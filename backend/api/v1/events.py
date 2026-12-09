"""CRUD журнала событий. Генератор пишет сюда, витрина читает."""

import os
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from marshmallow import ValidationError

from dbutil import get_session
from models import Event, Panel
from schemas import EventInSchema, EventUpdateSchema

bp = Blueprint("events", __name__, url_prefix="/api/v1")
event_in = EventInSchema()
event_update = EventUpdateSchema()


def as_iso(value):
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def event_json(event: Event) -> dict:
    return {
        "id": event.id,
        "panel_code": event.panel.code,
        "happened_at": as_iso(event.happened_at),
        "event_type": event.event_type,
        "severity": event.severity,
        "message": event.message,
    }


def _check_generator_key():
    expected_key = os.environ.get("GENERATOR_API_KEY")
    if expected_key and request.headers.get("X-API-Key") != expected_key:
        return jsonify({"error": "forbidden"}), 403
    return None


@bp.get("/events")
def events_list():
    session = get_session()
    try:
        limit = min(int(request.args.get("limit", 100)), 500)
        query = session.query(Event).join(Panel)
        code = request.args.get("panel")
        if code:
            query = query.filter(Panel.code == code)
        query = query.order_by(Event.happened_at.desc()).limit(limit)
        return jsonify({"items": [event_json(event) for event in query.all()]})
    finally:
        session.close()


@bp.get("/events/<int:event_id>")
def events_one(event_id: int):
    session = get_session()
    try:
        event = session.get(Event, event_id)
        if event is None:
            return jsonify({"error": "event not found"}), 404
        return jsonify(event_json(event))
    finally:
        session.close()


@bp.post("/events")
def events_create():
    denied = _check_generator_key()
    if denied is not None:
        return denied
    try:
        data = event_in.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"error": "Invalid input", "details": err.messages}), 400
    session = get_session()
    try:
        panel = session.query(Panel).filter_by(code=data["panel_code"]).one_or_none()
        if panel is None:
            return jsonify({"error": "panel not found"}), 404
        event = Event(
            panel_id=panel.id,
            happened_at=data.get("happened_at") or datetime.now(timezone.utc),
            event_type=data["event_type"],
            severity=data["severity"],
            message=data["message"],
        )
        session.add(event)
        session.commit()
        from app import EVENTS_IN

        EVENTS_IN.inc()
        return jsonify({"id": event.id, "status": "success"}), 201
    finally:
        session.close()


@bp.put("/events/<int:event_id>")
def events_update(event_id: int):
    try:
        data = event_update.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"error": "Invalid input", "details": err.messages}), 400
    session = get_session()
    try:
        event = session.get(Event, event_id)
        if event is None:
            return jsonify({"error": "event not found"}), 404
        if "message" in data:
            event.message = data["message"]
        if "severity" in data:
            event.severity = data["severity"]
        session.commit()
        return jsonify(event_json(event))
    finally:
        session.close()


@bp.delete("/events/<int:event_id>")
def events_delete(event_id: int):
    session = get_session()
    try:
        event = session.get(Event, event_id)
        if event is None:
            return jsonify({"error": "event not found"}), 404
        session.delete(event)
        session.commit()
        return jsonify({"status": "deleted", "id": event_id})
    finally:
        session.close()
