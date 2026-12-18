import json, urllib.request, sys

API = "http://localhost:8090/api_jsonrpc.php"
AUTH = None

def call(method, params, auth=None):
    body = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
    headers = {"Content-Type": "application/json"}
    tok = auth if auth is not None else AUTH
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    req = urllib.request.Request(API, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.loads(r.read())
    if "error" in resp:
        raise SystemExit(f"API error in {method}: {resp['error']}")
    return resp["result"]

AUTH = call("user.login", {"username": "Admin", "password": "__ZABBIX_API_PWD__"})

HOST_NAME = "WMSDB-MSSQL"
MSSQL_HOST = "192.168.12.153"
URI = f"sqlserver://{MSSQL_HOST}:1433"

groups = call("hostgroup.get", {"output": ["groupid", "name"], "filter": {"name": "Databases"}})
gid = groups[0]["groupid"]
tmpl = call("template.get", {"output": ["templateid", "host", "name"],
                             "filter": {"host": "MSSQL by Zabbix agent 2"}})
tid = tmpl[0]["templateid"]
print(f"group Databases={gid}, template={tmpl[0]['host']} ({tid})")

macros = [
    {"macro": "{$MSSQL.URI}", "value": URI},
    {"macro": "{$MSSQL.USER}", "value": "zabbix_monitor"},
    {"macro": "{$MSSQL.PASSWORD}", "value": "__MSSQL_MONITOR_PWD__"},
    {"macro": "{$MSSQL.HOST}", "value": MSSQL_HOST},
    {"macro": "{$MSSQL.PORT}", "value": "1433"},
    # реальный ритм бэкапов LV_MERIDIAN: FULL каждые 3 часа
    {"macro": "{$MSSQL.BACKUP_FULL.WARN}", "value": "4h"},
    {"macro": "{$MSSQL.BACKUP_FULL.CRIT}", "value": "6h"},
    # дифференциальных бэкапов нет - не алертить на их отсутствие
    {"macro": "{$MSSQL.BACKUP_DIFF.USED}", "value": "0"},
    # приглушение шумных триггеров
    {"macro": "{$MSSQL.PAGE_READS.MAX}", "value": "5000"},
    {"macro": "{$MSSQL.PAGE_WRITES.MAX}", "value": "5000"},
    {"macro": "{$MSSQL.LOCK_TIMEOUTS.MAX}", "value": "100"},
    {"macro": "{$MSSQL.PERCENT_COMPILATIONS.MAX}", "value": "50"},
    {"macro": "{$MSSQL.PERCENT_RECOMPILATIONS.MAX}", "value": "50"},
    {"macro": "{$MSSQL.JOB_DURATION.WARN}", "value": "24h"},
    # отключаем обнаружение джоб и членов кворума (джоб-мастер падает из-за прав)
    {"macro": "{$MSSQL.JOB.NOT_MATCHES}", "value": ".*"},
    {"macro": "{$MSSQL.QUORUM.MEMBER.DISCOVERY.NAME.NOT_MATCHES}", "value": ".*"},
]

existing = call("host.get", {"output": ["hostid", "host"], "filter": {"host": HOST_NAME}})
if existing:
    hid = existing[0]["hostid"]
    print(f"host already exists: {HOST_NAME} ({hid})")
    call("host.update", {"hostid": hid, "macros": macros})
else:
    params = {
        "host": HOST_NAME,
        "name": HOST_NAME,
        "groups": [{"groupid": gid}],
        "interfaces": [{"main": "1", "type": 1, "useip": "1",
                        "ip": "127.0.0.1", "dns": "", "port": "10050"}],
        "macros": macros,
    }
    res = call("host.create", params)
    hid = res["hostids"][0]
    print(f"host created: {HOST_NAME} ({hid})")

call("host.update", {"hostid": hid, "templates": [{"templateid": tid}]})
print(f"template linked to {HOST_NAME}")

hosts = call("host.get", {"output": ["hostid", "host", "name"], "selectInterfaces": ["ip", "port"],
                          "selectParentTemplates": ["name"], "hostids": [hid]})
print(json.dumps(hosts[0], ensure_ascii=False, indent=1))