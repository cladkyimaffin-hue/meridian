-- =====================================================================
-- wmsDB: пересоздание заданий резервного копирования и ротации
-- Составлено 2026-12-19 по фактическому состоянию msdb на WMSDB
-- (192.168.12.153, SQL Server 2019 Standard 15.0.2000.5)
--
-- КЛАСС РИСКА: [W] — создаёт расписания и задания на production.
-- СКРИПТ НЕ ИДЕМПОТЕНТЕН: при существующих именах sp_add_job /
-- sp_add_schedule вернут ошибку. Перед запуском проверить:
--
--   SELECT name FROM msdb.dbo.sysjobs
--    WHERE name LIKE 'Backup[_]%' OR name LIKE 'Cleanup[_]%';
--   SELECT name FROM msdb.dbo.sysschedules
--    WHERE name IN ('Backup_Every3Hours','Cleanup_Daily_0100');
--
-- Предварительные условия:
--   1. Служба SQL Server Agent запущена (NT Service\SQLSERVERAGENT).
--   2. Служба SQL Server работает под .\sqlbackup, и на Synology
--      существует совпадающая учётная запись с тем же паролем.
--   3. Папки на \\wmsbackup созданы и доступны на запись:
--      LV_MERIDIAN, MRDN_Exchange, WMS_WEB, ConnectDB.
--   4. Права на выполнение xp_delete_file есть у владельца задания (sa).
--
-- Откат: см. раздел 12 документа
-- ../Задания-SQL-Agent-скрипты-и-расписания.md
-- =====================================================================

USE msdb;
GO

-- =====================================================================
-- 1. РАСПИСАНИЯ
-- =====================================================================

-- Backup_Every3Hours — ежедневно, каждые 3 часа: 00,03,06,09,12,15,18,21 (локально UTC+3)
EXEC msdb.dbo.sp_add_schedule
    @schedule_name        = N'Backup_Every3Hours',
    @enabled              = 1,
    @freq_type            = 4,
    @freq_interval        = 1,
    @freq_subday_type     = 8,
    @freq_subday_interval = 3,
    @freq_relative_interval = 0,
    @freq_recurrence_factor = 0,
    @active_start_date    = 20260815,
    @active_end_date      = 99991231,
    @active_start_time    = 0,
    @active_end_time      = 235959;
GO

-- Cleanup_Daily_0100 — ежедневно в 01:00:00 (локально UTC+3)
EXEC msdb.dbo.sp_add_schedule
    @schedule_name        = N'Cleanup_Daily_0100',
    @enabled              = 1,
    @freq_type            = 4,
    @freq_interval        = 1,
    @freq_subday_type     = 1,
    @freq_subday_interval = 0,
    @freq_relative_interval = 0,
    @freq_recurrence_factor = 0,
    @active_start_date    = 20260815,
    @active_end_date      = 99991231,
    @active_start_time    = 10000,
    @active_end_time      = 235959;
GO

-- Коды: freq_type 4 = ежедневно; freq_subday_type 1 = один раз в день,
--       2 = секунды, 4 = минуты, 8 = часы. active_start_time = ЧЧММСС.

-- =====================================================================
-- 2. ЗАДАНИЯ
-- =====================================================================

-- ---------------------------------------------------------------------
-- Backup_ConnectDB
-- ---------------------------------------------------------------------
DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Backup_ConnectDB',
    @enabled = 1,
    @description = N'Полное резервирование ConnectDB каждые 3 часа на \\wmsbackup\ConnectDB\',
    @notify_level_eventlog = 2,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Backup_ConnectDB',
    @step_id = 1,
    @step_name = N'BACKUP_ConnectDB',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @dir  NVARCHAR(260) = N''\\wmsbackup\ConnectDB\'';
DECLARE @name NVARCHAR(260) =
    @dir +
    N''ConnectDB_'' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N''/'', N'''') +
    N''_'' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N'':'', N'''') +
    N''.bak'';

BACKUP DATABASE [ConnectDB]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule @job_name = N'Backup_ConnectDB', @schedule_name = N'Backup_Every3Hours';
GO

EXEC msdb.dbo.sp_add_jobserver @job_name = N'Backup_ConnectDB', @server_name = N'(local)';
GO

-- ---------------------------------------------------------------------
-- Backup_LV_MERIDIAN
-- ---------------------------------------------------------------------
DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Backup_LV_MERIDIAN',
    @enabled = 1,
    @description = N'Описание недоступно.',
    @notify_level_eventlog = 0,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Backup_LV_MERIDIAN',
    @step_id = 1,
    @step_name = N'BACKUP_LV_MERIDIAN',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @dir  NVARCHAR(260) = N''\\wmsbackup\LV_MERIDIAN\'';
DECLARE @name NVARCHAR(260) =
    @dir +
    N''LV_MERIDIAN_'' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N''/'', N'''') +        -- ДДММГГГГ
    N''_'' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N'':'', N'''') +        -- ЧЧММСС
    N''.bak'';

