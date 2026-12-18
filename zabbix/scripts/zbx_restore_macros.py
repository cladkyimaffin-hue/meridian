import json, urllib.request
API="http://localhost:8090/api_jsonrpc.php"
def call(m,p,a=None):
    b=json.dumps({"jsonrpc":"2.0","method":m,"params":p,"id":1}).encode()
    h={"Content-Type":"application/json"}
    if a: h["Authorization"]=f"Bearer {a}"
    r=urllib.request.Request(API,data=b,headers=h)
    with urllib.request.urlopen(r,timeout=30) as x: resp=json.loads(x.read())
    if "error" in resp: raise SystemExit(f"{m}: {json.dumps(resp['error'],ensure_ascii=False)}")
    return resp["result"]

A=call("user.login",{"username":"Admin","password": "__ZABBIX_API_PWD__"})
hid=call("host.get",{"output":["hostid"],"filter":{"host":"WMSDB-MSSQL"}},A)[0]["hostid"]

MSSQL_HOST="192.168.12.153"
macros=[
 {"macro":"{$MSSQL.URI}","value":f"sqlserver://{MSSQL_HOST}:1433"},
 {"macro":"{$MSSQL.USER}","value":"zabbix_monitor"},
 {"macro":"{$MSSQL.PASSWORD}","value":"__MSSQL_MONITOR_PWD__"},
 {"macro":"{$MSSQL.HOST}","value":MSSQL_HOST},
 {"macro":"{$MSSQL.PORT}","value":"1433"},
 {"macro":"{$MSSQL.BACKUP_FULL.WARN}","value":"4h"},
 {"macro":"{$MSSQL.BACKUP_FULL.CRIT}","value":"6h"},
 {"macro":"{$MSSQL.BACKUP_DIFF.USED}","value":"0"},
 {"macro":"{$MSSQL.BACKUP_LOG.USED}","value":"0"},
 {"macro":"{$MSSQL.PAGE_READS.MAX}","value":"5000"},
 {"macro":"{$MSSQL.PAGE_WRITES.MAX}","value":"5000"},
 {"macro":"{$MSSQL.LOCK_TIMEOUTS.MAX}","value":"100"},
 {"macro":"{$MSSQL.PERCENT_COMPILATIONS.MAX}","value":"50"},
 {"macro":"{$MSSQL.PERCENT_RECOMPILATIONS.MAX}","value":"50"},
 {"macro":"{$MSSQL.JOB_DURATION.WARN}","value":"24h"},
 {"macro":"{$MSSQL.JOB.NOT_MATCHES}","value":".*"},
 {"macro":"{$MSSQL.QUORUM.MEMBER.DISCOVERY.NAME.NOT_MATCHES}","value":".*"},
 {"macro":"{$MSSQL.WORK_FILES.MAX}","value":"1000"},
 {"macro":"{$MSSQL.WORK_TABLES.MAX}","value":"500"},
 {"macro":"{$MSSQL.LOCK_REQUESTS.MAX}","value":"20000"},
 {"macro":"{$MSSQL.LOG_FLUSH_WAITS.MAX}","value":"50"},
]
call("host.update",{"hostid":hid,"macros":macros},A)
h=call("host.get",{"output":["hostid","host","macros"],"selectMacros":["macro","value"],"hostids":[hid]},A)[0]
got={m["macro"]:m["value"] for m in h.get("macros",[])}
print(f"host {h['host']} ({hid}): macros in API = {len(got)}")
missing=[m["macro"] for m in macros if m["macro"] not in got]
wrong=[(m["macro"],got[m["macro"]]) for m in macros if m["macro"] in got and got[m["macro"]]!=m["value"]]
print("missing:",missing or "none")
print("wrong values:",wrong or "none")
