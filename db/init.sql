-- Учебные данные. Никаких боевых IP, дворов и серийников.
-- Адреса — вымысел, IP из документации TEST-NET-1 (192.0.2.0/24).
-- Время событий считается от now(), чтобы сюжет «панель молчит» оставался правдой.

CREATE TABLE IF NOT EXISTS panels (
    id          SERIAL PRIMARY KEY,
    code        TEXT NOT NULL UNIQUE,
    vendor      TEXT NOT NULL,
    firmware    TEXT NOT NULL,
    district    TEXT NOT NULL,
    courtyard   TEXT NOT NULL,
    fake_ip     TEXT NOT NULL,
    installed_on DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id          BIGSERIAL PRIMARY KEY,
    panel_id    INTEGER NOT NULL REFERENCES panels(id),
    happened_at TIMESTAMPTZ NOT NULL,
    event_type  TEXT NOT NULL,
    severity    TEXT NOT NULL CHECK (severity IN ('info', 'warn', 'error')),
    message     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS risk_assessments (
    id          SERIAL PRIMARY KEY,
    panel_id    INTEGER NOT NULL REFERENCES panels(id),
    assessed_at TIMESTAMPTZ NOT NULL,
    reason      TEXT NOT NULL,
    score       DOUBLE PRECISION NOT NULL,
    details     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS service_registry (
    id          SERIAL PRIMARY KEY,
    service_id  TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    address     TEXT NOT NULL,
    port        INTEGER NOT NULL,
    tags        TEXT,
    health      TEXT,
    updated_at  TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_events_panel_time ON events (panel_id, happened_at DESC);
CREATE INDEX IF NOT EXISTS idx_events_type ON events (event_type);

INSERT INTO panels (code, vendor, firmware, district, courtyard, fake_ip, installed_on) VALUES
    ('SYN-A-001', 'Aurora', '3.2.1', 'Северный', 'уч. двор Берёзовая 1',  '192.0.2.11', '2023-04-12'),
    ('SYN-A-002', 'Aurora', '3.2.1', 'Северный', 'уч. двор Берёзовая 3',  '192.0.2.12', '2023-05-03'),
    ('SYN-A-003', 'Aurora', '3.1.8', 'Северный', 'уч. двор Кедровая 7',   '192.0.2.13', '2022-11-20'),
    ('SYN-P-010', 'Plexum', '2.9.4', 'Центр',    'уч. двор Липовая 4',    '192.0.2.21', '2024-01-15'),
    ('SYN-P-011', 'Plexum', '2.9.4', 'Центр',    'уч. двор Липовая 8',    '192.0.2.22', '2024-02-02'),
    ('SYN-P-012', 'Plexum', '2.8.0', 'Центр',    'уч. двор Ясеневая 2',   '192.0.2.23', '2021-09-08'),
    ('SYN-N-020', 'Nexora', '1.6.2', 'Заречный', 'уч. двор Сосновая 11',  '192.0.2.31', '2024-06-19'),
    ('SYN-N-021', 'Nexora', '1.6.2', 'Заречный', 'уч. двор Сосновая 15',  '192.0.2.32', '2024-07-01'),
    ('SYN-N-022', 'Nexora', '1.5.0', 'Заречный', 'уч. двор Ивовая 9',     '192.0.2.33', '2022-03-14'),
    ('SYN-A-004', 'Aurora', '3.2.1', 'Южный',    'уч. двор Рябиновая 5',  '192.0.2.41', '2023-08-22'),
    ('SYN-P-013', 'Plexum', '2.9.4', 'Южный',    'уч. двор Кленовая 6',   '192.0.2.42', '2024-03-11'),
    ('SYN-N-023', 'Nexora', '1.4.9', 'Южный',    'уч. двор Тополиная 2',  '192.0.2.43', '2021-12-01');

INSERT INTO events (panel_id, happened_at, event_type, severity, message)
SELECT p.id,
       now() - interval '6 hours' + (g || ' minutes')::interval,
       (ARRAY['door_open', 'call_start', 'call_ok', 'key_ok'])[1 + (g % 4)],
       'info',
       'штатное событие учебного стенда'
FROM panels p
CROSS JOIN generate_series(0, 39) AS g
WHERE p.code IN ('SYN-A-001', 'SYN-P-010', 'SYN-N-020', 'SYN-A-004');

INSERT INTO events (panel_id, happened_at, event_type, severity, message)
SELECT p.id,
       now() - interval '3 hours' + (g || ' minutes')::interval,
       CASE WHEN g % 3 = 0 THEN 'sip_error' ELSE 'call_start' END,
       CASE WHEN g % 3 = 0 THEN 'error' ELSE 'warn' END,
       CASE WHEN g % 3 = 0 THEN 'учебный сбой SIP-регистрации' ELSE 'повторный набор' END
FROM panels p
CROSS JOIN generate_series(0, 29) AS g
WHERE p.code = 'SYN-P-012';

INSERT INTO events (panel_id, happened_at, event_type, severity, message)
SELECT p.id,
       now() - interval '4 hours' + (g * 12 || ' minutes')::interval,
       CASE WHEN g % 2 = 0 THEN 'reboot' ELSE 'offline' END,
       'error',
       'учебная серия перезапусков'
FROM panels p
CROSS JOIN generate_series(0, 15) AS g
WHERE p.code = 'SYN-N-023';

INSERT INTO events (panel_id, happened_at, event_type, severity, message)
SELECT p.id,
       now() - interval '40 days',
       'offline',
       'warn',
       'последнее известное событие, дальше тишина'
FROM panels p
WHERE p.code = 'SYN-A-003';
