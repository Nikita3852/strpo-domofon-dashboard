from datetime import datetime, timedelta, timezone

from models import Event
from scoring import assess_events

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def _event(kind, severity, minutes_ago=10, n=1):
    rows = []
    for i in range(n):
        e = Event(
            panel_id=1,
            happened_at=NOW - timedelta(minutes=minutes_ago + i),
            event_type=kind,
            severity=severity,
            message="test",
        )
        rows.append(e)
    return rows


def test_empty():
    assert assess_events([], now=NOW)["reason"] == "нет событий"


def test_normal_traffic():
    events = _event("door_open", "info", n=20) + _event("call_ok", "info", n=10)
    assert assess_events(events, now=NOW)["reason"] == "норма"


def test_sip_spike():
    events = _event("sip_error", "error", n=12) + _event("call_start", "warn", n=18)
    assert assess_events(events, now=NOW)["reason"] == "много SIP-ошибок"


def test_reboots():
    events = _event("reboot", "error", n=8) + _event("offline", "error", n=8)
    assert assess_events(events, now=NOW)["reason"] == "серия перезагрузок"


def test_silence():
    events = [
        Event(
            panel_id=1,
            happened_at=NOW - timedelta(days=40),
            event_type="offline",
            severity="warn",
            message="silence",
        )
    ]
    assert assess_events(events, now=NOW)["reason"] == "панель давно молчит"
