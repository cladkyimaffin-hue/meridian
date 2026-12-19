# =====================================================================
# wmsDB: D:\ZabbixChecks\backup_last_run_status.ps1
# Копия рабочего скрипта (805 байт, 17.08.2026 22:35:48) с ПЛЕЙСХОЛДЕРОМ
# вместо пароля. Оригинал лежит на сервере wmsDB (192.168.12.153).
# Этот документирующий блок добавлен при переносе в репозиторий;
# тело скрипта совпадает с оригиналом, кроме значения пароля.
#
# Назначение: вернуть run_status последнего запуска задания
# Backup_LV_MERIDIAN. Коды: 1 = успех, 0 = ошибка, -1 = запусков не было.
#
# Вызывается агентом Zabbix на wmsDB через UserParameter:
#   UserParameter=lvmeridian.backup.last_run_status,C:\Windows\System32\
#     WindowsPowerShell\v1.0\powershell.exe -NoProfile -ExecutionPolicy
#     Bypass -File "d:\ZabbixChecks\backup_last_run_status.ps1"
#
# Класс риска: [R] — только чтение msdb.
# Покрывает ТОЛЬКО задание Backup_LV_MERIDIAN. Остальные задания
# закрывает плагин MSSQL на сервере Zabbix (wmswifi) через LLD заданий.
#
# step_id = 0 — итоговая запись о задании в целом, а не об отдельном шаге.
#
# БЕЗОПАСНОСТЬ: в оригинале пароль учётной записи adm (sysadmin) лежит
# открытым текстом. Требуется ротация и вынос секрета. Значение пароля
# в репозиторий не записывается — хранится на сервере и в приватном
# репозитории meridian-secrets.
# =====================================================================

$connStr = 'Server=WMSDB;Database=master;User Id=adm;Password=<ПАРОЛЬ>;'
$q = @'
SELECT TOP (1) h.run_status
FROM msdb.dbo.sysjobs j
JOIN msdb.dbo.sysjobhistory h ON h.job_id = j.job_id
WHERE j.name = N'Backup_LV_MERIDIAN'
  AND h.step_id = 0
ORDER BY h.run_date DESC, h.run_time DESC;
'@
$cn = New-Object System.Data.SqlClient.SqlConnection $connStr
$cn.Open()
$cmd = $cn.CreateCommand()
$cmd.CommandText = $q
$cmd.CommandTimeout = 15
$val = $cmd.ExecuteScalar()
$cn.Close()
if ($null -eq $val) { Write-Output -1 } else { Write-Output ([int]$val) }
