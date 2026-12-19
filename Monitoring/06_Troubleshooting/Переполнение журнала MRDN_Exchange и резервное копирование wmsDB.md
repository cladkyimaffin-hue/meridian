---
document_id: MONITORING-MSSQL-BACKUP-WMSDB-2026-001
title: "Переполнение журнала MRDN_Exchange и резервное копирование wmsDB"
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
  - Windows-Server
  - Backup
  - Troubleshooting
  - Zabbix
  - Alerting
  - Security
ai_summary: "У базы MRDN_Exchange на wmsDB журнал транзакций был занят на 97 % (1745 МБ из 1800 МБ), потому что база в модели FULL, а резервные копии журнала никогда не настраивались: последняя полная копия датировалась 2026-10-28, то есть 51 сутки назад. 2026-12-19 журнал сбросили резервной копией журнала (97 % → 0,7 %, log_reuse_wait = NOTHING) и завели задания SQL Agent по образцу существующего Backup_LV_MERIDIAN: полное копирование WMS_WEB и журнала MRDN_Exchange каждые 3 часа плюс ежедневная очистка старше 7 дней. Отдельная нерешённая аномалия: прямые команды BACKUP через удалённое ODBC-соединение падают с ошибкой 3041 без детализации, тогда как те же команды через SQL Agent выполняются успешно. Штатные выполнения по расписанию подтверждены (03:00, 06:00, 09:00 — все со run_status = 1), занятость журнала MRDN_Exchange держится на 0,7 %. Для ConnectDB заведена пара заданий полного копирования и очистки; база маленькая (2 таблицы) и работает в модели SIMPLE."
dont_repeat:
  - "Резервное копирование на wmsDB нужно заводить заданиями SQL Agent, а не прямым T-SQL из удалённого клиентского соединения. Прямой BACKUP DATABASE через ODBC-сессию (логин adm, pyodbc с wmswifi) стабильно падает с ошибкой 3041 «BACKUP failed to complete the command» без сопутствующего сообщения в ERRORLOG и без созданного файла; тот же текст команды, выполненный заданием SQL Agent, проходит успешно. Проверено на трёх базах и на локальном, и на сетевом пути."
  - "Отсутствие исключения в Python НЕ означает успех резервного копирования. Несколько BACKUP завершались «без исключения», но файла не создавали и записи в msdb.dbo.backupset не оставляли. Единственная достоверная проверка — msdb.dbo.backupset (соединённый с backupmediafamily) и master.dbo.xp_fileexist; xp_fileexist на этом инстансе работает корректно (проверено на заведомо существующих файлах)."
  - "BACKUP LOG без предшествующей полной копии завершается ошибкой 4214. Порядок всегда: сначала полная копия, потом журнал."
  - "У базы с давно не бэкапившимся журналом первая резервная копия журнала огромная: у MRDN_Exchange это 1745 МБ (51 сутки накопления). Дальше объём определяется интенсивностью транзакций за интервал, но первый файл лучше не пугаться и заранее проверить место на сервере копий."
  - "STATS = 0 недопустимо (диапазон 1–100, ошибка 3250); «BACKUP FULL» не существует, синтаксис только BACKUP DATABASE."
  - "Пути UNC (\\\\wmsbackup\\...) ломаются при вложении в bash -c \"python -c \\\"...\\\"\" — двойные обратные слэши схлопываются в одинарные и файл «не находится». Писать .py файл через heredoc с одинарными кавычками (cat > f << 'PYEOF'), а не передавать SQL строкой во вложенной командной оболочке."
  - "sp_readerrorlog на этом инстансе принимает 4 аргумента (log_file, log_type, filter1, filter2); шесть дают «too many arguments». Текстовые фильтры ('Cannot open', 'denied', 'Win32') по ошибке 3041 ничего не находят — надёжнее выгрузить все строки и отфильтровать по LogDate на стороне клиента."
  - "Наличие папки на сервере копий проверяется через master.dbo.xp_fileexist: для каталога он возвращает (0, 1, 1) — «файл не существует», «это каталог», «родитель существует». Ноль в первом поле НЕ означает отсутствие папки. xp_dirtree по корню шары \\\\wmsbackup\\ ничего не возвращает (нет прав на перечисление корня), но по конкретным подпапкам доступ есть."
  - "Ранние записи в документации о wmsDB были неверны и исправлены: SQL Agent НЕ отсутствует (служба SQLSERVERAGENT работает от NT Service\\SQLSERVERAGENT), версия SQL Server — 2019 (MSSQL15.MSSQLSERVER), а MRDN_Exchange не «спящая» база, в неё пишут (последняя запись до бэкапа 2026-12-17)."
