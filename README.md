# Научный дашборд надёжности IoT-панелей домофонии

Учебный проект по курсу «Современные технологии разработки программного обеспечения». Восемь лабораторных — один стенд.

**Тема исследования.** Можно ли по потоку событий панели (открытия, звонки, SIP, перезагрузки) выделять устройства в зоне риска отказа раньше, чем появится жалоба.

**Важно.** Все данные синтетические. Дворы выдуманы, IP взяты из диапазона документации `192.0.2.0/24` (TEST-NET-1). Боевые панели, адреса домов и пароли в репозиторий не попадают.

## Сервисы

| Сервис | Зачем | Порт |
|---|---|---|
| `gateway` | единая точка входа (лаба 8) | 80 |
| `db` | PostgreSQL 18, том `pgdata` | 5432 |
| `backend` | Flask API `/api/v1`, `/api/docs`, `/metrics` | 5000 |
| `frontend` | витрина + графики + прокси `/api` | 3000 |
| `notebook` | Jupyter, временные ряды | 8888 |
| `consul` | service discovery (лаба 5) | 8500 |
| `generator` | поток учебных событий (лаба 6) | 8000 метрики |
| `analyzer` | оценка риска по гипотезе (лаба 6) | 8001 метрики |
| `victoriametrics` | мониторинг (лаба 7) | 8428 |

Бэкенд ходит в базу по имени `db` в сети `app-network`. Секреты только в `.env`.

## Запуск без Docker

```bat
cd strpo-domofon-dashboard
python run_local.py
```

Откройте http://127.0.0.1:5000 и Swagger http://127.0.0.1:5000/api/docs

С генератором и анализатором: `python run_local.py --full`

Перезалить учебные данные: `python backend\seed.py --force` из папки `backend`.

Тесты: `python -m pytest` из папки `backend`.

## Первый запуск в Docker

1. Установите Docker Desktop.
2. Скопируйте окружение: `copy .env-example .env`
3. Запуск:

```bash
docker compose up --build -d
docker compose ps
```

4. Проверка:

- дашборд: http://localhost и http://localhost:3000
- API: http://localhost:5000/api/health
- Swagger: http://localhost:5000/api/docs
- Consul: http://localhost:8500
- VictoriaMetrics: http://localhost:8428/vmui
- Jupyter: http://localhost:8888 — токен из `.env`

После удаления контейнеров данные таблиц остаются в named volume `pgdata`. С нуля:

```bash
docker compose down -v
docker compose up --build -d
```

## Что смотреть на защите

Три контрольные панели: `SYN-P-012` (SIP), `SYN-N-023` (перезагрузки), `SYN-A-003` (молчит). Разбор — `docs/defense.md`, схема — `docs/architecture.md`.

## Лабораторные в этом репозитории

1. Docker Compose, volumes, сеть, Jupyter как научная добавка.
2. SQLAlchemy-модели, Alembic `backend/alembic`, схема `docs/db_schema.md`.
3. REST `/api/v1`, Marshmallow, OpenAPI `/api/docs`, агрегация рядов.
4. Витрина с графиками Chart.js, состояния загрузка/ошибка, прокси nginx.
5. Consul + регистрация и `/discovery/services`.
6. Генератор событий и анализатор риска, retry и circuit breaker.
7. pytest, `/metrics`, VictoriaMetrics, `docs/testing.md`.
8. gateway на порту 80, документация, чек-лист защиты.

Сдача в ИнфоУПро: первая строка комментария — ссылка на публичный репозиторий, вторая — хеш коммита.
