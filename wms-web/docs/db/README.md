# Схема базы для wms-web

## Откуда брать сведения о базе

| Источник | Что даёт | Состояние |
|---|---|---|
| `../../../wms-constructor/docs/DATA-MAP-LV_MERIDIAN.md` | обзор базы, ключевые таблицы, словари, ловушки | `VERIFIED 2026-11-25` |
| `../../../wms-constructor/datamap/all-tables.csv`, `live-tables.csv` | все 1 238 таблиц; 505 таблиц с данными и колонками | `VERIFIED 2026-11-25` |
| `generated/` (этот каталог) | колонки с типами, PK, FK, процедуры и их параметры, представления; темы `product`, `access`, `stock` | `VERIFIED 2026-12-21` |

## Как получена выгрузка

Скрипт `tools/export_schema.py` читает только системный каталог SQL Server (`sys.tables`, `sys.columns`, `sys.foreign_keys`, `sys.objects`, `sys.parameters`). Данные таблиц не читаются; тексты хранимых процедур и представлений не выгружаются. Записи в базу нет. Команды: `../COMMANDS.md`.

Выполнено 2026-12-21 под учётной записью `constructor_ro` (настройки из `/opt/wms-constructor-secrets/app.env`, вне репозитория), полный режим + темы:

* таблиц — 1237 (с данными — 504), колонок — 12127, внешних ключей — 2076;
* представлений — 1306 (без колонок: `--include-views` не запускался);
* хранимых процедур и функций — 51 (все табличные функции; тексты определений не выгружались);
* темы `product` (`LV_Product*`, `LV_ItemUnit*`, `LV_Unit*`), `access` (`LV_User*`, `LV_Form*`, `COM_Employee*`, `COM_Person*`, `COM_LSUserAccess*`, `COM_LogisticSite*`), `stock` (`LV_Stock*`, `LV_Log*`, `LV_Location*`, `LV_Zone*`, `LV_LocZone*`) — с `--skip-empty`;
* объём каталога `generated/` — около 1,2 МБ CSV плюс темы.

## Что в `generated/`

| Файл | Содержимое |
|---|---|
| `SCHEMA-OVERVIEW.md` | счётчики по префиксам таблиц и представлений |
| `tables.csv` | таблицы и оценка числа строк (`sys.partitions`) |
| `columns.csv` | колонки: тип, NULL, identity, вычисляемая, коллация |
| `primary_keys.csv`, `foreign_keys.csv` | ключи |
| `routines.csv`, `routine_parameters.csv` | процедуры и функции с параметрами |
| `views.csv` (и `view_columns.csv` с `--include-views`) | представления |
| `topics/<тема>.md` | выбранные таблицы с колонками и связями; удобно передавать ИИ как контекст модуля |

## Правила

* Файлы `generated/` создаются скриптом, вручную не правятся: перезапустите скрипт.
* Количество строк — оценка по каталогу, не точный подсчёт.
* Приватные выгрузки (если понадобятся) класть в `docs/db/private/` (в `.gitignore`).
