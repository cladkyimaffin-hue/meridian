import json, urllib.request

API = "http://localhost:8090/api_jsonrpc.php"
AUTH = None

def call(method, params):
    body = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
    req = urllib.request.Request(API, data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {AUTH}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.loads(r.read())
    if "error" in resp:
        raise SystemExit(f"API error {method}: {resp['error']}")
    return resp["result"]

def login():
    global AUTH
    body = json.dumps({"jsonrpc": "2.0", "method": "user.login",
                       "params": {"username": "Admin", "password": "__ZABBIX_API_PWD__"}, "id": 1}).encode()
    req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        AUTH = json.loads(r.read())["result"]

login()

out = {}
hosts = call("host.get", {"output": ["hostid", "host", "name"],
                          "filter": {"host": ["WMSDB-MSSQL", "WMSDB"]}})
for h in hosts:
    hid = h["hostid"]
    items = call("item.get", {"output": ["itemid", "name", "key_", "state", "value_type",
                                         "delay", "lastvalue", "lastclock", "error"],
                              "hostids": [hid], "searchStrict": {"error": ""},
                              "sortfield": "name"})
    all_items = call("item.get", {"output": ["itemid"], "hostids": [hid]})
    unsupported = [i for i in items if i.get("error")]
    out[h["host"]] = {
        "hostid": hid,
        "items_total": len(all_items),
        "items_with_error": len(unsupported),
        "errors": [(i["key_"], i["error"][:90]) for i in unsupported][:20],
    }
    if h["host"] == "WMSDB-MSSQL":
        macros = call("host.get", {"output": "hostid", "selectMacros": ["macro", "value"],
                                   "hostids": [hid]})
        out[h["host"]]["macros_count"] = len(macros[0]["macros"])
        out[h["host"]]["macros"] = sorted(m["macro"] for m in macros[0]["macros"])
        tr = call("trigger.get", {"output": ["triggerid", "description", "priority"],
                                  "hostids": [hid]})
        out[h["host"]]["triggers_total"] = len(tr)
        # trigger.status в API НЕ означает «в проблеме»: открытые проблемы берём из problem.get
        pr = call("problem.get", {"output": ["eventid", "objectid", "name", "severity", "clock"],
                                  "hostids": [hid]})
        out[h["host"]]["open_problems"] = [
            {"trig": p["objectid"], "sev": p["severity"], "name": p["name"][:80]} for p in pr]
        mine = [t for t in tr if t["triggerid"] in ("25817", "25818")]
        out[h["host"]]["my_triggers"] = mine

print(json.dumps(out, ensure_ascii=False, indent=1))