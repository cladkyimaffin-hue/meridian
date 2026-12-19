---
document_id: "WMSBD-BACKUP-JOBS-2026-002"
title: "Задания SQL Server Agent на wmsDB: полные скрипты и расписания"
document_type: "reference"
status: "completed"
priority: "high"
date_created: 2026-12-19
date_modified: 2026-12-19
next_review: 2027-01-19
author: "Qoder"
category: "BACKUP_DB"
tags: [Backup, MS-SQL, Configuration, Audit, Troubleshooting]
ai_summary: "Все 20 заданий SQL Server Agent на wmsDB с полными текстами каждого шага: 6 заданий бэкапа (BACKUP DATABASE / BACKUP LOG), 4 задания ротации (xp_delete_file, у Cleanup_WMS_WEB_7D два шага), 9 заданий обмена ANT и системное syspolicy_purge_history; все 19 расписаний с полями freq_*, привязки, уведомления, история изменений 2026-12-19 и готовый скрипт закрытия пробела с .bak MRDN_Exchange."
dont_repeat:
  - "Все шаги бэкапа и очистки выполняются в контексте master, а не целевой базы — это нормально для BACKUP DATABASE"
  - "on_success_action: 1 = завершить с успехом, 2 = завершить с ошибкой, 3 = перейти к следующему шагу"
  - "xp_delete_file удаляет только одно расширение за вызов — для .bak и .trn нужны два шага или два вызова"
  - "Не запускать BACKUP DATABASE напрямую через удалённое ODBC-подключение: ошибка 3041, все копии делать заданиями Agent"
  - "Cleanup_MRDN_Exchange_7D удаляет только trn — не считать, что .bak там ротируются"
related_files:
  - "WMSBD-BACKUP-OVERVIEW-2026-001"
  - "WMSBD-BACKUP-DATABASES-2026-003"
  - "WMSBD-BACKUP-RESTORE-2026-005"
  - "MONITORING-MSSQL-BACKUP-WMSDB-2026-001"
schema_version: "1.1"
environment: "production"
target_system: "MSSQL 2019 Standard (WMSDB), SQL Server Agent"
hostname: "wmsDB"
keywords: [sysjobs, sysjobsteps, sysschedules, sysjobschedules, BACKUP DATABASE, BACKUP LOG, xp_delete_file, sp_add_job, sp_attach_schedule, ANT, SP_IFC, расписание, ротация]
confidentiality: "internal"
last_verified: 2026-12-19
---

# Задания SQL Server Agent на wmsDB: полные скрипты и расписания

Снято с живого сервера **2026-12-19, 11:24 локально (08:24 UTC)**. Все тексты шагов приведены **дословно**, как они хранятся в `msdb.dbo.sysjobsteps.command`.

Пометки: `VERIFIED` — проверено запросом · `INFERRED` — вывод · `OPEN` — не решено.
Классы риска: `[R]` чтение · `[W]` изменение · `[D]` удаление.

---

## 1. Сводная таблица: все 21 задание (VERIFIED)

Все задания `enabled = 1`, категория `[Uncategorized (Local)]`, `delete_level = 0` (история не удаляется), `notify_level_email = 0` (письма не настроены).

| # | Задание | Владелец | Шагов | Расписание | Когда (локально) | Создано |
|---|---|---|---|---|---|---|
| 1 | `Backup_LV_MERIDIAN` | `sa` | 1 | `Backup_Every3Hours` (18) | 00/03/06/09/12/15/18/21 | 2026-08-15 20:11:33 |
| 2 | `Backup_MRDN_Exchange_Full` | `sa` | 1 | `Backup_Every3Hours` (18) | те же 8 раз | 2026-12-19 00:28:16 |
| 3 | `Backup_MRDN_Exchange_Log` | `sa` | 1 | `Backup_Every3Hours` (18) | те же 8 раз | 2026-12-19 00:28:16 |
| 4 | `Backup_WMS_WEB` | `sa` | 1 | `Backup_Every3Hours` (18) | те же 8 раз | 2026-12-19 00:27:19 |
| 5 | `Backup_WMS_WEB_Log` | `sa` | 1 | `Backup_Every3Hours` (18) | те же 8 раз | 2026-12-19 09:52:57 |
| 6 | `Backup_ConnectDB` | `sa` | 1 | `Backup_Every3Hours` (18) | те же 8 раз | 2026-12-19 09:08:00 |
| 7 | **`Backup_SystemDB_EveryDay`** | `sa` | **4** | **`Backup_SystemDB_Daily_2330` (20)** | **23:30** | **2026-12-19 13:26:25** |
| 8 | `Cleanup_LV_MERIDIAN_7D` | `sa` | 1 | `Cleanup_Daily_0100` (19) | 01:00 | 2026-08-15 21:12:21 |
| 9 | `Cleanup_MRDN_Exchange_7D` | `sa` | **2** | `Cleanup_Daily_0100` (19) | 01:00 | 2026-12-19 00:28:16 |
| 10 | `Cleanup_WMS_WEB_7D` | `sa` | **2** | `Cleanup_Daily_0100` (19) | 01:00 | 2026-12-19 00:27:19 |
| 11 | `Cleanup_ConnectDB_7D` | `sa` | 1 | `Cleanup_Daily_0100` (19) | 01:00 | 2026-12-19 09:08:00 |
| 12 | `ANT_KM_ImportPost1` | `WMSDB\Administrator2` | 1 | `ANT_KM_ImportPost1_Sch1` (9) | каждые 30 сек | 2026-07-24 19:06:06 |
| 13 | `ANT_IFC_ExportReceipt` | `WMSDB\Administrator2` | 1 | `ANT_IFC_ExportReceipt_Scheduler` (10) | каждые 30 сек | 2026-07-28 12:21:48 |
| 14 | `ANT_IFC_ExportReceiptKM` | `WMSDB\Administrator2` | 1 | `ANT_IFC_ExportReceiptKM` (11) | каждые 30 сек | 2026-07-28 12:23:28 |
| 15 | `ANT_IFC_ExportOrder` | `WMSDB\Administrator2` | 1 | `ANT_IFC_ExportOrder_Sch` (12) | каждые 30 сек | 2026-07-28 12:25:04 |
| 16 | `ANT_IFC_ExportOrderCancel` | `WMSDB\Administrator2` | 1 | `ANT_IFC_ExportOrderCancel_Sch` (13) | каждые 30 сек | 2026-07-28 12:26:12 |
| 17 | `ANT_IFC_ExportOrderChangeStatus` | `WMSDB\Administrator2` | 1 | `ANT_IFC_ExportOrderChangeStatus_Sch` (14) | каждые 30 сек | 2026-07-28 12:27:30 |
| 18 | `ANT_IFC_ExportOrderKM` | `WMSDB\Administrator2` | 1 | `ANT_IFC_ExportOrderKM_Sch` (15) | каждые 30 сек | 2026-07-28 12:28:57 |
| 19 | `ANT_IFC_ExportKMAggregation` | `WMSDB\Administrator2` | 1 | `ANT_IFC_ExportKMAggregation_Sch` (16) | каждые 30 сек | 2026-07-28 12:30:20 |
| 20 | `ANT_IFC_ExportKMBoxSplitting` | `WMSDB\Administrator2` | 1 | `ANT_IFC_ExportKMBoxSplitting_Sch` (17) | каждые 30 сек | 2026-07-28 12:31:46 |
| 21 | `syspolicy_purge_history` | `sa` | 3 | `syspolicy_purge_history_schedule` (8) | 02:00 | 2025-12-24 19:30:59 |

