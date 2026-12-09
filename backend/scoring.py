"""Учебные правила зоны риска отказа панели.

Гипотеза: по потоку событий можно выделить устройство раньше жалобы.
Пороги подобраны под синтетический стенд, не под боевой мониторинг.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable

SILENCE_AFTER = timedelta(days=14)
ERROR_SPIKE = 8
SIP_SHARE = 0.3
REBOOT_EVENTS = {"reboot", "offline"}


def assess_events(
    events: Iterable[Any],
    now: datetime | None = None,
) -> dict[str, Any]:
    """Вернуть оценку по списку объектов с полями event_type, severity, happened_at."""
    now = now or datetime.now(timezone.utc)
    items = list(events)
    if not items:
        return {
            "reason": "нет событий",
            "score": 80,
            "errors": 0,
            "last_event_at": None,
            "details": "в журнале нет ни одной записи",
        }

    types = Counter(getattr(e, "event_type") for e in items)
    errors = sum(1 for e in items if getattr(e, "severity") == "error")
    last = max(getattr(e, "happened_at") for e in items)
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    now_cmp = now if now.tzinfo else now.replace(tzinfo=timezone.utc)

    sip = types.get("sip_error", 0)
    reboots = types.get("reboot", 0) + types.get("offline", 0)
    n = len(items)

    if last < now_cmp - SILENCE_AFTER and n <= 3:
        return {
            "reason": "панель давно молчит",
            "score": 90,
            "errors": errors,
            "last_event_at": last,
            "details": f"последнее событие {last.isoformat()}, записей {n}",
        }
    if reboots >= 6 and reboots / n >= 0.5:
        return {
            "reason": "серия перезагрузок",
            "score": 85,
            "errors": errors,
            "last_event_at": last,
            "details": f"reboot/offline={reboots} из {n} событий",
        }
    if errors >= ERROR_SPIKE and sip and sip / n >= SIP_SHARE:
        return {
            "reason": "много SIP-ошибок",
            "score": 75,
            "errors": errors,
            "last_event_at": last,
            "details": f"sip_error={sip}, аварийных={errors}",
        }
    if errors >= ERROR_SPIKE:
        return {
            "reason": "много аварийных событий",
            "score": 70,
            "errors": errors,
            "last_event_at": last,
            "details": f"аварийных={errors} из {n}",
        }
    return {
        "reason": "норма",
        "score": 10,
        "errors": errors,
        "last_event_at": last,
        "details": f"событий {n}, аварийных {errors}",
    }
