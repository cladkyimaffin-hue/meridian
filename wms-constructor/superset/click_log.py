#!/usr/bin/env python3
"""Что перерисовалось после кликов на дашборде: разбор журнала Superset (таблица logs), только чтение. Браузер не нужен.

  python3 superset/click_log.py <id дашборда> "<ГГГГ-ММ-ДД ЧЧ:ММ>"      # с какого времени (время сервера)
  SUPERSET_URL=http://<адрес>:8088 python3 superset/click_log.py 29 "2026-12-02 20:40"   # с названиями графиков

Для каждого клика (пачка запросов в пределах 10 секунд) показывает: сколько блоков запросили данные, какие НЕ запросили
(так выглядит источник клика: сам себя он не перезапрашивает) и какие фильтры ушли в блоки. Так видно, кто кого фильтрует.
Запускать на сервере wmssql (нужен docker и доступ к контейнеру superset-db). Сеанс администратора в журнале — user=1."""
import collections, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) < 3: sys.exit(__doc__)
dash, since = int(sys.argv[1]), sys.argv[2].replace("'", "")
names = {}
try:
    from sscli import SS
    names = {c["id"]: c["slice_name"] for c in SS().call("GET", f"/api/v1/dashboard/{dash}/charts")[1]["result"]}
except Exception: pass
sql = ("select to_char(dttm,'MM-DD HH24:MI:SS'), slice_id, user_id, json from logs where dashboard_id=%d and action='ChartDataRestApi.data' "
       "and dttm > timestamp '%s' order by dttm, slice_id" % (dash, since))
out = subprocess.run(["docker", "exec", "superset-db", "sh", "-c", 'psql -U "$POSTGRES_USER" "$POSTGRES_DB" -t -A -F "\t" -c "%s"' % sql], capture_output=True, text=True).stdout
bursts = collections.OrderedDict()
for line in out.splitlines():
    p = line.split("\t", 3)
    if len(p) < 4 or not p[1]: continue
    t, sid, uid, js = p
    try: fl = json.loads(js).get("form_data", {}).get("filters", [])
    except Exception: fl = []
    b = bursts.setdefault(t[:-1], {"t": t, "slices": {}, "user": uid})
    b["slices"][int(sid)] = [(f.get("col"), ",".join(map(str, f["val"] if isinstance(f.get("val"), list) else [f.get("val")]))[:40]) for f in fl if "col" in f]
nm = lambda i: (names.get(i) or str(i))[:34]
for b in bursts.values():
    asked = set(b["slices"]); allf = collections.Counter(c for fl in b["slices"].values() for c in fl)
    not_asked = sorted(set(names) - asked) if names else []
    print(f"{b['t']} user={b['user'] or 'аноним'} | запрошено {len(asked)}" + (f" из {len(names)}; НЕ запрошены: {[nm(i) for i in not_asked] or '—'}" if names else ""))
    for c, n in allf.items(): print(f"      фильтр {c[0]} = {c[1]} → в {n} блок(ов)")
    if not allf: print("      фильтров нет (загрузка или сброс)")
if not bursts: print("записей нет: после этого времени на дашборде не было запросов данных")
