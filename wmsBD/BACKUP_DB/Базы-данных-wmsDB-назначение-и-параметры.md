---
document_id: "WMSBD-BACKUP-DATABASES-2026-003"
title: "Базы данных wmsDB: назначение, параметры и что именно защищается бэкапом"
document_type: "reference"
status: "completed"
priority: "high"
date_created: 2026-12-19
date_modified: 2026-12-19
next_review: 2027-01-19
author: "Qoder"
category: "BACKUP_DB"
tags: [Backup, MS-SQL, Configuration, Audit, Troubleshooting]
ai_summary: "Четыре пользовательских базы wmsDB: LV_MERIDIAN (ядро WMS, 1238 таблиц), MRDN_Exchange (обмен с ANT, 31 таблица очередей), WMS_WEB (веб-сессии, 1 таблица), ConnectDB (настройки подключения, 2 таблицы) — назначение, состав таблиц, размеры и логические имена файлов для RESTORE MOVE, модели восстановления, а также найденные отклонения: collation Greek_CI_AI у ConnectDB, compatibility_level 100 у LV_MERIDIAN и ConnectDB, TORN_PAGE_DETECTION вместо CHECKSUM, автоприрост 10 %, AUTO_SHRINK."
dont_repeat:
  - "Логические имена файлов LV_MERIDIAN — LVision_Data и LVision_Log, а не LV_MERIDIAN: при RESTORE MOVE использовать именно их"
  - "Логические имена файлов MRDN_Exchange — Exchange_LV_Meridian и Exchange_LV_Meridian_log"
  - "В модели FULL полная копия не усекает журнал, усекает только BACKUP LOG"
  - "Не считать ConnectDB служебной базой MSSQL — это пользовательская база настроек подключения"
related_files:
  - "WMSBD-BACKUP-OVERVIEW-2026-001"
  - "WMSBD-BACKUP-JOBS-2026-002"
  - "WMSBD-BACKUP-RESTORE-2026-005"
schema_version: "1.1"
environment: "production"
target_system: "MSSQL 2019 Standard (WMSDB)"
hostname: "wmsDB"
keywords: [LV_MERIDIAN, MRDN_Exchange, WMS_WEB, ConnectDB, ANT, IFC, назначение баз, recovery_model, collation, compatibility_level, page_verify, auto_shrink, RESTORE MOVE]
confidentiality: "internal"
last_verified: 2026-12-19
---

# Базы данных wmsDB: назначение, параметры и что именно защищается бэкапом

Снято с живого сервера **2026-12-19, 11:24 локально (08:24 UTC)**.

Пометки: `VERIFIED` — проверено запросом · `INFERRED` — вывод · `UNKNOWN` — не установлено · `OPEN` — не решено.

---

## 1. Состав экземпляра (VERIFIED)

Всего 8 баз: 4 пользовательских и 4 системных.

