import json, time, urllib.request

API = "http://localhost:8090/api_jsonrpc.php"
body = json.dumps({"jsonrpc": "2.0", "method": "user.login",
                   "params": {"username": "Admin", "password": "__ZABBIX_API_PWD__"}, "id": 1}).encode()
req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json"})
AUTH = json.loads(urllib.request.urlopen(req, timeout=30).read())["result"]

def call(method, params):
    b = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
    r = urllib.request.Request(API, data=b, headers={"Content-Type": "application/json",
                                                     "Authorization": f"Bearer {AUTH}"})
    with urllib.request.urlopen(r, timeout=30) as resp:
        out = json.loads(resp.read())
    if "error" in out:
        raise SystemExit(f"{method}: {out['error']}")
    return out["result"]

keys = ["mssql.db.percent_log_used", "mssql.backup.full", "mssql.backup.raw",
        "mssql.last.backup.get", "mssql.uptime", "mssql.db.state", "mssql.db.log_files_size"]
items = call("item.get", {"output": ["itemid", "name", "key_", "state", "value_type", "error",
                                     "lastvalue", "lastclock", "delay", "type"],
                          "hostids": ["10703"], "search": {"key_": "mssql."},
                          "sortfield": "key_"})
items = [i for i in items if any(i["key_"].startswith(k) for k in keys)]
now = int(time.time())
res = []
for i in items:
    rec = {"key": i["key_"][:70], "state": i["state"], "vt": i["value_type"],
           "delay": i["delay"], "lastclock_ago_s": (now - int(i["lastclock"])) if i["lastclock"] else None,
           "error": (i["error"] or "")[:70]}
    if i["value_type"] in ("0", "3") and int(i["lastclock"] or 0) > 0:
        h = call("history.get", {"output": ["value", "clock"], "history": int(i["value_type"]),
                                 "itemids": [i["itemid"]], "sortfield": "clock", "sortorder": "DESC",
                                 "limit": 3})
        rec["recent"] = [(x["value"], now - int(x["clock"])) for x in h]
    res.append(rec)

res.sort(key=lambda r: r["key"])
print(json.dumps(res, ensure_ascii=False, indent=1))