Описания заданий бэкапа и очистки (поле `description`, актуализированы 2026-12-19 11:21):

| Задание | Описание |
|---|---|
| `Backup_ConnectDB` | Полное резервирование ConnectDB каждые 3 часа на `\\wmsbackup\ConnectDB\` |
| `Backup_LV_MERIDIAN` | Описание недоступно. |
| `Backup_MRDN_Exchange_Full` | Полное резервирование MRDN_Exchange каждые 3 часа на `\\wmsbackup\MRDN_Exchange\` (расписание Backup_Every3Hours) |
| `Backup_MRDN_Exchange_Log` | Резервирование журнала транзакций MRDN_Exchange каждые 3 часа на `\\wmsbackup\MRDN_Exchange\` |
| `Backup_WMS_WEB` | Полное резервирование WMS_WEB каждые 3 часа на `\\wmsbackup\WMS_WEB\` |
| `Backup_WMS_WEB_Log` | Копия журнала WMS_WEB каждые 3 часа (модель FULL) |
| `Backup_SystemDB_EveryDay` | Полное резервирование системных баз master, msdb и model ежедневно в 23:30 на `\\wmsbackup\SYSTEM\` + удаление .bak старше 7 дней |
| `Cleanup_ConnectDB_7D` | Удаление .bak старше 7 дней в `\\wmsbackup\ConnectDB\` |
| `Cleanup_LV_MERIDIAN_7D` | Описание недоступно. |
| `Cleanup_MRDN_Exchange_7D` | Удаление .trn (шаг 1) и .bak (шаг 2) старше 7 дней в `\\wmsbackup\MRDN_Exchange\` |
| `Cleanup_WMS_WEB_7D` | Удаление .bak (шаг 1) и .trn (шаг 2) старше 7 дней в `\\wmsbackup\WMS_WEB\` |

---

## 2. Расписания: все 20 (VERIFIED)

Поля `msdb.dbo.sysschedules`. Коды `freq_type`: 4 = ежедневно, 64 = при старте службы Agent. Коды `freq_subday_type`: **1 = в указанное время (один раз в день), 2 = секунды, 4 = минуты, 8 = часы**. `active_start_time` в формате `ЧЧММСС`.

| id | Имя | en | freq_type | freq_interval | subday_type | subday_interval | start_time | end_time | active_start_date | Фактически |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `RunAsSQLAgentServiceStartSchedule` | 1 | 64 | 0 | 0 | 0 | 0 | 235959 | 20190924 | при старте службы Agent |
| 2 | `CollectorSchedule_Every_5min` | 1 | 4 | 1 | 4 | 5 | 0 | 235959 | 20190924 | каждые 5 мин |
| 3 | `CollectorSchedule_Every_10min` | 1 | 4 | 1 | 4 | 10 | 0 | 235959 | 20190924 | каждые 10 мин |
| 4 | `CollectorSchedule_Every_15min` | 1 | 4 | 1 | 4 | 15 | 0 | 235959 | 20190924 | каждые 15 мин |
| 5 | `CollectorSchedule_Every_30min` | 1 | 4 | 1 | 4 | 30 | 0 | 235959 | 20190924 | каждые 30 мин |
| 6 | `CollectorSchedule_Every_60min` | 1 | 4 | 1 | 4 | 60 | 0 | 235959 | 20190924 | каждые 60 мин |
| 7 | `CollectorSchedule_Every_6h` | 1 | 4 | 1 | 8 | 6 | 0 | 235959 | 20190924 | каждые 6 ч |
| 8 | `syspolicy_purge_history_schedule` | 1 | 4 | 1 | 1 | 0 | **20000** | 235959 | 20080101 | **02:00** |
| 9 | `ANT_KM_ImportPost1_Sch1` | 1 | 4 | 1 | 2 | 30 | 0 | 235959 | 20260724 | каждые 30 сек |
| 10 | `ANT_IFC_ExportReceipt_Scheduler` | 1 | 4 | 1 | 2 | 30 | 0 | 235959 | 20260728 | каждые 30 сек |
| 11 | `ANT_IFC_ExportReceiptKM` | 1 | 4 | 1 | 2 | 30 | 0 | 235959 | 20260728 | каждые 30 сек |
| 12 | `ANT_IFC_ExportOrder_Sch` | 1 | 4 | 1 | 2 | 30 | 0 | 235959 | 20260728 | каждые 30 сек |
| 13 | `ANT_IFC_ExportOrderCancel_Sch` | 1 | 4 | 1 | 2 | 30 | 0 | 235959 | 20260728 | каждые 30 сек |
| 14 | `ANT_IFC_ExportOrderChangeStatus_Sch` | 1 | 4 | 1 | 2 | 30 | 0 | 235959 | 20260728 | каждые 30 сек |
| 15 | `ANT_IFC_ExportOrderKM_Sch` | 1 | 4 | 1 | 2 | 30 | 0 | 235959 | 20260728 | каждые 30 сек |
| 16 | `ANT_IFC_ExportKMAggregation_Sch` | 1 | 4 | 1 | 2 | 30 | 0 | 235959 | 20260728 | каждые 30 сек |
| 17 | `ANT_IFC_ExportKMBoxSplitting_Sch` | 1 | 4 | 1 | 2 | 30 | 0 | 235959 | 20260728 | каждые 30 сек |
| **18** | **`Backup_Every3Hours`** | 1 | 4 | 1 | **8** | **3** | **0** | 235959 | 20260815 | **00,03,06,09,12,15,18,21** |
| **19** | **`Cleanup_Daily_0100`** | 1 | 4 | 1 | **1** | 0 | **10000** | 235959 | 20260815 | **01:00** |
| **20** | **`Backup_SystemDB_Daily_2330`** | 1 | 4 | 1 | **1** | 0 | **233000** | 235959 | 20261219 | **23:30** |

Расписания 2–7 (`CollectorSchedule_*`) — штатные, для сборщиков данных; к бэкапу отношения не имеют. `active_end_date` у всех `99991231` (без ограничения).

### Расшифровка трёх ключевых расписаний

**id 18 `Backup_Every3Hours`** — «ежедневно, каждые 3 часа в окне 00:00:00–23:59:59». `freq_subday_type = 8` означает часы, `freq_subday_interval = 3` — интервал. Восемь запусков в сутки. Создано 2026-08-15 20:20:59.

**id 19 `Cleanup_Daily_0100`** — «ежедневно, один раз в 01:00:00». `freq_subday_type = 1` (один раз в день), `active_start_time = 10000` → 01:00:00. Создано 2026-08-15 21:12:21.

**id 20 `Backup_SystemDB_Daily_2330`** — «ежедневно, один раз в 23:30:00». `freq_subday_type = 1`, `active_start_time = 233000`. Создано 2026-12-19 13:26:25 вместе с заданием. Время выбрано в разрыве между 21:00 и 00:00 (не нагружает NAS вместе с шестью потоками `Backup_Every3Hours`) и вне окна очистки в 01:00.

---

## 3. Привязки заданий к расписаниям (VERIFIED)

`msdb.dbo.sysjobschedules`:

| Задание | Расписание | schedule_id |
|---|---|---|
| `Backup_LV_MERIDIAN` | `Backup_Every3Hours` | 18 |
| `Backup_MRDN_Exchange_Full` | `Backup_Every3Hours` | 18 |
| `Backup_MRDN_Exchange_Log` | `Backup_Every3Hours` | 18 |
| `Backup_WMS_WEB` | `Backup_Every3Hours` | 18 |
| `Backup_WMS_WEB_Log` | `Backup_Every3Hours` | 18 |
| `Backup_ConnectDB` | `Backup_Every3Hours` | 18 |
| `Cleanup_LV_MERIDIAN_7D` | `Cleanup_Daily_0100` | 19 |
| `Cleanup_MRDN_Exchange_7D` | `Cleanup_Daily_0100` | 19 |
| `Cleanup_WMS_WEB_7D` | `Cleanup_Daily_0100` | 19 |
| `Cleanup_ConnectDB_7D` | `Cleanup_Daily_0100` | 19 |
| `ANT_KM_ImportPost1` | `ANT_KM_ImportPost1_Sch1` | 9 |
| `ANT_IFC_ExportReceipt` | `ANT_IFC_ExportReceipt_Scheduler` | 10 |
| `ANT_IFC_ExportReceiptKM` | `ANT_IFC_ExportReceiptKM` | 11 |
| `ANT_IFC_ExportOrder` | `ANT_IFC_ExportOrder_Sch` | 12 |
| `ANT_IFC_ExportOrderCancel` | `ANT_IFC_ExportOrderCancel_Sch` | 13 |
| `ANT_IFC_ExportOrderChangeStatus` | `ANT_IFC_ExportOrderChangeStatus_Sch` | 14 |
| `ANT_IFC_ExportOrderKM` | `ANT_IFC_ExportOrderKM_Sch` | 15 |
| `ANT_IFC_ExportKMAggregation` | `ANT_IFC_ExportKMAggregation_Sch` | 16 |
| `ANT_IFC_ExportKMBoxSplitting` | `ANT_IFC_ExportKMBoxSplitting_Sch` | 17 |
| `syspolicy_purge_history` | `syspolicy_purge_history_schedule` | 8 |

У каждого задания ровно одно расписание. Заданий без расписания нет.

---

## 4. Полные тексты шагов бэкапа (VERIFIED, дословно)

Общие свойства всех девяти шагов: `subsystem = TSQL`, `database_name = master`, `on_success_action = 1` (завершить с успехом; у шагов 1–3 `Backup_SystemDB_EveryDay` — 3, перейти к следующему), `on_fail_action = 2` (завершить с ошибкой), владелец `sa`. С 2026-12-19 во всех девяти командах есть `WITH CHECKSUM` — контрольные суммы пишутся в копию, и `RESTORE … WITH CHECKSUM` становится возможен.

### 4.1 `Backup_LV_MERIDIAN` → шаг 1 `BACKUP_LV_MERIDIAN`

```sql
DECLARE @dir  NVARCHAR(260) = N'\\wmsbackup\LV_MERIDIAN\';
DECLARE @name NVARCHAR(260) =
    @dir +
    N'LV_MERIDIAN_' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N'/', N'') +        -- ДДММГГГГ
    N'_' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N':', N'') +        -- ЧЧММСС
    N'.bak';

