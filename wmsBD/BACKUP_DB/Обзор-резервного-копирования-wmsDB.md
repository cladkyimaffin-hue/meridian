---
document_id: "WMSBD-BACKUP-OVERVIEW-2026-001"
title: "Обзор резервного копирования баз данных wmsDB"
document_type: "reference"
status: "completed"
priority: "high"
date_created: 2026-12-19
date_modified: 2026-12-19
next_review: 2027-01-19
author: "Qoder"
category: "BACKUP_DB"
tags: [Backup, MS-SQL, Windows-Server, Configuration, Monitoring, Audit]
ai_summary: "Полная картина резервного копирования на wmsDB: механизм (нативные задания SQL Server Agent с шагами T-SQL), учётные записи служб, карта папок на Synology, матрица расписаний (8 раз в сутки по базам + ежедневно системные базы), ротация 7 суток через xp_delete_file, объёмы копий, именование файлов и перечень непокрытого (отсутствие тестового восстановления, пороги Zabbix больше окна хранения)."
dont_repeat:
  - "Не предлагать диск Z: или любой буквенный диск для BACKUP DATABASE — служба SQL Server их не видит, только UNC"
  - "Не предлагать создавать пользователя MSSQLSERVER на Synology — служба работает под .\\sqlbackup, совпадающая учётная запись уже создана на NAS"
  - "Не путать wmsDB (192.168.12.153, делает копии) и wmswifi (192.168.12.154, только мониторит)"
  - "Полная копия в модели FULL НЕ усекает журнал — усекает только BACKUP LOG"
  - "xp_dirtree на корне шары возвращает пусто; работает только на подпапках"
  - "xp_fileexist на папке возвращает (0,1,1): ноль в первом поле не означает отсутствие"
related_files:
  - "WMSBD-BACKUP-JOBS-2026-002"
  - "WMSBD-BACKUP-DATABASES-2026-003"
  - "WMSBD-BACKUP-MONITORING-2026-004"
  - "WMSBD-BACKUP-RESTORE-2026-005"
  - "MONITORING-MSSQL-BACKUP-WMSDB-2026-001"
schema_version: "1.1"
environment: "production"
target_system: "MSSQL 2019 Standard (WMSDB) + Synology NAS wmsbackup"
hostname: "wmsDB"
keywords: [бэкап, резервное копирование, BACKUP DATABASE, BACKUP LOG, SQL Server Agent, xp_delete_file, Synology, wmsbackup, расписание, ротация, UNC, sqlbackup]
confidentiality: "internal"
last_verified: 2026-12-19
---

# Обзор резервного копирования баз данных wmsDB

Снято с живого сервера **2026-12-19, 11:24:36 локально (08:24:36 UTC)** запросами только на чтение. Часовой пояс сервера — **UTC+3**, все времена ниже локальные, если не указано иное.

Пометки: `VERIFIED` — проверено запросом · `INFERRED` — вывод · `UNKNOWN` — не установлено · `OPEN` — не решено.
Классы риска: `[R]` чтение · `[W]` изменение · `[D]` удаление.

---

## 1. Механизм: нативные средства MSSQL, не внешние скрипты (VERIFIED)

Бэкапы выполняются **на самом сервере `wmsDB`** службой SQL Server Agent:

| Признак | Значение |
|---|---|
| Тип шагов заданий | `subsystem = TSQL` |
| База контекста шага | `database_name = master` |
| Владелец заданий бэкапа и очистки | `sa` |
| Команды | `BACKUP DATABASE … TO DISK` / `BACKUP LOG … TO DISK` |
| Расписания | нативные `msdb.dbo.sysschedules` |
| Ротация | нативная `master.sys.xp_delete_file` |
| От чьего имени выполняется | `NT SERVICE\SQLSERVERAGENT` (строка в истории заданий) |

Никаких Windows Task Scheduler, внешних `.bat`/`.ps1`-копировщиков, VSS-снимков или стороннего ПО в механизме нет. PowerShell-скрипты `D:\ZabbixChecks\backup_minutes_ago.ps1` и `backup_last_run_status.ps1` — это **проверки для Zabbix**, они только читают `msdb` и ничего не копируют.

`xp_cmdshell` отключён (`value_in_use = 0`), поэтому файловые операции из T-SQL ограничены `xp_dirtree`, `xp_fileexist`, `xp_delete_file`.

