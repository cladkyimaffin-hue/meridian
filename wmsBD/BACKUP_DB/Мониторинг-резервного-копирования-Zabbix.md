---
document_id: "WMSBD-BACKUP-MONITORING-2026-004"
title: "Мониторинг резервного копирования wmsDB в Zabbix"
document_type: "reference"
status: "completed"
priority: "high"
date_created: 2026-12-19
date_modified: 2026-12-19
next_review: 2027-01-19
author: "Qoder"
category: "BACKUP_DB"
tags: [Monitoring, Zabbix, MS-SQL, Backup, Alerting, Configuration, Security]
ai_summary: "Как Zabbix контролирует бэкапы wmsDB: узел WMSDB-MSSQL (hostid 10703) с интерфейсом 127.0.0.1:10050 и плагином MSSQL на самом сервере Zabbix, мастер-элементы mssql.last.backup.get и mssql.job.status.get, 21 макрос узла с порогами 4h/6h, элементы возраста копий по четырём базам, LLD заданий и ловушка макроса {$MSSQL.JOB.NOT_MATCHES}=.*, четыре UserParameter на агенте wmsDB и оба PowerShell-скрипта с плейсхолдерами вместо паролей."
dont_repeat:
  - "problem.r_clock = 0 означает АКТИВНАЯ проблема, а не IS NULL; время начала — в problem.clock"
  - "В Zabbix 7.0 runtime-данные в item_rtdata (state, error), в items нет lastvalue/lastclock/state"
  - "Таблица макросов узла — hostmacro, не usermacro; таблица функций — functions (множественное число)"
  - "items.flags: 0 обычный, 1 правило LLD, 2 прототип, 4 обнаруженный"
  - "Плагин MSSQL стоит на wmswifi (сервер Zabbix), а не на wmsDB — интерфейс узла 127.0.0.1:10050 указывает на локальный агент"
  - "freq_subday_type = 2 в sysschedules — это СЕКУНДЫ, не минуты"
  - "Зависимое LLD создаёт элементы после обработки мастер-значения, поэтому новые элементы получают данные только со следующего опроса"
related_files:
  - "WMSBD-BACKUP-OVERVIEW-2026-001"
  - "WMSBD-BACKUP-JOBS-2026-002"
  - "ZABBIX-MSSQL-SETUP-2026-001"
  - "ZABBIX-MSSQL-WMSDB-OPEN-2026-001"
  - "MONITORING-MSSQL-GAPS-WMSDB-2026-002"
schema_version: "1.1"
environment: "production"
target_system: "Zabbix 7.0.27 + MSSQL 2019 (WMSDB)"
hostname: "wmswifi"
keywords: [Zabbix, MSSQL by Zabbix agent 2, mssql.last.backup.get, mssql.job.status.get, hostmacro, BACKUP_FULL.WARN, BACKUP_LOG.USED, JOB.NOT_MATCHES, UserParameter, zabbix_monitor, LLD]
confidentiality: "internal"
last_verified: 2026-12-19
---

# Мониторинг резервного копирования wmsDB в Zabbix

Снято с живой системы **2026-12-19, 08:22–08:35 UTC (11:22–11:35 локально на wmsDB)**.

Пометки: `VERIFIED` — проверено запросом к БД Zabbix или к MSSQL · `INFERRED` — вывод · `OPEN` — не решено.

---

## 1. Архитектура: где что стоит (VERIFIED)

Ключевой момент, который легко понять неправильно: **плагин MSSQL стоит на сервере Zabbix, а не на wmsDB.**

