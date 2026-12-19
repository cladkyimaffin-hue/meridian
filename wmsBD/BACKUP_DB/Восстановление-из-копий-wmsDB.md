---
document_id: "WMSBD-BACKUP-RESTORE-2026-005"
title: "Восстановление баз данных wmsDB из резервных копий"
document_type: "runbook"
status: "in_progress"
priority: "critical"
date_created: 2026-12-19
date_modified: 2026-12-19
next_review: 2027-01-19
author: "Qoder"
category: "BACKUP_DB"
tags: [Backup, MS-SQL, Troubleshooting, Configuration]
ai_summary: "Регламент восстановления баз wmsDB из копий на \\wmsbackup: проверка RESTORE VERIFYONLY и HEADERONLY, восстановление полной копии с MOVE по логическим именам файлов, восстановление цепочки FULL+LOG для FULL-модели с STOPAT, порядок действий при аварии, план тестового восстановления на wmsDB-TEST (192.168.12.201) и перечень того, что ещё не проверено."
dont_repeat:
  - "Логические имена файлов LV_MERIDIAN — LVision_Data и LVision_Log; MRDN_Exchange — Exchange_LV_Meridian и Exchange_LV_Meridian_log. Не подставлять имя базы вместо логического имени файла"
  - "RESTORE VERIFYONLY не восстанавливает базу и не гарантирует восстановимость — только читаемость носителя"
  - "Не восстанавливать боевую базу поверх рабочей без остановки приложения и подтверждения администратора"
  - "Цепочку журналов нельзя разрывать: пропущенный .trn делает все последующие непригодными"
  - "Все копии делать заданиями Agent; прямой BACKUP через удалённое ODBC даёт ошибку 3041"
related_files:
  - "WMSBD-BACKUP-OVERVIEW-2026-001"
  - "WMSBD-BACKUP-JOBS-2026-002"
  - "WMSBD-BACKUP-DATABASES-2026-003"
schema_version: "1.1"
environment: "production"
target_system: "MSSQL 2019 Standard (WMSDB) / wmsDB-TEST"
hostname: "wmsDB"
keywords: [RESTORE, VERIFYONLY, HEADERONLY, FILELISTONLY, MOVE, STOPAT, NORECOVERY, RECOVERY, восстановление, тестовое восстановление, drill-restore, цепочка журналов]
confidentiality: "internal"
last_verified: 2026-12-19
---

# Восстановление баз данных wmsDB из резервных копий

Составлено 2026-12-19. Пометки: `VERIFIED` — проверено на живой системе · `INFERRED` — вывод · `OPEN` — не выполнено.

Классы риска: `[R]` только чтение · `[W]` изменение · `[D]` уничтожение данных.

> **Статус регламента: `in_progress`.** Проверка читаемости копий (`VERIFYONLY`) выполнена и прошла. **Само восстановление ни одной базы не выполнялось** — ни боевое, ни тестовое. Разделы 4–6 — проверенный синтаксис и порядок, но не пройденная практика. Раздел 8 — план, который нужно выполнить на `wmsDB-TEST`.

---

## 1. Что есть для восстановления (VERIFIED)

Хранилище `\\wmsbackup` = `wmsbackup.local` = 192.168.12.157 (Synology, SMB 445).

| База | Модель | Полные `.bak` | Журнал `.trn` | Ротация | Возможное восстановление |
|---|---|---|---|---|---|
| `LV_MERIDIAN` | `SIMPLE` | каждые 3 ч, ~173 МБ | нет | 7 суток | только на момент полной копии |
| `MRDN_Exchange` | `FULL` | каждые 3 ч, ~14 МБ | каждые 3 ч | **только `.trn`** | на точку времени, шаг 3 ч |
| `WMS_WEB` | `FULL` | каждые 3 ч, ~3,3 МБ | каждые 3 ч | 7 суток (оба типа) | на точку времени, шаг 3 ч |
| `ConnectDB` | `SIMPLE` | каждые 3 ч, ~3,3 МБ | нет | 7 суток | только на момент полной копии |
| `master` | `SIMPLE` | **нет** | — | — | **невозможно из копии** |
| `msdb` | `SIMPLE` | **нет** | — | — | **невозможно из копии** |

