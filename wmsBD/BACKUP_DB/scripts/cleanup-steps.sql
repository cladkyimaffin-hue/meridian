-- =====================================================================
-- wmsDB: шаги заданий ротации (4 задания, 5 шагов)
-- Снято дословно с msdb.dbo.sysjobsteps.command 2026-12-19 11:24 (UTC+3)
-- Сервер: WMSDB = 192.168.12.153, SQL Server 2019 Standard 15.0.2000.5
-- Хранилище: \\wmsbackup = wmsbackup.local = 192.168.12.157 (Synology, SMB 445)
-- Контекст выполнения всех шагов: master. Владелец заданий: sa.
-- Исполняется службой Агент SQL Server под NT Service\SQLSERVERAGENT.
--
-- КЛАСС РИСКА: [D] каждый блок УДАЛЯЕТ файлы копий старше 7 суток на общем хранилище. Не запускать без подтверждения администратора
-- Это тексты шагов заданий. Запускать по одному блоку, осознанно.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Задание: Cleanup_ConnectDB_7D | шаг 1: CLEANUP_ConnectDB_7D
-- subsystem=TSQL  database_name=master  on_success_action=1  on_fail_action=2
-- ---------------------------------------------------------------------
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,
    N'\\wmsbackup\ConnectDB\',
    N'bak',
    @cutoff,
    0;
GO

-- ---------------------------------------------------------------------
-- Задание: Cleanup_LV_MERIDIAN_7D | шаг 1: CLEANUP_7D
-- subsystem=TSQL  database_name=master  on_success_action=1  on_fail_action=2
-- ---------------------------------------------------------------------
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,                              -- файлы резервных копий
    N'\\wmsbackup\LV_MERIDIAN\',
    N'bak',
    @cutoff,                        -- удалить старше 7 дней
    0;
GO

-- ---------------------------------------------------------------------
-- Задание: Cleanup_MRDN_Exchange_7D | шаг 1: CLEANUP_MRDN_Exchange_7D
-- subsystem=TSQL  database_name=master  on_success_action=1  on_fail_action=2
-- ---------------------------------------------------------------------
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,
    N'\\wmsbackup\MRDN_Exchange\',
    N'trn',
    @cutoff,
    0;
GO

-- ---------------------------------------------------------------------
-- Задание: Cleanup_WMS_WEB_7D | шаг 1: CLEANUP_WMS_WEB_7D
-- subsystem=TSQL  database_name=master  on_success_action=3  on_fail_action=2
-- ---------------------------------------------------------------------
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());

EXECUTE master.sys.xp_delete_file
    0,
    N'\\wmsbackup\WMS_WEB\',
    N'bak',
    @cutoff,
    0;
GO

-- ---------------------------------------------------------------------
-- Задание: Cleanup_WMS_WEB_7D | шаг 2: CLEANUP_WMS_WEB_TRN_7D
-- subsystem=TSQL  database_name=master  on_success_action=1  on_fail_action=2
-- ---------------------------------------------------------------------
DECLARE @cutoff DATETIME = DATEADD(DAY, -7, GETDATE());
EXECUTE master.sys.xp_delete_file 0, N'\\wmsbackup\WMS_WEB\', N'trn', @cutoff, 0;
GO

