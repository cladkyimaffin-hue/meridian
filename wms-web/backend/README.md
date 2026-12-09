# backend

FastAPI + pyodbc. Чистый параметризованный SQL, без ORM и миграций (схема базы принадлежит вендору). Правила: `../AGENTS.md`, разделы 5, 6, 8.

```text
app/
├── main.py          create_app() для uvicorn --factory
├── core/            config.py (из окружения), db.py (подключение)
├── api/v1/          роутеры; сейчас только health
├── services/        бизнес-логика (пока пусто)
├── repositories/    весь SQL (пока пусто)
└── schemas/         Pydantic-модели (пока пусто)
tests/
```

Эндпоинты каркаса:

* `GET /api/health` — процесс жив, без обращения к базе.
* `GET /api/health/db` — подключение к БД и имя базы; при ошибке `503` без деталей.
* `GET /api/docs` — документация Swagger.

Запуск и тесты: `../docs/COMMANDS.md`. Статус каркаса: `UNVERIFIED` (проверена только компиляция).