BACKUP DATABASE [LV_MERIDIAN]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule @job_name = N'Backup_LV_MERIDIAN', @schedule_name = N'Backup_Every3Hours';
GO

EXEC msdb.dbo.sp_add_jobserver @job_name = N'Backup_LV_MERIDIAN', @server_name = N'(local)';
GO

-- ---------------------------------------------------------------------
-- Backup_MRDN_Exchange_Full
-- ---------------------------------------------------------------------
DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Backup_MRDN_Exchange_Full',
    @enabled = 1,
    @description = N'Полное резервирование MRDN_Exchange каждые 3 часа на \\wmsbackup\MRDN_Exchange\ (расписание Backup_Every3Hours)',
    @notify_level_eventlog = 2,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Backup_MRDN_Exchange_Full',
    @step_id = 1,
    @step_name = N'BACKUP_MRDN_Exchange_FULL',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @dir  NVARCHAR(260) = N''\\wmsbackup\MRDN_Exchange\'';
DECLARE @name NVARCHAR(260) =
    @dir +
    N''MRDN_Exchange_'' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N''/'', N'''') +
    N''_'' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N'':'', N'''') +
    N''.bak'';

BACKUP DATABASE [MRDN_Exchange]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule @job_name = N'Backup_MRDN_Exchange_Full', @schedule_name = N'Backup_Every3Hours';
GO

EXEC msdb.dbo.sp_add_jobserver @job_name = N'Backup_MRDN_Exchange_Full', @server_name = N'(local)';
GO

-- ---------------------------------------------------------------------
-- Backup_MRDN_Exchange_Log
-- ---------------------------------------------------------------------
DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Backup_MRDN_Exchange_Log',
    @enabled = 1,
    @description = N'Резервирование журнала транзакций MRDN_Exchange каждые 3 часа на \\wmsbackup\MRDN_Exchange\',
    @notify_level_eventlog = 2,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Backup_MRDN_Exchange_Log',
    @step_id = 1,
    @step_name = N'BACKUP_MRDN_Exchange_LOG',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @dir  NVARCHAR(260) = N''\\wmsbackup\MRDN_Exchange\'';
DECLARE @name NVARCHAR(260) =
    @dir +
    N''MRDN_Exchange_'' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N''/'', N'''') +
    N''_'' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N'':'', N'''') +
    N''.trn'';

BACKUP LOG [MRDN_Exchange]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule @job_name = N'Backup_MRDN_Exchange_Log', @schedule_name = N'Backup_Every3Hours';
GO

EXEC msdb.dbo.sp_add_jobserver @job_name = N'Backup_MRDN_Exchange_Log', @server_name = N'(local)';
GO

-- ---------------------------------------------------------------------
-- Backup_WMS_WEB
-- ---------------------------------------------------------------------
DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Backup_WMS_WEB',
    @enabled = 1,
    @description = N'Полное резервирование WMS_WEB каждые 3 часа на \\wmsbackup\WMS_WEB\',
    @notify_level_eventlog = 2,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Backup_WMS_WEB',
    @step_id = 1,
    @step_name = N'BACKUP_WMS_WEB',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @dir  NVARCHAR(260) = N''\\wmsbackup\WMS_WEB\'';
DECLARE @name NVARCHAR(260) =
    @dir +
    N''WMS_WEB_'' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N''/'', N'''') +
    N''_'' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N'':'', N'''') +
    N''.bak'';

BACKUP DATABASE [WMS_WEB]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule @job_name = N'Backup_WMS_WEB', @schedule_name = N'Backup_Every3Hours';
GO

EXEC msdb.dbo.sp_add_jobserver @job_name = N'Backup_WMS_WEB', @server_name = N'(local)';
GO

-- ---------------------------------------------------------------------
-- Backup_WMS_WEB_Log
-- ---------------------------------------------------------------------
DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Backup_WMS_WEB_Log',
    @enabled = 1,
    @description = N'Копия журнала WMS_WEB каждые 3 часа (модель FULL)',
    @notify_level_eventlog = 2,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Backup_WMS_WEB_Log',
    @step_id = 1,
    @step_name = N'BACKUP_WMS_WEB_LOG',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @dir  NVARCHAR(260) = N''\\wmsbackup\WMS_WEB\'';
DECLARE @name NVARCHAR(260) = @dir + N''WMS_WEB_'' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N''/'', N'''') + N''_'' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N'':'', N'''') + N''.trn'';
BACKUP LOG [WMS_WEB] TO DISK = @name WITH INIT, CHECKSUM, STATS = 10;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule @job_name = N'Backup_WMS_WEB_Log', @schedule_name = N'Backup_Every3Hours';
GO

EXEC msdb.dbo.sp_add_jobserver @job_name = N'Backup_WMS_WEB_Log', @server_name = N'(local)';
GO

