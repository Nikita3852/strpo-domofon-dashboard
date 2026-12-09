# Тесты и мониторинг (лабораторная 7)

## Unit и API

Из каталога `backend`:

```bat
python -m pytest --cov=. --cov-report=term-missing
```

Покрыто:

- правила риска (`test_scoring.py`) — пустой журнал, норма, SIP, перезагрузки, тишина;
- валидация Marshmallow (неверный `event_type` → 400);
- приём события, снимок анализатора, агрегация, fallback-реестр сервисов;
- три контрольные панели после `seed()`.

Отдельная тестовая SQLite, боевой `data/local.db` не трогается.

## Нагрузка

С запущенным API:

```bat
python backend\tests\load_probe.py
```

80 последовательных запросов к `/api/v1/panels`. Прогон 7 декабря 2026, Docker Desktop, ошибок 0:

- среднее **909 мс**
- p95 **1117 мс**

Цифра большая, потому что запросы идут по одному через Docker Desktop на Windows, а не пачкой. Для учебного стенда важно, что ни один запрос не упал.

## Витрина

`frontend/dashboard.test.js` проверяет окраску риска и сборку ряда для графика:

```bat
node --test frontend\dashboard.test.js
```

## CRUD

Коллекция для Postman: `docs/postman_collection.json`. Покрывает создание, чтение, изменение и удаление события и смену прошивки панели.

## Метрики

| Имя | Откуда | Смысл для исследования |
|---|---|---|
| `events_ingested_total` | backend | сколько событий дошло до журнала |
| `panels_at_risk` | backend `/metrics` | сколько панелей не в «норме» |
| `api_request_seconds` | backend | задержка API |
| `generator_events_sent_total` | generator | живой поток |
| `analyzer_panels_at_risk` | analyzer | оценка научного модуля |

VictoriaMetrics скрейпит эти точки по `monitoring/scrape.yml`. UI: http://localhost:8428/vmui