```text
wmsDB = 192.168.12.153 (Windows Server 2022)
  └─ Zabbix Agent 2, служба Running/Automatic
     конфиг C:\Program Files\Zabbix Agent 2\zabbix_agent2.conf
       Server=192.168.12.154
       ServerActive=192.168.12.154
       Hostname=WMSDB
     4 собственных UserParameter (см. раздел 6)
     в plugins.d\ только штатные conf: ceph, docker, memcached, modbus,
       mqtt, mysql, oracle, redis, smart — MSSQL-плагина НЕТ
     узел Zabbix «WMSDB» — шаблон «Windows by Zabbix agent» (ОС, диски, службы)

wmswifi = 192.168.12.154 (Ubuntu) — ЭТО И ЕСТЬ сервер Zabbix
  ├─ zabbix-server 7.0.27 (zabbix-server-pgsql) + PostgreSQL
  ├─ фронтенд PHP/Apache, порт 8090
  └─ zabbix-agent2 7.0.27, Server=127.0.0.1, порт 10050
     └─ zabbix-agent2-plugin-mssql 1:7.0.32-2+ubuntu24.04
        /usr/sbin/zabbix-agent2-plugin/zabbix-agent2-plugin-mssql
        конфиг /etc/zabbix/zabbix_agent2.d/plugins.d/mssql.conf:
          Plugins.MSSQL.System.Path=/usr/sbin/zabbix-agent2-plugin/zabbix-agent2-plugin-mssql

Узел Zabbix «WMSDB-MSSQL» (hostid 10703, группа Databases, groupid 20)
  интерфейс 127.0.0.1:10050, useip=1  →  агент НА ЭТОМ ЖЕ сервере (wmswifi)
  шаблон «MSSQL by Zabbix agent 2» (templateid 10609)
  плагин ходит НАРУЖУ: sqlserver://192.168.12.153:1433 под zabbix_monitor
```

То есть цепочка такая: сервер Zabbix опрашивает **свой локальный** агент2 → агент2 вызывает плагин MSSQL → плагин подключается **по сети к wmsDB:1433** → забирает данные из `msdb` и `sys.dm_*`.

`INFERRED`: поэтому права `zabbix_monitor` на wmsDB определяют, что вообще видно в мониторинге, а на wmsDB агент2 для MSSQL-метрик не используется.

---

## 2. Состояние узла `WMSDB-MSSQL` (VERIFIED, 2026-12-19 08:35 UTC)

| Показатель | Значение |
|---|---|
| hostid | 10703 |
| Статус узла | 0 (включён) |
| Элементов всего (flags 0 и 4) | 322 |
| Из них обнаруженных (flags 4) | 232 |
| Включённых элементов | 387 (с прототипами и правилами) |
| **Неподдерживаемых (`item_rtdata.state <> 0`)** | **0** |
| Триггеров | 149 |
| Макросов узла | 21 |
| Правил LLD | 9 |
| Активных проблем | 3 (все — предупреждения о производительности, не о бэкапах) |

Шаблон `MSSQL by Zabbix agent 2` (10609): 90 элементов, 67 триггеров, 41 макрос.

### Девять правил LLD

| itemid | Правило | Ключ |
|---|---|---|
| 51810 | Availability group discovery | `mssql.availability.group.discovery` |
| 51811 | Database discovery | `mssql.database.discovery` |
| **51812** | **Job discovery** | `mssql.job.discovery` |
| 51813 | Local database discovery | `mssql.local.db.discovery` |
| 51814 | Mirroring discovery | `mssql.mirroring.discovery` |
| 51815 | Non-local database discovery | `mssql.non.local.db.discovery` |
| 51816 | Quorum discovery | `mssql.quorum.discovery` |
| 51817 | Quorum members discovery | `mssql.quorum.member.discovery` |
| 51818 | Replication discovery | `mssql.replica.discovery` |

---

## 3. Мастер-элементы: откуда берутся данные о бэкапах (VERIFIED)

| itemid | Имя | Ключ | Тип | Интервал | history |
|---|---|---|---|---|---|
| **51725** | Get last backup | `mssql.last.backup.get["{$MSSQL.URI}","{$MSSQL.USER}","{$MSSQL.PASSWORD}"]` | 0 (агент) | **10m** | **0** |
| **51724** | Get job status | `mssql.job.status.get[…]` | 0 (агент) | **10m** | **0** |
| 51731 | Get performance counters | `mssql.perfcounter.get[…]` | 0 (агент) | `0;m0-59` | 0 |
| 51812 | Job discovery | `mssql.job.discovery` | **18 (зависимый)**, master = 51724 | 0 | 31d |

`history = 0` у мастер-элементов означает, что сырой JSON не хранится — хранятся только производные элементы. Поэтому «последнее значение» мастер-элемента в интерфейсе посмотреть нельзя, нужно смотреть дочерние.

**Период опроса бэкапов — 10 минут.** Это значит, что алерт о просроченной копии появляется с задержкой до 10 минут после превышения порога.

### Эффект зависимого LLD

Правило `mssql.job.discovery` — зависимый элемент от `mssql.job.status.get`. LLD создаёт элементы **после** обработки мастер-значения, поэтому только что созданные элементы пропускают этот опрос и получают первое значение лишь со **следующего** опроса мастера (через 10 минут). Наблюдение 2026-12-19: элементы созданы в 06:42:04 UTC, первые значения — в 06:52:04 UTC.