Имя файла: `<База>_ДДММГГГГ_ЧЧММСС.bak|.trn`, время **локальное (UTC+3)**.

Логические имена файлов — критично для `MOVE`:

| База | Данные | Журнал |
|---|---|---|
| `LV_MERIDIAN` | `LVision_Data` | `LVision_Log` |
| `MRDN_Exchange` | `Exchange_LV_Meridian` | `Exchange_LV_Meridian_log` |
| `WMS_WEB` | `WMS_WEB` | `WMS_WEB_log` |
| `ConnectDB` | `ConnectDB_Data` | `ConnectDB_Log` |

---

## 2. Проверка копий `[R]`

### 2.1 `RESTORE VERIFYONLY` — читаемость носителя

Проверяет, что копия читается. **Не восстанавливает базу и не проверяет логическую целостность данных.** Контрольные суммы страниц проверяются только с ключом `WITH CHECKSUM`, а он требует, чтобы копия была снята с `WITH CHECKSUM` — иначе ошибка 3187 «резервный набор данных не содержит данных контрольной суммы».

```sql
RESTORE VERIFYONLY
FROM DISK = N'\\wmsbackup\LV_MERIDIAN\LV_MERIDIAN_19122026_090000.bak';
```

С 2026-12-19 шаги резервного копирования снимают копии с `WITH CHECKSUM` (`scripts/add-checksum-to-backup-jobs.sql`), поэтому для свежих копий проверка контрольных сумм доступна:

```sql
RESTORE VERIFYONLY
FROM DISK = N'\\wmsbackup\SYSTEM\model_19122026_143307.bak'
WITH CHECKSUM;
```

Для цепочки журналов — проверять весь набор сразу, чтобы убедиться в непрерывности:

```sql
RESTORE VERIFYONLY
FROM DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_094827.bak',
     DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_001313.trn',
     DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_030000.trn',
     DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_060000.trn',
     DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_090000.trn';
```

**Результат 2026-12-19 (VERIFIED):** все реальные копии на шаре прошли успешно — полные `LV_MERIDIAN` 00:00 / 00:22 / 03:00 / 06:00 / 09:00; полные `MRDN_Exchange` 00:28:16 / 09:48:27 и журналы 00:13:13 / 03:00 / 06:00 / 09:00; полные `WMS_WEB` 00:27:20 / 03:00:01 / 06:00:02 / 09:00:02 и журналы 00:13:31 / 09:52:57; полная `ConnectDB` 09:08:00.

Ошибки были только для трёх удалённых локальных тестовых файлов (`D:\BACKUP\__perm_test.bak`, `__q7.bak`, `__retry2.trn`), записи о которых остались в `msdb.dbo.backupset`. Это не повреждение копий.

Готовый скрипт перебора всех копий за сутки — `scripts/restore-verifyonly.sql`.

### 2.2 `RESTORE HEADERONLY` — что внутри копии

```sql
RESTORE HEADERONLY
FROM DISK = N'\\wmsbackup\LV_MERIDIAN\LV_MERIDIAN_19122026_090000.bak';
```

Ключевые поля: `BackupType` (1 = полная, 2 = журнал, 5 = дифференциальная), `DatabaseName`, `BackupStartDate`, `BackupFinishDate`, `FirstLSN`, `LastLSN`, `CheckpointLSN`, `DatabaseBackupLSN`, `RecoveryModel`, `Position`.

Для цепочки журналов `FirstLSN` следующей копии должен совпадать с `LastLSN` предыдущей.

### 2.3 `RESTORE FILELISTONLY` — логические имена файлов

```sql
RESTORE FILELISTONLY
FROM DISK = N'\\wmsbackup\LV_MERIDIAN\LV_MERIDIAN_19122026_090000.bak';
```

Показывает `LogicalName`, `PhysicalName`, `Type` (`D` данные / `L` журнал), `Size`. **Именно отсюда брать имена для `MOVE`**, а не угадывать по имени базы.

### 2.4 Что уже записано в `msdb` `[R]`

