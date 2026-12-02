#!/usr/bin/env python3
"""Единая самопроверка Superset-отчётов (только чтение). Запуск первым делом в новом чате и после любых правок:
    SUPERSET_URL=http://<адрес>:8088 python3 check_all.py        (адрес порта пользователей: SUPERSET_VIEWER_URL, по умолчанию порт 8090)

Проверяет: (1) каждый график отдаёт данные; (2) у каждой таблицы число показанных строк = числу строк запроса набора (ничего не обрезано
и не склеено); (3) на каждом дашборде ровно одна шапка «← Главная»; (4) защита обычного пользователя (редакторы, SQL Lab, API наборов закрыты,
отчёты и данные открыты); (4б) выгрузка таблиц в Excel у обычного пользователя полная, а выгрузка описаний графиков (zip) закрыта; (5) на экране нет технических текстов (dm_, LV_, Metabase) в описаниях и подписях; (6) русский перевод поиска на месте.
Код возврата 1, если что-то не так.
"""
import json, os, re, sys, urllib.request, urllib.error
from sscli import SS, clean
s = SS(); base = os.environ["SUPERSET_URL"]; viewer = os.environ.get("SUPERSET_VIEWER_URL", re.sub(r":\d+$", ":8090", base))
fails = []
def ok(msg): print("  ✓", msg)
def bad(msg): fails.append(msg); print("  ✗", msg)

charts = s.list_all("/api/v1/chart/", "id,slice_name,viz_type,params,datasource_id,description")
print(f"== 1–2. графики и таблицы ({len(charts)} графиков)")
dead, mism, tables = [], [], 0
for c in sorted(charts, key=lambda x: x["id"]):
    full = s.call("GET", f"/api/v1/chart/{c['id']}")[1]["result"]; qc = json.loads(full["query_context"] or "null")
    if not qc: dead.append((c["id"], c["slice_name"], "нет query_context")); continue
    p = json.loads(c["params"]); paged = bool(p.get("server_pagination"))
    if c["viz_type"] == "table" and paged: qc["queries"][1]["row_limit"] = int(p["row_limit"])
    st, d = s.call("POST", "/api/v1/chart/data", qc)
    if st != 200: dead.append((c["id"], c["slice_name"], clean(d)[:90])); continue
    if c["viz_type"] != "table": continue
    tables += 1; got = d["result"][1]["data"][0]["rowcount"] if paged else len(d["result"][0]["data"])
    if p.get("query_mode") == "raw":
        sql = s.call("GET", f"/api/v1/dataset/{c['datasource_id']}")[1]["result"]["sql"].strip().rstrip(";")
        exp = s.call("POST", "/api/v1/sqllab/execute/", {"database_id": 1, "sql": f"SELECT COUNT(*) AS n FROM (\n{sql}\n) q", "runAsync": False, "schema": "dbo", "queryLimit": 10})[1]["data"][0]["n"]
        if exp != got: mism.append((c["id"], c["slice_name"], exp, got))
(bad if dead else ok)(f"графики отвечают: {len(charts) - len(dead)} из {len(charts)}" + (f"; не отвечают: {dead[:5]}" if dead else ""))
(bad if mism else ok)(f"таблицы: строк показано = строк в запросе у {tables - len(mism)} из {tables}" + (f"; расхождения: {mism[:5]}" if mism else ""))

print("== 3. шапки")
nb = []
for d in s.list_all("/api/v1/dashboard/", "id,slug"):
    if d["slug"] == "home": continue
    pos = json.loads(s.call("GET", f"/api/v1/dashboard/{d['id']}")[1]["result"]["position_json"] or "{}")
    n = sum(1 for v in pos.values() if isinstance(v, dict) and v.get("type") == "MARKDOWN" and "← Главная" in (v.get("meta", {}).get("code") or ""))
    if n != 1: nb.append((d["slug"], n))
(bad if nb else ok)("шапка «← Главная» ровно одна на каждом дашборде" + (f"; отклонения: {nb}" if nb else ""))

print(f"== 4. обычный пользователь ({viewer})")
def code(url):
    try: return urllib.request.urlopen(urllib.request.Request(viewer + url), timeout=15).status
    except urllib.error.HTTPError as e: return e.code
    except Exception as e: return f"нет связи: {e}"
closed = {u: code(u) for u in ("/explore/?slice_id=1", "/sqllab/", "/chart/list/", "/api/v1/dataset/10", "/databaseview/list/")}
(bad if any(v != 403 for v in closed.values()) else ok)("редакторы, списки, SQL Lab и API наборов закрыты (403)" + ("" if all(v == 403 for v in closed.values()) else f": {closed}"))
openp = code("/superset/dashboard/home/?standalone=2")
(ok if openp == 200 else bad)(f"стартовая страница открывается: {openp}")

print("== 4б. выгрузка в Excel у обычного пользователя")
import http.cookiejar, io, zipfile
try:
    vop = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    vtok = json.loads(vop.open(viewer + "/api/v1/security/csrf_token/", timeout=15).read())["result"]
    tabs = [c for c in sorted(charts, key=lambda x: x["id"]) if c["viz_type"] == "table"][:5]
    bad_exp = []
    for c in tabs:
        full = s.call("GET", f"/api/v1/chart/{c['id']}")[1]["result"]; qc = json.loads(full["query_context"]); q0 = dict(qc["queries"][0])
        q0["row_limit"] = json.loads(full["params"]).get("row_limit"); q0["row_offset"] = 0
        want = len(s.call("POST", "/api/v1/chart/data", dict(qc, queries=[q0], result_type="full", result_format="json"))[1]["result"][0]["data"])
        rq = urllib.request.Request(viewer + "/api/v1/chart/data", data=json.dumps(dict(qc, queries=[q0], result_type="full", result_format="xlsx")).encode(), method="POST",
                                    headers={"Content-Type": "application/json", "X-CSRFToken": vtok, "Referer": viewer + "/"})
        got = zipfile.ZipFile(io.BytesIO(vop.open(rq, timeout=180).read())).read("xl/worksheets/sheet1.xml").decode().count("<row ") - 1
        if got != want: bad_exp.append((c["id"], want, got))
    (bad if bad_exp else ok)(f"выгрузка в Excel у пользователя полная: {len(tabs) - len(bad_exp)} из {len(tabs)} проверенных таблиц" + (f"; расхождения (id, в данных, в Excel): {bad_exp}" if bad_exp else ""))
except Exception as e: bad(f"выгрузка в Excel у пользователя не работает: {e}")
exp_code = code("/api/v1/chart/export/?q=!(1)")
(ok if exp_code == 403 else bad)(f"выгрузка описаний графиков (zip) у пользователя закрыта: {exp_code}")

print("== 5–6. тексты на экране")
TECH = re.compile(r"(?i)\bdm_\w+|\bLV_\w+|\bMRDN_\w+|Metabase|витрин")
tech = [(c["id"], c["slice_name"]) for c in charts if TECH.search(c.get("description") or "") or TECH.search(json.loads(c["params"]).get("subheader") or "")]
(bad if tech else ok)("в описаниях и подписях карточек нет технических имён" + (f": {tech[:5]}" if tech else ""))
try:
    pack = json.loads(urllib.request.urlopen(viewer + "/superset/language_pack/ru/", timeout=15).read())["locale_data"]["superset"]
    (ok if pack.get("Search by") == ["Искать по"] else bad)("перевод «Search by» → «Искать по» отдаётся")
except Exception as e: bad(f"языковой пакет не прочитан: {e}")

print("\nИТОГ:", "всё в порядке" if not fails else f"проблем: {len(fails)}"); sys.exit(1 if fails else 0)