---

## 4. Элементы по бэкапам (VERIFIED)

Обнаружены LLD по базам (`mssql.database.discovery`). На каждую из четырёх баз — по 7 элементов. Имена в интерфейсе подставлены вместо `{#DBNAME}`.

| Ключ | Что показывает | value_type | history |
|---|---|---|---|
| `mssql.backup.full["<База>"]` | секунд с последней полной копии | 3 (uint) | 31d |
| `mssql.backup.full.duration["<База>"]` | длительность последней полной копии, с | 3 | 31d |
| `mssql.backup.log["<База>"]` | секунд с последней копии журнала | 3 | 31d |
| `mssql.backup.log.duration["<База>"]` | длительность последней копии журнала, с | 3 | 31d |
| `mssql.backup.diff["<База>"]` | секунд с последней дифференциальной копии | 3 | 31d |
| `mssql.backup.diff.duration["<База>"]` | длительность дифференциальной копии, с | 3 | 31d |
| `mssql.backup.recovery_model["<База>"]` | модель восстановления (числовой код) | 3 | 31d |
| `mssql.backup.raw["<База>"]` | сырой JSON (мастер для остальных) | 4 (text) | 0 |

itemid по базам:

| База | full | log | diff | recovery_model | raw |
|---|---|---|---|---|---|
| `LV_MERIDIAN` | 51879 | 51877 | 51881 | 51876 | 51875 |
| `MRDN_Exchange` | 51895 | 51893 | 51897 | 51892 | 51891 |
| `WMS_WEB` | 51903 | 51901 | 51905 | 51900 | 51899 |
| `ConnectDB` | 51887 | 51885 | 51889 | 51884 | 51883 |

Прототипы: 51851 (full), 51853 (log), 51849 (diff), 51854 (recovery_model), 51823 (raw).

Дифференциальных копий на сервере нет, поэтому элементы `diff` всегда показывают «нет данных» — их триггеры погашены макросом `{$MSSQL.BACKUP_DIFF.USED} = 0`.

### Фактические значения на 2026-12-19 08:22:05 UTC (11:22:05 локально)

| Элемент | Возраст, с | Человекочитаемо | Последняя копия (локально) |
|---|---|---|---|
| `mssql.backup.full["LV_MERIDIAN"]` | 8523 | 2 ч 22 мин | 09:00:02 |
| `mssql.backup.full["MRDN_Exchange"]` | 5617 | 1 ч 33 мин | 09:48:28 |
| `mssql.backup.full["WMS_WEB"]` | 8523 | 2 ч 22 мин | 09:00:02 |
| `mssql.backup.full["ConnectDB"]` | 8045 | 2 ч 14 мин | 09:08:00 |
| `mssql.backup.log["MRDN_Exchange"]` | 8525 | 2 ч 22 мин | 09:00:00 |
| `mssql.backup.log["WMS_WEB"]` | 5348 | 1 ч 29 мин | 09:52:57 |

Все значения ниже порога предупреждения 4 ч. **Алертов по возрасту копий нет.**

---

## 5. Макросы узла: все 21 (VERIFIED)

