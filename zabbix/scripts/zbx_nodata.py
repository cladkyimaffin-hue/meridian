import json, urllib.request

API = "http://localhost:8090/api_jsonrpc.php"

def call(method, params, auth=None):
    body = json.dumps({"jsonrpc":"2.0","method":method,"params":params,"id":1}).encode()
    h = {"Content-Type":"application/json"}
    if auth: h["Authorization"] = f"Bearer {auth}"
    req = urllib.request.Request(API, data=body, headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.loads(r.read())
    if "error" in resp:
        raise SystemExit(f"API error {method}: {json.dumps(resp['error'], ensure_ascii=False)}")
    return resp["result"]

AUTH = call("user.login", {"username":"Admin","password": "__ZABBIX_API_PWD__"})
HOST = "WMSDB-MSSQL"

triggers = [
    (f'nodata(/"{HOST}"/mssql.backup.full["WMS_WEB"],3h)=1',
     'MSSQL: WMS_WEB - нет данных о Full-бэкапе (бэкапы отсутствуют)', 4,
     [{"tag":"backup","value":"missing"}],
     'База WMS_WEB в модели восстановления FULL, но в msdb.dbo.backupset нет ни одной записи о бэкапе. '
     'Элемент mssql.backup.full["WMS_WEB"] не получает значений, поэтому штатный триггер шаблона '
     '"Full backup is old" на эту базу молча не срабатывает. Этот NODATA-триггер закрывает брешь.'),
    (f'nodata(/"{HOST}"/mssql.uptime,15m)=1',
     'MSSQL: сбор метрик не работает (плагин не отдаёт данные)', 3,
     [{"tag":"collector","value":"broken"}],
     'mssql.uptime - зависимый элемент от mssql.perfcounter.get (опрос каждую минуту). Если плагин MSSQL, '
     'логин zabbix_monitor или сеть до 192.168.12.153:1433 сломаются, элементы перестанут обновляться, '
     'а TCP-триггер шаблона "Service is unavailable" при этом молчит.'),
]

for expr, name, prio, tags, desc in triggers:
    for quoted in (True, False):
        e = expr if quoted else expr.replace(f'/"{HOST}"/', f'/{HOST}/')
        params = {"description": name, "expression": e, "priority": prio,
                  "tags": tags, "manual_close": "0"}
        try:
            res = call("trigger.create", params, AUTH)
            print(f"CREATED triggerid={res['triggerids'][0]} prio={prio}")
            print(f"  name: {name}")
            print(f"  expr: {e}")
            break
        except SystemExit as err:
            print(f"  failed (quoted={quoted}): {str(err)[:160]}")
            if not quoted:
                raise