BACKUP DATABASE [LV_MERIDIAN]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;
```

### 4.2 `Backup_MRDN_Exchange_Full` → шаг 1 `BACKUP_MRDN_Exchange_FULL`

```sql
DECLARE @dir  NVARCHAR(260) = N'\\wmsbackup\MRDN_Exchange\';
DECLARE @name NVARCHAR(260) =
    @dir +
    N'MRDN_Exchange_' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N'/', N'') +
    N'_' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N':', N'') +
    N'.bak';

BACKUP DATABASE [MRDN_Exchange]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;
```

### 4.3 `Backup_MRDN_Exchange_Log` → шаг 1 `BACKUP_MRDN_Exchange_LOG`

```sql
DECLARE @dir  NVARCHAR(260) = N'\\wmsbackup\MRDN_Exchange\';
DECLARE @name NVARCHAR(260) =
    @dir +
    N'MRDN_Exchange_' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N'/', N'') +
    N'_' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N':', N'') +
    N'.trn';

BACKUP LOG [MRDN_Exchange]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;
```

### 4.4 `Backup_WMS_WEB` → шаг 1 `BACKUP_WMS_WEB`

```sql
DECLARE @dir  NVARCHAR(260) = N'\\wmsbackup\WMS_WEB\';
DECLARE @name NVARCHAR(260) =
    @dir +
    N'WMS_WEB_' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N'/', N'') +
    N'_' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N':', N'') +
    N'.bak';