| hostmacroid | Макрос | Значение на узле | Значение в шаблоне | Комментарий |
|---|---|---|---|---|
| 8007 | `{$MSSQL.URI}` | `sqlserver://192.168.12.153:1433` | — | куда ходит плагин |
| 8008 | `{$MSSQL.USER}` | `zabbix_monitor` | — | учётная запись только для чтения |
| 8009 | `{$MSSQL.PASSWORD}` | `<ПАРОЛЬ>` | — | хранится в Zabbix, в репозиторий не пишется |
| 8010 | `{$MSSQL.HOST}` | `192.168.12.153` | — | |
| 8011 | `{$MSSQL.PORT}` | `1433` | — | |
| **8012** | **`{$MSSQL.BACKUP_FULL.WARN}`** | **`4h`** | `9d` | ужесточено под расписание «каждые 3 ч» |
| **8013** | **`{$MSSQL.BACKUP_FULL.CRIT}`** | **`6h`** | `10d` | ужесточено |
| **8014** | **`{$MSSQL.BACKUP_DIFF.USED}`** | **`0`** | `1` | дифференциальных копий нет |
| **8015** | **`{$MSSQL.BACKUP_LOG.USED}`** | **`1`** | `1` | **изменено с `0` на `1` 2026-12-19** |
| 8016 | `{$MSSQL.PAGE_READS.MAX}` | `5000` | — | |
| 8017 | `{$MSSQL.PAGE_WRITES.MAX}` | `5000` | — | |
| 8018 | `{$MSSQL.LOCK_TIMEOUTS.MAX}` | `100` | — | |
| 8019 | `{$MSSQL.PERCENT_COMPILATIONS.MAX}` | `50` | — | |
| 8020 | `{$MSSQL.PERCENT_RECOMPILATIONS.MAX}` | `50` | — | |
| 8021 | `{$MSSQL.JOB_DURATION.WARN}` | `24h` | — | |
| **8022** | **`{$MSSQL.JOB.NOT_MATCHES}`** | **`CHANGE_IF_NEEDED`** | `CHANGE_IF_NEEDED` | **исправлено с `.*` 2026-12-19** |
| 8023 | `{$MSSQL.QUORUM.MEMBER.DISCOVERY.NAME.NOT_MATCHES}` | `.*` | — | кластера нет, обнаружение не нужно |
| 8024 | `{$MSSQL.WORK_FILES.MAX}` | `1000` | — | |
| 8025 | `{$MSSQL.WORK_TABLES.MAX}` | `500` | — | |
| 8026 | `{$MSSQL.LOCK_REQUESTS.MAX}` | `20000` | — | |
| 8027 | `{$MSSQL.LOG_FLUSH_WAITS.MAX}` | `50` | — | |

Пороги журнала (`{$MSSQL.BACKUP_LOG.WARN}` = `4h`, `{$MSSQL.BACKUP_LOG.CRIT}` = `8h`) на узле не переопределены — берутся из шаблона.

### Почему пороги 4h/6h, а не шаблонные 9d/10d

Расписание — каждые 3 часа. Шаблонные 9 суток означали бы, что алерт появится только через 9 дней простоя. Порог 4 ч даёт предупреждение уже после одного пропущенного запуска, 6 ч — критическое после двух.

Оборотная сторона: пока полная копия `MRDN_Exchange` снималась только вручную, эти пороги подняли два алерта («старше 4 ч» и «старше 6 ч», severity 4), которые никто не замечал, потому что уведомления отключены. Исправлено привязкой задания к расписанию.

### Как макросы гасят триггеры

Выражения триггеров содержат условие `USED`:

```text
25792  MSSQL: DB 'LV_MERIDIAN': Full backup is old   (priority 4)
  {36849}>{$MSSQL.BACKUP_FULL.CRIT:"LV_MERIDIAN"} and {$MSSQL.BACKUP_FULL.USED:"LV_MERIDIAN"}=1

25780  MSSQL: DB 'MRDN_Exchange': Log backup is old  (priority 4)
  {36833}>{$MSSQL.BACKUP_LOG.CRIT:"MRDN_Exchange"} and {$MSSQL.BACKUP_LOG.USED:"MRDN_Exchange"}=1
  and {36834}<>3

25784  MSSQL: DB 'LV_MERIDIAN': Diff backup is old   (priority 4)
  {36841}>{$MSSQL.BACKUP_DIFF.CRIT:"LV_MERIDIAN"} and {$MSSQL.BACKUP_DIFF.USED:"LV_MERIDIAN"}=1
```

`{$MSSQL.BACKUP_DIFF.USED} = 0` → все 8 триггеров «Diff backup is old» никогда не срабатывают.
`{$MSSQL.BACKUP_LOG.USED} = 0` (как было до 2026-12-19) → **все триггеры по журналу были выключены**, и именно поэтому переполнение журнала `MRDN_Exchange` не было замечено вовремя.

Условие `{36834}<>3` в триггере журнала отсекает базы в модели `SIMPLE` (код 3), где журнальные копии не нужны.

---

## 6. Что стоит на самом wmsDB: 4 UserParameter (VERIFIED)

Файл `C:\Program Files\Zabbix Agent 2\zabbix_agent2.conf`:

```ini
Server=192.168.12.154
ServerActive=192.168.12.154
Hostname=WMSDB

UserParameter=mssql.db.count,sqlcmd -S localhost -U zabbix_monitor -P <ПАРОЛЬ> -Q "SET NOCOUNT ON; SELECT COUNT(*) FROM sys.databases" -h -1
UserParameter=mssql.connections,sqlcmd -S localhost -U zabbix_monitor -P <ПАРОЛЬ> -Q "SET NOCOUNT ON; SELECT COUNT(*) FROM sys.dm_exec_sessions" -h -1
UserParameter=lvmeridian.backup.minutes_ago,C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -NoProfile -ExecutionPolicy Bypass -File "d:\ZabbixChecks\backup_minutes_ago.ps1"
UserParameter=lvmeridian.backup.last_run_status,C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -NoProfile -ExecutionPolicy Bypass -File "d:\ZabbixChecks\backup_last_run_status.ps1"
```

| Ключ | Что возвращает | Покрывает |
|---|---|---|
| `mssql.db.count` | число баз в `sys.databases` | весь экземпляр |
| `mssql.connections` | число сессий в `sys.dm_exec_sessions` | весь экземпляр |
| `lvmeridian.backup.minutes_ago` | минут с последней полной копии | **только `LV_MERIDIAN`** |
| `lvmeridian.backup.last_run_status` | `run_status` последнего запуска задания | **только `Backup_LV_MERIDIAN`** |

`<ПАРОЛЬ>` в первых двух — пароль учётной записи `zabbix_monitor`; в скриптах — пароль `adm`. **Значения в репозиторий не записываются**, хранятся на сервере и в приватном репозитории `meridian-secrets`.

Эти проверки **дополняют** плагин на wmswifi, а не заменяют его. Они исторически появились раньше (17.08.2026) и покрывают только `LV_MERIDIAN`. Остальные три базы они не видят — их закрывает плагин.

В папке агента также лежат `zabbix_agent2.conf.bak_20260817`, `zabbix_get.exe`, `zabbix_sender.exe`.

### 6.1 `D:\ZabbixChecks\backup_minutes_ago.ps1` (588 байт, 17.08.2026 08:26:50)

Возвращает минуты с последней успешной полной копии `LV_MERIDIAN`; `-1`, если копий нет.

```powershell
$connStr = 'Server=WMSDB;Database=master;User Id=adm;Password=<ПАРОЛЬ>;'
$q = @'
SELECT ISNULL(DATEDIFF(MINUTE, MAX(backup_finish_date), GETDATE()), -1)
FROM msdb.dbo.backupset
WHERE database_name = N'LV_MERIDIAN' AND type = N'D';
'@
$cn = New-Object System.Data.SqlClient.SqlConnection $connStr
$cn.Open()
$cmd = $cn.CreateCommand()
$cmd.CommandText = $q
$cmd.CommandTimeout = 15
$val = $cmd.ExecuteScalar()
$cn.Close()
Write-Output ([int]$val)
```

### 6.2 `D:\ZabbixChecks\backup_last_run_status.ps1` (805 байт, 17.08.2026 22:35:48)

Возвращает `run_status` последнего запуска задания `Backup_LV_MERIDIAN`: `1` успех, `0` ошибка, `-1` запусков не было.

```powershell
$connStr = 'Server=WMSDB;Database=master;User Id=adm;Password=<ПАРОЛЬ>;'
$q = @'
SELECT TOP (1) h.run_status
FROM msdb.dbo.sysjobs j
JOIN msdb.dbo.sysjobhistory h ON h.job_id = j.job_id
WHERE j.name = N'Backup_LV_MERIDIAN'
  AND h.step_id = 0
ORDER BY h.run_date DESC, h.run_time DESC;
'@
$cn = New-Object System.Data.SqlClient.SqlConnection $connStr
$cn.Open()
$cmd = $cn.CreateCommand()
$cmd.CommandText = $q
$cmd.CommandTimeout = 15
$val = $cmd.ExecuteScalar()
$cn.Close()
if ($null -eq $val) { Write-Output -1 } else { Write-Output ([int]$val) }
```

`step_id = 0` — это итоговая запись о задании в целом, а не об отдельном шаге.

**Проблема безопасности `[W]`, OPEN:** в обоих скриптах пароль `adm` (учётная запись с правами `sysadmin`) лежит открытым текстом в файле на диске. Нужна ротация и вынос секрета (Windows-аутентификация, DPAPI, gMSA или файл с ограниченными ACL). Исполняемые копии с плейсхолдерами — `scripts/backup_minutes_ago.ps1` и `scripts/backup_last_run_status.ps1`.

---

## 7. LLD заданий: ловушка, из-за которой мониторинг не видел ничего

### Симптом

