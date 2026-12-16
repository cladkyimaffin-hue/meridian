# Контекст wms-web для нового чата

> Бюджет файла: не более 15 КБ. Подробности живут в `DECISIONS.md`, `JOURNAL.md`, `modules/`. Дата состояния: 2026-12-14.

**Как начать.** Прочитать `../AGENTS.md`, затем этот файл, затем `DECISIONS.md`. Для входа и прав — `docs/modules/00-auth.md`. Остальное по теме.

## Что это

Веб-клиент WMS поверх базы `LV_MERIDIAN` (MS SQL 2019, LogisVision / ant LVision). База тестовая, отдельной копии нет, работа пока только на чтение. Цепочка: браузер -> Caddy (`wms-web-caddy`, порт 8095) -> FastAPI -> MS SQL. Свои данные приложения — в отдельной БД `WMS_WEB` (учётка `wms_web_app`, создана). Все изменения коммитятся напрямую в `main` (решение 2026-12-13, без PR).

## Что сделано и работает (VERIFIED 2026-12-14)

* **Вход** (`POST /api/auth/login`): находит пользователя в `LV_Users`, сравнивает пароль через воспроизведённый алгоритм вендора (AES-256-CBC + багнутый Base64, `app/core/security.py`), создаёт серверную сессию в `WMS_WEB.dbo.Sessions` и отдаёт `session_id` через HttpOnly cookie `wms_session`.
* **Сессия — серверная, не подписанный cookie** (решение 2026-12-14): таблица `dbo.Sessions` (`session_id, usr_id, created_at, expires_at`) в `WMS_WEB`. `app/deps.py` (`get_current_usr_id`) читает cookie, ищет в таблице, 401 если нет/истекла. `POST /api/auth/logout` удаляет строку — мгновенный выход.
* **Права на форму** (`app/services/rights_service.py`, `has_form_right`): LV_UserRoles → LV_UserCategoryFormRights → LV_Form, деление на биты (1 чтение, 2 добавление, 4 изменение, 8 удаление, 16 печать, 32 экспорт), deny by default, отказ если хотя бы одна категория пользователя не разрешает. `GET /api/auth/rights` теперь берёт `usr_id` из сессии (`Depends(get_current_usr_id)`), не из параметра запроса — временная дыра закрыта.
* Проверено end-to-end на реальном сервере: вход (`123`/`123`) → cookie → `rights` с этой cookie → `logout` → `rights` той же cookie даёт `401`. Попытка без cookie вообще — тоже `401`.
* **Важно:** код формы «Товары» для проверки прав — `frm_SecurityCode = 'Product'`, а не `SEC_Product` (это `frm_MessageCode`, код подписи в `LV_Messages`, с правами не связан — ошибка 2026-12-11/12 исправлена 2026-12-13).
* `sa` разрешён для административных задач на своей инфраструктуре (`WMS_WEB`), не для `LV_MERIDIAN` (исключение 2026-12-14, `AGENTS.md` §4.4). Пароль в `/opt/wms-web-secrets/app.env`. Саму таблицу/объекты `WMS_WEB` создавали под `wms_web_app` (`db_owner` своей базы), не под `sa`.
* Ключ/IV алгоритма пароля — тоже в `/opt/wms-web-secrets/app.env` (права 600, вне репозитория); там же `check_real_password.py`.
* На `wmssql-analytics` (`.202`): `unixODBC` + `msodbcsql18`, venv `/opt/wms-web/venv`, `/opt/wms-web/backend` — симлинк на `/opt/meridian/wms-web/backend`; контейнер `wms-web-caddy` слушает `192.168.12.202:8095` (пока заглушка, backend туда не подключён).
* 26 тестов (`pytest backend/tests`), все проходят на сервере.

## Не сделано / открыто

* Доступ к складским комплексам (`COM_LSUserAccess`/`V_LSUserAccess`, `usr_AllLSLED`) не реализован.
* `tools/export_schema.py` не запускался на реальной базе.
* Сам экран «Товары» (список, фильтры) не начат — только вход и проверка прав на чтение.
* Руководство вендора: приватный репозиторий ещё не создан (оглавление не прислано).
* `wms-web-caddy` не проксирует `/api/*` в backend — только отдаёт заглушку.
* Чистка истёкших строк `dbo.Sessions` не настроена (пока не мешает — таблица маленькая).

## Следующий шаг

1. Эндпоинт списка товаров (`GET /api/products` или похоже): `has_form_right(usr_id, "Product", "select")` через `Depends(get_current_usr_id)` → параметризованный `SELECT` нужных колонок `LV_Product` с постраничной выдачей.
2. Подключить `wms-web-caddy` к backend (`reverse_proxy` на `/api/*` в Caddyfile вместо текущей заглушки).
3. Запустить `tools/export_schema.py` под `constructor_ro`.

## Уроки (чтобы не повторять)

* При правке `.env.example`/`config.py`/любого файла через `push_files` — отправлять ПОЛНОЕ содержимое файла, включая шапку (docstring, импорты): 2026-12-13 дважды потерял их при копировании черновика в вызов инструмента, сломав `config.py` и `deps.py` на сервере. Перед отправкой — перечитывать итоговый текст целиком, не только добавленный кусок.
* `create_or_update_file` ждёт обычный текст, не base64 — раз уже наступал на эти грабли 2026-12-13.

## Как не дать файлу разрастись

Каждый факт живёт в одном месте. Закрытые вопросы переносятся в `DECISIONS.md` или `JOURNAL.md` одной строкой. У каждого утверждения о состоянии есть дата.
