OPENAPI = {
    "openapi": "3.0.3",
    "info": {
        "title": "Research Dashboard API",
        "version": "1.0.0",
        "description": (
            "Учебный API дашборда надёжности IoT-панелей домофонии. "
            "Все дворы и IP синтетические (TEST-NET-1)."
        ),
    },
    "servers": [{"url": "/", "description": "текущий хост"}],
    "paths": {
        "/api/health": {
            "get": {
                "summary": "Проверка API и БД",
                "responses": {"200": {"description": "ok"}, "503": {"description": "бд недоступна"}},
            }
        },
        "/api/v1/panels": {
            "get": {
                "summary": "Список учебных панелей",
                "responses": {"200": {"description": "список панелей"}},
            }
        },
        "/api/v1/panels/{code}": {
            "get": {
                "summary": "Одна панель",
                "parameters": [
                    {"name": "code", "in": "path", "required": True, "schema": {"type": "string"}}
                ],
                "responses": {"200": {"description": "панель"}, "404": {"description": "нет такой"}},
            },
            "put": {
                "summary": "Изменить прошивку или учебный двор",
                "responses": {"200": {"description": "обновлено"}, "400": {"description": "валидация"}, "404": {"description": "нет такой"}},
            },
        },
        "/api/v1/events": {
            "get": {
                "summary": "Журнал событий",
                "parameters": [
                    {"name": "panel", "in": "query", "schema": {"type": "string"}},
                    {"name": "limit", "in": "query", "schema": {"type": "integer", "default": 100}},
                ],
                "responses": {"200": {"description": "события"}},
            },
            "post": {
                "summary": "Принять событие от генератора",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/EventIn"},
                            "example": {
                                "panel_code": "SYN-P-012",
                                "event_type": "sip_error",
                                "severity": "error",
                                "message": "учебный сбой SIP-регистрации",
                            },
                        }
                    },
                },
                "responses": {
                    "201": {"description": "создано"},
                    "400": {"description": "ошибка валидации"},
                    "404": {"description": "панель не найдена"},
                },
            },
        },
        "/api/v1/events/{id}": {
            "get": {"summary": "Одно событие", "responses": {"200": {"description": "событие"}, "404": {"description": "нет"}}},
            "put": {"summary": "Изменить текст или важность", "responses": {"200": {"description": "обновлено"}, "404": {"description": "нет"}}},
            "delete": {"summary": "Удалить событие", "responses": {"200": {"description": "удалено"}, "404": {"description": "нет"}}},
        },
        "/api/v1/metrics/aggregate": {
            "get": {
                "summary": "Агрегация событий по интервалу (научная ручка временных рядов)",
                "parameters": [
                    {
                        "name": "interval",
                        "in": "query",
                        "schema": {"type": "string", "enum": ["hour", "day", "minute"]},
                    }
                ],
                "responses": {"200": {"description": "ряды"}},
            }
        },
        "/api/v1/risk": {
            "get": {"summary": "Текущая оценка риска панелей", "responses": {"200": {"description": "оценки"}}}
        },
        "/api/v1/risk-assessments": {
            "post": {
                "summary": "Снимок оценки от анализатора",
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/RiskIn"}}},
                },
                "responses": {"201": {"description": "сохранено"}},
            }
        },
        "/api/v1/stats": {"get": {"summary": "Сводка по журналу", "responses": {"200": {"description": "сводка"}}}},
        "/discovery/register": {
            "post": {"summary": "Регистрация сервиса в Consul или локальном реестре", "responses": {"200": {"description": "ok"}}}
        },
        "/discovery/services": {
            "get": {
                "summary": "Список живых сервисов",
                "parameters": [{"name": "tag", "in": "query", "schema": {"type": "string"}}],
                "responses": {"200": {"description": "сервисы"}},
            }
        },
    },
    "components": {
        "schemas": {
            "EventIn": {
                "type": "object",
                "required": ["panel_code", "event_type", "severity", "message"],
                "properties": {
                    "panel_code": {"type": "string"},
                    "event_type": {
                        "type": "string",
                        "enum": [
                            "door_open",
                            "call_start",
                            "call_ok",
                            "key_ok",
                            "sip_error",
                            "reboot",
                            "offline",
                        ],
                    },
                    "severity": {"type": "string", "enum": ["info", "warn", "error"]},
                    "message": {"type": "string"},
                    "happened_at": {"type": "string", "format": "date-time"},
                },
            },
            "RiskIn": {
                "type": "object",
                "required": ["panel_code", "reason", "score", "details"],
                "properties": {
                    "panel_code": {"type": "string"},
                    "reason": {"type": "string"},
                    "score": {"type": "number"},
                    "details": {"type": "string"},
                },
            },
        }
    },
}

SWAGGER_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8"/>
  <title>Research Dashboard API</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css"/>
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    SwaggerUIBundle({ url: '/api/openapi.json', dom_id: '#swagger-ui' });
  </script>
</body>
</html>
"""