related_files:
  - MONITORING-WINDOWS-EXPORTER-WMSDB-2026-001
  - MONITORING-DASHBOARD-WMSDB-SERVER-2026-001
  - MONITORING-MSSQL-GAPS-WMSDB-2026-002
schema_version: "1.1"
environment: production
hostname: wmsDB
last_verified: 2026-12-19
---

# Переполнение журнала MRDN_Exchange и резервное копирование wmsDB

## Симптом

Мониторинг Zabbix показал `mssql.db.percent_log_used["MRDN_Exchange"]` = 97 %. Журнал транзакций базы `MRDN_Exchange` на `wmsDB` (192.168.12.153) был занят на 1745 МБ из 1800 МБ, `log_reuse_wait_desc = LOG_BACKUP`. База работает в модели восстановления `FULL`, при этом резервные копии журнала никогда не настраивались: последняя полная копия — от 2026-10-28 (51 сутки), копия журнала — отсутствует вообще.

Непосредственной угрозы остановки не было: свободно C: 72,2 ГиБ и D: 492,6 ГиБ, предел роста журнала 2 ТиБ, шаг автороста 64 МБ. Реальный ущерб был в другом — **отсутствовала восстановимая цепочка копий**: без копии журнала за 51 сутки восстановление возможно только на конец октября.

## Диагностика (VERIFIED, 2026-12-19, чтение)

