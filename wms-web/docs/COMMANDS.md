# Команды wms-web

Класс риска: `[R]` только чтение, `[W]` меняет состояние, `[D]` разрушающая (только с подтверждением). Секреты — только плейсхолдеры.

## Выгрузка схемы БД

Нужны Python 3.9+, `pip install pyodbc`, ODBC Driver 18 для SQL Server. Файл с настройками подключения хранить вне репозитория (образец: `.env.example`).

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

`VERIFIED 2026-12-21` на `wmssql-analytics` (учётка `constructor_ro`, файл `/opt/wms-constructor-secrets/app.env`, интерпретатор `/opt/wms-web/venv/bin/python`): полный режим и темы `product`, `access`, `stock` с `--skip-empty` выполнены, результат — в `docs/db/generated/` (см. `db/README.md`).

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

Статус: тесты и запуск проверены на сервере (`VERIFIED 2026-12-21`: 33 passed; backend работает в контейнере `wms-web-backend`).

## Очистка истёкших сессий

Строки `WMS_WEB.dbo.Sessions` с истёкшим сроком сами не удаляются. Очистка — одна
команда на сервере; запускать вручную или по cron. Скрипт:
`backend/app/tools/cleanup_sessions.py`, SQL — `delete_expired_sessions` в
`backend/app/repositories/sessions_repo.py`.

```bash
# [W] удалить истёкшие строки и напечатать их число; активные сессии не трогает
docker exec wms-web-backend python -m app.tools.cleanup_sessions

# [W] то же по cron каждый час (пример строки crontab на сервере)
17 * * * * docker exec wms-web-backend python -m app.tools.cleanup_sessions >> /var/log/wms-web-cleanup.log 2>&1
```

## Деплой

На сервере (`/opt/wms-web/`) проверено 2026-12-21: `docker compose config -q`, затем `docker compose up -d --force-recreate --no-build backend wms-web-caddy`; HTTPS-сертификат лежит в `/opt/wms-web/certs/` вне репозитория (как сгенерировать самоподписанный — см. `deploy/Caddyfile.example`).

```bash
# [R] проверка файла compose без запуска (образцы из deploy/)
cd deploy && cp Caddyfile.example Caddyfile && cp .env.example .env
docker compose -f docker-compose.example.yml config

# [W] запуск (только после проверки порта и BIND_ADDR на сервере; перед запуском сгенерировать ./certs)
docker compose -f docker-compose.example.yml up -d --build
```