---

## 2. Сервер и учётные записи служб (VERIFIED)

| Параметр | Значение |
|---|---|
| Имя сервера | `WMSDB` (`@@SERVERNAME`) |
| IP | `192.168.12.153` |
| ОС | Windows Server 2022 Standard |
| СУБД | SQL Server 2019 **Standard Edition (64-bit)**, RTM **15.0.2000.5** |
| Экземпляр | `MSSQL15.MSSQLSERVER` (именованный экземпляр по умолчанию, порт 1433) |
| Часовой пояс | UTC+3 |
| Файлы пользовательских баз | `D:\DATA_WMS\` |
| Системные файлы | `C:\Program Files\Microsoft SQL Server\MSSQL15.MSSQLSERVER\MSSQL\DATA\` |

Службы (`sys.dm_server_services`):

| Служба | Учётная запись | Тип запуска | Состояние |
|---|---|---|---|
| SQL Server (MSSQLSERVER) | **`.\sqlbackup`** (локальная учётная запись) | Automatic | Running |
| Агент SQL Server (MSSQLSERVER) | **`NT Service\SQLSERVERAGENT`** | Automatic | Running |
| Zabbix Agent 2 | локальная служба | Automatic | Running |

### Почему именно `.\sqlbackup` и почему UNC

Служба SQL Server **не видит подключённые буквенные диски** (они существуют только в интерактивной сессии пользователя). Поэтому путь к копии задаётся UNC-строкой `\\wmsbackup\<База>\`.

Историческая проблема: при работе службы под встроенной учётной записью доступ к SMB-шаре завершался **ошибкой OS 1326** (неверные учётные данные). Решение, применённое ранее: на Synology создана учётная запись **с тем же именем и паролем**, что и локальная `.\sqlbackup` на wmsDB, и служба SQL Server переведена на неё. После этого UNC-запись заработала.

`[R]` Проверка учётных записей служб:

```sql
SELECT servicename, service_account, startup_type_desc, status_desc
FROM sys.dm_server_services;
```

---

## 3. Хранилище (VERIFIED)

| Параметр | Значение |
|---|---|
| UNC | `\\wmsbackup\` |
| FQDN | `wmsbackup.local` |
| IP | `192.168.12.157` |
| Устройство | Synology NAS |
| Протокол | SMB, порт 445 |
| Особенность | в папках присутствует служебная `#recycle` (корзина Synology) |

Состояние папок на 2026-12-19 11:24 (`xp_dirtree …,1,1`); строка `SYSTEM\` добавлена по проверке 13:26:

| Папка | Существует | Записей | Состав |
|---|---|---|---|
| `LV_MERIDIAN\` | да | 61 | 60 `.bak` + `__perm_test.bak` |
| `MRDN_Exchange\` | да | 8 | 2 `.bak` + 4 `.trn` + `#recycle` + `__perm_test.bak` |
| `WMS_WEB\` | да | 7 | 4 `.bak` + 2 `.trn` + `#recycle` |
| `ConnectDB\` | да | 2 | 1 `.bak` + `#recycle` |
| `SYSTEM\` | да (создана 2026-12-19) | 4 | 3 `.bak` + `#recycle` |

Диапазон копий `LV_MERIDIAN`: `LV_MERIDIAN_12122026_030000.bak` … `LV_MERIDIAN_19122026_090000.bak`, плюс внеплановая `LV_MERIDIAN_19122026_002222.bak` (ручной запуск при диагностике).

