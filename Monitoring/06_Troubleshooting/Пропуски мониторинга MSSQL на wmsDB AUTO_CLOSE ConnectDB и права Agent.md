---
document_id: MONITORING-MSSQL-GAPS-WMSDB-2026-002
title: "Пропуски мониторинга MSSQL на wmsDB: AUTO_CLOSE у ConnectDB и права на задания Agent"
document_type: troubleshooting
status: in_progress
priority: high
date_created: 2026-12-19
date_modified: 2026-12-19
next_review: 2027-01-19
author: "Claude (по запросу cladkyimaffin-hue)"
category: 06_Troubleshooting
tags:
  - Monitoring
  - MS-SQL
  - Zabbix
  - Troubleshooting
  - Windows-Server
  - Configuration
  - Security
ai_summary: "На узле WMSDB-MSSQL в Zabbix 14 элементов были в состоянии unsupported: 13 по базе ConnectDB и элементы заданий SQL Agent. Причина по ConnectDB — включённый AUTO_CLOSE: после отключения последнего клиента SQL Server закрывает базу и убирает её экземпляры счётчиков SQLServer:Databases, поэтому опрос раз в минуту всегда видел только счётчик State. AUTO_CLOSE отключён, все 13 элементов получают данные. Причина по заданиям Agent — у мониторингового логина не было пользователя в msdb, права EXECUTE на msdb.dbo.agent_datetime и прав SELECT на базовые таблицы sysjobs, sysjobservers, sysjobactivity; роль SQLAgentReaderRole даёт доступ только к представлению sysjobs_view, а плагин читает базовые таблицы. Права выданы точечно. Третья причина по заданиям — переопределённый на узле макрос {$MSSQL.JOB.NOT_MATCHES} = .* отсекал все 19 заданий из обнаружения без каких-либо ошибок; макрос возвращён к шаблонному CHANGE_IF_NEEDED, после чего обнаружение создало 133 элемента (19 заданий × 7), а после заведения Backup_WMS_WEB_Log — 140 элементов и 40 триггеров по 20 заданиям, все поддерживаемые. Отдельно зафиксирована причина сломанных пакетов prometheus-node-exporter на wmswifi: postinst вызывает adduser --system prometheus, а пользователь prometheus уже существует с UID 1003 вне системного диапазона."
dont_repeat:
  - "AUTO_CLOSE ON на базе делает её метрики производительности невидимыми для мониторинга: SQL Server убирает экземпляры счётчиков SQLServer:Databases, когда база закрывается после отключения последнего клиента. Опрос раз в минуту почти всегда попадает в закрытое состояние. Проверка: обратиться к базе запросом и сразу пересчитать счётчики — они появляются (60 штук), а через несколько секунд после закрытия соединения снова исчезают (0). Лечится ALTER DATABASE ... SET AUTO_CLOSE OFF."
  - "Роль SQLAgentReaderRole в msdb НЕ даёт прав на базовые таблицы sysjobs, sysjobservers, sysjobactivity, sysschedules, sysjobhistory — только на представление sysjobs_view. Плагин Zabbix MSSQL читает именно базовые таблицы (msdb..sysjobs, msdb..sysjobservers, msdb..sysjobactivity), поэтому одной роли недостаточно: нужны точечные GRANT SELECT."
  - "Ошибка Zabbix «Запрещено разрешение EXECUTE на объект agent_datetime» может быть устаревшей: элемент mssql.job.status.get опрашивается раз в 10 минут, и до следующего опроса в item_rtdata.error лежит прежний текст. Проверять надо прямым запросом от имени мониторингового логина, а не только состоянием элемента."
  - "В Zabbix 7.0 runtime-данные элементов лежат в item_rtdata (поля state, error, mtime), а не в items; у items нет lastvalue/lastclock. У мастер-элементов вроде mssql.perfcounter.get стоит history=0 («не хранить историю»), поэтому их значения нет в history_text — смотреть надо на зависимые элементы или вызывать ключ через zabbix_get."
  - "Правило обнаружения mssql.job.discovery в шаблоне MSSQL — зависимое (type=18, мастер mssql.job.status.get с интервалом 10 минут), а не самостоятельное. После починки прав элементы по заданиям появляются не сразу, а только после следующего опроса мастера. Проверять наличие обнаруженных элементов по items.flags=4, а прототипы — по items.flags=2."
  - "Переопределённый на узле макрос {$MSSQL.JOB.NOT_MATCHES} = .* исключает из обнаружения ВСЕ задания SQL Agent, при этом правило обнаружения остаётся поддерживаемым и не выдаёт ошибок — симптом «элементов заданий нет, ошибок нет». В шаблоне MSSQL by Zabbix agent 2 значение по умолчанию CHANGE_IF_NEEDED; сверять макросы узла с шаблонными до поиска причин в правах и расписаниях."
  - "adduser --system падает с кодом 13 и сообщением «user already exists, but is not a system user», если одноимённый пользователь уже есть с UID из обычного диапазона (>=1000). Это ломает postinst пакета и оставляет его в состоянии iF, а зависимые пакеты — в iU, блокируя apt. Перенумеровать UID нельзя, если от него работают службы и лежат данные."