-- ---------------------------------------------------------------------
-- Cleanup_ConnectDB_7D
-- ---------------------------------------------------------------------
DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Cleanup_ConnectDB_7D',
    @enabled = 1,
    @description = N'Удаление .bak старше 7 дней в \\wmsbackup\ConnectDB\',
    @notify_level_eventlog = 2,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Cleanup_ConnectDB_7D',
    @step_id = 1,
    @step_name = N'CLEANUP_ConnectDB_7D',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,
    N''\\wmsbackup\ConnectDB\'',
    N''bak'',
    @cutoff,
    0;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule @job_name = N'Cleanup_ConnectDB_7D', @schedule_name = N'Cleanup_Daily_0100';
GO

EXEC msdb.dbo.sp_add_jobserver @job_name = N'Cleanup_ConnectDB_7D', @server_name = N'(local)';
GO

-- ---------------------------------------------------------------------
-- Cleanup_LV_MERIDIAN_7D
-- ---------------------------------------------------------------------
DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Cleanup_LV_MERIDIAN_7D',
    @enabled = 1,
    @description = N'Описание недоступно.',
    @notify_level_eventlog = 0,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Cleanup_LV_MERIDIAN_7D',
    @step_id = 1,
    @step_name = N'CLEANUP_7D',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,                              -- файлы резервных копий
    N''\\wmsbackup\LV_MERIDIAN\'',
    N''bak'',
    @cutoff,                        -- удалить старше 7 дней
    0;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule @job_name = N'Cleanup_LV_MERIDIAN_7D', @schedule_name = N'Cleanup_Daily_0100';
GO

EXEC msdb.dbo.sp_add_jobserver @job_name = N'Cleanup_LV_MERIDIAN_7D', @server_name = N'(local)';
GO

-- ---------------------------------------------------------------------
-- Cleanup_MRDN_Exchange_7D
-- ---------------------------------------------------------------------
DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Cleanup_MRDN_Exchange_7D',
    @enabled = 1,
    @description = N'Удаление .trn старше 7 дней в \\wmsbackup\MRDN_Exchange\',
    @notify_level_eventlog = 2,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Cleanup_MRDN_Exchange_7D',
    @step_id = 1,
    @step_name = N'CLEANUP_MRDN_Exchange_7D',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,
    N''\\wmsbackup\MRDN_Exchange\'',
    N''trn'',
    @cutoff,
    0;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule @job_name = N'Cleanup_MRDN_Exchange_7D', @schedule_name = N'Cleanup_Daily_0100';
GO

EXEC msdb.dbo.sp_add_jobserver @job_name = N'Cleanup_MRDN_Exchange_7D', @server_name = N'(local)';
GO

-- ---------------------------------------------------------------------
-- Cleanup_WMS_WEB_7D
-- ---------------------------------------------------------------------
DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Cleanup_WMS_WEB_7D',
    @enabled = 1,
    @description = N'Удаление .bak (шаг 1) и .trn (шаг 2) старше 7 дней в \\wmsbackup\WMS_WEB\',
    @notify_level_eventlog = 2,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Cleanup_WMS_WEB_7D',
    @step_id = 1,
    @step_name = N'CLEANUP_WMS_WEB_7D',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,
    N''\\wmsbackup\WMS_WEB\'',
    N''bak'',
    @cutoff,
    0;',
    @on_success_action = 3,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule @job_name = N'Cleanup_WMS_WEB_7D', @schedule_name = N'Cleanup_Daily_0100';
GO

EXEC msdb.dbo.sp_add_jobserver @job_name = N'Cleanup_WMS_WEB_7D', @server_name = N'(local)';
GO

EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Cleanup_WMS_WEB_7D',
    @step_id = 2,
    @step_name = N'CLEANUP_WMS_WEB_TRN_7D',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());
EXECUTE master.sys.xp_delete_file 0, N''\\wmsbackup\WMS_WEB\'', N''trn'', @cutoff, 0;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

-- =====================================================================
-- 3. ПРОВЕРКА ПОСЛЕ СОЗДАНИЯ  [R]
-- =====================================================================
SELECT j.name, j.enabled, s.step_id, s.step_name, s.subsystem, s.database_name,
       s.on_success_action, s.on_fail_action, sc.name AS schedule_name
FROM msdb.dbo.sysjobs j
JOIN msdb.dbo.sysjobsteps s      ON s.job_id = j.job_id
LEFT JOIN msdb.dbo.sysjobschedules js ON js.job_id = j.job_id
LEFT JOIN msdb.dbo.sysschedules sc    ON sc.schedule_id = js.schedule_id
WHERE j.name LIKE 'Backup[_]%' OR j.name LIKE 'Cleanup[_]%'
ORDER BY j.name, s.step_id;

-- Пробный запуск одного задания (создаст внеплановую копию) [W]:
-- EXEC msdb.dbo.sp_start_job @job_name = N'Backup_ConnectDB';
