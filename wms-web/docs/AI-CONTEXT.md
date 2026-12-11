# Контекст wms-web для нового чата

> Бюджет файла: не более 15 КБ. Подробности живут в `DECISIONS.md`, `ROADMAP.md`, `JOURNAL.md`, `modules/`. Дата состояния: 2026-12-11.

**Как начать.** Прочитать `../AGENTS.md`, затем этот файл. При расхождении с `AGENTS.md` по вопросам ниже действует `DECISIONS.md` от 2026-12-11 (`AGENTS.md` будет обновлён отдельным PR: там ещё написано, что база боевая).

## Что это

Веб-клиент WMS поверх базы `LV_MERIDIAN` (MS SQL 2019, LogisVision / ant LVision). По решению администратора 2026-12-11 база тестовая, отдельной копии нет. Цепочка: браузер -> Caddy -> FastAPI -> MS SQL. Права проверяются на backend. Разработка ведётся ИИ-помощником в Visual Studio Code под управлением администратора; всё хранится в этой папке репозитория `meridian`.

## Что уже есть в репозитории (VERIFIED 2026-12-09, по листингу)

| Что | Где |
|---|---|
| Карта базы: 1 238 таблиц, 1 306 представлений, 131 процедура, 85 функций, 2 076 FK | `../wms-constructor/docs/DATA-MAP-LV_MERIDIAN.md`, `../wms-constructor/datamap/*.csv` |
| Спецификация Меридиан, ТЗ интеграции с 1С (приход, расход) | `../wms-constructor/docs/integration-1c/` (файл 05, около 400 КБ) |
| Ловушки работы с данными | `../wms-constructor/docs/PITFALLS.md` |
| Рабочий образец стека (FastAPI, pyodbc, Docker, `.env`) | `../wms-constructor/` |
| Вход и главное окно клиента вендора (по скриншотам) | `modules/00-shell-login.md` |
| Руководство пользователя WMS ant LVision, 336 стр. (несколько PDF по ~17 стр., с картинками) | вне репозитория; будет в отдельном приватном репозитории (`DECISIONS.md`) |

На сервере `wmssql` уже работают Docker, Caddy-прокси портала (порт 80), Superset (8088, 8090, 8091), конструктор отчётов (8080), Metabase (3001), менеджер паролей. Файрвол `ufw` включён, но Docker его обходит: порты привязывать к адресу локальной сети (`BIND_ADDR`).

## Состояние

* Этап 0 (подготовка): структура, `AGENTS.md`, скрипт `tools/export_schema.py`, каркас backend.
* Не сделано: выгрузка схемы, сквозная проверка цепочки, любой бизнес-модуль.
* Каркас backend (`/api/health`, `/api/health/db`) и скрипт выгрузки **не запускались на базе**.

## Принято 2026-12-11

1. База тестовая, копия не нужна, пока только чтение. Подключение `constructor_ro`.
2. Вход обязателен, по SQL-логину MS SQL; пароль проверяет SQL Server. Сессия: пробное подключение; пароль только в памяти процесса; HTTPS обязателен. Связь SQL-логина с `LV_Users` — `UNKNOWN` (проверка ниже).
3. Порт 8095, если свободен.
4. Свои данные — отдельная БД `WMS_WEB` на том же экземпляре (создаёт администратор), свои SQL-миграции.
5. Frontend: React + TypeScript + Vite; Caddy раздаёт статику и проксирует `/api/*`.
6. Руководство вендора — позже, в отдельном приватном репозитории: сначала оглавление, по нему структура по меню WMS, затем наполнение.
7. `docs/JOURNAL.md` пишется напрямую в `main`.
8. Чтение декомпилированного клиента (`LVision-decompiled`) для уточнения входа разрешено.

## Проверить на сервере (команды без секретов)

```bash
# свободен ли 8095
sudo ss -ltnp | grep ':8095' || echo 'free'
docker ps --format '{{.Names}} {{.Ports}}' | grep 8095 || echo 'free in docker'
# как запущен Caddy (контейнер или служба) и где Caddyfile
docker ps --format '{{.Names}} {{.Image}}' | grep -i caddy; systemctl status caddy --no-pager | head -5
```

```sql
-- SQL-логины (только имена и состояние)
SELECT name, type_desc, is_disabled FROM sys.server_principals WHERE type IN ('S','U','G') ORDER BY name;
-- пользователи базы и их логины
SELECT dp.name AS db_user, sp.name AS login FROM LV_MERIDIAN.sys.database_principals dp
  LEFT JOIN sys.server_principals sp ON sp.sid = dp.sid WHERE dp.type IN ('S','U','G');
-- столбцы таблиц с User/Login/Site/Warehouse в имени (только метаданные)
SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE FROM LV_MERIDIAN.INFORMATION_SCHEMA.COLUMNS
 WHERE TABLE_NAME LIKE '%User%' OR TABLE_NAME LIKE '%Login%' OR TABLE_NAME LIKE '%Complex%' OR TABLE_NAME LIKE '%Warehouse%'
 ORDER BY TABLE_NAME, ORDINAL_POSITION;
```

## Что дальше

1. Слить PR с решениями 2026-12-11.
2. Выполнить проверки выше, результат (без IP и паролей) в `JOURNAL.md`.
3. Администратор присылает оглавление руководства; из него строится структура по меню WMS (`docs/manual/`), приватный репозиторий создаётся после.
4. Запустить `tools/export_schema.py` под `constructor_ro`, результат в `docs/db/generated/` отдельным PR.
5. Сквозная проверка: backend + Caddy на 8095 + пустой frontend; `/api/health/db` показывает имя базы.
6. Вход по SQL-логину (`/api/auth/login`) с выбором языка и складского комплекса, затем модуль «Товар — Поиск» (только чтение).
7. Обновить `AGENTS.md` (база тестовая, вход, журнал в `main`).

## Как не дать файлу разрастись

Каждый факт живёт в одном месте. Закрытые вопросы переносятся в `DECISIONS.md` или `JOURNAL.md` одной строкой. У каждого утверждения о состоянии есть дата.