BACKUP DATABASE [WMS_WEB]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;
```

### 4.5 `Backup_WMS_WEB_Log` → шаг 1 `BACKUP_WMS_WEB_LOG`

Создано 2026-12-19 09:52:57 в ответ на алерт «Log backup older than 8h».

```sql
DECLARE @dir  NVARCHAR(260) = N'\\wmsbackup\WMS_WEB\';
DECLARE @name NVARCHAR(260) = @dir + N'WMS_WEB_' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N'/', N'') + N'_' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N':', N'') + N'.trn';
BACKUP LOG [WMS_WEB] TO DISK = @name WITH INIT, CHECKSUM, STATS = 10;
```

### 4.6 `Backup_ConnectDB` → шаг 1 `BACKUP_ConnectDB`

```sql
DECLARE @dir  NVARCHAR(260) = N'\\wmsbackup\ConnectDB\';
DECLARE @name NVARCHAR(260) =
    @dir +
    N'ConnectDB_' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N'/', N'') +
    N'_' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N':', N'') +
    N'.bak';

BACKUP DATABASE [ConnectDB]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;
```

### 4.7 `Backup_SystemDB_EveryDay` → шаги 1–4 (добавлено 2026-12-19)

Единственное задание с несколькими шагами бэкапа. Шаги 1–3: `on_success_action = 3` (к следующему), `on_fail_action = 2` (завершить с ошибкой). Шаг 4: `on_success_action = 1`, `on_fail_action = 2`.

Шаг 1 `BACKUP_master`:

```sql
DECLARE @dir  NVARCHAR(260) = N'\\wmsbackup\SYSTEM\';
DECLARE @name NVARCHAR(260) =
    @dir +
    N'master_' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N'/', N'') +
    N'_' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N':', N'') +
    N'.bak';

BACKUP DATABASE [master]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;
```

Шаги 2 и 3 (`BACKUP_msdb`, `BACKUP_model`) отличаются только именем базы и префиксом файла.

Шаг 4 `CLEANUP_SYSTEM_7D`:

```sql
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());
EXECUTE master.sys.xp_delete_file 0, N'\\wmsbackup\SYSTEM\', N'bak', @cutoff, 0;
```

Собственный шаг ротации внутри задания, а не отдельное `Cleanup_*` — потому что системные базы копируются раз в сутки, и держать отдельное задание очистки ради одного вызова незачем.

### Что означают параметры

| Параметр | Смысл |
|---|---|
| `TO DISK = @name` | один файл-приёмник на UNC-шаре |
| `WITH INIT` | перезаписать носитель (не дописывать в конец). Имя уникально по времени, поэтому фактически создаётся новый файл |
| `STATS = 10` | сообщать о прогрессе каждые 10 % |
| нет `COMPRESSION` | сжатие не включено явно; используется настройка сервера по умолчанию |
| нет `CHECKSUM` | контрольная сумма при создании не включена явно |
| нет `DIFFERENTIAL` | все полные копии |
| нет `COPY_ONLY` | обычные копии, влияют на цепочку восстановления |

`INFERRED`: отсутствие `WITH CHECKSUM` и `COMPRESSION` — возможное улучшение, но менять параметры действующих заданий на production без решения администратора не следует. `OPEN`.

---

## 5. Полные тексты шагов ротации (VERIFIED, дословно)

Общие свойства: `subsystem = TSQL`, `database_name = master`, владелец `sa`. Порог всюду `DATEADD(DAY, -7, GETDATE())`.

### 5.1 `Cleanup_LV_MERIDIAN_7D` → шаг 1 `CLEANUP_7D`

`on_success_action = 1`, `on_fail_action = 2`.

```sql
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,                              -- файлы резервных копий
    N'\\wmsbackup\LV_MERIDIAN\',
    N'bak',
    @cutoff,                        -- удалить старше 7 дней
    0;