- `sys.databases`: `MRDN_Exchange` и `WMS_WEB` — `FULL`; `LV_MERIDIAN`, `ConnectDB`, `master`, `msdb` — `SIMPLE`. Все в состоянии 0 (ONLINE).
- Файлы баз на `D:\DATA_WMS\`; `MRDN_Exchange_log.ldf` — 1800 МБ.
- Существующий режим копирования (эталон для новых заданий): задание `Backup_LV_MERIDIAN`, расписание `Backup_Every3Hours` (`freq_type=4`, `freq_subday_type=8`, интервал 3, начало 00:00, конец 23:59), шаг пишет `\\wmsbackup\LV_MERIDIAN\LV_MERIDIAN_<ДДММГГГГ>_<ЧЧММСС>.bak` с `WITH INIT, STATS = 10` (по 173 МБ каждые 3 часа); задание `Cleanup_LV_MERIDIAN_7D`, расписание `Cleanup_Daily_0100`, шаг `master.sys.xp_delete_file(0, папка, 'bak', DATEADD(DAY,-7,GETDATE()), 0)`.
- Сервер копий `\\wmsbackup` = `wmsbackup.local` = **192.168.12.157**, порт 445 с `wmsDB` доступен. Учётная запись `vadmin` на шару доступа не имеет («Access is denied»), создать в ней папки самостоятельно нельзя.
- Службы: `MSSQLSERVER` — от `.\sqlbackup` (эта учётка входит в «Администраторы»), `SQLSERVERAGENT` — от `NT SERVICE\SQLSERVERAGENT`, работает.
- Задания Agent, выполнявшиеся в `LV_MERIDIAN`: восемь `ANT_IFC_Export*` / `ANT_KM_ImportPost1` и `syspolicy_purge_history`. Все включены, все завершаются успешно.

## Исправление (выполнено 2026-12-19 после подтверждения администратора)

Класс действий: [W] на продакшене. Администратор выбрал для `MRDN_Exchange` «бэкап журнала по расписанию» плюс разовую полную копию, для остальных баз — «тот же режим, что у LV_MERIDIAN».

1. **Сброс журнала `MRDN_Exchange`** [W]: `BACKUP LOG` в `\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_001313.trn` (1745,68 МБ). Результат: занятость журнала **97,03 % → 0,69 %**, `log_reuse_wait_desc = NOTHING`.
2. **Полная копия `MRDN_Exchange`** [W]: через задание Agent, `\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_002816.bak` (14,13 МБ) — теперь цепочка восстановления замкнута (полная + журнал).
3. **Полная и копия журнала `WMS_WEB`** [W]: `\\wmsbackup\WMS_WEB\WMS_WEB_19122026_002720.bak` (3,33 МБ) и `WMS_WEB_19122026_001331.trn`.
4. **Заведены задания SQL Agent** (все владельцем `sa`, включены, по образцу `Backup_LV_MERIDIAN`):

| Задание | Расписание | Что делает |
|---|---|---|
| `Backup_WMS_WEB` | `Backup_Every3Hours` | полное копирование в `\\wmsbackup\WMS_WEB\` |
| `Backup_MRDN_Exchange_Log` | `Backup_Every3Hours` | копия журнала в `\\wmsbackup\MRDN_Exchange\` |
| `Backup_MRDN_Exchange_Full` | нет (запуск вручную) | полная копия `MRDN_Exchange` |
| `Backup_ConnectDB` | `Backup_Every3Hours` | полное копирование в `\\wmsbackup\ConnectDB\` |
| `Cleanup_WMS_WEB_7D` | `Cleanup_Daily_0100` | удаление `.bak` старше 7 дней |
| `Cleanup_MRDN_Exchange_7D` | `Cleanup_Daily_0100` | удаление `.trn` старше 7 дней |
| `Cleanup_ConnectDB_7D` | `Cleanup_Daily_0100` | удаление `.bak` старше 7 дней |

`ConnectDB` — модель `SIMPLE`, поэтому для неё заведено только полное копирование (как у `LV_MERIDIAN`), копия журнала не нужна. База маленькая: данные 3,1 МБ, журнал 1 МБ, всего 2 таблицы (`dtproperties`, `LV_Connection`).

Папки на сервере копий `\\wmsbackup\MRDN_Exchange\`, `\\wmsbackup\WMS_WEB\` и `\\wmsbackup\ConnectDB\` создал администратор. Папок `\\wmsbackup\master\` и `\\wmsbackup\msdb\` нет.

## Проверка результата

- [x] `DBCC SQLPERF(LOGSPACE)`: `MRDN_Exchange` — 1800 МБ, занято **0,7 %**; `WMS_WEB` — 8 МБ, занято 11,9 %.
- [x] `log_reuse_wait_desc = NOTHING` для всех шести пользовательских и системных баз.
- [x] `msdb.dbo.backupset` содержит новые записи: `MRDN_Exchange` 'L' 1745,68 МБ и 'D' 14,13 МБ, `WMS_WEB` 'D' 3,33 МБ и 'L'.
- [x] Задания `Backup_WMS_WEB` (00:27:20) и `Backup_MRDN_Exchange_Full` (00:28:17) завершились со `run_status = 1`.
- [x] Zabbix: `mssql.db.percent_log_used["MRDN_Exchange"]` = **0** (было 97), `["WMS_WEB"]` = 12.
- [x] **Штатные выполнения по расписанию подтверждены** (проверено 2026-12-19 в 09:07 по времени `wmsDB`): `Backup_WMS_WEB`, `Backup_MRDN_Exchange_Log` и `Backup_LV_MERIDIAN` отработали в 03:00, 06:00 и 09:00, все со `run_status = 1`; `Cleanup_WMS_WEB_7D`, `Cleanup_MRDN_Exchange_7D` и `Cleanup_LV_MERIDIAN_7D` — в 01:00, все `run_status = 1`. Записи в `msdb.dbo.sysjobhistory`, запуск «Расписание 18 (Backup_Every3Hours)» / «Расписание 19 (Cleanup_Daily_0100)».
- [x] Повторный замер в 09:07: `MRDN_Exchange` — журнал 1800 МБ, занято **0,70 %**; `WMS_WEB` — 8 МБ, 14,96 %; `log_reuse_wait_desc = NOTHING` у всех баз. Копии журнала `MRDN_Exchange` накопились: 4 записи типа 'L', последняя 09:00:00.
- [x] `ConnectDB` настроен: `Backup_ConnectDB` создан и выполнен вручную в 09:08:00 (`run_status = 1`), файл `\\wmsbackup\ConnectDB\ConnectDB_19122026_090800.bak` (3,33 МБ). Первое штатное выполнение — 12:00.
- [ ] `master` и `msdb` не копируются вообще — папок на сервере копий нет.

## Аномалия: ошибка 3041 при прямом BACKUP (НЕ решена)

Прямые команды резервного копирования, отправленные из удалённого ODBC-соединения (pyodbc с `wmswifi`, логин `adm`, `Encrypt=yes`), падают:

```
Ошибка: 3041, серьезность: 16, состояние: 1.
BACKUP failed to complete the command BACKUP DATABASE <имя>. Check the backup application log for detailed messages.
```

В ERRORLOG **нет никакого сопутствующего сообщения**, файл не создаётся, записи в `backupset` не остаётся. При этом `BEGIN TRY/CATCH` возвращает только обёртку `3013 «BACKUP DATABASE прервано с ошибкой»`.

Что проверено и **исключено** как причина:

| Гипотеза | Проверка | Вывод |
|---|---|---|
| Нет места на томе | `Get-PSDrive`, `sys.dm_os_volume_stats` | C: 72,2 ГиБ и D: 492,6 ГиБ свободно, тома видны SQL Server — не причина |
| Права учётной записи службы | ACL `D:\BACKUP`, членство `sqlbackup` | `sqlbackup` входит в «Администраторы», на папке FullControl; `BACKUP LOG` в эту же папку проходит — не причина |
| Антивирус | Defender: RealTime=True, событий блокировки нет, исключений нет | не причина |
| Always On / зеркалирование | `sys.dm_hadr_database_replica_states` = 0, `sys.database_mirroring` пусто | не причина |
| Триггеры | `sys.server_triggers`, `sys.triggers` | нет |
| Блокировки / зависший бэкап | `sys.dm_exec_requests`, `sys.dm_tran_database_transactions` | зависших задач и блокировок нет |
| Права логина | `IS_SRVROLEMEMBER` для `adm` | sysadmin=1, securityadmin=1, serveradmin=1 |
| Контекст логина | `EXECUTE AS LOGIN = 'sa'` + BACKUP | падает так же — не причина |
| Путь/расширение/буферизация | локальный путь, сетевой путь, `.txt`, `BUFFERCOUNT=1`, `MAXTRANSFERSIZE=65536`, `FORMAT`, `COPY_ONLY`, `STATS=10`, без опций | всё падает одинаково |

Ключевое наблюдение: **в одну и ту же секунду** прямая команда `BACKUP DATABASE [WMS_WEB]` в `D:\BACKUP\__z1.bak` упала с 3041 (00:27:19.610), а задание Agent `Backup_WMS_WEB` с тем же текстом команды прошло успешно (00:27:20.820). Замеры: `BACKUP DATABASE` — 0 успехов из 10 попыток, `BACKUP LOG` — 5 из 5 в аналогичной серии. Раньше прямые полные копии всё же проходили несколько раз (00:12:12 — три копии `WMS_WEB`, 00:24:35 — одна под `sa`), то есть сбой непостоянный, но подавляющее большинство попыток не удаётся.

**Рабочий вывод:** все резервные копии на `wmsDB` делать через задания SQL Agent. Причина аномалии не установлена; открытым вопросом передан администратору.

## Что не сделано и требует решения администратора

1. **`master` и `msdb`** не копируются. Без них инстанс не восстанавливается целиком. Папок `\\wmsbackup\master\` и `\\wmsbackup\msdb\` на сервере копий нет; создать их самостоятельно нельзя (`xp_cmdshell` отключён, `value_in_use = 0`; у `vadmin` нет доступа к шаре, а `xp_dirtree` по корню шары ничего не возвращает).
2. **Полные копии `MRDN_Exchange`** завязаны на ручной запуск (`Backup_MRDN_Exchange_Full` без расписания). Цепочка «полная + журнал» со временем деградирует; нужна периодичность (например, еженедельно) — отдельное решение.
3. **Оповещения в Zabbix отключены**: два аварийных триггера не дошли до администратора.
4. **Секрет в открытом виде на сервере**: в `D:\ZabbixChecks\backup_last_run_status.ps1` и `D:\ZabbixChecks\backup_minutes_ago.ps1` строка подключения с паролем административного логина MSSQL записана открытым текстом. Значения в этот репозиторий не переносятся.
5. **Две простаивающие сессии SSMS** от `WMSDB\Administrator2` к `MRDN_Exchange` висят 71 и 51 сутки.
6. **Приложение WMS подключается к SQL Server как `sa`** с хоста `WMSAPP`.
7. **`auto_shrink` включён** у `LV_MERIDIAN` и `ConnectDB` — не менялся, требует отдельного решения.
8. **Сломанные пакеты `prometheus-node-exporter`** на `wmswifi` (состояния iF/iU) блокируют `apt`. Причина установлена: postinst вызывает `adduser --system prometheus`, а пользователь `prometheus` уже существует с UID 1003 (не системный диапазон) — `adduser` возвращает 13. Этот UID занят работающим Prometheus (`prometheus.service`, данные в `/opt/prometheus`), поэтому просто перенумеровать его нельзя. Решение требует выбора администратора; подробности — в `MONITORING-MSSQL-GAPS-WMSDB-2026-002`.

## Откат

Задания удаляются командой `EXEC msdb.dbo.sp_delete_job @job_name = N'<имя>';` — файлы копий на сервере копий при этом не трогаются. Созданные копии (`MRDN_Exchange_19122026_001313.trn`, `MRDN_Exchange_19122026_002816.bak`, `WMS_WEB_19122026_002720.bak`, `WMS_WEB_19122026_001331.trn`) оставлены как первые валидные копии новых баз; тестовые файлы с локального `D:\BACKUP` удалены.