related_files:
  - MONITORING-MSSQL-BACKUP-WMSDB-2026-001
  - MONITORING-WINDOWS-EXPORTER-WMSDB-2026-001
schema_version: "1.1"
environment: production
hostname: wmsDB
last_verified: 2026-12-19
---

# Пропуски мониторинга MSSQL на wmsDB: AUTO_CLOSE у ConnectDB и права на задания Agent

## Симптом

На узле `WMSDB-MSSQL` (hostid 10703) в Zabbix 14 элементов данных были в состоянии «не поддерживается»:

- 13 элементов по базе `ConnectDB` (`mssql.db.percent_log_used`, `mssql.db.log_files_size`, `mssql.db.data_files_size`, `mssql.db.active_transactions`, `mssql.db.log_*` и др.) с ошибкой предобработки `Failed: cannot extract value from json by path "$[?(@.counter_name=='Percent Log Used')].cntr_value.first()"`;
- `mssql.job.status.get` (itemid 51724, опрос раз в 10 минут) и `mssql.job.discovery` (itemid 51812) с ошибкой `Запрещено разрешение "EXECUTE" на объект "agent_datetime" базы данных "msdb", схемы "dbo"`.

## Диагностика 1: ConnectDB и AUTO_CLOSE (VERIFIED)

Мастер-элемент `mssql.perfcounter.get` (itemid 51731) опрашивается каждую минуту и возвращает JSON по `sys.dm_os_performance_counters`. Прямой вызов ключа через `zabbix_get` показал: из 1810 записей по `ConnectDB` приходит **ровно одна** — счётчик `State`.

При этом запрос от имени административного логина сразу после обращения к базе возвращает **60** счётчиков по `ConnectDB`, включая `Percent Log Used`.

Решающий эксперимент (три замера в одной сессии и в новой):

| Момент замера | Счётчиков `SQLServer:Databases` по `ConnectDB` |
|---|---|
| Без обращения к базе | **0** |
| Сразу после `SELECT ... FROM ConnectDB.sys.tables` | **60** |
| Через 8 секунд после закрытия соединения | **0** |

Причина: `sys.databases.is_auto_close_on = true` у `ConnectDB` (и только у неё среди четырёх пользовательских баз). SQL Server закрывает базу, когда отключается последний клиент, и убирает её экземпляры счётчиков производительности. Zabbix опрашивает раз в минуту и почти всегда попадает в закрытое состояние — отсюда только `State` и 13 ошибок предобработки.

Побочно выяснено назначение базы: в `ConnectDB` всего **2 таблицы** — `dtproperties` и `LV_Connection`; данные 3,1 МБ, журнал 1 МБ. Это небольшая база настроек подключения, а не «спящая» и не требующая удаления.

## Исправление 1 [W]