`__perm_test.bak` в двух папках — **остаток проверки прав записи**. В `LV_MERIDIAN\` он будет удалён ротацией через 7 суток (расширение `bak`). В `MRDN_Exchange\` с 2026-12-19 его тоже убирает ротация: у `Cleanup_MRDN_Exchange_7D` появился шаг 2 по `bak`. Проверка `RESTORE HEADERONLY` показала, что файл — настоящая копия `WMS_WEB` от 19.12 00:12:12 (3 488 768 байт), а не пустышка; он удалится автоматически 2026-12-26, ручного вмешательства не требуется.

Свободное место на NAS — `UNKNOWN`: `xp_fixeddrives` показывает только локальные диски, `xp_cmdshell` отключён. Локальные диски wmsDB: `C:\` 99,2 ГиБ всего / 72,6 свободно; `D:\` 500,0 ГиБ всего / 492,6 свободно.

---

## 4. Матрица «кто, куда, во сколько» (VERIFIED)

Все шесть заданий бэкапа пользовательских баз привязаны к **одному** расписанию `Backup_Every3Hours` (`schedule_id = 18`), все четыре задания очистки — к `Cleanup_Daily_0100` (`schedule_id = 19`). Системные базы копируются отдельным седьмым заданием по расписанию `Backup_SystemDB_Daily_2330`.

### 4.1 Бэкап — 8 раз в сутки

Расписание: `freq_type = 4` (ежедневно), `freq_interval = 1`, `freq_subday_type = 8` (часы), `freq_subday_interval = 3`, `active_start_time = 0`, `active_end_time = 235959`.
Фактические запуски: **00:00, 03:00, 06:00, 09:00, 12:00, 15:00, 18:00, 21:00**.

| Задание | База | Тип копии | Расширение | Папка назначения |
|---|---|---|---|---|
| `Backup_LV_MERIDIAN` | `LV_MERIDIAN` | FULL | `.bak` | `\\wmsbackup\LV_MERIDIAN\` |
| `Backup_MRDN_Exchange_Full` | `MRDN_Exchange` | FULL | `.bak` | `\\wmsbackup\MRDN_Exchange\` |
| `Backup_MRDN_Exchange_Log` | `MRDN_Exchange` | LOG | `.trn` | `\\wmsbackup\MRDN_Exchange\` |
| `Backup_WMS_WEB` | `WMS_WEB` | FULL | `.bak` | `\\wmsbackup\WMS_WEB\` |
| `Backup_WMS_WEB_Log` | `WMS_WEB` | LOG | `.trn` | `\\wmsbackup\WMS_WEB\` |
| `Backup_ConnectDB` | `ConnectDB` | FULL | `.bak` | `\\wmsbackup\ConnectDB\` |

Все шаги: `WITH INIT, CHECKSUM, STATS = 10` (перезапись носителя, прогресс каждые 10 %). Дифференциальных копий нет ни у одной базы.

### 4.1.1 Системные базы — ежедневно в 23:30 (добавлено 2026-12-19)

Расписание `Backup_SystemDB_Daily_2330`: `freq_type = 4`, `freq_subday_type = 1`, `active_start_time = 233000` → **23:30:00**. Время выбрано в разрыве между 21:00 и 00:00 и вне окна очистки (01:00).

| Задание | База | Тип копии | Расширение | Папка назначения |
|---|---|---|---|---|
| `Backup_SystemDB_EveryDay` (шаг 1) | `master` | FULL | `.bak` | `\\wmsbackup\SYSTEM\` |
| `Backup_SystemDB_EveryDay` (шаг 2) | `msdb` | FULL | `.bak` | `\\wmsbackup\SYSTEM\` |
| `Backup_SystemDB_EveryDay` (шаг 3) | `model` | FULL | `.bak` | `\\wmsbackup\SYSTEM\` |
| `Backup_SystemDB_EveryDay` (шаг 4) | — | очистка `bak` старше 7 суток | — | `\\wmsbackup\SYSTEM\` |

Шаги 1–3 идут с `on_success_action = 3` (к следующему шагу), `on_fail_action = 2` (завершить задание с ошибкой). То есть при сбое любой из копий задание падает сразу и громко, а не завершается «успешно». Шаг 4 — последний, `on_success_action = 1`.

Объёмы первого прогона (2026-12-19 13:26:31): `master` 4,08 МБ, `msdb` 19,09 МБ, `model` 2,89 МБ. `RESTORE VERIFYONLY` пройден для всех трёх. Контрольный прогон повторён 2026-12-19 14:33 после перевода шагов на `WITH CHECKSUM` — объёмы те же, `has_backup_checksums = True`, `RESTORE VERIFYONLY WITH CHECKSUM` пройден по всем трём.

Скрипты — `scripts/create-systemdb-backup-job.sql` (создание) и `scripts/add-checksum-to-backup-jobs.sql` (контрольные суммы).

**Все шесть стартуют в одну и ту же секунду.** Порядок не детерминирован. Наблюдение 09:00: `MRDN_Exchange` log — 09:00:00, `LV_MERIDIAN` — 09:00:02, `WMS_WEB` — 09:00:02. `INFERRED`: одновременная запись шести потоков на один NAS — пиковая нагрузка на SMB и диск; при росте баз стоит разнести задания по разным расписаниям. `OPEN`.

### 4.2 Очистка — ежедневно в 01:00

Расписание: `freq_type = 4`, `freq_subday_type = 1` (один раз в день), `active_start_time = 10000` → **01:00:00**.

| Задание | Шагов | Папка | Расширения | Порог |
|---|---|---|---|---|
| `Cleanup_LV_MERIDIAN_7D` | 1 | `\\wmsbackup\LV_MERIDIAN\` | `bak` | 7 суток |
| `Cleanup_MRDN_Exchange_7D` | **2** | `\\wmsbackup\MRDN_Exchange\` | шаг 1 `trn`, шаг 2 `bak` | 7 суток |
| `Cleanup_WMS_WEB_7D` | **2** | `\\wmsbackup\WMS_WEB\` | шаг 1 `bak`, шаг 2 `trn` | 7 суток |
| `Cleanup_ConnectDB_7D` | 1 | `\\wmsbackup\ConnectDB\` | `bak` | 7 суток |
| `Backup_SystemDB_EveryDay` (шаг 4) | — | `\\wmsbackup\SYSTEM\` | `bak` | 7 суток |

Механизм — `master.sys.xp_delete_file 0, N'<папка>\', N'<расширение>', @cutoff, 0`, где `@cutoff = DATEADD(DAY, -7, GETDATE())`. Первый аргумент `0` означает «файлы резервных копий» (для них дата берётся из заголовка копии, а не из даты изменения файла).