Правило `mssql.job.discovery` было в состоянии «поддерживается», ошибок нет, но **ни одного элемента по заданиям не создавалось**. Все 20 заданий Agent были невидимы для Zabbix.

### Причина (VERIFIED)

Макрос узла `{$MSSQL.JOB.NOT_MATCHES}` (hostmacroid 8022) был установлен в **`.*`** — регулярное выражение, совпадающее с любым именем. Это макрос **исключения**, поэтому он отсекал все задания без остатка. Ошибки при этом не возникало: правило честно возвращало пустой список.

### Исправление `[W]`, применено 2026-12-19

`usermacro.update` hostmacroid 8022 → `CHANGE_IF_NEEDED` (значение шаблона по умолчанию, то есть «ничего не исключать»).

| Время (UTC) | Событие |
|---|---|
| 06:42:04 | LLD создало **133 элемента и 38 триггеров** |
| 06:52:04 | первые значения: все `runstatus = 1`, кроме `Cleanup_ConnectDB_7D = 5` («никогда не запускалось») |
| 07:02:04 | **20 заданий, 140 элементов, 40 триггеров, 0 неподдерживаемых**; `Cleanup_ConnectDB_7D` теперь `1` |

Откат: вернуть макрос в `.*` — но это снова ослепит мониторинг по заданиям.

### Элементы по заданиям

На каждое задание — `mssql.job.runstatus["<Имя>"]` (value_type 3, history 31d) и `mssql.job.duration`. Прототипы 51825, 51869–51874.

Коды `runstatus`: `0` ошибка, `1` успех, `2` повтор, `3` отмена, `4` в процессе, `5` неизвестно/никогда не запускалось.

Триггеры: «Job '<Имя>': Failed to run» (priority 2, выражение `{…}=0`) и «Job '<Имя>': Job duration is high» (priority 2, порог `{$MSSQL.JOB_DURATION.WARN}` = 24h).

Примеры itemid триггеров: 25821 `Backup_LV_MERIDIAN` Failed to run, 25824 `Backup_MRDN_Exchange_Log`, 25827 `Backup_MRDN_Exchange_Full`, 25834 `Backup_WMS_WEB`, 25857 `Backup_WMS_WEB_Log`, 25823 `Backup_ConnectDB`.

---

## 8. Собственные триггеры узла (VERIFIED)

Помимо шаблонных, на узле есть два собственных:

| triggerid | Имя | priority | Выражение | Статус |
|---|---|---|---|---|
| 25817 | `MSSQL: WMS_WEB - нет данных о Full-бэкапе (бэкапы отсутствуют)` | 4 | `{36874}=1` | включён, значение 0 (OK) |
| 25818 | `MSSQL: сбор метрик не работает (плагин не отдаёт данные)` | 3 | — | включён |

25817 создан, когда у `WMS_WEB` не было ни одной копии: шаблонный триггер «Full backup is old» в такой ситуации не срабатывает никогда, потому что сравнивать не с чем. После создания задания бэкапа триггер перешёл в OK и остаётся как страховка от исчезновения данных.

---

## 9. Активные проблемы на 2026-12-19 08:35 UTC (VERIFIED)

По бэкапам — **ни одной**. Остались три предупреждения о производительности (severity 2):

| eventid | Триггер | Проблема | С какого момента (UTC) |
|---|---|---|---|
| 11994 | 25746 | `MSSQL: Too frequently using pointers` | 2026-12-18 17:57 |
| 12005 | 25738 | `MSSQL: Number of index and table scans exceeds index searches in the last 15m` | 2026-12-18 17:57 |
| 12513 | 25747 | `MSSQL: Too many physical reads occurring` | **2026-12-19 08:31** |

Первые два — известные постоянные предупреждения: 42 736 forwarded records/s и зашитый в шаблон порог 0.001. Макросами не приглушаются. Третье появилось в 08:31 UTC и связано с чтением страниц с диска.

`OPEN`: чинить индексы/фрагментацию или отключить эти триггеры на узле — решение администратора. К резервному копированию отношения не имеют.

**Важно для запросов к БД Zabbix:** `problem.r_clock = 0` означает «проблема активна», а не «время не задано». Время начала лежит в `problem.clock`. Фильтр `WHERE r_clock IS NULL` вернёт ноль строк и скроет все реальные проблемы.

---

## 10. Пробелы мониторинга бэкапов