```sql
ALTER DATABASE [ConnectDB] SET AUTO_CLOSE OFF;
```

Выполнено 2026-12-19 в 06:12 UTC (09:12 по времени `wmsDB`). Команда интерактивная, не требует монопольного доступа и не разрывает существующие соединения.

Проверка: через 10 секунд **без каких-либо обращений к базе** счётчиков по `ConnectDB` снова 60, `Percent Log Used = 44`, `Log File(s) Size (KB) = 1016`, `Data File(s) Size (KB) = 3200`.

Результат в Zabbix: все 13 элементов перешли в поддерживаемое состояние к 06:14:11 UTC, значения пошли (`mssql.db.log_files_size["ConnectDB"]` = 1 040 384 байт, `mssql.db.data_files_size["ConnectDB"]` = 3 276 800 байт, `mssql.db.percent_log_used["ConnectDB"]` = 44).

`AUTO_SHRINK` у `ConnectDB` и `LV_MERIDIAN` **не менялся** — это отдельный открытый вопрос.

## Диагностика 2: права на задания SQL Agent (VERIFIED)

Служба `SQLSERVERAGENT` на `wmsDB` работает, заданий 19. Ошибка элемента была не в отсутствии Agent, а в правах мониторингового логина `zabbix_monitor`:

| Проверка от имени `zabbix_monitor` | До исправления |
|---|---|
| Пользователь в `msdb` | отсутствует (доступ шёл через `guest`) |
| `EXECUTE` на `msdb.dbo.agent_datetime` | запрещено |
| `SELECT` на `msdb.dbo.sysjobs_view` | разрешено (через `SQLAgentReaderRole`) |
| `SELECT` на `msdb.dbo.sysjobs`, `sysjobservers`, `sysjobactivity` | запрещено |

Текст запроса плагина (`plugin/queries/job.status.get.sql`, версия 7.0.32) читает **базовые таблицы**: `msdb..sysjobs`, `msdb..sysjobservers`, `msdb..sysjobactivity` и вызывает `msdb.dbo.agent_datetime`. Роль `SQLAgentReaderRole` даёт доступ только к представлению `sysjobs_view`, поэтому её одной недостаточно.

## Исправление 2 [W]

Выполнено 2026-12-19 в 06:15–06:18 UTC, все команды в базе `msdb`:

```sql
CREATE USER [zabbix_monitor] FOR LOGIN [zabbix_monitor];
GRANT EXECUTE ON msdb.dbo.agent_datetime TO [zabbix_monitor];
ALTER ROLE [SQLAgentReaderRole] ADD MEMBER [zabbix_monitor];
GRANT SELECT ON msdb.dbo.sysjobs        TO [zabbix_monitor];
GRANT SELECT ON msdb.dbo.sysjobservers  TO [zabbix_monitor];
GRANT SELECT ON msdb.dbo.sysjobactivity TO [zabbix_monitor];
```

Права выданы точечно, только на чтение; роль `SQLAgentReaderRole` — встроенная роль только для чтения заданий Agent. Никаких прав на запись, запуск или изменение заданий не выдавалось.

Проверка: полный текст запроса плагина, выполненный от имени `zabbix_monitor`, возвращает **19 заданий**, включая все новые задания резервного копирования, с полями `last_run_date_time` и `next_scheduled_run_date`. Например, `Backup_WMS_WEB`: последний запуск 2026-12-19T09:00:00+03:00, следующий 2026-12-19T12:00:00+03:00.

## Диагностика 3: фильтр обнаружения заданий отсекал все задания (VERIFIED)

После выдачи прав элементы заданий перестали быть неподдерживаемыми, но обнаружение не создавало ни одного элемента. Причина — **переопределённый макрос узла**:

| Макрос | Шаблон `MSSQL by Zabbix agent 2` (10609) | Узел `WMSDB-MSSQL` (10703) до исправления |
|---|---|---|
| `{$MSSQL.JOB.MATCHES}` | `.*` | наследуется |
| `{$MSSQL.JOB.NOT_MATCHES}` | `CHANGE_IF_NEEDED` | **`.*`** |

