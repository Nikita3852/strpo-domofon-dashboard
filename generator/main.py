"""Микросервис-генератор учебных событий панелей.

Шлёт поток в backend, при обрыве повторяет запрос, после серии ошибок
открывает circuit breaker. Панель SYN-A-003 намеренно не трогаем —
она должна оставаться «молчащей» для гипотезы недоступности.
"""

from __future__ import annotations

import logging
import os
import random
import time

import requests
from prometheus_client import Counter, start_http_server
from tenacity import retry, stop_after_attempt, wait_exponential

logging.basicConfig(level=logging.INFO, format="%(asctime)s generator %(message)s")
log = logging.getLogger("generator")

BACKEND = os.environ.get("BACKEND_URL", "http://backend:5000").rstrip("/")
API_KEY = os.environ.get("GENERATOR_API_KEY", "")
CONSUL = os.environ.get("CONSUL_URL", "").rstrip("/")
SERVICE_ID = os.environ.get("HOSTNAME", "generator-1")
SENT = Counter("generator_events_sent_total", "успешно отправлено")
FAILED = Counter("generator_events_failed_total", "ошибки отправки")

NORMAL = ("SYN-A-001", "SYN-P-010", "SYN-N-020", "SYN-A-004")
SIP_PANEL = "SYN-P-012"
REBOOT_PANEL = "SYN-N-023"

_fail_streak = 0
_open_until = 0.0


class CircuitOpen(Exception):
    pass


def _headers() -> dict:
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["X-API-Key"] = API_KEY
    return headers


def register() -> None:
    payload = {
        "id": SERVICE_ID,
        "name": "generator",
        "address": os.environ.get("SERVICE_ADDRESS", f"{SERVICE_ID}:8000"),
        "port": 8000,
        "tags": ["data-generator", "iot"],
        "health_url": os.environ.get("HEALTH_URL", ""),
    }
    try:
        requests.post(f"{BACKEND}/discovery/register", json=payload, timeout=5)
        log.info("registered via backend")
    except requests.RequestException as exc:
        log.warning("backend register failed: %s", exc)
    if CONSUL:
        try:
            requests.put(
                f"{CONSUL}/v1/agent/service/register",
                json={
                    "ID": SERVICE_ID,
                    "Name": "generator",
                    "Address": "generator",
                    "Port": 8000,
                    "Tags": ["data-generator", "iot"],
                    "Check": {"TTL": "30s"},
                },
                timeout=3,
            )
        except requests.RequestException as exc:
            log.warning("consul register failed: %s", exc)


def pick_event() -> dict:
    roll = random.random()
    if roll < 0.35:
        return {
            "panel_code": SIP_PANEL,
            "event_type": "sip_error",
            "severity": "error",
            "message": "учебный сбой SIP-регистрации",
        }
    if roll < 0.5:
        return {
            "panel_code": REBOOT_PANEL,
            "event_type": random.choice(["reboot", "offline"]),
            "severity": "error",
            "message": "учебная серия перезапусков",
        }
    return {
        "panel_code": random.choice(NORMAL),
        "event_type": random.choice(["door_open", "call_start", "call_ok", "key_ok"]),
        "severity": "info",
        "message": "штатное событие учебного стенда",
    }


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.4, min=0.4, max=4))
def send(event: dict) -> None:
    global _fail_streak, _open_until
    if time.time() < _open_until:
        raise CircuitOpen("circuit open")
    r = requests.post(f"{BACKEND}/api/v1/events", json=event, headers=_headers(), timeout=5)
    r.raise_for_status()
    _fail_streak = 0
    SENT.inc()


def send_safe(event: dict) -> None:
    global _fail_streak, _open_until
    try:
        send(event)
        log.info("sent %s %s", event["panel_code"], event["event_type"])
    except CircuitOpen:
        log.warning("circuit open, skip")
        FAILED.inc()
    except Exception as exc:
        _fail_streak += 1
        FAILED.inc()
        log.error("send failed: %s (streak=%s)", exc, _fail_streak)
        if _fail_streak >= 5:
            _open_until = time.time() + 20
            _fail_streak = 0
            log.error("circuit opened for 20s")


def main() -> None:
    start_http_server(int(os.environ.get("METRICS_PORT", "8000")))
    register()
    interval = float(os.environ.get("INTERVAL_SEC", "5"))
    while True:
        send_safe(pick_event())
        time.sleep(interval)


if __name__ == "__main__":
    main()