```sql
SELECT b.database_name, b.type, b.backup_start_date, b.backup_finish_date,
       b.first_lsn, b.last_lsn, b.checkpoint_lsn, b.database_backup_lsn,
       b.recovery_model, b.is_copy_only, b.has_backup_checksums,
       CAST(b.backup_size / 1048576.0 AS DECIMAL(12,2)) AS size_mb,
       m.physical_device_name
FROM msdb.dbo.backupset b
JOIN msdb.dbo.backupmediafamily m ON m.media_set_id = b.media_set_id
WHERE b.database_name = N'MRDN_Exchange'
ORDER BY b.backup_finish_date;
```

---

## 3. Порядок действий при аварии

1. **Остановить приложение WMS**, чтобы оно не писало в восстанавливаемую базу. `[W]`
2. Определить, что теряется: для `SIMPLE` — всё после последней полной копии (до 3 ч); для `FULL` — всё после последней копии журнала (до 3 ч).
3. Выбрать копию: последнюю успешную полную, затем **все** журнальные копии после неё без пропусков.
4. Проверить выбранный набор `RESTORE VERIFYONLY` (раздел 2.1).
5. **Согласовать с администратором** точку восстановления и факт перезаписи рабочей базы. Это `[D]`-операция.
6. Если база ещё доступна — снять «хвост» журнала (раздел 5.1), чтобы не потерять последние транзакции.
7. Восстановить (разделы 4–6).
8. Проверить целостность: `DBCC CHECKDB` (раздел 7).
9. Запустить приложение, проверить работу.
10. Записать инцидент в `Monitoring/06_Troubleshooting/`.

---

## 4. Восстановление полной копии `[D]`

### 4.1 Поверх существующей базы, файлы на прежних местах

Только если пути файлов совпадают с текущими и база не используется.

```sql
USE master;
ALTER DATABASE [LV_MERIDIAN] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;

RESTORE DATABASE [LV_MERIDIAN]
FROM DISK = N'\\wmsbackup\LV_MERIDIAN\LV_MERIDIAN_19122026_090000.bak'
WITH REPLACE, RECOVERY, STATS = 10;

ALTER DATABASE [LV_MERIDIAN] SET MULTI_USER;
```

`REPLACE` нужен, чтобы перезаписать существующую базу. `RECOVERY` — база сразу доступна. `SINGLE_USER WITH ROLLBACK IMMEDIATE` отключает все сеансы.

### 4.2 В другие файлы (безопасный вариант, рекомендуется для проверки)

```sql
RESTORE DATABASE [LV_MERIDIAN_RESTORE_TEST]
FROM DISK = N'\\wmsbackup\LV_MERIDIAN\LV_MERIDIAN_19122026_090000.bak'
WITH MOVE N'LVision_Data' TO N'D:\RESTORE_TEST\LV_MERIDIAN_test.mdf',
     MOVE N'LVision_Log'  TO N'D:\RESTORE_TEST\LV_MERIDIAN_test_log.ldf',
     RECOVERY, STATS = 10;
```

Имя базы новое, файлы новые — рабочая база не затрагивается. Папка `D:\RESTORE_TEST\` должна существовать.

### 4.3 Полные копии остальных баз

```sql
-- MRDN_Exchange
RESTORE DATABASE [MRDN_Exchange_RESTORE_TEST]
FROM DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_094827.bak'
WITH MOVE N'Exchange_LV_Meridian'     TO N'D:\RESTORE_TEST\MRDN_Exchange_test.mdf',
     MOVE N'Exchange_LV_Meridian_log' TO N'D:\RESTORE_TEST\MRDN_Exchange_test_log.ldf',
     RECOVERY, STATS = 10;

-- WMS_WEB
RESTORE DATABASE [WMS_WEB_RESTORE_TEST]
FROM DISK = N'\\wmsbackup\WMS_WEB\WMS_WEB_19122026_090000.bak'
WITH MOVE N'WMS_WEB'     TO N'D:\RESTORE_TEST\WMS_WEB_test.mdf',
     MOVE N'WMS_WEB_log' TO N'D:\RESTORE_TEST\WMS_WEB_test_log.ldf',
     RECOVERY, STATS = 10;

-- ConnectDB
RESTORE DATABASE [ConnectDB_RESTORE_TEST]
FROM DISK = N'\\wmsbackup\ConnectDB\ConnectDB_19122026_090800.bak'
WITH MOVE N'ConnectDB_Data' TO N'D:\RESTORE_TEST\ConnectDB_test.mdf',
     MOVE N'ConnectDB_Log'  TO N'D:\RESTORE_TEST\ConnectDB_test_log.ldf',
     RECOVERY, STATS = 10;