| # | Пробел | Класс | Статус |
|---|---|---|---|
| 1 | **Уведомления отключены полностью** — алерты видны только в веб-интерфейсе | `[W]` | `OPEN`, нужен канал, получатели, эскалация |
| 2 | **Свободное место на NAS не контролируется** — ни метрики, ни триггера | `[R]`/`[W]` | `OPEN`, `xp_fixeddrives` видит только локальные диски |
| 3 | Пароль `adm` открытым текстом в обоих `.ps1` | `[W]` | `OPEN`, ротация и вынос секрета |
| 4 | `lvmeridian.backup.*` покрывают только `LV_MERIDIAN` | `[W]` | `OPEN`, либо расширить, либо удалить как избыточные (плагин покрывает все базы) |
| 5 | Нет контроля целостности копий по расписанию (`VERIFYONLY` делался вручную) | `[W]` | `OPEN`, можно завести задание Agent |
| 6 | Нет контроля тестового восстановления | `[W]` | `OPEN` |
| 7 | `Backup_LV_MERIDIAN` и `Cleanup_LV_MERIDIAN_7D` не пишут неудачи в журнал Windows (`notify_level_eventlog = 0`) | `[W]` | `OPEN`, Zabbix компенсирует чтением `sysjobhistory` |
| 8 | ~~Ротация `.bak` в `MRDN_Exchange\` отсутствует, мониторинга роста папки нет~~ | `[W]`+`[D]` | `CLOSED` 2026-12-19, шаг 2 ротации добавлен; мониторинга роста папки по-прежнему нет |
| 9 | **Копии `master`/`msdb`/`model` не мониторятся** | `[W]` | `CLOSED` 2026-12-19, макросы проставлены (см. ниже) |

Пробел 1 — самый существенный: именно из-за него два алерта по полной копии `MRDN_Exchange` горели незамеченными с 01:32 и 03:32 UTC.

### 10.1 Почему Zabbix не видел системные базы (VERIFIED 2026-12-19, исправлено)

С 2026-12-19 13:26 системные базы копируются заданием `Backup_SystemDB_EveryDay`, но Zabbix этого не заметит. Разобрано по цепочке:

1. Возраст копии даёт элемент `mssql.backup.full["<база>"]`. Он зависимый: берёт значение из `mssql.backup.raw["<база>"]`, а тот — из мастер-элемента `mssql.last.backup.get["{$MSSQL.URI}",…]`.
2. Проверка через `zabbix_get` показала: `mssql.last.backup.get` **уже отдаёт** `master`, `msdb`, `model` с `type = "D"` и `time_since_last_backup` — данных нет только у обнаружения.
3. Прототип `mssql.backup.raw["{#DBNAME}"]` создаёт правило обнаружения `mssql.database.discovery`, и у него стоит фильтр на два макроса: `{#DBNAME}` должен совпасть с `{$MSSQL.DBNAME.MATCHES}` и не совпасть с `{$MSSQL.DBNAME.NOT_MATCHES}` (evaltype `AND`).
4. Оба макроса на узле `WMSDB-MSSQL` не переопределены, значит действуют значения из шаблона: `{$MSSQL.DBNAME.MATCHES}` = `.*`, `{$MSSQL.DBNAME.NOT_MATCHES}` = `master|tempdb|model|msdb`.

Итого обнаружение намеренно пропускает системные базы — шаблон считает их мусором для мониторинга приложения.

**Что сделано `[W]` 2026-12-19.** На уровне узла `WMSDB-MSSQL` через JSON-RPC (`usermacro.create`) проставлены макросы:

| Макрос | Значение | hostmacroid | Зачем |
|---|---|---|---|
| `{$MSSQL.DBNAME.NOT_MATCHES}` | `tempdb\|model` | 8028 | пропускать `tempdb` и `model`, но пропустить `master` и `msdb` |
| `{$MSSQL.BACKUP_FULL.WARN:"master"}` | `26h` | 8029 | узел держит `4h`, а копия системной базы — раз в сутки |
| `{$MSSQL.BACKUP_FULL.CRIT:"master"}` | `30h` | 8030 | то же |
| `{$MSSQL.BACKUP_FULL.WARN:"msdb"}` | `26h` | 8031 | то же |
| `{$MSSQL.BACKUP_FULL.CRIT:"msdb"}` | `30h` | 8032 | то же |

Изменения **не отражены** в файле `zabbix/config-export/WMSDB-MSSQL.yaml` — там снимок на момент выгрузки; перечень расхождений записан в `zabbix/config-export/README.md`.

Контекст `:"master"` работает, потому что триггер-прототип использует макросы с контекстом: `last(/…/mssql.backup.full["{#DBNAME}"])>{$MSSQL.BACKUP_FULL.CRIT:"{#DBNAME}"} and {$MSSQL.BACKUP_FULL.USED:"{#DBNAME}"}=1`.

`model` намеренно не подключаем: он в модели восстановления `FULL`, журнальных копий у него нет, а триггер `Log backup is old` для таких баз создавался бы и горел бы постоянно. `master` и `msdb` в `SIMPLE` — их этот триггер не трогает двумя способами сразу: и переопределение LLD «Log backup» (`{#RECOVERY_MODEL} = 3` → `NO_DISCOVER`), и условие в самом выражении `… and last(… mssql.backup.recovery_model["{#DBNAME}"])<>3`.

**На что влияет.** Появятся элементы `mssql.backup.full["master"]`, `mssql.backup.full["msdb"]` и связанные триггеры. Это добавляет мониторинг, ничего не ломает. Риск — ложные алерты, если пороги с контекстом не задать или задать меньше 24 часов.

**Когда появятся элементы.** Макросы действуют сразу, а вот элементы создаёт следующий проход `mssql.database.discovery`, и он отложен. У правила, как и у всех девяти LLD-правил узла, стоит предобработка `DISCARD_UNCHANGED_HEARTBEAT 1d`: значение передаётся дальше, только если оно изменилось либо прошли сутки с последнего пропуска. Состав баз у `mssql.db.get` стабилен (проверено двумя подряд опросами — хэши совпали), поэтому срабатывают только суточные проходы. Последний проход обнаружения баз — около `2026-12-18 17:57 UTC`; следующий ожидается в те же часы `2026-12-19`, то есть не позже чем через сутки.

Для сравнения: задание `Backup_SystemDB_EveryDay` обнаружение подхватило за 16 минут (элементы `mssql.job.*` впервые получили данные в `2026-12-19 10:42 UTC`) — там значение мастер-элемента `mssql.job.status.get` меняется при каждом появлении задания, и правило проходит сразу.

**Как проверить, что мониторинг поднялся** `[R]`:

```sql
-- должны появиться строки по master и msdb (model появиться не должен)
SELECT itemid, key_, flags FROM items
WHERE hostid = 10703 AND key_ ~ '^mssql\.backup\.(raw|full)\["(master|msdb|model)"\]'
ORDER BY key_;
```

`flags = 4` означает «создано обнаружением». Появятся 6 элементов: `mssql.backup.raw` и `mssql.backup.full` для `master` и для `msdb`, плюс триггеры `Full backup is old` с порогами `26h`/`30h`. Пустой результат — обнаружение ещё не дошло, проверить позже.

---

## 11. Быстрые проверки `[R]`

Состояние элементов и проблем (PostgreSQL на wmswifi, `sudo -n -u postgres psql -d zabbix`):

```sql
-- Активные проблемы узла WMSDB-MSSQL
SELECT p.eventid, p.name, p.severity,
       to_char(to_timestamp(p.clock), 'YYYY-MM-DD HH24:MI') AS started_utc
FROM problem p
WHERE p.r_clock = 0
  AND p.objectid IN (
    SELECT t.triggerid FROM triggers t
    JOIN functions f ON f.triggerid = t.triggerid
    JOIN items i ON i.itemid = f.itemid
    WHERE i.hostid = 10703);

-- Возраст копий: последние значения
SELECT i.key_, h.value, to_char(to_timestamp(h.clock), 'MM-DD HH24:MI:SS') AS at_utc
FROM items i
JOIN history_uint h ON h.itemid = i.itemid
WHERE i.hostid = 10703 AND i.key_ LIKE 'mssql.backup.%'
  AND h.clock = (SELECT MAX(clock) FROM history_uint h2 WHERE h2.itemid = i.itemid)
ORDER BY i.key_;

-- Неподдерживаемые элементы
SELECT i.itemid, i.key_, r.state, r.error
FROM items i JOIN item_rtdata r ON r.itemid = i.itemid
WHERE i.hostid = 10703 AND i.status = 0 AND r.state <> 0;

-- Макросы узла
SELECT hostmacroid, macro, value FROM hostmacro WHERE hostid = 10703 ORDER BY macro;
```

Проверка со стороны MSSQL — `scripts/diagnostics-readonly.sql`.