Фильтр обнаружения исключает задания, чьё имя совпадает с `NOT_MATCHES`. Значение `.*` совпадает с любым именем, поэтому исключались **все 19 заданий**, а правило обнаружения при этом оставалось поддерживаемым и не выдавало ошибок.

Дополнительная особенность: `mssql.job.discovery` (itemid 51812) — **зависимое** правило (`type = 18`, мастер `mssql.job.status.get`, itemid 51724, интервал 10 минут) с предобработкой «discard unchanged with heartbeat» `1d`. Оно отрабатывает только после опроса мастера, поэтому изменения видны не сразу.

## Исправление 3 [W]

Макрос узла возвращён к значению шаблона через API `usermacro.update` (hostmacroid 8022, узел 10703): `{$MSSQL.JOB.NOT_MATCHES}` = `CHANGE_IF_NEEDED`. Выполнено 2026-12-19; обнаружение создало элементы заданий в **06:42:04 UTC**. В шаблонах Zabbix `CHANGE_IF_NEEDED` — служебная заглушка: она не совпадает ни с одним реальным именем задания, поэтому исключение фактически отключено.

## Проверка результата

- [x] `ConnectDB`: `is_auto_close_on = false`, счётчики производительности сохраняются без обращений к базе (60 штук).
- [x] 13 элементов `ConnectDB` в Zabbix перешли в поддерживаемое состояние, значения поступают (проверено в 06:14:11 UTC).
- [x] Запрос плагина `job.status.get` выполняется от имени мониторингового логина и возвращает 19 заданий.
- [x] Задания резервного копирования видны мониторингу с временем следующего запуска.
- [x] **На узле `WMSDB-MSSQL` не осталось неподдерживаемых элементов: было 14, стало 0** (проверено в 06:22:15 UTC по `item_rtdata.state`). Ошибки у `mssql.job.status.get` и `mssql.job.discovery` очищены.
- [x] Обнаружение заданий создало **133 элемента** (19 заданий × 7 прототипов: `mssql.job.status_raw`, `enabled`, `lastrundatetime`, `lastrunstatusmessage`, `nextrundatetime`, `runstatus`, `run_duration`) в 06:42:04 UTC. Все 133 в поддерживаемом состоянии (`item_rtdata.state = 0`), срок жизни обнаруженных объектов — 7 суток. Среди них все новые задания: `Backup_ConnectDB`, `Cleanup_ConnectDB_7D`, `Backup_WMS_WEB`, `Cleanup_WMS_WEB_7D`, `Backup_MRDN_Exchange_Full`, `Backup_MRDN_Exchange_Log`, `Cleanup_MRDN_Exchange_7D`.
- [x] По заданиям создано **38 триггеров** (19 × 2 прототипа: «Failed to run» и «Job duration is high»). Всего на узле 380 включённых элементов, из них 225 созданы обнаружением; неподдерживаемых — **0**.
- [x] Значения по заданиям поступают: в **06:52:04 UTC** у всех 19 заданий `mssql.job.runstatus` = 1 (успех), кроме `Cleanup_ConnectDB_7D` = 5 (задание ещё не выполнялось — создано после окна 01:00; после ручного запуска в 09:53:42 отработало успешно). Элементы появились не сразу: обнаружение создаёт их уже после обработки значения мастера, поэтому первый опрос мастера их «пропускает».
- [x] После заведения `Backup_WMS_WEB_Log` обнаружение в **07:02:04 UTC** довело счётчик до **20 заданий / 140 элементов / 40 триггеров**, все 140 поддерживаемые. На узле 387 включённых элементов, 232 из них созданы обнаружением; неподдерживаемых — **0**. `Cleanup_ConnectDB_7D` в 07:02:04 показал `runstatus` = 1 (было 5).

## Отдельно: сломанные пакеты на wmswifi (причина найдена, не исправлено)

