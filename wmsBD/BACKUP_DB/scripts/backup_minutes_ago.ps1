# =====================================================================
# wmsDB: D:\ZabbixChecks\backup_minutes_ago.ps1
# Копия рабочего скрипта (588 байт, 17.08.2026 08:26:50) с ПЛЕЙСХОЛДЕРОМ
# вместо пароля. Оригинал лежит на сервере wmsDB (192.168.12.153).
# Этот документирующий блок добавлен при переносе в репозиторий;
# тело скрипта совпадает с оригиналом, кроме значения пароля.
#
# Назначение: вернуть число минут с последней успешной ПОЛНОЙ копии
# базы LV_MERIDIAN. Возвращает -1, если копий нет.
#
# Вызывается агентом Zabbix на wmsDB через UserParameter:
#   UserParameter=lvmeridian.backup.minutes_ago,C:\Windows\System32\
#     WindowsPowerShell\v1.0\powershell.exe -NoProfile -ExecutionPolicy
#     Bypass -File "d:\ZabbixChecks\backup_minutes_ago.ps1"
#
# Класс риска: [R] — только чтение msdb.
# Покрывает ТОЛЬКО LV_MERIDIAN. Остальные базы закрывает плагин MSSQL
# на сервере Zabbix (wmswifi), см. ../Мониторинг-резервного-копирования-Zabbix.md
#
# БЕЗОПАСНОСТЬ: в оригинале пароль учётной записи adm (sysadmin) лежит
# открытым текстом. Требуется ротация и вынос секрета. Значение пароля
# в репозиторий не записывается — хранится на сервере и в приватном
# репозитории meridian-secrets.
# =====================================================================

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
