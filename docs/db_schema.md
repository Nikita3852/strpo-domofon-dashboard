# Схема БД

```mermaid
erDiagram
  panels ||--o{ events : writes
  panels ||--o{ risk_assessments : scored
  panels {
    int id PK
    string code UK
    string vendor
    string firmware
    string district
    string courtyard
    string fake_ip
    date installed_on
  }
  events {
    int id PK
    int panel_id FK
    datetime happened_at
    string event_type
    string severity
    string message
  }
  risk_assessments {
    int id PK
    int panel_id FK
    datetime assessed_at
    string reason
    float score
    string details
  }
  service_registry {
    string service_id UK
    string name
    string address
    int port
    string tags
  }
```

Нормализация: панели отдельно от журнала, оценка риска — снимок анализатора, не колонка в `panels`. Так можно смотреть историю оценок.

Миграции: `backend/alembic/versions/001_initial_schema.py`.
В Docker схему и демо-данные на пустом томе создаёт `db/init.sql`.
Локально SQLite таблицы строит `init_db()` / `create_all()`.