| База | Тип | Бэкапится | Папка на NAS |
|---|---|---|---|
| `LV_MERIDIAN` | пользовательская | да, FULL каждые 3 ч | `\\wmsbackup\LV_MERIDIAN\` |
| `MRDN_Exchange` | пользовательская | да, FULL + LOG каждые 3 ч | `\\wmsbackup\MRDN_Exchange\` |
| `WMS_WEB` | пользовательская | да, FULL + LOG каждые 3 ч | `\\wmsbackup\WMS_WEB\` |
| `ConnectDB` | пользовательская | да, FULL каждые 3 ч | `\\wmsbackup\ConnectDB\` |
| `master` | системная | да, FULL раз в сутки в 23:30 (с 2026-12-19) | `\\wmsbackup\SYSTEM\` |
| `msdb` | системная | да, FULL раз в сутки в 23:30 (с 2026-12-19) | `\\wmsbackup\SYSTEM\` |
| `model` | системная | да, FULL раз в сутки в 23:30 (с 2026-12-19) | `\\wmsbackup\SYSTEM\` |
| `tempdb` | системная | нет (пересоздаётся при старте) | — |

Все базы `state_desc = ONLINE`, `is_auto_close_on = False` у всех четырёх пользовательских.

Системные базы копирует одно задание `Backup_SystemDB_EveryDay` (4 шага: три копии + ротация 7 суток), расписание `Backup_SystemDB_Daily_2330`. Zabbix эти копии пока не мониторит — см. раздел 10.1 в `Мониторинг-резервного-копирования-Zabbix.md`.

---

## 2. `LV_MERIDIAN` — ядро WMS

### Назначение

Основная рабочая база складской системы (WMS). Содержит номенклатуру, атрибуты товаров, остатки, единицы измерения и упаковки, клиентов, журналы импорта. **Это главная база, ради которой существует весь сервер.**

`VERIFIED`: **1238 таблиц**. Крупнейшие по числу строк:

| Таблица | Строк |
|---|---|
| `dbo.LV_ProductAttributesValues` | 112 150 |
| `dbo.LV_ImpLogRecord` | 54 653 |
| `dbo.LV_ImpLogFile` | 43 805 |
| `dbo.LV_ProductStockAttributes` | 32 016 |
| `dbo.LV_ProductLang` | 30 952 |
| `dbo.LV_CustomerAttributeValues` | 22 117 |
| `dbo.LV_LogStockAttrValue` | 18 979 |
| `dbo.LV_ItemUnit` | 15 478 |
| `dbo.LV_ItemPackType` | 15 478 |
| `dbo.LV_ProductDepositor` | 15 476 |
| `dbo.LV_Product` | 15 476 |
| `dbo.LV_ProductLS` | 15 476 |

`INFERRED`: префикс `LV_` — от продукта «LVision» (логические имена файлов `LVision_Data` / `LVision_Log` это подтверждают). `LV_Product` ≈ 15,5 тыс. позиций номенклатуры.

Здесь же живут процедуры обмена `dbo.SP_IFC_*` и `dbo.SP_ANT_KM_ImportPost1`, которые вызывают 9 заданий Agent `ANT_*` и которые обращаются к `MRDN_Exchange`.

### Параметры (VERIFIED)

| Параметр | Значение |
|---|---|
| Создана | 2026-01-14 15:55:04 |
| Модель восстановления | **`SIMPLE`** |
| `log_reuse_wait_desc` | `NOTHING` |
| `compatibility_level` | **100** (SQL Server 2008) |
| `collation_name` | `Cyrillic_General_CI_AS` |
| `page_verify_option_desc` | **`TORN_PAGE_DETECTION`** |
| `is_auto_shrink_on` | **True** |
| `is_auto_close_on` | False |

### Файлы (VERIFIED) — нужны для `RESTORE … MOVE`

| Тип | Логическое имя | Путь | Размер, МБ | Автоприрост | `max_size` |
|---|---|---|---|---|---|
| ROWS | **`LVision_Data`** | `D:\DATA_WMS\LV_MERIDIAN.mdf` | 185,625 | **10 %** | не ограничен |
| LOG | **`LVision_Log`** | `D:\DATA_WMS\LV_MERIDIAN_log.ldf` | 1,000 | **10 %** | не ограничен |

Логическое имя файла данных — `LVision_Data`, **не** `LV_MERIDIAN`. Частая ошибка при восстановлении.

### Что защищено бэкапом

Полная копия каждые 3 часа, `.bak`, ~173 МБ. Модель `SIMPLE` → **восстановление возможно только на момент полной копии**, RPO до 3 часов. Восстановление на точку времени невозможно. Журнал не бэкапится и не нужен для восстановления.

---

## 3. `MRDN_Exchange` — база обмена с внешней системой ANT

### Назначение

Промежуточная база интеграции WMS ↔ внешняя система **ANT**. Содержит очереди импорта и экспорта: номенклатура, приёмки, заказы, отмены, смена статусов, коды маркировки, контрагенты, сопоставление единиц измерения.

`VERIFIED`: **31 таблица**. Полный состав:

| Таблица | Строк | Назначение (`INFERRED` по имени и составу) |
|---|---|---|
| `dbo.IFC_ExchangeQueueImport` | 32 821 | входящая очередь обмена |
| `dbo.IFC_ExchangeQueueExport` | 372 | исходящая очередь обмена |
| `dbo.IFC_ExchangeQueueType` | 17 | справочник типов сообщений очереди |
| `dbo.IFC_ImportProduct` | 16 957 | импортированная номенклатура |
| `dbo.IFC_ImportKMDetails` | 1 083 | импорт кодов маркировки, строки |
| `dbo.IFC_ImportKMHeader` | 285 | импорт кодов маркировки, заголовки |
| `dbo.IFC_ImportKM` | 33 | импорт кодов маркировки |
| `dbo.IFC_ImportReceiptDetails` | 494 | импорт приёмок, строки |
| `dbo.IFC_ImportReceiptHeader` | 276 | импорт приёмок, заголовки |
| `dbo.IFC_ImportReceiptDocumentStatus` | 6 | статусы документов приёмки |
| `dbo.IFC_ImportOrderDetails` | 142 | импорт заказов, строки |
| `dbo.IFC_ImportOrderHeader` | 64 | импорт заказов, заголовки |
| `dbo.IFC_ImportOrderChange` | 97 | импорт изменений заказов |
| `dbo.IFC_ImportAgency` | 86 | импорт агентств/представительств |
| `dbo.IFC_ImportCustomer` | 66 | импорт клиентов |
| `dbo.IFC_ImportSupplier` | 62 | импорт поставщиков |
| `dbo.IFC_ExportReceiptDetails` | 187 | экспорт приёмок, строки |
| `dbo.IFC_ExportReceiptHeader` | 100 | экспорт приёмок, заголовки |
| `dbo.IFC_ExportReceiptKMDetails` | 285 | экспорт приёмок с кодами маркировки, строки |
| `dbo.IFC_ExportReceiptKMHeader` | 53 | экспорт приёмок с кодами маркировки, заголовки |
| `dbo.IFC_ExportOrderDetails` | 53 | экспорт заказов, строки |
| `dbo.IFC_ExportOrderHeader` | 27 | экспорт заказов, заголовки |
| `dbo.IFC_ExportOrderCancel` | 19 | экспорт отмен заказов |
| `dbo.IFC_ExportOrderChangeStatus` | 115 | экспорт смены статусов заказов |
| `dbo.IFC_ExportOrderKMDetails` | 31 | экспорт заказов с кодами маркировки, строки |
| `dbo.IFC_ExportOrderKMHeader` | 7 | экспорт заказов с кодами маркировки, заголовки |
| `dbo.IFC_ExportKMAgg` | 45 | экспорт агрегации кодов маркировки |
| `dbo.IFC_ExportKMBoxSplitDetails` | 13 | экспорт расформирования коробов, строки |
| `dbo.IFC_ExportKMBoxSplitHeader` | 5 | экспорт расформирования коробов, заголовки |
| `dbo.IFC_UnitMapping` | 5 | сопоставление единиц измерения между системами |
| `dbo.sysdiagrams` | 0 | служебная таблица диаграмм SSMS |

Таблицы точно соответствуют именам 9 заданий Agent: `ANT_IFC_ExportReceipt` → `IFC_ExportReceipt*`, `ANT_IFC_ExportKMAggregation` → `IFC_ExportKMAgg`, `ANT_IFC_ExportKMBoxSplitting` → `IFC_ExportKMBoxSplit*` и т. д.

`VERIFIED`: более 40 процедур `SP_IFC*` / `SP_ANT*` в `LV_MERIDIAN` содержат обращения к `MRDN_Exchange`. Обмен идёт через связанные обращения из `LV_MERIDIAN`, а не через отдельное приложение к `MRDN_Exchange`.

Точное значение `KM` — `UNKNOWN`; `INFERRED` по составу таблиц это коды маркировки. Что именно за система `ANT` и кто её владелец — `UNKNOWN`, требует уточнения у администратора.

### Почему именно эта база переполнялась

Девять заданий `ANT_*` выполняются **каждые 30 секунд** и пишут в очереди обмена. Модель восстановления `FULL`, а журнальных копий не было вовсе → журнал не усекался (`log_reuse_wait = LOG_BACKUP`) и вырос до **97 %** (1,71 из 1,76 ГБ). Усугублялось тем, что `max_size` журнала фактически не ограничен (2 ТБ), а автоприрост фиксированный 64 МБ.

Устранено 2026-12-19: заведена цепочка `BACKUP LOG` каждые 3 часа. Первая копия забрала 1745,68 МБ накопленного, следующие — 0,19 / 0,12 / 0,12 МБ. На 11:24 `log_reuse_wait_desc = NOTHING`.

### Параметры (VERIFIED)

| Параметр | Значение |
|---|---|
| Создана | 2026-02-05 12:08:56 |
| Модель восстановления | **`FULL`** |
| `log_reuse_wait_desc` | `NOTHING` (было `LOG_BACKUP`) |
| `compatibility_level` | 150 (SQL Server 2019) |
| `collation_name` | `Cyrillic_General_CI_AS` |
| `page_verify_option_desc` | `CHECKSUM` |
| `is_auto_shrink_on` | False |
| `is_auto_close_on` | False |

### Файлы (VERIFIED)

| Тип | Логическое имя | Путь | Размер, МБ | Автоприрост | `max_size` |
|---|---|---|---|---|---|
| ROWS | **`Exchange_LV_Meridian`** | `D:\DATA_WMS\MRDN_Exchange.mdf` | 72,000 | 64 МБ (8192 стр.) | не ограничен |
| LOG | **`Exchange_LV_Meridian_log`** | `D:\DATA_WMS\MRDN_Exchange_log.ldf` | **1800,000** | 64 МБ (8192 стр.) | 2 ТБ (268435456 стр.) |

Логические имена унаследованы от прежнего имени базы (`Exchange_LV_Meridian`) и **не совпадают** с текущим именем базы. При `RESTORE … MOVE` использовать именно их.

`INFERRED`: файл журнала 1800 МБ теперь избыточен — реальный прирост между копиями ~0,1 МБ. Выделенное место не возвращается ОС автоматически. Уменьшение — `[W]` с риском фрагментации VLF, `OPEN`.

### Что защищено бэкапом

Полная копия `.bak` (~14,13 МБ) **и** копия журнала `.trn` каждые 3 часа. Модель `FULL` → возможно восстановление на точку времени, но шаг цепочки журналов 3 часа, поэтому фактический RPO — **до 3 часов**.

**Пробел:** ротация в этой папке удаляет только `.trn`, поэтому `.bak` накапливаются бессрочно (~113 МБ/сутки). См. `Задания-SQL-Agent-скрипты-и-расписания.md`, раздел 10.1. `OPEN`.

---

## 4. `WMS_WEB` — хранилище веб-сессий

### Назначение

`VERIFIED`: **ровно одна таблица** `dbo.Sessions`, **4 строки**. База обслуживает веб-часть WMS и хранит состояние пользовательских сессий.

`INFERRED`: база создана недавно (2026-12-14) и, вероятно, ещё не набрала нагрузку либо сессии в ней короткоживущие. Данных, которые нельзя потерять, почти нет — но база в модели `FULL`, поэтому без журнальных копий её журнал рос бы так же, как у `MRDN_Exchange`.

Какое именно приложение пишет в `Sessions` — `UNKNOWN`.

### Параметры (VERIFIED)

| Параметр | Значение |
|---|---|
| Создана | **2026-12-14 15:58:55** |
| Модель восстановления | **`FULL`** |
| `log_reuse_wait_desc` | `NOTHING` |
| `compatibility_level` | 150 |
| `collation_name` | `Cyrillic_General_CI_AS` |
| `page_verify_option_desc` | `CHECKSUM` |
| `is_auto_shrink_on` | False |
| `is_auto_close_on` | False |

### Файлы (VERIFIED)

| Тип | Логическое имя | Путь | Размер, МБ | Автоприрост | `max_size` |
|---|---|---|---|---|---|
| ROWS | **`WMS_WEB`** | `D:\DATA_WMS\WMS_WEB.mdf` | 8,000 | 64 МБ | не ограничен |
| LOG | **`WMS_WEB_log`** | `D:\DATA_WMS\WMS_WEB_log.ldf` | 8,000 | 64 МБ | 2 ТБ |

### Что защищено бэкапом

Полная копия `.bak` (~3,33 МБ) и копия журнала `.trn` (~0,28 МБ) каждые 3 часа. Ротация — **два шага** в `Cleanup_WMS_WEB_7D`: сначала `bak`, затем `trn`.

До 2026-12-19 у базы не было **ни одной** копии в `msdb.dbo.backupset`. Задания `Backup_WMS_WEB` и `Cleanup_WMS_WEB_7D` созданы 00:27:19, `Backup_WMS_WEB_Log` и второй шаг очистки — 09:52:57, после того как включение контроля журнала в Zabbix сразу подняло алерт «Log backup older than 8h».

`INFERRED`: для базы из одной таблицы с 4 строками модель `FULL` и журнальные копии каждые 3 часа избыточны; `SIMPLE` был бы достаточен. Но менять модель восстановления — `[W]`-решение администратора, тем более что назначение приложения до конца не выяснено. `OPEN`.

---

## 5. `ConnectDB` — настройки подключения клиентов

### Назначение

`VERIFIED`: **2 таблицы**:

| Таблица | Строк | Назначение |
|---|---|---|
| `dbo.LV_Connection` | **1** | строка подключения клиентов WMS к серверу баз |
| `dbo.dtproperties` | 0 | служебная таблица диаграмм времён SQL Server 2000 |

`INFERRED`: база хранит параметры, по которым клиентские приложения WMS находят и подключаются к `LV_MERIDIAN`. Одна строка — одна конфигурация подключения. Наличие `dtproperties` указывает на то, что база создана или восстанавливалась из очень старого шаблона.

Несмотря на крошечный размер, база критична: без неё клиенты могут не подключиться. Поэтому бэкап заведён.

### Параметры (VERIFIED)

| Параметр | Значение |
|---|---|
| Создана | 2026-01-14 16:09:54 |
| Модель восстановления | **`SIMPLE`** |
| `log_reuse_wait_desc` | `NOTHING` |
| `compatibility_level` | **100** (SQL Server 2008) |
| `collation_name` | **`Greek_CI_AI`** ⚠ |
| `page_verify_option_desc` | **`TORN_PAGE_DETECTION`** |
| `is_auto_shrink_on` | **True** |
| `is_auto_close_on` | False |

### Файлы (VERIFIED)

| Тип | Логическое имя | Путь | Размер, МБ | Автоприрост | `max_size` |
|---|---|---|---|---|---|
| ROWS | **`ConnectDB_Data`** | `D:\DATA_WMS\ConnectDB.mdf` | 3,125 | **10 %** | не ограничен |
| LOG | **`ConnectDB_Log`** | `D:\DATA_WMS\ConnectDB_log.ldf` | 1,000 | **10 %** | не ограничен |

### Что защищено бэкапом

Полная копия `.bak` (~3,33 МБ) каждые 3 часа, ротация 7 суток. Модель `SIMPLE` → RPO до 3 часов, восстановление на точку времени невозможно.

До 2026-12-19 последняя копия была **27.07.2026** (144 дня), всего в истории 2 копии. Задания `Backup_ConnectDB` и `Cleanup_ConnectDB_7D` созданы 2026-12-19 09:08:00.

---

## 6. Найденные отклонения в параметрах баз (VERIFIED, OPEN)

Ни одно из них не исправлялось — все требуют `[W]`-решения администратора на production.

| # | База | Отклонение | Чем грозит | Приоритет |
|---|---|---|---|---|
| 1 | `ConnectDB` | `collation_name = Greek_CI_AI` при `Cyrillic_General_CI_AS` у остальных баз | ошибки сопоставления строк и конфликты collation при соединениях между базами; греческая сортировка для русскоязычной WMS | высокий |
| 2 | `LV_MERIDIAN`, `ConnectDB` | `page_verify_option_desc = TORN_PAGE_DETECTION` вместо `CHECKSUM` | более слабая проверка целостности страниц; `BACKUP … WITH CHECKSUM` и `RESTORE VERIFYONLY` не дают полноценной проверки | высокий |
| 3 | `LV_MERIDIAN`, `ConnectDB` | `compatibility_level = 100` (SQL Server 2008) на SQL Server 2019 | старый оптимизатор, недоступны современные возможности; `INFERRED` база восстановлена со старого сервера | средний |
| 4 | `LV_MERIDIAN`, `ConnectDB` | автоприрост файлов **10 %** | скачкообразный рост задержек при увеличении файла; для маленькой базы терпимо, для растущей — плохо | средний |
| 5 | `LV_MERIDIAN`, `ConnectDB` | `is_auto_shrink_on = True` | постоянные операции сжатия, фрагментация индексов, «прыгающее» заполнение журнала | средний |
| 6 | `MRDN_Exchange`, `WMS_WEB` | `max_size` журнала = 2 ТБ | журнал может занять весь диск `D:` (500 ГиБ) до остановки базы | средний |
| 7 | `MRDN_Exchange` | файл журнала 1800 МБ при приросте ~1 МБ/сутки | занятое место не используется | низкий |
| 8 | `WMS_WEB` | модель `FULL` для базы из 1 таблицы с 4 строками | избыточные журнальные копии | низкий |

Отклонения 1–5 сосредоточены в двух самых старых базах (`LV_MERIDIAN` и `ConnectDB`, обе созданы 2026-01-14) — `INFERRED` они восстановлены с прежнего сервера со старыми настройками. Две новые базы (`MRDN_Exchange`, `WMS_WEB`) созданы уже с современными параметрами: `CHECKSUM`, `compatibility_level 150`, фиксированный автоприрост.

Проверка `[R]`:

```sql
SELECT name, create_date, compatibility_level, collation_name, recovery_model_desc,
       is_auto_close_on, is_auto_shrink_on, page_verify_option_desc,
       state_desc, log_reuse_wait_desc