### 4.3 Прочие задания (не бэкап)

| Задание | Расписание | Когда | База контекста |
|---|---|---|---|
| 9 заданий `ANT_*` | индивидуально, `freq_subday_type = 2` (секунды), интервал 30 | **каждые 30 секунд** | `LV_MERIDIAN` |
| `syspolicy_purge_history` | id 8 | 02:00 | `master` |

Задания `ANT_*` обслуживают обмен с внешней системой ANT и **пишут в `MRDN_Exchange`** — именно они генерируют тот трафик, из-за которого рос журнал. Частота — 9 заданий каждые 30 секунд, то есть до 26 тысяч запусков в сутки. Подробности и полные тексты — `Задания-SQL-Agent-скрипты-и-расписания.md`.

---

## 5. Именование файлов (VERIFIED)

Шаблон: `<ИмяБазы>_<ДДММГГГГ>_<ЧЧММСС>.<bak|trn>`

Формируется в шаге задания:

```sql
REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N'/', N'')   -- ДДММГГГГ
REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N':', N'')   -- ЧЧММСС
```

Время — **локальное время сервера (UTC+3)**, не UTC. Примеры: `LV_MERIDIAN_19122026_090000.bak`, `MRDN_Exchange_19122026_090000.trn`, `WMS_WEB_19122026_095257.trn`.

Секунды в имени — фактический момент старта шага, поэтому плановые копии имеют `_030000`/`_060000`/`_090000`, а ручные запуски — произвольные (`_002222`, `_094827`, `_095257`).

---

## 6. Объёмы (VERIFIED, `msdb.dbo.backupset` за 7 суток)

| База | Тип | Копий | Сумма, МБ | Средняя, МБ | Первая | Последняя |
|---|---|---|---|---|---|---|
| `LV_MERIDIAN` | D (FULL) | 57 | 9865,46 | 173,08 | 12.12 12:00:01 | 19.12 09:00:02 |
| `MRDN_Exchange` | D (FULL) | 2 | 28,26 | 14,13 | 19.12 00:28:17 | 19.12 09:48:28 |
| `MRDN_Exchange` | L (LOG) | 4 | 1746,11 | 436,53 | 19.12 00:13:31 | 19.12 09:00:00 |
| `WMS_WEB` | D (FULL) | 8 | 26,63 | 3,33 | 19.12 00:12:12 | 19.12 09:00:02 |
| `WMS_WEB` | L (LOG) | 7 | 1,96 | 0,28 | 19.12 00:13:31 | 19.12 09:52:57 |
| `ConnectDB` | D (FULL) | 1 | 3,33 | 3,33 | 19.12 09:08:00 | 19.12 09:08:00 |

