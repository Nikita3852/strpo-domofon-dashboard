from datetime import date, datetime, timedelta, timezone

from dbutil import get_session, init_db
from models import Event, Panel, RiskAssessment
from scoring import assess_events

PANELS = [
    ("SYN-A-001", "Aurora", "3.2.1", "Северный", "уч. двор Берёзовая 1", "192.0.2.11", date(2023, 4, 12)),
    ("SYN-A-002", "Aurora", "3.2.1", "Северный", "уч. двор Берёзовая 3", "192.0.2.12", date(2023, 5, 3)),
    ("SYN-A-003", "Aurora", "3.1.8", "Северный", "уч. двор Кедровая 7", "192.0.2.13", date(2022, 11, 20)),
    ("SYN-P-010", "Plexum", "2.9.4", "Центр", "уч. двор Липовая 4", "192.0.2.21", date(2024, 1, 15)),
    ("SYN-P-011", "Plexum", "2.9.4", "Центр", "уч. двор Липовая 8", "192.0.2.22", date(2024, 2, 2)),
    ("SYN-P-012", "Plexum", "2.8.0", "Центр", "уч. двор Ясеневая 2", "192.0.2.23", date(2021, 9, 8)),
    ("SYN-N-020", "Nexora", "1.6.2", "Заречный", "уч. двор Сосновая 11", "192.0.2.31", date(2024, 6, 19)),
    ("SYN-N-021", "Nexora", "1.6.2", "Заречный", "уч. двор Сосновая 15", "192.0.2.32", date(2024, 7, 1)),
    ("SYN-N-022", "Nexora", "1.5.0", "Заречный", "уч. двор Ивовая 9", "192.0.2.33", date(2022, 3, 14)),
    ("SYN-A-004", "Aurora", "3.2.1", "Южный", "уч. двор Рябиновая 5", "192.0.2.41", date(2023, 8, 22)),
    ("SYN-P-013", "Plexum", "2.9.4", "Южный", "уч. двор Кленовая 6", "192.0.2.42", date(2024, 3, 11)),
    ("SYN-N-023", "Nexora", "1.4.9", "Южный", "уч. двор Тополиная 2", "192.0.2.43", date(2021, 12, 1)),
]


def _write_assessments(session) -> None:
    now = datetime.now(timezone.utc)
    for panel in session.query(Panel).all():
        verdict = assess_events(panel.events, now=now)
        session.add(
            RiskAssessment(
                panel_id=panel.id,
                assessed_at=now,
                reason=verdict["reason"],
                score=verdict["score"],
                details=verdict["details"],
            )
        )


def seed(force: bool = False) -> None:
    init_db()
    session = get_session()
    try:
        if session.query(Panel).count() and not force:
            print("данные уже есть, пропуск (seed --force чтобы перезалить)")
            return
        if force:
            session.query(RiskAssessment).delete()
            session.query(Event).delete()
            session.query(Panel).delete()
            session.commit()

        by_code = {}
        for row in PANELS:
            panel = Panel(
                code=row[0],
                vendor=row[1],
                firmware=row[2],
                district=row[3],
                courtyard=row[4],
                fake_ip=row[5],
                installed_on=row[6],
            )
            session.add(panel)
            session.flush()
            by_code[panel.code] = panel

        now = datetime.now(timezone.utc)
        kinds = ["door_open", "call_start", "call_ok", "key_ok"]
        for code in ("SYN-A-001", "SYN-P-010", "SYN-N-020", "SYN-A-004"):
            start = now - timedelta(hours=6)
            for i in range(40):
                session.add(
                    Event(
                        panel_id=by_code[code].id,
                        happened_at=start + timedelta(minutes=i),
                        event_type=kinds[i % 4],
                        severity="info",
                        message="штатное событие учебного стенда",
                    )
                )

        sip_start = now - timedelta(hours=3)
        for i in range(30):
            bad = i % 3 == 0
            session.add(
                Event(
                    panel_id=by_code["SYN-P-012"].id,
                    happened_at=sip_start + timedelta(minutes=i),
                    event_type="sip_error" if bad else "call_start",
                    severity="error" if bad else "warn",
                    message="учебный сбой SIP-регистрации" if bad else "повторный набор",
                )
            )

        reboot_start = now - timedelta(hours=4)
        for i in range(16):
            session.add(
                Event(
                    panel_id=by_code["SYN-N-023"].id,
                    happened_at=reboot_start + timedelta(minutes=i * 12),
                    event_type="reboot" if i % 2 == 0 else "offline",
                    severity="error",
                    message="учебная серия перезапусков",
                )
            )

        session.add(
            Event(
                panel_id=by_code["SYN-A-003"].id,
                happened_at=now - timedelta(days=40),
                event_type="offline",
                severity="warn",
                message="последнее известное событие, дальше тишина",
            )
        )
        session.flush()
        _write_assessments(session)
        session.commit()
        print("залито панелей:", session.query(Panel).count(), "событий:", session.query(Event).count())
    finally:
        session.close()


if __name__ == "__main__":
    import sys

    seed(force="--force" in sys.argv)