```

### 5.2 `Cleanup_MRDN_Exchange_7D` → шаг 1 `CLEANUP_MRDN_Exchange_7D`

`on_success_action = 1`, `on_fail_action = 2`. **Только `trn`.**

```sql
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,
    N'\\wmsbackup\MRDN_Exchange\',
    N'trn',
    @cutoff,
    0;
```

### 5.3 `Cleanup_WMS_WEB_7D` → шаг 1 `CLEANUP_WMS_WEB_7D`

`on_success_action = `**`3`** (перейти к следующему шагу), `on_fail_action = 2`.

```sql
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,
    N'\\wmsbackup\WMS_WEB\',
    N'bak',
    @cutoff,
    0;
```

### 5.4 `Cleanup_WMS_WEB_7D` → шаг 2 `CLEANUP_WMS_WEB_TRN_7D`

`on_success_action = 1`, `on_fail_action = 2`. Добавлен 2026-12-19 вместе с заданием журнального бэкапа.

```sql
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());
EXECUTE master.sys.xp_delete_file 0, N'\\wmsbackup\WMS_WEB\', N'trn', @cutoff, 0;
```

### 5.5 `Cleanup_ConnectDB_7D` → шаг 1 `CLEANUP_ConnectDB_7D`

`on_success_action = 1`, `on_fail_action = 2`.

```sql
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,
    N'\\wmsbackup\ConnectDB\',
    N'bak',
    @cutoff,
    0;
```

### Аргументы `xp_delete_file`

```text
xp_delete_file  <тип>, <папка>, <расширение>, <дата-порог>, <подпапки>
                 0      UNC\     'bak'/'trn'   DATETIME       0
```

- `0` — файлы резервных копий (дата берётся из заголовка копии); `1` — файлы отчётов/трассировки;
- последний `0` — не заходить в подпапки;
- **одно расширение за вызов** — поэтому для `.bak` и `.trn` в одной папке нужны два вызова (как в `Cleanup_WMS_WEB_7D`).

---

## 6. Задания обмена ANT: 9 заданий (VERIFIED)

Все: `subsystem = TSQL`, `database_name = `**`LV_MERIDIAN`**, владелец `WMSDB\Administrator2`, `on_success_action = 1`, `on_fail_action = 2`, расписание — **каждые 30 секунд** (`freq_subday_type = 2` — секунды, `freq_subday_interval = 30`).

Подтверждение из истории: запуски 2026-12-19 идут в 11:21:00, 11:21:30, 11:22:00, 11:22:30, 11:23:00, 11:23:30, 11:24:00, 11:24:30 — шаг ровно 30 секунд, все `run_status = 1`, `run_duration = 0`. Девять заданий × 2880 запусков в сутки ≈ **26 тысяч запусков в сутки**.

| Задание | Шаг | Полный текст команды |
|---|---|---|
| `ANT_KM_ImportPost1` | `ANT_KM_ImportPost1` | `exec dbo.SP_ANT_KM_ImportPost1` |
| `ANT_IFC_ExportReceipt` | `ANT_IFC_ExportReceipt` | `exec dbo.SP_IFC_ExportReceipt` |
| `ANT_IFC_ExportReceiptKM` | `ANT_IFC_ExportReceiptKM` | `exec dbo.SP_IFC_ExportReceiptKM` |
| `ANT_IFC_ExportOrder` | `ANT_IFC_ExportOrder` | `exec dbo.SP_IFC_ExportOrder` |
| `ANT_IFC_ExportOrderCancel` | `ANT_IFC_ExportOrderCancel` | `exec dbo.SP_IFC_ExportOrderCancel` |
| `ANT_IFC_ExportOrderChangeStatus` | `ANT_IFC_ExportOrderChangeStatus` | `exec dbo.SP_IFC_ExportOrderChangeStatus` |
| `ANT_IFC_ExportOrderKM` | `ANT_IFC_ExportOrderKM` | `exec dbo.SP_IFC_ExportOrderKM` |
| `ANT_IFC_ExportKMAggregation` | `ANT_IFC_ExportKMAggregation` | `exec dbo.SP_IFC_ExportKMAggregation` |
| `ANT_IFC_ExportKMBoxSplitting` | `ANT_IFC_ExportKMBoxSplitting` | `exec dbo.SP_IFC_ExportKMBoxSplitting` |

Эти задания **не делают бэкапов**, но именно они создают нагрузку на журнал `MRDN_Exchange`: процедуры `dbo.SP_IFC_*` в `LV_MERIDIAN` обращаются к таблицам `MRDN_Exchange`. Проверено: более 40 процедур `SP_IFC*`/`SP_ANT*` содержат обращения к `MRDN_Exchange`.

Точное значение аббревиатуры `KM` в именах — `UNKNOWN` (по составу таблиц `IFC_ImportKMHeader`, `IFC_ImportKMDetails`, `IFC_ExportReceiptKMDetails` `INFERRED` связано с кодами маркировки).

Именно эти 9 заданий сначала не попадали в мониторинг Zabbix: макрос узла `{$MSSQL.JOB.NOT_MATCHES}` был `.*` и отсекал все задания. Исправлено 2026-12-19 — см. `Мониторинг-резервного-копирования-Zabbix.md`.

---

## 7. Системное задание `syspolicy_purge_history` (VERIFIED)

Расписание id 8, 02:00. Три шага, владелец `sa`.

**Шаг 1 `Verify that automation is enabled.`** — TSQL, `master`, `on_success_action = 3`, `on_fail_action = 1`:

```sql
IF (msdb.dbo.fn_syspolicy_is_automation_enabled() != 1)
        BEGIN
            RAISERROR(34022, 16, 1)
        END