```

---

## 5. Восстановление на точку времени (только `FULL`: `MRDN_Exchange`, `WMS_WEB`) `[D]`

### 5.1 Снять «хвост» журнала, если база ещё жива

Позволяет не потерять транзакции после последней копии журнала.

```sql
BACKUP LOG [MRDN_Exchange]
TO DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_tail.trn'
WITH NORECOVERY, INIT, STATS = 10;
```

`NORECOVERY` переводит базу в состояние восстановления — после этого она недоступна, зато журнал снят полностью. Если база уже повреждена и не открывается, добавить `CONTINUE_AFTER_ERROR`.

### 5.2 Полная копия с `NORECOVERY`

```sql
RESTORE DATABASE [MRDN_Exchange]
FROM DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_094827.bak'
WITH MOVE N'Exchange_LV_Meridian'     TO N'D:\DATA_WMS\MRDN_Exchange.mdf',
     MOVE N'Exchange_LV_Meridian_log' TO N'D:\DATA_WMS\MRDN_Exchange_log.ldf',
     NORECOVERY, REPLACE, STATS = 10;
```

База остаётся в состоянии `RESTORING` и недоступна — это обязательно для наката журналов.

### 5.3 Накатить все журнальные копии по порядку

```sql
RESTORE LOG [MRDN_Exchange]
FROM DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_030000.trn'
WITH NORECOVERY, STATS = 10;

RESTORE LOG [MRDN_Exchange]
FROM DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_060000.trn'
WITH NORECOVERY, STATS = 10;

RESTORE LOG [MRDN_Exchange]
FROM DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_090000.trn'
WITH NORECOVERY, STATS = 10;
```

**Порядок строго по времени. Пропуск одного файла делает все последующие непригодными.** Если между полной копией и первым журналом есть разрыв в LSN, восстановление остановится с ошибкой.

### 5.4 Остановиться на нужном моменте и открыть базу

```sql
RESTORE LOG [MRDN_Exchange]
FROM DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_tail.trn'
WITH STOPAT = N'2026-12-19T11:15:00', RECOVERY, STATS = 10;
```

`STOPAT` — локальное время сервера (UTC+3). `RECOVERY` в последнем шаге открывает базу. Если «хвост» не снимался, `RECOVERY` указывается в последнем доступном `.trn`.

### 5.5 То же для `WMS_WEB`

```sql
RESTORE DATABASE [WMS_WEB]
FROM DISK = N'\\wmsbackup\WMS_WEB\WMS_WEB_19122026_090000.bak'
WITH MOVE N'WMS_WEB'     TO N'D:\DATA_WMS\WMS_WEB.mdf',
     MOVE N'WMS_WEB_log' TO N'D:\DATA_WMS\WMS_WEB_log.ldf',
     NORECOVERY, REPLACE, STATS = 10;

RESTORE LOG [WMS_WEB]
FROM DISK = N'\\wmsbackup\WMS_WEB\WMS_WEB_19122026_095257.trn'
WITH RECOVERY, STATS = 10;
```

---

## 6. Восстановление `master` и `msdb` — невозможно из копии (OPEN)

Копий этих баз нет, папок на NAS нет. При потере диска `C:` порядок такой:

1. переустановить SQL Server 2019 той же версии и редакции;
2. пересоздать логины и права (в том числе `.\sqlbackup`, `zabbix_monitor`, `adm`);
3. восстановить пользовательские базы из `\\wmsbackup`;
4. **пересоздать все задания Agent вручную** — скрипт есть: `scripts/create-backup-jobs.sql`;
5. перенастроить мониторинг Zabbix.

`INFERRED`: шаг 4 — самый трудоёмкий и легко забываемый. Именно поэтому стоит завести бэкап `msdb`. Решение администратора `OPEN`.

---

## 7. Проверка после восстановления `[R]`

```sql
-- Целостность восстановленной базы
DBCC CHECKDB (N'LV_MERIDIAN_RESTORE_TEST') WITH NO_INFOMSGS, ALL_ERRORMSGS;

