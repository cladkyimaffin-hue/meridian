-- =====================================================================
-- wmsDB: шаги заданий резервного копирования (6 заданий)
-- Снято дословно с msdb.dbo.sysjobsteps.command 2026-12-19 11:24 (UTC+3)
-- Сервер: WMSDB = 192.168.12.153, SQL Server 2019 Standard 15.0.2000.5
-- Хранилище: \\wmsbackup = wmsbackup.local = 192.168.12.157 (Synology, SMB 445)
-- Контекст выполнения всех шагов: master. Владелец заданий: sa.
-- Исполняется службой Агент SQL Server под NT Service\SQLSERVERAGENT.
--
-- КЛАСС РИСКА: [W] каждый блок создаёт внеплановую копию базы на \\wmsbackup
-- Это тексты шагов заданий. Запускать по одному блоку, осознанно.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Задание: Backup_ConnectDB | шаг 1: BACKUP_ConnectDB
-- subsystem=TSQL  database_name=master  on_success_action=1  on_fail_action=2
-- ---------------------------------------------------------------------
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
GO

-- ---------------------------------------------------------------------
-- Задание: Backup_LV_MERIDIAN | шаг 1: BACKUP_LV_MERIDIAN
-- subsystem=TSQL  database_name=master  on_success_action=1  on_fail_action=2
-- ---------------------------------------------------------------------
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
GO

-- ---------------------------------------------------------------------
-- Задание: Backup_MRDN_Exchange_Full | шаг 1: BACKUP_MRDN_Exchange_FULL
-- subsystem=TSQL  database_name=master  on_success_action=1  on_fail_action=2
-- ---------------------------------------------------------------------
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
GO

-- ---------------------------------------------------------------------
-- Задание: Backup_MRDN_Exchange_Log | шаг 1: BACKUP_MRDN_Exchange_LOG
-- subsystem=TSQL  database_name=master  on_success_action=1  on_fail_action=2
-- ---------------------------------------------------------------------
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
GO

-- ---------------------------------------------------------------------
-- Задание: Backup_WMS_WEB | шаг 1: BACKUP_WMS_WEB
-- subsystem=TSQL  database_name=master  on_success_action=1  on_fail_action=2
-- ---------------------------------------------------------------------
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
GO

-- ---------------------------------------------------------------------
-- Задание: Backup_WMS_WEB_Log | шаг 1: BACKUP_WMS_WEB_LOG
-- subsystem=TSQL  database_name=master  on_success_action=1  on_fail_action=2
-- ---------------------------------------------------------------------
DECLARE @dir  NVARCHAR(260) = N'\\wmsbackup\WMS_WEB\';
DECLARE @name NVARCHAR(260) = @dir + N'WMS_WEB_' +
    REPLACE(CONVERT(NVARCHAR(10), GETDATE(), 103), N'/', N'') + N'_' +
    REPLACE(CONVERT(NVARCHAR(8),  GETDATE(), 108), N':', N'') + N'.trn';
BACKUP LOG [WMS_WEB] TO DISK = @name WITH INIT, CHECKSUM, STATS = 10;
GO

