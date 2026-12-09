"""Микросервис-анализатор надёжности панелей.

Читает журнал через REST, применяет правила scoring и пишет снимок
в /api/v1/risk-assessments. Это научный модуль стенда: гипотеза
«аномальный поток → зона отказа» считается здесь, а не во фронте.
"""

from __future__ import annotations

import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from prometheus_client import Gauge, start_http_server

try:
    from scoring import assess_events
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
    from scoring import assess_events

logging.basicConfig(level=logging.INFO, format="%(asctime)s analyzer %(message)s")
log = logging.getLogger("analyzer")

BACKEND = os.environ.get("BACKEND_URL", "http://backend:5000").rstrip("/")
CONSUL = os.environ.get("CONSUL_URL", "").rstrip("/")
SERVICE_ID = os.environ.get("HOSTNAME", "analyzer-1")
AT_RISK = Gauge("analyzer_panels_at_risk", "панелей не в норме")


class Row:
    def __init__(self, event_type, severity, happened_at):
        self.event_type = event_type
        self.severity = severity
        self.happened_at = happened_at


def parse_dt(value: str | None):
    if not value:
        return datetime.now(timezone.utc)
    raw = value.replace("Z", "+00:00")
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def register() -> None:
    payload = {
        "id": SERVICE_ID,
        "name": "analyzer",
        "address": os.environ.get("SERVICE_ADDRESS", f"{SERVICE_ID}:8001"),
        "port": 8001,
        "tags": ["analyzer", "iot", "reliability"],
        "health_url": os.environ.get("HEALTH_URL", ""),
    }
    try:
        requests.post(f"{BACKEND}/discovery/register", json=payload, timeout=5)
        log.info("registered via backend")
    except requests.RequestException as exc:
        log.warning("register failed: %s", exc)
    if CONSUL:
        try:
            requests.put(
                f"{CONSUL}/v1/agent/service/register",
                json={
                    "ID": SERVICE_ID,
                    "Name": "analyzer",
                    "Address": "analyzer",
                    "Port": 8001,
                    "Tags": ["analyzer", "iot", "reliability"],
                    "Check": {"TTL": "30s"},
                },
                timeout=3,
            )
        except requests.RequestException as exc:
            log.warning("consul register failed: %s", exc)


def cycle() -> None:
    panels = requests.get(f"{BACKEND}/api/v1/panels", timeout=10).json()["items"]
    risky = 0
    for panel in panels:
        events_json = requests.get(
            f"{BACKEND}/api/v1/events",
            params={"panel": panel["code"], "limit": 400},
            timeout=10,
        ).json()["items"]
        rows = [
            Row(e["event_type"], e["severity"], parse_dt(e.get("happened_at")))
            for e in events_json
        ]
        verdict = assess_events(rows)
        if verdict["reason"] != "норма":
            risky += 1
        requests.post(
            f"{BACKEND}/api/v1/risk-assessments",
            json={
                "panel_code": panel["code"],
                "reason": verdict["reason"],
                "score": verdict["score"],
                "details": verdict["details"],
            },
            timeout=10,
        ).raise_for_status()
        log.info("%s -> %s (%s)", panel["code"], verdict["reason"], verdict["score"])
    AT_RISK.set(risky)


def main() -> None:
    start_http_server(int(os.environ.get("METRICS_PORT", "8001")))
    register()
    interval = float(os.environ.get("INTERVAL_SEC", "20"))
    while True:
        try:
            cycle()
        except Exception as exc:
            log.error("cycle failed: %s", exc)
        time.sleep(interval)


if __name__ == "__main__":
    main()