-- Что восстановилось: число таблиц и строк в ключевых таблицах
SELECT COUNT(*) AS tables_count FROM LV_MERIDIAN_RESTORE_TEST.sys.tables;
SELECT COUNT(*) AS products FROM LV_MERIDIAN_RESTORE_TEST.dbo.LV_Product;

-- Модель восстановления и состояние
SELECT name, state_desc, recovery_model_desc, log_reuse_wait_desc
FROM sys.databases WHERE name LIKE '%RESTORE_TEST%';
```

Ориентиры для сверки (VERIFIED на 2026-12-19): `LV_MERIDIAN` — 1238 таблиц, `LV_Product` ≈ 15 476 строк; `MRDN_Exchange` — 31 таблица, `IFC_ExchangeQueueImport` ≈ 32 821 строка; `WMS_WEB` — 1 таблица `Sessions`, 4 строки; `ConnectDB` — 2 таблицы, `LV_Connection` 1 строка.

После проверки тестовую базу удалить `[D]`:

```sql
DROP DATABASE [LV_MERIDIAN_RESTORE_TEST];
```

---

## 8. План тестового восстановления на `wmsDB-TEST` (OPEN, не выполнен)

Цель — убедиться, что копии действительно восстанавливаются, **не трогая production**. Тестовый сервер `wmsDB-TEST` = **192.168.12.201**, боевой нагрузки нет.

### 8.1 Что установлено о `wmsDB-TEST` 2026-12-19 (VERIFIED)

Разведка выполнена `[R]`, шаг 1 плана закрыт.

| Что | Факт |
|---|---|
| ОС и SQL | Windows Server 2022 Standard, SQL Server 2019 `MSSQL15.MSSQLSERVER`, служба и Agent запущены |
| Диски | `C:` 78,2 ГБ свободно, `D:` 495,2 ГБ — места для восстановления хватает |
| Сущность | **старый клон `wmsDB`**: `@@SERVERNAME` внутри SQL всё ещё `WMSDB`, на `D:` лежат `BACKUP`, `DATA_WMS`, `SQL2019`, `SQLServer2019-x64-RUS.iso` |
| Базы | `LV_MERIDIAN`, `ConnectDB`, `MRDN_Exchange`; **`WMS_WEB` нет** — клон сделан до её появления |
| Логины SQL | всего два: `sa` и `NT AUTHORITY\SYSTEM`. У `SYSTEM` нет ни одной роли сервера и ни одного разрешения. `adm` на тесте не существует — поэтому вход с `adm`/`zabbix_monitor` падает с 18456 |
| Службы SQL | `MSSQLSERVER` и `SQLSERVERAGENT` под `NT Service\…`, а не под `.\sqlbackup` как на `wmsDB` |
| Доступ к шаре | `\\wmsbackup` с теста не виден (`Test-Path` ложно, `Get-ChildItem` — «путь не найден»), хотя NAS 192.168.12.157 пингуется |
| SSH | под `vadmin` работает; учётка входит в локальные «Администраторы» |
| SQL-логин `vadmin` | отсутствует |

### 8.2 Что блокирует шаги 4–11

Чтобы восстановить базу, нужен sysadmin на тестовом инстансе, а известен только `sa`, пароль которого нигде не зафиксирован: в `meridian-secrets` записи S-002 указывают на строки с плейсхолдером `<ВАШ_ПАРОЛЬ_sa>`, на диске `wmsDB` в `D:\ZabbixChecks\*.ps1` и в `D:\WebRestore\server.ps1` хранится пароль `adm`, а не `sa`. Варианты: дать пароль `sa` для 192.168.12.201 либо разрешить восстановление доступа через одно-пользовательский режим (`net start MSSQLSERVER /m` под локальным администратором, стандартная процедура Microsoft).

Дополнительно: копии надо переносить на тест вручную — с теста `\\wmsbackup` не читается.

### 8.3 Шаги плана

| Шаг | Действие | Класс |
|---|---|---|
| 1 | ~~Убедиться, что `wmsDB-TEST` доступен и на нём есть SQL Server; проверить свободное место на диске~~ | `[R]` **выполнен**, см. 8.1 |
| 2 | Создать папку для восстановленных файлов, например `D:\RESTORE_TEST\` | `[W]` на тесте |
| 3 | Проверить доступ тестового сервера к `\\wmsbackup` | `[R]` **выполнен** — доступа нет, копии переносить вручную |
| 4 | Скопировать на тест набор: полная копия `WMS_WEB` | `[R]` |
| 5 | `RESTORE VERIFYONLY` на тесте | `[R]` |
| 6 | Восстановить `WMS_WEB` под именем `WMS_WEB_RESTORE_TEST` с `MOVE` (раздел 4.2) | `[W]` на тесте |
| 7 | `DBCC CHECKDB`, сверить число таблиц и строк с ориентирами раздела 7 (`WMS_WEB` — 1 таблица `Sessions`, 4 строки) | `[R]` |
| 8 | Замерить время восстановления — это оценка RTO | `[R]` |
| 9 | Удалить тестовую базу и файлы | `[D]` на тесте |
| 10 | Записать результат (RTO, целостность, проблемы) сюда и в `Monitoring/06_Troubleshooting/` | — |

Оригинальный план из 12 шагов разворачивал на тесте `LV_MERIDIAN` плюс цепочку `MRDN_Exchange` FULL+LOG с `STOPAT`. По решению администратора 2026-12-19 делается `WMS_WEB` — самая маленькая база (3,3 МБ), её хватает, чтобы доказать восстановимость; цепочка FULL+LOG остаётся отдельной проверкой.

Ожидаемый результат: база восстанавливается, `DBCC CHECKDB` без ошибок, число таблиц и строк совпадает с ориентирами.

**Пока этот план не выполнен, утверждать «бэкапы рабочие» нельзя — проверена только читаемость и запись контрольных сумм.**

---

## 9. Что мешает восстановлению прямо сейчас

| # | Проблема | Влияние | Класс |
|---|---|---|---|
| 1 | Тестовое восстановление не выполнялось | восстановимость не доказана | `OPEN` |
| 2 | `master` и `msdb` без копий | при потере `C:` сервер собирается вручную | `[W]` `OPEN` |
| 3 | `.bak` `MRDN_Exchange` не ротируются | папка растёт бессрочно, место на NAS может кончиться | `[W]`+`[D]` `OPEN` |
| 4 | Свободное место на NAS не контролируется | переполнение хранилища остановит все бэкапы | `[R]`/`[W]` `OPEN` |
| 5 | У `LV_MERIDIAN` и `ConnectDB` `page_verify = TORN_PAGE_DETECTION` | более слабая проверка целостности страниц при записи и чтении | `[W]` `OPEN` |
| 6 | ~~**Копии делаются без `WITH CHECKSUM`**~~ **ЗАКРЫТО 2026-12-19** | `[W]` | Было: `RESTORE VERIFYONLY` не проверял контрольные суммы страниц, а `RESTORE … WITH CHECKSUM` был невозможен (ошибка 3187) — `has_backup_checksums = 0` у всех 31 копии за сутки. Сделано: в 9 шагов резервного копирования (7 заданий) добавлен `WITH CHECKSUM` — `scripts/add-checksum-to-backup-jobs.sql`. Контрольный прогон `Backup_SystemDB_EveryDay` 14:33:06–14:33:07: `has_backup_checksums = 1`, `is_damaged = 0`, `RESTORE VERIFYONLY WITH CHECKSUM` пройден по `master`, `msdb`, `model`. Побочный эффект задуман: при повреждённой странице задание теперь падает, а не создаёт неполноценную копию |
| 7 | Уведомления Zabbix отключены | о сбое бэкапа никто не узнает, пока не откроет интерфейс | `[W]` `OPEN` |
| 8 | RPO 3 часа у всех баз | при аварии теряется до 3 часов данных | `[W]` `OPEN` |

Проблема 6 закрыта, но связь с проблемой 5 остаётся: у `LV_MERIDIAN` и `ConnectDB` `page_verify = TORN_PAGE_DETECTION`, поэтому контрольные суммы в их копиях проверяют только то, что страница читается, а не то, что она была корректна при записи. У `MRDN_Exchange` и `WMS_WEB` `page_verify = CHECKSUM` — там гарантия полная. Переводить эти две базы на `CHECKSUM` отложено решением администратора 2026-12-19: суммы начнут проставляться страницам по мере их перезаписи, и полный эффект наступит не сразу.
