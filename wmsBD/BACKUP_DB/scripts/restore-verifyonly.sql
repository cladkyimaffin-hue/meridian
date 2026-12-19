-- =====================================================================
-- wmsDB: проверка восстановимости копий — RESTORE VERIFYONLY
-- Класс риска: [R]. Ничего не восстанавливает, не изменяет и не удаляет.
-- Составлено 2026-12-19.
--
-- ВАЖНО: VERIFYONLY проверяет читаемость носителя и контрольные суммы,
-- но НЕ восстанавливает базу и не доказывает восстановимость.
-- Полноценная проверка — тестовое восстановление на wmsDB-TEST
-- (192.168.12.201), см. ../Восстановление-из-копий-wmsDB.md раздел 8.
--
-- Запускать в SSMS на WMSDB под учётной записью с правами на чтение
-- \\wmsbackup и выполнением RESTORE. Контекст: master.
-- =====================================================================

USE master;
GO

-- ---------------------------------------------------------------------
-- 1. Проверить одну конкретную копию
-- ---------------------------------------------------------------------
RESTORE VERIFYONLY
FROM DISK = N'\\wmsbackup\LV_MERIDIAN\LV_MERIDIAN_19122026_090000.bak';
GO

-- ---------------------------------------------------------------------
-- 2. Проверить цепочку FULL + LOG целиком (непрерывность LSN)
--    Порядок файлов важен: сначала полная, затем журналы по времени.
-- ---------------------------------------------------------------------
RESTORE VERIFYONLY
FROM DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_094827.bak',
     DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_001313.trn',
     DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_030000.trn',
     DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_060000.trn',
     DISK = N'\\wmsbackup\MRDN_Exchange\MRDN_Exchange_19122026_090000.trn';
GO

-- ---------------------------------------------------------------------
-- 3. Что внутри копии: тип, LSN, модель восстановления
--    BackupType: 1 = полная, 2 = журнал, 5 = дифференциальная
-- ---------------------------------------------------------------------
RESTORE HEADERONLY
FROM DISK = N'\\wmsbackup\LV_MERIDIAN\LV_MERIDIAN_19122026_090000.bak';
GO

-- ---------------------------------------------------------------------
-- 4. Логические имена файлов — отсюда брать имена для RESTORE ... MOVE
-- ---------------------------------------------------------------------
RESTORE FILELISTONLY
FROM DISK = N'\\wmsbackup\LV_MERIDIAN\LV_MERIDIAN_19122026_090000.bak';
GO

-- ---------------------------------------------------------------------
-- 5. Перебор ВСЕХ копий за сутки с записью результата в таблицу
--    Создаёт временную таблицу в tempdb — на боевые данные не влияет.
-- ---------------------------------------------------------------------
SET NOCOUNT ON;

IF OBJECT_ID('tempdb..#verify_result') IS NOT NULL DROP TABLE #verify_result;
CREATE TABLE #verify_result (
    database_name   NVARCHAR(128),
    backup_type     CHAR(1),
    finish_date     DATETIME,
    device          NVARCHAR(260),
    size_mb         DECIMAL(12,2),
    has_checksums   BIT,
    verify_status   NVARCHAR(20),
    error_message   NVARCHAR(2048)
);

DECLARE @db NVARCHAR(128), @type CHAR(1), @fin DATETIME,
        @dev NVARCHAR(260), @mb DECIMAL(12,2), @chk BIT, @sql NVARCHAR(MAX);

DECLARE c CURSOR LOCAL FAST_FORWARD FOR
    SELECT b.database_name, b.type, b.backup_finish_date,
           m.physical_device_name,
           CAST(b.backup_size / 1048576.0 AS DECIMAL(12,2)),
           b.has_backup_checksums
    FROM msdb.dbo.backupset b
    JOIN msdb.dbo.backupmediafamily m ON m.media_set_id = b.media_set_id
    WHERE b.backup_finish_date > DATEADD(DAY, -1, GETDATE())
      AND m.physical_device_name LIKE N'\\wmsbackup\%'   -- только реальные копии на шаре
    ORDER BY b.database_name, b.backup_finish_date;

OPEN c;
FETCH NEXT FROM c INTO @db, @type, @fin, @dev, @mb, @chk;
WHILE @@FETCH_STATUS = 0
BEGIN
    SET @sql = N'RESTORE VERIFYONLY FROM DISK = N''' + REPLACE(@dev, '''', '''''') + N''';';
    BEGIN TRY
        EXEC sp_executesql @sql;
        INSERT #verify_result VALUES (@db, @type, @fin, @dev, @mb, @chk, N'OK', NULL);
    END TRY
    BEGIN CATCH
        INSERT #verify_result VALUES (@db, @type, @fin, @dev, @mb, @chk, N'ERROR', ERROR_MESSAGE());
    END CATCH;
    FETCH NEXT FROM c INTO @db, @type, @fin, @dev, @mb, @chk;
END
CLOSE c; DEALLOCATE c;

SELECT database_name,
       CASE backup_type WHEN 'D' THEN N'полная' WHEN 'L' THEN N'журнал'
                        WHEN 'I' THEN N'дифф.' ELSE backup_type END AS type_desc,
       finish_date, size_mb, has_checksums, verify_status, error_message, device
FROM #verify_result
ORDER BY database_name, finish_date;

SELECT verify_status, COUNT(*) AS copies FROM #verify_result GROUP BY verify_status;

DROP TABLE #verify_result;
GO

-- ---------------------------------------------------------------------
-- 6. Результат, полученный 2026-12-19 (VERIFIED)
--    Блок 5 выполнен на живом сервере: проверено 24 копии, все OK, ошибок 0.
--    Все реальные копии на шаре прошли VERIFYONLY успешно:
--      LV_MERIDIAN    полные 00:00, 00:22, 03:00, 06:00, 09:00
--      MRDN_Exchange  полные 00:28:16, 09:48:27
--                     журналы 00:13:13, 03:00, 06:00, 09:00
--      WMS_WEB        полные 00:27:20, 03:00:01, 06:00:02, 09:00:02
--                     журналы 00:13:31, 09:52:57
--      ConnectDB      полная 09:08:00
--    Ошибки были только для удалённых локальных тестовых файлов
--    D:\BACKUP\__perm_test.bak, __q7.bak, __retry2.trn — строки о них
--    остались в msdb.dbo.backupset. Фильтр LIKE '\\wmsbackup\%'
--    в блоке 5 исключает такие записи.
--    В выборке две строки WMS_WEB полная 00:12:12 — дублирующиеся записи
--    backupset об одном запуске, обе указывают на существующий файл.
-- ---------------------------------------------------------------------
