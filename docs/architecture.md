# Архитектура учебного стенда

Научный вопрос: можно ли по потоку событий IoT-панели (открытия, звонки, SIP, перезагрузки) выделить устройство в зоне риска отказа раньше жалобы жителя.

Все дворы, вендоры и IP синтетические. Диапазон адресов — `192.0.2.0/24` (TEST-NET-1).

## Компоненты

```mermaid
flowchart LR
  Browser[Браузер :80] --> Gateway[gateway nginx]
  Gateway --> Frontend[frontend :3000]
  Gateway --> Backend[backend Flask :5000]
  Frontend -->|/api| Backend
  Generator[generator] -->|POST /api/v1/events| Backend
  Analyzer[analyzer] -->|GET события, POST оценки| Backend
  Backend --> DB[(PostgreSQL volume pgdata)]
  Backend --> Consul[Consul :8500]
  Generator --> Consul
  Analyzer --> Consul
  VM[VictoriaMetrics :8428] -->|scrape /metrics| Backend
  VM --> Generator
  VM --> Analyzer
  Jupyter[notebook :8888] --> DB
```

## Поток данных исследования

1. `db/init.sql` и `backend/seed.py` кладут 12 панелей и три учебных сюжета.
2. Генератор продолжает поток: SIP на `SYN-P-012`, перезагрузки на `SYN-N-023`, штатные события на «здоровых», `SYN-A-003` не трогает.
3. Анализатор считает правила из `backend/scoring.py` и пишет `risk_assessments`.
4. Витрина читает `/api/v1/panels`, `/api/v1/risk`, `/api/v1/metrics/aggregate`.

## Почему не админка

Это не мониторинг двора. На защите объясняется гипотеза, три контрольных панели и пороги в `scoring.py`.
