-- =====================================================================
-- wmsDB: добавить WITH CHECKSUM в шаги резервного копирования
-- 9 шагов в 7 заданиях SQL Agent, 2026-12-19
--
-- Зачем: копии делались с WITH INIT, STATS = 10 — без контрольных сумм.
-- Из-за этого RESTORE VERIFYONLY ничего не проверяет кроме читаемости
-- носителя, а RESTORE ... WITH CHECKSUM вообще невозможен: ошибка 3187
-- «резервный набор данных не содержит данных контрольной суммы».
-- Проверено на 31 копии за сутки — has_backup_checksums = 0 у всех.
--
-- WITH CHECKSUM заставляет сервер вычислить контрольную сумму каждого
-- читаемого страницы во время копирования и записать её в заголовок.
-- Дальше RESTORE VERIFYONLY ... WITH CHECKSUM сверяет эти суммы, а
-- RESTORE ... WITH CHECKSUM — проверяет их и при разворачивании.
--
-- Составлено 2026-12-19. КЛАСС РИСКА: [W] — меняет команды шагов
-- заданий на production. Ни одно задание не пересоздаётся, меняется
-- только текст команды через REPLACE по одному узнаваемому месту.
--
-- Скрипт идемпотентен: при повторном запуске шаблон
-- 'WITH INIT, STATS = 10' уже не найдётся и ничего не изменится.
--
-- Что меняется (ровно одно место в каждой команде):
--   было:  WITH INIT, STATS = 10
--   стало: WITH INIT, CHECKSUM, STATS = 10
--
-- Затронутые задания и шаги:
--   Backup_ConnectDB            шаг 1  BACKUP_ConnectDB
--   Backup_LV_MERIDIAN          шаг 1  BACKUP_LV_MERIDIAN
--   Backup_MRDN_Exchange_Full   шаг 1  BACKUP_MRDN_Exchange_FULL
--   Backup_MRDN_Exchange_Log    шаг 1  BACKUP_MRDN_Exchange_LOG
--   Backup_SystemDB_EveryDay    шаги 1-3  BACKUP_master / msdb / model
--   Backup_WMS_WEB              шаг 1  BACKUP_WMS_WEB
--   Backup_WMS_WEB_Log          шаг 1  BACKUP_WMS_WEB_LOG
-- Шаги CLEANUP_* не содержат BACKUP и не затрагиваются.
--
-- Что это меняет по поведению:
--   1. Копии, снятые после применения, получают has_backup_checksums = 1.
--      Старые копии остаются без сумм — RESTORE ... WITH CHECKSUM по ним
--      так и будет падать с 3187. Это нормально, они вычищаются за 7 суток.
--   2. Если в базе есть повреждённая страница, задание теперь ПАДАЕТ
--      вместо тихого создания неполноценной копии. Это задумано: о сбое
--      видно в истории заданий и в Zabbix.
--   3. Копирование чуть дольше и чуть больше читает страницы.
--
-- Предварительные условия: служба SQL Server Agent запущена; прав на
-- sp_update_jobstep / UPDATE по msdb.dbo.sysjobsteps хватает владельцу
-- заданий (sa).
--
-- Откат (вернуть прежний вид шагов):
--   UPDATE msdb.dbo.sysjobsteps
--   SET command = REPLACE(command, N'WITH INIT, CHECKSUM, STATS = 10',
--                              N'WITH INIT, STATS = 10')
--   WHERE command LIKE N'%BACKUP %'
--     AND command LIKE N'%WITH INIT, CHECKSUM, STATS = 10%';
--   Уже снятые копии при откате НЕ меняются: контрольные суммы в них
--   остаются, и это ни на что не влияет.
-- =====================================================================

USE msdb;
GO

-- =====================================================================
-- 1. ЧТО БУДЕТ ИЗМЕНЕНО (запустить и посмотреть до применения)
-- =====================================================================

SELECT j.name AS job_name,
       s.step_id,
       s.step_name,
       CASE WHEN s.command LIKE N'%WITH INIT, CHECKSUM, STATS = 10%'
            THEN N'уже с CHECKSUM'
            WHEN s.command LIKE N'%WITH INIT, STATS = 10%'
            THEN N'будет добавлен CHECKSUM'
            ELSE N'нет знакомого шаблона — смотреть вручную'
       END AS action
FROM msdb.dbo.sysjobsteps AS s
JOIN msdb.dbo.sysjobs     AS j ON j.job_id = s.job_id
WHERE s.command LIKE N'%BACKUP %'
ORDER BY j.name, s.step_id;
GO

-- =====================================================================
-- 2. ПРИМЕНИТЬ
-- =====================================================================

UPDATE msdb.dbo.sysjobsteps
SET command = REPLACE(command,
                      N'WITH INIT, STATS = 10',
                      N'WITH INIT, CHECKSUM, STATS = 10')
WHERE command LIKE N'%BACKUP %'
  AND command LIKE N'%WITH INIT, STATS = 10%';
GO

-- =====================================================================
-- 3. ПРОВЕРИТЬ
-- =====================================================================

-- Должно остаться 0 строк с прежним шаблоном.
SELECT j.name AS job_name, s.step_id, s.step_name
FROM msdb.dbo.sysjobsteps AS s
JOIN msdb.dbo.sysjobs     AS j ON j.job_id = s.job_id
WHERE s.command LIKE N'%BACKUP %'
  AND s.command LIKE N'%WITH INIT, STATS = 10%'
  AND s.command NOT LIKE N'%WITH INIT, CHECKSUM, STATS = 10%';
GO

-- Должно быть 9 строк.
SELECT j.name AS job_name, s.step_id, s.step_name
FROM msdb.dbo.sysjobsteps AS s
JOIN msdb.dbo.sysjobs     AS j ON j.job_id = s.job_id
WHERE s.command LIKE N'%WITH INIT, CHECKSUM, STATS = 10%'
ORDER BY j.name, s.step_id;
GO

-- =====================================================================
-- 4. КОНТРОЛЬНАЯ ПРОВЕРКА КОПИИ
-- =====================================================================
-- Снять одну копию (например, заданием Backup_SystemDB_EveryDay) и
-- сверить, что суммы записались, а затем что они читаются обратно:
--
--   SELECT database_name, backup_finish_date, has_backup_checksums, is_damaged
--   FROM msdb.dbo.backupset
--   WHERE backup_start_date > DATEADD(hour, -1, GETDATE())
--   ORDER BY backup_finish_date DESC;
--
--   RESTORE VERIFYONLY FROM DISK = N'\\wmsbackup\SYSTEM\model_<файл>.bak'
--   WITH CHECKSUM;
--
-- has_backup_checksums = 1 и успешный VERIFYONLY означают, что задача
-- выполнена. У старых копий has_backup_checksums = 0, и VERIFYONLY ...
-- WITH CHECKSUM по ним вернёт ошибку 3187 — это ожидаемо.
-- =====================================================================
