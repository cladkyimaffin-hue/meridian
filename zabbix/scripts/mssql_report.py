import json, datetime, pyodbc

CS = ("DRIVER={ODBC Driver 18 for SQL Server};SERVER=192.168.12.153,1433;DATABASE=master;"
      "UID=zabbix_monitor;PWD=__MSSQL_MONITOR_PWD__;Encrypt=yes;TrustServerCertificate=yes;LoginTimeout=8")

conn = pyodbc.connect(CS)
cur = conn.cursor()
rep = {"generated": str(datetime.datetime.now()), "queries": {}}

def run(label, sql):
    try:
        cur.execute(sql)
        cols = [c[0] for c in cur.description]
        rep["queries"][label] = [dict(zip(cols, [str(v) for v in row])) for row in cur.fetchall()]
    except Exception as e:
        rep["queries"][label] = f"ERROR: {str(e)[:160]}"

run("version", "SELECT @@VERSION AS v, SERVERPROPERTY('MachineName') AS machine, "
               "SERVERPROPERTY('InstanceName') AS inst")

run("databases", "SELECT name, state_desc, recovery_model_desc, is_read_only, "
                 "log_reuse_wait_desc, is_auto_shrink_on, collation_name "
                 "FROM sys.databases ORDER BY name")

run("backups_all_types",
    "SELECT d.name AS dbname, "
    "MAX(CASE WHEN b.type='D' THEN b.backup_finish_date END) AS last_full, "
    "MAX(CASE WHEN b.type='I' THEN b.backup_finish_date END) AS last_diff, "
    "MAX(CASE WHEN b.type='L' THEN b.backup_finish_date END) AS last_log, "
    "SUM(CASE WHEN b.type='D' THEN 1 ELSE 0 END) AS full_cnt, "
    "SUM(CASE WHEN b.type='I' THEN 1 ELSE 0 END) AS diff_cnt, "
    "SUM(CASE WHEN b.type='L' THEN 1 ELSE 0 END) AS log_cnt "
    "FROM sys.databases d LEFT JOIN msdb.dbo.backupset b ON b.database_name=d.name "
    "GROUP BY d.name ORDER BY d.name")

run("files", "SELECT DB_NAME(database_id) AS dbname, type_desc, "
             "SUM(size)*8/1024.0 AS size_mb, "
             "MAX(CASE WHEN is_percent_growth=1 THEN 1 ELSE 0 END) AS percent_growth "
             "FROM sys.master_files GROUP BY DB_NAME(database_id), type_desc ORDER BY 1,2")

# per-DB log usage
loginfo = []
try:
    cur.execute("SELECT name FROM sys.databases WHERE database_id>4 AND state=0")
    dbs = [r[0] for r in cur.fetchall()]
except Exception as e:
    dbs, loginfo = [], [f"ERROR listing dbs: {str(e)[:120]}"]
for db in dbs:
    entry = {"db": db}
    try:
        cur.execute(f"USE [{db}]")
    except Exception as e:
        entry["use_error"] = str(e)[:100]
        loginfo.append(entry)
        continue
    try:
        cur.execute("SELECT percent_log_used, log_size_in_bytes/1048576.0, used_log_space_in_bytes/1048576.0 "
                    "FROM sys.dm_db_log_stats(DB_ID())")
        row = cur.fetchone()
        entry["percent_log_used"] = float(row[0]) if row[0] is not None else None
        entry["log_mb"] = round(float(row[1]), 1) if row[1] is not None else None
        entry["log_used_mb"] = round(float(row[2]), 1) if row[2] is not None else None
    except Exception as e:
        entry["dm_db_log_stats"] = f"ERROR: {str(e)[:120]}"
        try:
            cur.execute("DBCC SQLPERF(LOGSPACE) WITH NO_INFOMSGS")
            for row in cur.fetchall():
                if row[0] == db:
                    entry["dbcc_logspace"] = {"name": row[0], "log_size_mb": round(float(row[1]), 1),
                                              "log_used_pct": round(float(row[2]), 2),
                                              "status": row[3]}
        except Exception as e2:
            entry["dbcc_sqlperf"] = f"ERROR: {str(e2)[:120]}"
    loginfo.append(entry)
rep["queries"]["log_usage"] = loginfo

print(json.dumps(rep, ensure_ascii=False, indent=1))
conn.close()