На `wmswifi` (сам сервер Zabbix) пакеты `prometheus-node-exporter` (iF) и `prometheus-node-exporter-collectors` (iU) блокируют `apt`.

Точная причина из вывода `dpkg --configure -a`:

```
fatal: The user `prometheus' already exists, but is not a system user. Exiting.
подпроцесс ... установлен сценарий post-installation возвратил код ошибки 13
```

Postinst пакета вызывает `adduser --quiet --system --home /var/lib/prometheus --no-create-home --group prometheus`. Пользователь `prometheus` уже существует с **UID 1003** — это обычный, а не системный диапазон (`UID_MIN 1000`), поэтому `adduser --system` отказывается работать и возвращает 13.

Перенумеровать UID нельзя без последствий: от имени `prometheus` работает `prometheus.service` (`/opt/prometheus/prometheus`, данные в `/opt/prometheus/data`, retention 30d), и весь каталог `/opt/prometheus` принадлежит этому UID.

Дополнительно: порт 9100 уже занят Docker-контейнером `node-exporter` (`prom/node-exporter`), а штатный `prometheus-node-exporter.service` отключён и не активен. Контейнер не использует textfile-каталоги пакета (монтируются только `/proc`, `/sys`, `/`), то есть пакет и его collectors функционально избыточны.

Варианты для решения администратора (не применялись):

1. Удалить избыточные пакеты `prometheus-node-exporter` и `prometheus-node-exporter-collectors` — node-exporter уже работает в Docker. Освобождает `apt` без влияния на Prometheus и Grafana.
2. Перевести пользователя `prometheus` в системный диапазон UID с остановкой Prometheus и `chown -R /opt/prometheus` — рискованно, затрагивает работающий сервер мониторинга.
3. Оставить как есть и смириться с заблокированным `apt` — сервер не получает обновления безопасности.

## Что не сделано

1. **Уведомления Zabbix** по-прежнему отключены — аварийные триггеры видны только в интерфейсе.
2. **`master` и `msdb`** не копируются; папок на сервере копий нет.
3. **Полная копия `MRDN_Exchange`** — только ручной запуск, нужна периодичность.
4. **`AUTO_SHRINK`** у `LV_MERIDIAN` и `ConnectDB` включён — не менялся.
5. **Пароль административного логина MSSQL в открытом виде** в `D:\ZabbixChecks\backup_last_run_status.ps1` и `backup_minutes_ago.ps1` на `wmsDB`.
6. **Пакеты на `wmswifi`** — причина найдена, решение требует выбора администратора (см. выше).
7. **Аномалия 3041** при прямом `BACKUP` через удалённое ODBC-соединение — не решена, копии делаются только через задания SQL Agent (см. `MONITORING-MSSQL-BACKUP-WMSDB-2026-001`).

## Откат

```sql
-- вернуть AUTO_CLOSE (не рекомендуется: метрики ConnectDB снова станут невидимы)
ALTER DATABASE [ConnectDB] SET AUTO_CLOSE ON;

-- снять выданные права
REVOKE SELECT ON msdb.dbo.sysjobactivity FROM [zabbix_monitor];
REVOKE SELECT ON msdb.dbo.sysjobservers  FROM [zabbix_monitor];
REVOKE SELECT ON msdb.dbo.sysjobs        FROM [zabbix_monitor];
ALTER ROLE [SQLAgentReaderRole] DROP MEMBER [zabbix_monitor];
REVOKE EXECUTE ON msdb.dbo.agent_datetime FROM [zabbix_monitor];
DROP USER [zabbix_monitor];
```

Откат прав вернёт оба элемента заданий в состояние «не поддерживается». Данные и задания резервного копирования при откате не затрагиваются.

Макрос `{$MSSQL.JOB.NOT_MATCHES}` откатывается через API `usermacro.update` (hostmacroid 8022) или в интерфейсе узла. Возврат значения `.*` снова скроет все задания из обнаружения; уже созданные элементы исчезнут по истечении срока жизни (7 суток).