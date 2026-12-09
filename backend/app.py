import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from marshmallow import ValidationError
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from sqlalchemy import func

from dbutil import get_session, init_db
from discovery import list_services, register_service
from models import Event, Panel, RiskAssessment
from openapi import OPENAPI, SWAGGER_HTML
from api.v1.events import bp as events_bp
from schemas import PanelUpdateSchema, RiskInSchema, ServiceInSchema
from scoring import assess_events
from seed import seed

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"

log = logging.getLogger("api")
logging.basicConfig(level=logging.INFO)

REQUESTS = Counter("api_requests_total", "HTTP запросов", ["method", "path", "status"])
LATENCY = Histogram("api_request_seconds", "время ответа API", ["path"])
EVENTS_IN = Counter("events_ingested_total", "событий принято генератором")
AT_RISK = Gauge("panels_at_risk", "панелей в зоне риска")

risk_in = RiskInSchema()
service_in = ServiceInSchema()
panel_update_schema = PanelUpdateSchema()


def as_iso(value):
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def create_app() -> Flask:
    app = Flask(__name__)
    origins = os.environ.get("CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:5000,http://localhost")
    CORS(app, origins=[o.strip() for o in origins.split(",") if o.strip()], supports_credentials=True)
    Limiter(get_remote_address, app=app, default_limits=["100 per minute"], storage_uri="memory://")
    app.register_blueprint(events_bp)

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({"error": "Invalid input", "details": getattr(error, "description", str(error))}), 400

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "not found"}), 404

    @app.after_request
    def after(response):
        path = request.path
        REQUESTS.labels(request.method, path, str(response.status_code)).inc()
        return response

    @app.get("/api/health")
    def health():
        session = get_session()
        try:
            session.query(Panel).count()
            return jsonify({"ok": True, "db": "up", "data": "synthetic"})
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 503
        finally:
            session.close()

    @app.get("/metrics")
    def metrics():
        session = get_session()
        try:
            n = 0
            for panel in session.query(Panel).all():
                latest = (
                    session.query(RiskAssessment)
                    .filter_by(panel_id=panel.id)
                    .order_by(RiskAssessment.assessed_at.desc())
                    .first()
                )
                reason = latest.reason if latest else assess_events(panel.events)["reason"]
                if reason != "норма":
                    n += 1
            AT_RISK.set(n)
        finally:
            session.close()
        return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

    @app.get("/api/openapi.json")
    def openapi_json():
        return jsonify(OPENAPI)

    @app.get("/api/docs")
    def docs():
        return SWAGGER_HTML

    @app.get("/api/v1/panels")
    def panels():
        started = time.perf_counter()
        session = get_session()
        try:
            rows = []
            for panel in session.query(Panel).order_by(Panel.code):
                last = max((e.happened_at for e in panel.events), default=None)
                rows.append(
                    {
                        "code": panel.code,
                        "vendor": panel.vendor,
                        "firmware": panel.firmware,
                        "district": panel.district,
                        "courtyard": panel.courtyard,
                        "fake_ip": panel.fake_ip,
                        "events_count": len(panel.events),
                        "error_count": sum(1 for e in panel.events if e.severity == "error"),
                        "last_event_at": as_iso(last),
                    }
                )
            LATENCY.labels("/api/v1/panels").observe(time.perf_counter() - started)
            return jsonify({"source": "synthetic", "items": rows})
        finally:
            session.close()

    @app.get("/api/v1/panels/<code>")
    def panel_one(code: str):
        session = get_session()
        try:
            panel = session.query(Panel).filter_by(code=code).one_or_none()
            if panel is None:
                return jsonify({"error": "panel not found"}), 404
            return jsonify(
                {
                    "code": panel.code,
                    "vendor": panel.vendor,
                    "firmware": panel.firmware,
                    "district": panel.district,
                    "courtyard": panel.courtyard,
                    "fake_ip": panel.fake_ip,
                    "events_count": len(panel.events),
                }
            )
        finally:
            session.close()

    @app.put("/api/v1/panels/<code>")
    def panel_update(code: str):
        try:
            data = panel_update_schema.load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return jsonify({"error": "Invalid input", "details": err.messages}), 400
        session = get_session()
        try:
            panel = session.query(Panel).filter_by(code=code).one_or_none()
            if panel is None:
                return jsonify({"error": "panel not found"}), 404
            if "firmware" in data:
                panel.firmware = data["firmware"]
            if "courtyard" in data:
                panel.courtyard = data["courtyard"]
            session.commit()
            return jsonify({"code": panel.code, "firmware": panel.firmware, "courtyard": panel.courtyard})
        finally:
            session.close()

    @app.get("/api/v1/metrics/aggregate")
    def aggregate():
        interval = request.args.get("interval", "hour")
        trunc = {"minute": "minute", "hour": "hour", "day": "day"}.get(interval, "hour")
        session = get_session()
        try:
            dialect = session.bind.dialect.name if session.bind is not None else "sqlite"
            if dialect == "postgresql":
                bucket = func.date_trunc(trunc, Event.happened_at).label("bucket")
                rows = (
                    session.query(bucket, Event.event_type, Event.severity, func.count(Event.id))
                    .group_by(bucket, Event.event_type, Event.severity)
                    .order_by(bucket)
                    .all()
                )
                series = [
                    {
                        "bucket": as_iso(b) if isinstance(b, datetime) else str(b),
                        "event_type": t,
                        "severity": s,
                        "n": n,
                    }
                    for b, t, s, n in rows
                ]
            else:
                fmt = {"minute": "%Y-%m-%d %H:%M", "hour": "%Y-%m-%d %H:00", "day": "%Y-%m-%d"}[trunc]
                counts = {}
                for event in session.query(Event).all():
                    dt = event.happened_at
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    key = (dt.astimezone(timezone.utc).strftime(fmt), event.event_type, event.severity)
                    counts[key] = counts.get(key, 0) + 1
                series = [
                    {"bucket": b, "event_type": t, "severity": s, "n": n}
                    for (b, t, s), n in sorted(counts.items())
                ]
            return jsonify({"interval": interval, "items": series})
        finally:
            session.close()

    @app.get("/api/v1/stats")
    def stats():
        session = get_session()
        try:
            breakdown = (
                session.query(Event.event_type, Event.severity, func.count(Event.id))
                .group_by(Event.event_type, Event.severity)
                .all()
            )
            return jsonify(
                {
                    "source": "synthetic",
                    "panels": session.query(Panel).count(),
                    "events": session.query(Event).count(),
                    "breakdown": [{"event_type": t, "severity": s, "n": n} for t, s, n in breakdown],
                }
            )
        finally:
            session.close()

    @app.get("/api/v1/risk")
    def risk():
        session = get_session()
        try:
            items = []
            now = datetime.now(timezone.utc)
            for panel in session.query(Panel).order_by(Panel.code):
                latest = (
                    session.query(RiskAssessment)
                    .filter_by(panel_id=panel.id)
                    .order_by(RiskAssessment.assessed_at.desc())
                    .first()
                )
                live = assess_events(panel.events, now=now)
                reason = latest.reason if latest else live["reason"]
                score = latest.score if latest else live["score"]
                details = latest.details if latest else live["details"]
                items.append(
                    {
                        "code": panel.code,
                        "vendor": panel.vendor,
                        "errors": live["errors"],
                        "reason": reason,
                        "score": score,
                        "details": details,
                        "last_event_at": as_iso(live["last_event_at"]),
                        "source": "analyzer" if latest else "live",
                    }
                )
            return jsonify({"source": "synthetic", "items": items})
        finally:
            session.close()

    @app.post("/api/v1/risk-assessments")
    def risk_write():
        try:
            data = risk_in.load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return jsonify({"error": "Invalid input", "details": err.messages}), 400
        session = get_session()
        try:
            panel = session.query(Panel).filter_by(code=data["panel_code"]).one_or_none()
            if panel is None:
                return jsonify({"error": "panel not found"}), 404
            row = RiskAssessment(
                panel_id=panel.id,
                assessed_at=datetime.now(timezone.utc),
                reason=data["reason"],
                score=data["score"],
                details=data["details"],
            )
            session.add(row)
            session.commit()
            return jsonify({"id": row.id, "status": "success"}), 201
        finally:
            session.close()

    @app.post("/discovery/register")
    def discovery_register():
        try:
            data = service_in.load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return jsonify({"error": "Invalid input", "details": err.messages}), 400
        result = register_service(data)
        return jsonify(result)

    @app.get("/discovery/services")
    def discovery_list():
        tag = request.args.get("tag")
        return jsonify({"items": list_services(tag)})

    # совместимость с первой витриной
    app.add_url_rule("/api/panels", view_func=panels)
    app.add_url_rule("/api/stats", view_func=stats)
    app.add_url_rule("/api/risk", view_func=risk)

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND, "index.html")

    @app.get("/<path:filename>")
    def static_file(filename):
        if filename.startswith("api/") or filename.startswith("discovery/"):
            return jsonify({"error": "not found"}), 404
        return send_from_directory(FRONTEND, filename)

    return app


app = create_app()


def prepare() -> None:
    init_db()
    if os.environ.get("SKIP_SEED") != "1":
        seed(force=False)
    if os.environ.get("SELF_REGISTER", "1") == "1":
        try:
            register_service(
                {
                    "id": os.environ.get("HOSTNAME", "backend-local"),
                    "name": "backend",
                    "address": os.environ.get("SERVICE_ADDRESS", "backend:5000"),
                    "port": 5000,
                    "tags": ["api", "v1"],
                    "health_url": os.environ.get("HEALTH_URL", ""),
                }
            )
        except Exception as exc:
            log.warning("self-register skipped: %s", exc)


prepare()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=os.environ.get("FLASK_DEBUG") == "1")