```

**Шаг 2 `Purge history.`** — TSQL, `master`, `on_success_action = 3`, `on_fail_action = 2`:

```sql
EXEC msdb.dbo.sp_syspolicy_purge_history
```

**Шаг 3 `Erase Phantom System Health Records.`** — **PowerShell**, `master`, `on_success_action = 1`, `on_fail_action = 2`:

```powershell
if ('$(ESCAPE_SQUOTE(INST))' -eq 'MSSQLSERVER') {$a = '\DEFAULT'} ELSE {$a = ''};
(Get-Item SQLSERVER:\SQLPolicy\$(ESCAPE_NONE(SRVR))$a).EraseSystemHealthPhantomRecords()
```

Штатное задание политики управления SQL Server. К резервному копированию отношения не имеет, приведено для полноты списка заданий.

---

## 8. Уведомления заданий: несогласованность (VERIFIED, OPEN)

`notify_level_eventlog` (запись в журнал Windows при неудаче):

| Значение | Задания |
|---|---|
| `2` — при ошибке | все задания, созданные 2026-12-19: `Backup_ConnectDB`, `Backup_MRDN_Exchange_Full`, `Backup_MRDN_Exchange_Log`, `Backup_WMS_WEB`, `Backup_WMS_WEB_Log`, `Cleanup_ConnectDB_7D`, `Cleanup_MRDN_Exchange_7D`, `Cleanup_WMS_WEB_7D` |
| `0` — никогда | **`Backup_LV_MERIDIAN`**, **`Cleanup_LV_MERIDIAN_7D`** (созданы 2026-08-15), все 9 `ANT_*`, `syspolicy_purge_history` |

`notify_level_email = 0` у всех — операторы и Database Mail не настроены.

`INFERRED`: два самых старых задания бэкапа не пишут неудачи в журнал Windows, поэтому внешний мониторинг по журналу их не увидит. Zabbix это компенсирует (он читает `sysjobhistory` напрямую), но выравнивание настройки — полезное `[W]`-изменение:

```sql
EXEC msdb.dbo.sp_update_job @job_name = N'Backup_LV_MERIDIAN',    @notify_level_eventlog = 2;
EXEC msdb.dbo.sp_update_job @job_name = N'Cleanup_LV_MERIDIAN_7D', @notify_level_eventlog = 2;
```

Не применено. `OPEN`.

---

## 9. Что было изменено 2026-12-19 и почему

Хронология (локальное время). Полная история инцидента — `Monitoring/06_Troubleshooting/Переполнение журнала MRDN_Exchange и резервное копирование wmsDB.md`.

| Время | Действие | Класс | Причина |
|---|---|---|---|
| 00:13 | первые копии журнала `MRDN_Exchange` и `WMS_WEB` при диагностике | `[W]` | сброс накопленного журнала |
| 00:27:19 | созданы `Backup_WMS_WEB` + `Cleanup_WMS_WEB_7D` | `[W]` | у `WMS_WEB` не было ни одной копии |
| 00:28:16 | созданы `Backup_MRDN_Exchange_Full`, `Backup_MRDN_Exchange_Log`, `Cleanup_MRDN_Exchange_7D` | `[W]` | журнал `MRDN_Exchange` занят на 97 %, `log_reuse_wait = LOG_BACKUP` |
| 09:08:00 | созданы `Backup_ConnectDB` + `Cleanup_ConnectDB_7D` | `[W]` | последняя копия `ConnectDB` была 27.07.2026 (144 дня) |
| ~09:40 | `sp_attach_schedule`: `Backup_MRDN_Exchange_Full` привязано к `Backup_Every3Hours` | `[W]` | полная копия была только ручной → горели алерты «старше 4 ч» и «старше 6 ч» |
| 09:48:27 | ручной запуск `Backup_MRDN_Exchange_Full` (14,13 МБ, `VERIFYONLY` OK) | `[W]` | погасить активные алерты |
| 09:52:57 | создано `Backup_WMS_WEB_Log`; в `Cleanup_WMS_WEB_7D` добавлен шаг 2, `on_success_action` шага 1 изменён `1 → 3` | `[W]` | включение `{$MSSQL.BACKUP_LOG.USED}=1` сразу выявило отсутствие журнальных копий у `WMS_WEB` |
| 09:53:42 | проверочные ручные запуски `Cleanup_ConnectDB_7D` и обоих шагов `Cleanup_WMS_WEB_7D` | `[R]`/`[W]` | убедиться, что ротация работает (`run_status = 1`) |
| 11:21:24 | `sp_update_job`: актуализированы описания `Backup_MRDN_Exchange_Full` и `Cleanup_WMS_WEB_7D` | `[W]` | описания противоречили фактическому расписанию и составу шагов |
| 12:48:12 | в `Cleanup_MRDN_Exchange_7D` добавлен шаг 2 `CLEANUP_MRDN_Exchange_BAK_7D`, шаг 1 переведён на `on_success_action = 3`, описание обновлено; контрольный запуск — оба шага `run_status = 1`, удалено 0 файлов | `[W]`+`[D]` | `.bak` `MRDN_Exchange` копились бы бессрочно (~113 МБ/сутки). Подтверждение администратора получено |
| 13:26:25 | созданы `Backup_SystemDB_EveryDay` (4 шага) и расписание `Backup_SystemDB_Daily_2330`; папка `\\wmsbackup\SYSTEM\` создана администратором. Контрольный прогон 13:26:31 — все 4 шага `run_status = 1` | `[W]` | `master` и `msdb` не копировались вовсе → сервер «с нуля» не восстанавливался |
| 14:31 | в 9 шагов резервного копирования (7 заданий) добавлен `WITH CHECKSUM`: `WITH INIT, STATS = 10` → `WITH INIT, CHECKSUM, STATS = 10`. Контрольный прогон `Backup_SystemDB_EveryDay` 14:33:06–14:33:07 — все 4 шага `run_status = 1`, `has_backup_checksums = 1`, `RESTORE VERIFYONLY WITH CHECKSUM` пройден по `master`, `msdb`, `model` | `[W]` | копии снимались без контрольных сумм → `RESTORE VERIFYONLY` проверял только читаемость носителя, а `RESTORE … WITH CHECKSUM` был невозможен (ошибка 3187) |

Результат на 11:24: `log_reuse_wait_desc = NOTHING` у всех четырёх баз, все задания `run_status = 1`, активных алертов по возрасту копий нет.
Результат на 13:27: в `\\wmsbackup\SYSTEM\` лежат `master_19122026_132631.bak` (4,08 МБ), `msdb_19122026_132631.bak` (19,09 МБ), `model_19122026_132631.bak` (2,89 МБ); `RESTORE VERIFYONLY` пройден для всех трёх.
Результат на 14:33: те же три базы сняты повторно с `WITH CHECKSUM` (`master_19122026_143306.bak`, `msdb_19122026_143306.bak`, `model_19122026_143307.bak`), `has_backup_checksums = 1`, `is_damaged = 0`; `RESTORE VERIFYONLY WITH CHECKSUM` пройден по всем трём. Старые копии без сумм остались, они вычищаются ротацией за 7 суток.

---

## 10. Пробелы и готовые скрипты их закрытия

### 10.1 ~~`.bak` в `MRDN_Exchange\` не ротируются~~ `[W]`+`[D]` — CLOSED 2026-12-19

**Применено 2026-12-19 12:48** по подтверждению администратора. Шаг 2 добавлен, шаг 1 переведён на `on_success_action = 3`, описание обновлено. Контрольный запуск — оба шага `run_status = 1`, удалено 0 файлов (все копии свежие). Текст шага 2 — `scripts/cleanup-steps.sql`.

Было: `Cleanup_MRDN_Exchange_7D` удалял только `trn`. Полная копия снимается 8 раз в сутки по 14,13 МБ → **~113 МБ/сутки, ~41 ГБ/год без ограничения**.

Решение — повторить ровно тот же приём, что уже применён для `WMS_WEB`: добавить второй шаг и переключить первый на переход к нему.

```sql
-- ШАГ 1. Добавить шаг 2 «удаление .bak старше 7 суток»
EXEC msdb.dbo.sp_add_jobstep
    @job_name            = N'Cleanup_MRDN_Exchange_7D',
    @step_id             = 2,
    @step_name           = N'CLEANUP_MRDN_Exchange_BAK_7D',
    @subsystem           = N'TSQL',
    @database_name       = N'master',
    @command             = N'DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());
