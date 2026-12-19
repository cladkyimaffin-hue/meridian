-- =====================================================================
-- wmsDB: диагностика резервного копирования — ТОЛЬКО ЧТЕНИЕ
-- Класс риска: [R]. Ничего не изменяет и не удаляет.
-- Составлено 2026-12-19. Запускать в SSMS на WMSDB или через sqlcmd.
--   sqlcmd -S WMSDB -E -i diagnostics-readonly.sql
-- Контекст: master (запросы обращаются к msdb и sys.* по полным именам).
-- =====================================================================

USE master;
GO

PRINT '=== 1. СЕРВЕР И ВРЕМЯ ===';
SELECT @@SERVERNAME                        AS server_name,
       GETDATE()                           AS local_time,
       SYSUTCDATETIME()                    AS utc_time,
       DATEDIFF(HOUR, SYSUTCDATETIME(), GETDATE()) AS utc_offset_hours,
       CAST(SERVERPROPERTY('ProductVersion') AS NVARCHAR(64)) AS version,
       CAST(SERVERPROPERTY('Edition')        AS NVARCHAR(64)) AS edition,
       CAST(SERVERPROPERTY('ProductLevel')   AS NVARCHAR(64)) AS product_level;
GO

PRINT '=== 2. УЧЁТНЫЕ ЗАПИСИ СЛУЖБ ===';
SELECT servicename, service_account, startup_type_desc, status_desc
FROM sys.dm_server_services;
GO

PRINT '=== 3. БАЗЫ: МОДЕЛЬ, ЖУРНАЛ, ПАРАМЕТРЫ ===';
SELECT name, create_date, compatibility_level, collation_name,
       recovery_model_desc, log_reuse_wait_desc,
       is_auto_close_on, is_auto_shrink_on, page_verify_option_desc, state_desc
FROM sys.databases
ORDER BY name;
GO

PRINT '=== 4. ФАЙЛЫ БАЗ (логические имена нужны для RESTORE MOVE) ===';
SELECT DB_NAME(database_id) AS db, name AS logical_name, type_desc, physical_name,
       CAST(size * 8.0 / 1024 AS DECIMAL(12,3)) AS size_mb,
       max_size, growth, is_percent_growth
FROM sys.master_files
WHERE database_id IN (DB_ID('LV_MERIDIAN'), DB_ID('MRDN_Exchange'),
                      DB_ID('WMS_WEB'),    DB_ID('ConnectDB'))
ORDER BY DB_NAME(database_id), type_desc;
GO

PRINT '=== 5. ЗАПОЛНЕНИЕ ЖУРНАЛОВ ПО БАЗАМ ===';
-- sys.dm_db_log_space_usage показывает только текущую базу, поэтому из master
-- берём счётчик SQLServer:Databases\Percent Log Used — он виден по всем базам.
SELECT instance_name AS db,
       CAST(cntr_value AS DECIMAL(6,2)) AS log_used_pct
FROM sys.dm_os_performance_counters
WHERE object_name LIKE '%Databases%'
  AND counter_name = 'Percent Log Used'
  AND instance_name IN ('LV_MERIDIAN','MRDN_Exchange','WMS_WEB','ConnectDB')
ORDER BY instance_name;
GO

PRINT '=== 6. ВСЕ ЗАДАНИЯ AGENT ===';
SELECT j.name, j.enabled, SUSER_SNAME(j.owner_sid) AS owner,
       j.description, j.notify_level_eventlog, j.notify_level_email,
       j.date_created, j.date_modified, c.name AS category
FROM msdb.dbo.sysjobs j
LEFT JOIN msdb.dbo.syscategories c ON c.category_id = j.category_id
ORDER BY j.name;
GO

PRINT '=== 7. ВСЕ РАСПИСАНИЯ ===';
-- freq_type: 4 = ежедневно, 64 = при старте службы Agent
-- freq_subday_type: 1 = в указанное время, 2 = СЕКУНДЫ, 4 = минуты, 8 = часы
-- active_start_time / active_end_time в формате ЧЧММСС
SELECT schedule_id, name, enabled, freq_type, freq_interval,
       freq_subday_type, freq_subday_interval, freq_relative_interval,
       freq_recurrence_factor, active_start_date, active_end_date,
       active_start_time, active_end_time
FROM msdb.dbo.sysschedules
ORDER BY schedule_id;
GO

PRINT '=== 8. ПРИВЯЗКИ ЗАДАНИЙ К РАСПИСАНИЯМ ===';
SELECT j.name AS job_name, s.name AS schedule_name, s.schedule_id, j.enabled
FROM msdb.dbo.sysjobschedules js
JOIN msdb.dbo.sysjobs j      ON j.job_id = js.job_id
JOIN msdb.dbo.sysschedules s ON s.schedule_id = js.schedule_id
ORDER BY j.name;
GO

PRINT '=== 9. ВСЕ ШАГИ ВСЕХ ЗАДАНИЙ (полный текст команд) ===';
SELECT j.name AS job_name, s.step_id, s.step_name, s.subsystem, s.database_name,
       s.on_success_action, s.on_fail_action, s.command
FROM msdb.dbo.sysjobsteps s
JOIN msdb.dbo.sysjobs j ON j.job_id = s.job_id
ORDER BY j.name, s.step_id;
GO

