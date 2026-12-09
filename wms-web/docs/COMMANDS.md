# Команды wms-web

Класс риска: `[R]` только чтение, `[W]` меняет состояние, `[D]` разрушающая (только с подтверждением). Секреты — только плейсхолдеры.

## Выгрузка схемы БД

Нужны Python 3.9+, `pip install pyodbc`, ODBC Driver 18 for SQL Server. Файл с настройками подключения хранить вне репозитория (образец: `.env.example`).

```bash
# [R] полная выгрузка: CSV и SCHEMA-OVERVIEW.md в docs/db/generated/
python tools/export_schema.py --env-file /путь/вне/репозитория/export.env

# [R] то же, плюс колонки представлений (файл view_columns.csv, большой)
python tools/export_schema.py --env-file /путь/вне/репозитория/export.env --include-views

# [R] тема для ИИ: таблицы по шаблону имён -> docs/db/generated/topics/receipts.md
python tools/export_schema.py --env-file /путь/вне/репозитория/export.env --topic receipts --match "LV_Receipt*" --skip-empty

# [R] тема «пользователи и права»: подберите шаблоны по имени после первой полной выгрузки
python tools/export_schema.py --env-file /путь/вне/репозитория/export.env --topic access --match "LV_User*" --match "COM_Employee*" --match "COM_Person*"
```

Перед коммитом результата просмотреть файлы: схема уже публична в `wms-constructor/datamap/`, но убедиться, что нет лишнего.

## Backend локально

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate     Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

# [R] тесты (без подключения к БД)
python -m pytest

# [R] запуск; значения MSSQL_* из окружения или из файла вне репозитория
uvicorn app.main:create_app --factory --reload --port 8000
# затем: http://localhost:8000/api/health и /api/health/db
```

Статус команд раздела: `UNVERIFIED` (не запускались, см. `JOURNAL.md`).

## Деплой (черновик)

```bash
# [R] проверка файла compose без запуска
cd deploy && cp Caddyfile.example Caddyfile && cp .env.example .env
docker compose -f docker-compose.example.yml config

# [W] запуск (только после проверки порта и BIND_ADDR на сервере)
docker compose -f docker-compose.example.yml up -d --build
```