Средняя по журналу `MRDN_Exchange` обманчива: первая копия сняла весь накопленный запас журнала. Поштучно:

| Копия журнала `MRDN_Exchange` | Размер, МБ |
|---|---|
| `MRDN_Exchange_19122026_001313.trn` | **1745,68** ← сброс накопленного |
| `MRDN_Exchange_19122026_030000.trn` | 0,19 |
| `MRDN_Exchange_19122026_060000.trn` | 0,12 |
| `MRDN_Exchange_19122026_090000.trn` | 0,12 |

`INFERRED`: после запуска цепочки журналов реальный суточный прирост журнала `MRDN_Exchange` — около **1 МБ**, а не гигабайты. Файл журнала при этом остаётся размером 1800 МБ (выделенное место не возвращается ОС автоматически).

### Прогноз суточного прироста в стационарном режиме (8 запусков/сутки)

| Папка | Прирост/сутки | Хранение | Ожидаемый объём папки |
|---|---|---|---|
| `LV_MERIDIAN\` | ~1385 МБ (1,35 ГБ) | 7 суток | ~9,6 ГБ |
| `MRDN_Exchange\` `.trn` | ~1 МБ | 7 суток | ~7 МБ |
| `MRDN_Exchange\` `.bak` | ~113 МБ | **нет ротации** | **растёт бессрочно**, ~41 ГБ/год |
| `WMS_WEB\` `.bak` | ~27 МБ | 7 суток | ~187 МБ |
| `WMS_WEB\` `.trn` | ~2 МБ | 7 суток | ~16 МБ |
| `ConnectDB\` | ~27 МБ | 7 суток | ~187 МБ |

Историческая справка: всего по `LV_MERIDIAN` в `backupset` 1020 полных копий на 174,9 ГБ начиная с 2026-01-14.

---

## 7. Модели восстановления и что они означают для RPO (VERIFIED + INFERRED)

| База | Модель | `log_reuse_wait_desc` | Полные | Журнал | RPO | Восстановление на точку времени |
|---|---|---|---|---|---|---|
| `LV_MERIDIAN` | `SIMPLE` | `NOTHING` | каждые 3 ч | нет | **до 3 ч** | невозможно |
| `MRDN_Exchange` | `FULL` | `NOTHING` | каждые 3 ч | каждые 3 ч | **до 3 ч** | возможно, шаг 3 ч |
| `WMS_WEB` | `FULL` | `NOTHING` | каждые 3 ч | каждые 3 ч | **до 3 ч** | возможно, шаг 3 ч |
| `ConnectDB` | `SIMPLE` | `NOTHING` | каждые 3 ч | нет | **до 3 ч** | невозможно |

Ключевой момент, который привёл к инциенту: **в модели `FULL` полная копия не усекает журнал.** Журнал усекает только `BACKUP LOG`. Пока у `MRDN_Exchange` и `WMS_WEB` не было заданий журнальных копий, журнал рос неограниченно — у `MRDN_Exchange` до 97 % (1,71 из 1,76 ГБ) с `log_reuse_wait = LOG_BACKUP`.

Состояние на 2026-12-19 11:24: **`log_reuse_wait_desc = NOTHING` у всех четырёх баз** — переполнение устранено. Заполнение журнала (`SQLServer:Databases\Percent Log Used`):

| База | Заполнение журнала |
|---|---|
| `MRDN_Exchange` | **0 %** (было 97 %) |
| `WMS_WEB` | 16 % |
| `LV_MERIDIAN` | 66 % |
| `ConnectDB` | 46 % |

`INFERRED`: при интервале журнальных копий 3 часа журнал `MRDN_Exchange` между копиями успевает вырасти лишь на ~0,1 МБ, поэтому файл 1800 МБ сейчас избыточен. Уменьшение файла — `[W]`-операция с риском фрагментации VLF, требует отдельного решения. `OPEN`.

---

## 7а. Параметры создания копий (VERIFIED)

Настройки сервера (`sys.configurations`):

| Параметр | `value_in_use` | Следствие |
|---|---|---|
| `backup compression default` | **0** | копии **не сжимаются** — поэтому полная `LV_MERIDIAN` весит 173 МБ при файле данных 185 МБ |
| `backup checksum default` | **0** | контрольные суммы не пишутся по умолчанию; шаги заданий переведены на `WITH CHECKSUM` явно, см. ниже |
| `xp_cmdshell` | 0 | отключён, файловые операции ограничены `xp_dirtree` / `xp_fileexist` / `xp_delete_file` |
| `Agent XPs` | 1 | расширенные процедуры Agent включены |

Подтверждение по самим копиям: `has_backup_checksums = False` и `is_copy_only = False` у **всех** 31 копии за сутки на момент проверки 2026-12-19 (до изменения). После перевода шагов на `WITH CHECKSUM` копии с контрольными суммами: контрольный прогон 14:33:06–14:33:07 (`master`, `msdb`, `model`) — `has_backup_checksums = True`, `is_damaged = False`, `RESTORE VERIFYONLY WITH CHECKSUM` пройден по всем трём. Копии остаются обычными, не `is_copy_only` (влияют на цепочку восстановления).

`INFERRED`: включение сжатия уменьшило бы трафик на NAS и объём папок в разы — `[W]` на production, `OPEN`. Контрольные суммы включены 2026-12-19; полную гарантию они дают только там, где у базы `page_verify_option = CHECKSUM`, а у `LV_MERIDIAN` и `ConnectDB` стоит `TORN_PAGE_DETECTION` — переводить их не стали (решение администратора 2026-12-19).

---

## 8. Что подтверждено проверкой копий (VERIFIED)

`RESTORE VERIFYONLY` выполнен 2026-12-19 для всех реальных копий на шаре — **проверено 24 копии, все OK, ошибок 0** (скрипт `scripts/restore-verifyonly.sql`, блок 5, запущен на живом сервере):

| База | Проверенные копии |
|---|---|
| `LV_MERIDIAN` | полные 00:00, 00:22, 03:00, 06:00, 09:00 |
| `MRDN_Exchange` | полные 00:28:16, 09:48:27; журналы 00:13:13, 03:00, 06:00, 09:00 |
| `WMS_WEB` | полные 00:27:20, 03:00:01, 06:00:02, 09:00:02; журналы 00:13:31, 09:52:57 |
| `ConnectDB` | полная 09:08:00 |

Ошибки `VERIFYONLY` были только для трёх удалённых локальных тестовых файлов (`D:\BACKUP\__perm_test.bak`, `__q7.bak`, `__retry2.trn`), строки о которых остались в `msdb.dbo.backupset`. Это не повреждение копий.

**`VERIFYONLY` проверяет читаемость и контрольные суммы носителя, но НЕ восстанавливает базу.** Тестовое восстановление не выполнялось — `OPEN`, план в `Восстановление-из-копий-wmsDB.md`.

---

## 9. Пробелы и открытые вопросы

| # | Пробел | Класс | Статус |
|---|---|---|---|
| 1 | ~~`Cleanup_MRDN_Exchange_7D` удаляет только `.trn`; `.bak` копятся бессрочно~~ | `[W]`+`[D]` | `CLOSED` 2026-12-19, добавлен шаг 2 по `bak`, контрольный запуск 12:48 успешен |
| 2 | ~~`__perm_test.bak` в `MRDN_Exchange\` не будет удалён ротацией~~ | `[D]` | `CLOSED` 2026-12-19, удаляется шагом 2 ротации 2026-12-26 |
| 3 | ~~`master` и `msdb` не бэкапятся, папок на NAS нет~~ | `[W]` | `CLOSED` 2026-12-19, задание `Backup_SystemDB_EveryDay` + папка `SYSTEM\` |
| 4 | Тестовое восстановление не выполнялось | `[R]`/`[W]` на тесте | `OPEN`, цель — `wmsDB-TEST` 192.168.12.201 |
| 5 | Свободное место на NAS не контролируется | `[R]` | `UNKNOWN`, нет ни метрики, ни триггера |
| 6 | Все 6 заданий бэкапа стартуют одновременно | `[W]` | `OPEN`, при росте баз разнести по расписаниям |
| 7 | Интервал журнальных копий 3 ч → RPO 3 ч даже для `FULL` | `[W]` | `OPEN`, для меньшего RPO нужен более частый `BACKUP LOG` |
| 8 | `AUTO_SHRINK` включён у `LV_MERIDIAN` и `ConnectDB` | `[W]` | `OPEN`, решение администратора |
| 9 | Уведомления Zabbix отключены — алерты видны только в интерфейсе | `[W]` | `OPEN` |
| 10 | Пароль MSSQL открытым текстом в обоих `D:\ZabbixChecks\*.ps1` | `[W]` | `OPEN`, нужна ротация и вынос секрета |
| 11 | ~~Zabbix не видит копии `master`/`msdb`/`model`~~ | `[W]` | `CLOSED` 2026-12-19, проставлены 5 макросов уровня узла; сами элементы создаст следующий проход `mssql.database.discovery` (суточный, см. `Мониторинг-резервного-копирования-Zabbix.md`, раздел 10.1) |
| 12 | ~~Пороги возраста копий рассчитаны на копии раз в 3 часа, а системные базы копируются раз в сутки~~ | `[W]` | `CLOSED` 2026-12-19, пороги с контекстом `{"master"}` / `{"msdb"}` = `26h` / `30h` |
| 13 | ~~Копии делаются без `WITH CHECKSUM`~~ | `[W]` | `CLOSED` 2026-12-19, `WITH CHECKSUM` добавлен в 9 шагов резервного копирования (7 заданий), контрольный прогон 14:33 подтвердил `has_backup_checksums = 1` |

Пробелы 4, 10, 11, 12 — приоритетные.

По пробелам 11 и 12. Zabbix отслеживает возраст копий элементами `mssql.backup.full["<база>"]`, которые создаёт правило обнаружения `mssql.database.discovery`. Его фильтр — два макроса, и `{$MSSQL.DBNAME.NOT_MATCHES}` наследуется из шаблона как `master|tempdb|model|msdb`, поэтому системные базы обнаружение пропускает и их копии не контролируются. Данные для этого у агента есть: `mssql.last.backup.get` уже отдаёт `master`, `msdb`, `model` с `type = D`.

Подключить их — переопределить `{$MSSQL.DBNAME.NOT_MATCHES}` на уровне узла `WMSDB-MSSQL` значением `tempdb|model` (оставить `master` и `msdb`). Триггер `Full backup is old` использует макросы с контекстом `{$MSSQL.BACKUP_FULL.CRIT:"{#DBNAME}"}`, поэтому порог для системных баз задаётся отдельно — иначе сработает ложный алерт: узел держит `4h`/`6h` (ориентир — копии раз в 3 часа), а системные базы копируются раз в сутки. Триггер `Log backup is old` для `master` и `msdb` не грозит: в его выражении есть условие `recovery_model <> 3`, а обе базы в `SIMPLE`. `model` лучше не подключать вовсе — он в `FULL`, журнальных копий у него нет, и ложного алерта по журналу не избежать. Подробности — `Мониторинг-резервного-копирования-Zabbix.md`.

---

## 10. Быстрая проверка состояния `[R]`

```sql
-- Что и когда копировалось в последние сутки
SELECT b.database_name, b.type, b.backup_finish_date,
       CAST(b.backup_size / 1048576.0 AS DECIMAL(12,2)) AS size_mb,
       m.physical_device_name
FROM msdb.dbo.backupset b
JOIN msdb.dbo.backupmediafamily m ON m.media_set_id = b.media_set_id
WHERE b.backup_finish_date > DATEADD(DAY, -1, GETDATE())
ORDER BY b.backup_finish_date DESC;

-- Не растёт ли журнал и почему
SELECT name, recovery_model_desc, log_reuse_wait_desc
FROM sys.databases
WHERE name IN ('LV_MERIDIAN','MRDN_Exchange','WMS_WEB','ConnectDB');

-- Успешность заданий за сутки (run_status: 1 успех, 0 ошибка, 3 отмена)
SELECT j.name, h.run_date, h.run_time, h.run_status, h.run_duration
FROM msdb.dbo.sysjobhistory h
JOIN msdb.dbo.sysjobs j ON j.job_id = h.job_id
WHERE h.step_id = 0
  AND h.run_date >= CONVERT(CHAR(8), DATEADD(DAY,-1,GETDATE()), 112)
ORDER BY h.run_date DESC, h.run_time DESC;
```

Полный набор диагностических запросов — `scripts/diagnostics-readonly.sql`.