FROM sys.databases
WHERE name IN ('LV_MERIDIAN','MRDN_Exchange','WMS_WEB','ConnectDB');

SELECT DB_NAME(database_id) AS db, name AS logical_name, type_desc, physical_name,
       CAST(size * 8.0 / 1024 AS DECIMAL(12,3)) AS size_mb,
       max_size, growth, is_percent_growth
FROM sys.master_files
WHERE database_id IN (DB_ID('LV_MERIDIAN'), DB_ID('MRDN_Exchange'),
                      DB_ID('WMS_WEB'), DB_ID('ConnectDB'));
```

---

## 7. Сводная таблица для восстановления (VERIFIED)

Логические имена файлов — главное, что нужно знать перед `RESTORE … MOVE`:

| База | Логическое имя данных | Логическое имя журнала | Файл данных | Файл журнала |
|---|---|---|---|---|
| `LV_MERIDIAN` | `LVision_Data` | `LVision_Log` | `D:\DATA_WMS\LV_MERIDIAN.mdf` | `D:\DATA_WMS\LV_MERIDIAN_log.ldf` |
| `MRDN_Exchange` | `Exchange_LV_Meridian` | `Exchange_LV_Meridian_log` | `D:\DATA_WMS\MRDN_Exchange.mdf` | `D:\DATA_WMS\MRDN_Exchange_log.ldf` |
| `WMS_WEB` | `WMS_WEB` | `WMS_WEB_log` | `D:\DATA_WMS\WMS_WEB.mdf` | `D:\DATA_WMS\WMS_WEB_log.ldf` |
| `ConnectDB` | `ConnectDB_Data` | `ConnectDB_Log` | `D:\DATA_WMS\ConnectDB.mdf` | `D:\DATA_WMS\ConnectDB_log.ldf` |

Порядок восстановления и готовые команды — `Восстановление-из-копий-wmsDB.md`.
