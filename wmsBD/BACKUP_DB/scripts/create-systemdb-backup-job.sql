-- =====================================================================
-- wmsDB: задание резервного копирования системных баз
-- master + msdb + model в \\wmsbackup\SYSTEM\, ежедневно в 23:30
--
-- Зачем: без копий master и msdb сервер с нуля не восстанавливается.
-- master даёт список баз, файловые пути и права; msdb — все задания
-- SQL Agent, расписания, операторы и историю резервного копирования.
-- model — шаблон новых баз, копируется заодно (крошечный).
--
-- Составлено 2026-12-19. КЛАСС РИСКА: [W] — создаёт задание
-- и расписание на production. Скрипт НЕ идемпотентен: при
-- существующих именах sp_add_job / sp_add_schedule вернут ошибку.
-- Перед запуском проверить:
--
--   SELECT name FROM msdb.dbo.sysjobs WHERE name = 'Backup_SystemDB_EveryDay';
--   SELECT name FROM msdb.dbo.sysschedules WHERE name = 'Backup_SystemDB_Daily_2330';
--
-- Предварительные условия:
--   1. Служба SQL Server Agent запущена (NT Service\SQLSERVERAGENT).
--   2. Служба SQL Server работает под .\sqlbackup, и на Synology
--      существует совпадающая учётная запись с тем же паролем.
--   3. Папка \\wmsbackup\SYSTEM\ создана и доступна на запись.
--   4. Права на выполнение xp_delete_file есть у владельца задания (sa).
--
-- Откат:
--   EXEC msdb.dbo.sp_delete_job @job_name = N'Backup_SystemDB_EveryDay';
--   EXEC msdb.dbo.sp_delete_schedule @schedule_name = N'Backup_SystemDB_Daily_2330';
--   Файлы копий в \\wmsbackup\SYSTEM\ при откате НЕ удаляются.
-- =====================================================================

USE msdb;
GO

-- =====================================================================
-- 1. РАСПИСАНИЕ
-- =====================================================================

-- Backup_SystemDB_Daily_2330 — ежедневно в 23:30:00 (локально UTC+3).
-- Время выбрано в разрыве между запусками Backup_Every3Hours
-- (21:00 и 00:00) и вне окна очистки (01:00).
EXEC msdb.dbo.sp_add_schedule
    @schedule_name        = N'Backup_SystemDB_Daily_2330',
    @enabled              = 1,
    @freq_type            = 4,
    @freq_interval        = 1,
    @freq_subday_type     = 1,
    @freq_subday_interval = 0,
    @freq_relative_interval = 0,
    @freq_recurrence_factor = 0,
    @active_start_date    = 20261219,
    @active_end_date      = 99991231,
    @active_start_time    = 233000,
    @active_end_time      = 235959;
GO

-- Коды: freq_type 4 = ежедневно; freq_subday_type 1 = один раз в день,
--       2 = секунды, 4 = минуты, 8 = часы. active_start_time = ЧЧММСС.

-- =====================================================================
-- 2. ЗАДАНИЕ
-- =====================================================================

DECLARE @jobId BINARY(16);

EXEC msdb.dbo.sp_add_job
    @job_name = N'Backup_SystemDB_EveryDay',
    @enabled = 1,
    @owner_login_name = N'sa',
    @description = N'Полное резервирование системных баз master, msdb и model ежедневно в 23:30 на \\wmsbackup\SYSTEM\ + удаление .bak старше 7 дней',
    @notify_level_eventlog = 2,
    @notify_level_email = 0,
    @delete_level = 0,
    @job_id = @jobId OUTPUT;
GO

-- Шаг 1: master
EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Backup_SystemDB_EveryDay',
    @step_id = 1,
    @step_name = N'BACKUP_master',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @dir  NVARCHAR(260) = N''\\wmsbackup\SYSTEM\'';
DECLARE @name NVARCHAR(260) =
    @dir +
    N''master_'' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N''/'', N'''') +
    N''_'' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N'':'', N'''') +
    N''.bak'';

BACKUP DATABASE [master]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;',
    @on_success_action = 3,
    @on_fail_action = 2;
GO

-- Шаг 2: msdb
EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Backup_SystemDB_EveryDay',
    @step_id = 2,
    @step_name = N'BACKUP_msdb',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @dir  NVARCHAR(260) = N''\\wmsbackup\SYSTEM\'';
DECLARE @name NVARCHAR(260) =
    @dir +
    N''msdb_'' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N''/'', N'''') +
    N''_'' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N'':'', N'''') +
    N''.bak'';

BACKUP DATABASE [msdb]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;',
    @on_success_action = 3,
    @on_fail_action = 2;
GO

-- Шаг 3: model
EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Backup_SystemDB_EveryDay',
    @step_id = 3,
    @step_name = N'BACKUP_model',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @dir  NVARCHAR(260) = N''\\wmsbackup\SYSTEM\'';
DECLARE @name NVARCHAR(260) =
    @dir +
    N''model_'' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N''/'', N'''') +
    N''_'' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N'':'', N'''') +
    N''.bak'';

BACKUP DATABASE [model]
TO DISK = @name
WITH INIT, CHECKSUM, STATS = 10;',
    @on_success_action = 3,
    @on_fail_action = 2;
GO

-- Шаг 4: ротация — удалить .bak старше 7 дней.
-- on_success_action = 1: последний шаг, завершить задание успешно.
EXEC msdb.dbo.sp_add_jobstep
    @job_name = N'Backup_SystemDB_EveryDay',
    @step_id = 4,
    @step_name = N'CLEANUP_SYSTEM_7D',
    @subsystem = N'TSQL',
    @database_name = N'master',
    @command = N'DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());
EXECUTE master.sys.xp_delete_file 0, N''\\wmsbackup\SYSTEM\'', N''bak'', @cutoff, 0;',
    @on_success_action = 1,
    @on_fail_action = 2;
GO

EXEC msdb.dbo.sp_attach_schedule
    @job_name     = N'Backup_SystemDB_EveryDay',
    @schedule_name = N'Backup_SystemDB_Daily_2330';
GO

EXEC msdb.dbo.sp_add_jobserver
    @job_name     = N'Backup_SystemDB_EveryDay',
    @server_name  = N'(local)';
GO

-- =====================================================================
-- 3. ПРОВЕРКА ПОСЛЕ СОЗДАНИЯ  [R]
-- =====================================================================
SELECT j.name, j.enabled, j.owner_sid, s.step_id, s.step_name, s.subsystem,
       s.database_name, s.on_success_action, s.on_fail_action,
       sc.name AS schedule_name, sc.active_start_time
FROM msdb.dbo.sysjobs j
JOIN msdb.dbo.sysjobsteps s           ON s.job_id = j.job_id
LEFT JOIN msdb.dbo.sysjobschedules js ON js.job_id = j.job_id
LEFT JOIN msdb.dbo.sysschedules sc    ON sc.schedule_id = js.schedule_id
WHERE j.name = N'Backup_SystemDB_EveryDay'
ORDER BY s.step_id;

-- Пробный запуск (создаст внеплановые копии) [W]:
-- EXEC msdb.dbo.sp_start_job @job_name = N'Backup_SystemDB_EveryDay';