EXECUTE master.sys.xp_delete_file 0, N''\\wmsbackup\MRDN_Exchange\'', N''bak'', @cutoff, 0;',
    @on_success_action   = 1,   -- завершить с успехом
    @on_fail_action      = 2;   -- завершить с ошибкой

-- ШАГ 2. Первый шаг теперь ведёт ко второму, а не завершает задание
EXEC msdb.dbo.sp_update_jobstep
    @job_name            = N'Cleanup_MRDN_Exchange_7D',
    @step_id             = 1,
    @on_success_action   = 3;   -- перейти к следующему шагу

-- ШАГ 3. Описание задания
EXEC msdb.dbo.sp_update_job
    @job_name    = N'Cleanup_MRDN_Exchange_7D',
    @description = N'Удаление .trn (шаг 1) и .bak (шаг 2) старше 7 дней в \\wmsbackup\MRDN_Exchange\';
```

Откат:

```sql
EXEC msdb.dbo.sp_update_jobstep @job_name=N'Cleanup_MRDN_Exchange_7D', @step_id=1, @on_success_action=1;
EXEC msdb.dbo.sp_delete_jobstep @job_name=N'Cleanup_MRDN_Exchange_7D', @step_id=2;
```

**Почему не применялось сразу:** задание удаляет файлы резервных копий на общем хранилище. Это `[D]`-операция на production, требует явного подтверждения администратора. Порядок шагов (сначала `trn`, потом `bak`) выбран так, чтобы при ошибке на первом шаге второй не выполнялся. Подтверждение получено 2026-12-19.

### 10.2 ~~`__perm_test.bak` — остаток проверки прав~~ `[D]` — CLOSED 2026-12-19

Файл присутствует в двух папках, и теперь **оба убираются ротацией**:

| Путь | Будет ли удалён ротацией |
|---|---|
| `\\wmsbackup\LV_MERIDIAN\__perm_test.bak` | да, 2026-12-26 (расширение `bak`, папка ротируется по `bak`) |
| `\\wmsbackup\MRDN_Exchange\__perm_test.bak` | да, 2026-12-26 — после появления шага 2 в `Cleanup_MRDN_Exchange_7D` |

Ручного удаления не требуется. Проверка `RESTORE HEADERONLY` показала, что это настоящая копия `WMS_WEB` (BackupType = 1, BackupFinishDate 2026-12-19 00:12:12, 3 488 768 байт), а не пустой файл проверки — отсюда и дубли строк в `msdb.dbo.backupset` по `WMS_WEB` на 00:12:12.

### 10.3 ~~`master` и `msdb` не бэкапятся~~ `[W]` — CLOSED 2026-12-19

Сделано 2026-12-19 13:26: папка `\\wmsbackup\SYSTEM\` (создана администратором), задание `Backup_SystemDB_EveryDay` из четырёх шагов, расписание `Backup_SystemDB_Daily_2330` на 23:30. Скрипт — `scripts/create-systemdb-backup-job.sql`, тексты шагов — в разделе 4.7.

Было: папок `\\wmsbackup\master\` и `\\wmsbackup\msdb\` не существовало (`xp_fileexist` → `0,0,0`), заданий не было, в `msdb.dbo.backupset` не было ни одной копии `master`, `msdb` и `model`. `master` хранит логины, пароли и настройки сервера; `msdb` — сами задания, расписания и историю копий. При потере диска `C:` сервер пришлось бы собирать вручную.

Одна папка `SYSTEM\` вместо отдельных `master\` и `msdb\` выбрана намеренно: задание одно, шагов четыре, и отдельные папки ничего не дали бы — а вот контроль и ротация стали проще.

### 10.4 Прочее

| Пробел | Класс | Комментарий |
|---|---|---|
| Все 6 заданий бэкапа стартуют одновременно | `[W]` | при росте баз разнести по расписаниям |
| Нет `COMPRESSION` в шагах бэкапа | `[W]` | сжатие уменьшило бы трафик на NAS и объём папок в разы; `WITH CHECKSUM` добавлен 2026-12-19, сжатие не трогали |
| Интервал журнальных копий 3 ч → RPO 3 ч | `[W]` | для меньшего RPO нужен более частый `BACKUP LOG` |
| Файл журнала `MRDN_Exchange` 1800 МБ при реальном приросте ~1 МБ/сутки | `[W]` | уменьшение возможно, но риск фрагментации VLF |
| Тестовое восстановление не выполнялось | `[R]`/`[W]` | цель — `wmsDB-TEST` 192.168.12.201 |

---

## 11. Пересоздание заданий с нуля

Полный исполняемый скрипт (расписания + задания + шаги + привязки) — `scripts/create-backup-jobs.sql`. Дословные тексты шагов отдельными файлами — `scripts/backup-steps.sql` и `scripts/cleanup-steps.sql`.

Скрипт пересоздания **не идемпотентен**: при существующих именах `sp_add_job` / `sp_add_schedule` вернут ошибку. Перед запуском на живом сервере проверить наличие имён запросом:

```sql
SELECT name FROM msdb.dbo.sysjobs      WHERE name LIKE 'Backup[_]%' OR name LIKE 'Cleanup[_]%';
SELECT name FROM msdb.dbo.sysschedules WHERE name IN ('Backup_Every3Hours','Cleanup_Daily_0100','Backup_SystemDB_Daily_2330');
```

---

## 12. Откат изменений 2026-12-19 `[W]`

Если потребуется вернуть состояние «до»:

```sql
-- Отвязать полную копию MRDN_Exchange от расписания (вернуть «только вручную»)
EXEC msdb.dbo.sp_detach_schedule @job_name=N'Backup_MRDN_Exchange_Full', @schedule_name=N'Backup_Every3Hours';