PRINT '=== 10. ИСТОРИЯ ЗАДАНИЙ ЗА СУТКИ (step_id = 0 — итог по заданию) ===';
-- run_status: 0 ошибка, 1 успех, 2 повтор, 3 отмена, 4 в процессе, 5 неизвестно
SELECT j.name, h.run_date, h.run_time, h.run_status, h.run_duration, h.message
FROM msdb.dbo.sysjobhistory h
JOIN msdb.dbo.sysjobs j ON j.job_id = h.job_id
WHERE h.step_id = 0
  AND h.run_date >= CONVERT(CHAR(8), DATEADD(DAY, -1, GETDATE()), 112)
ORDER BY h.run_date DESC, h.run_time DESC;
GO

PRINT '=== 11. ПОСЛЕДНИЕ 3 КОПИИ КАЖДОЙ БАЗЫ И ТИПА ===';
SELECT database_name, type, backup_finish_date, physical_device_name, size_mb
FROM (
    SELECT b.database_name, b.type, b.backup_finish_date, m.physical_device_name,
           CAST(b.backup_size / 1048576.0 AS DECIMAL(12,2)) AS size_mb,
           ROW_NUMBER() OVER (PARTITION BY b.database_name, b.type
                              ORDER BY b.backup_finish_date DESC) AS rn
    FROM msdb.dbo.backupset b
    JOIN msdb.dbo.backupmediafamily m ON m.media_set_id = b.media_set_id
) x
WHERE rn <= 3
ORDER BY database_name, type, backup_finish_date DESC;
GO

PRINT '=== 12. ОБЪЁМЫ ЗА 7 СУТОК ===';
-- type: D = полная, L = журнал, I = дифференциальная
SELECT database_name, type, COUNT(*) AS copies,
       CAST(SUM(backup_size) / 1048576.0 AS DECIMAL(12,2)) AS total_mb,
       CAST(AVG(backup_size) / 1048576.0 AS DECIMAL(12,2)) AS avg_mb,
       MIN(backup_finish_date) AS first_copy, MAX(backup_finish_date) AS last_copy
FROM msdb.dbo.backupset
WHERE backup_finish_date > DATEADD(DAY, -7, GETDATE())
GROUP BY database_name, type
ORDER BY database_name, type;
GO

PRINT '=== 13. ВОЗРАСТ КОПИЙ И ЦЕПОЧКА LSN ===';
SELECT b.database_name, b.type, b.backup_start_date, b.backup_finish_date,
       b.first_lsn, b.last_lsn, b.checkpoint_lsn, b.database_backup_lsn,
       b.recovery_model, b.is_copy_only, b.has_backup_checksums,
       CAST(b.backup_size / 1048576.0 AS DECIMAL(12,2)) AS size_mb,
       m.physical_device_name
FROM msdb.dbo.backupset b
JOIN msdb.dbo.backupmediafamily m ON m.media_set_id = b.media_set_id
WHERE b.backup_finish_date > DATEADD(DAY, -1, GETDATE())
ORDER BY b.database_name, b.backup_finish_date;
GO

PRINT '=== 14. СОДЕРЖИМОЕ ПАПОК НА ШАРЕ ===';
-- xp_dirtree работает на ПОДпапках шары; на корне шары возвращает пусто.
-- Поля: name, depth, is_file (1 = файл, 0 = папка).
EXEC master.sys.xp_dirtree N'\\wmsbackup\LV_MERIDIAN\',   1, 1;
EXEC master.sys.xp_dirtree N'\\wmsbackup\MRDN_Exchange\', 1, 1;
EXEC master.sys.xp_dirtree N'\\wmsbackup\WMS_WEB\',       1, 1;
EXEC master.sys.xp_dirtree N'\\wmsbackup\ConnectDB\',     1, 1;
GO

PRINT '=== 15. СУЩЕСТВУЮТ ЛИ ПАПКИ master и msdb ===';
-- xp_fileexist: (файл, папка, родитель). Для папки ожидается (0,1,1).
-- (0,0,0) означает, что пути нет. Ноль в первом поле НЕ означает отсутствие.
EXEC master.sys.xp_fileexist N'\\wmsbackup\master\';
EXEC master.sys.xp_fileexist N'\\wmsbackup\msdb\';
GO

PRINT '=== 16. ЛОКАЛЬНЫЕ ДИСКИ (NAS здесь не виден) ===';
EXEC master.sys.xp_fixeddrives;
GO

PRINT '=== 17. НАСТРОЙКИ СЕРВЕРА, ВЛИЯЮЩИЕ НА БЭКАП ===';
-- CAST в NVARCHAR: столбцы value/value_in_use имеют тип sql_variant,
-- который понимают не все клиентские драйверы.
SELECT name,
       CAST(value        AS NVARCHAR(128)) AS value,
       CAST(value_in_use AS NVARCHAR(128)) AS value_in_use
FROM sys.configurations
WHERE name IN ('xp_cmdshell', 'backup compression default', 'backup checksum default',
               'Agent XPs', 'show advanced options');
GO

PRINT '=== 18. АКТИВНЫЕ СЕАНСЫ И БЛОКИРОВКИ ===';
SELECT session_id, login_name, host_name, program_name, status,
       last_request_start_time, last_request_end_time
FROM sys.dm_exec_sessions
WHERE is_user_process = 1
ORDER BY last_request_start_time;
GO