-- Удалить журнальный бэкап WMS_WEB и второй шаг очистки
EXEC msdb.dbo.sp_delete_job     @job_name=N'Backup_WMS_WEB_Log';
EXEC msdb.dbo.sp_update_jobstep @job_name=N'Cleanup_WMS_WEB_7D', @step_id=1, @on_success_action=1;
EXEC msdb.dbo.sp_delete_jobstep @job_name=N'Cleanup_WMS_WEB_7D', @step_id=2;

-- Удалить задания ConnectDB
EXEC msdb.dbo.sp_delete_job @job_name=N'Backup_ConnectDB';
EXEC msdb.dbo.sp_delete_job @job_name=N'Cleanup_ConnectDB_7D';

-- Удалить задания MRDN_Exchange и WMS_WEB
EXEC msdb.dbo.sp_delete_job @job_name=N'Backup_MRDN_Exchange_Full';
EXEC msdb.dbo.sp_delete_job @job_name=N'Backup_MRDN_Exchange_Log';
EXEC msdb.dbo.sp_delete_job @job_name=N'Cleanup_MRDN_Exchange_7D';
EXEC msdb.dbo.sp_delete_job @job_name=N'Backup_WMS_WEB';
EXEC msdb.dbo.sp_delete_job @job_name=N'Cleanup_WMS_WEB_7D';

-- Убрать шаг 2 ротации MRDN_Exchange (вернуть «чистится только trn»)
EXEC msdb.dbo.sp_update_jobstep @job_name=N'Cleanup_MRDN_Exchange_7D', @step_id=1, @on_success_action=1;
EXEC msdb.dbo.sp_delete_jobstep @job_name=N'Cleanup_MRDN_Exchange_7D', @step_id=2;
EXEC msdb.dbo.sp_update_job @job_name=N'Cleanup_MRDN_Exchange_7D',
    @description=N'Удаление .trn старше 7 дней в \\wmsbackup\MRDN_Exchange\';

-- Удалить задание системных баз и его расписание
EXEC msdb.dbo.sp_delete_job @job_name=N'Backup_SystemDB_EveryDay';
EXEC msdb.dbo.sp_delete_schedule @schedule_name=N'Backup_SystemDB_Daily_2330';
```

**Последствие отката:** журнал `MRDN_Exchange` и `WMS_WEB` снова перестанет усекаться и вернётся переполнение. Откатывать только вместе с переводом баз в `SIMPLE` либо с осознанным принятием риска. Удаление заданий не удаляет уже созданные файлы копий.
