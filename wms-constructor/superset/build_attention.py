#!/usr/bin/env python3
"""Дашборд «Требует внимания»: одна страница с тахометрами-светофорами по тому, что нужно разобрать сегодня.

Числа считаются теми же запросами, что и подробные отчёты (запрос набора данных каждого отчёта берётся из Superset
по паре «дашборд + название графика»), поэтому цифра на тахометре всегда совпадает со списком в подробном отчёте.
Нового SQL к базе WMS нет — только подсчёт строк существующих запросов. Только чтение.

Запуск: SUPERSET_URL=http://<адрес>:8088 python3 build_attention.py [--rebuild]
--rebuild удаляет и пересоздаёт ТОЛЬКО свой дашборд, свои диаграммы и свой набор данных. После — python3 finalize.py.
"""
import json, math, os, subprocess, sys
from sscli import SS, clean, B
import sdesign as D

THEME, TITLE, SLUG, DSNAME = "Требует внимания", "Требует внимания", "wms-attention", "Требует внимания: сводка"
COL = D.THEMES[THEME]
REBUILD = "--rebuild" in sys.argv
s = SS()
DB_ID = next(d["id"] for d in s.call("GET", "/api/v1/database/")[1]["result"] if d["database_name"] == "LV_MERIDIAN (WMS)")

# (подпись тахометра, (slug отчёта, название графика-источника), доп. условие WHERE или None, куда смотреть)
ITEMS = [
    ("Отрицательные остатки, строк", ("wms-stock-issues", "Отрицательные остатки"), None, "wms-stock-issues"),
    ("Непригодный товар, строк", ("wms-stock-issues", "Непригодный товар"), None, "wms-stock-issues"),
    ("Ячейки с остатком без пересчёта", ("wms-inventory", "Ячейки с остатком, которые ещё не пересчитывались"), None, "wms-inventory"),
    ("Повторно загруженные приходы", ("wms-reconcile-receipts", "Повторно загруженные приходы"), None, "wms-reconcile-receipts"),
    ("Повторно загруженные заказы", ("wms-reconcile-orders", "Повторно загруженные заказы"), None, "wms-reconcile-orders"),
    ("Записи обмена в ошибке", ("wms-exchange", "Записи в ошибке"), None, "wms-exchange"),
    ("Ошибки обмена старше 7 дней", ("wms-exchange", "Записи в ошибке"), "age_days > 7", "wms-exchange"),
    ("Зависшие и незавершённые задачи", ("tasks-pilot", "Незавершённые и зависшие задачи"), None, "tasks-pilot"),
]
SCHEME = "svetofor"   # зелёный = мало, красный = много: везде, где «0 — норма»


def strip_order(sql):
    """Убирает последний ORDER BY верхнего уровня (в подзапросе SQL Server он запрещён без TOP)."""
    if " TOP " in sql[:80].upper(): return sql
    depth, last, i, instr, up = 0, -1, 0, False, sql.upper()
    while i < len(sql):
        ch = sql[i]
        if ch == "'": instr = not instr
        elif not instr:
            if ch == "(": depth += 1
            elif ch == ")": depth -= 1
            elif depth == 0 and up.startswith("ORDER BY", i) and (i == 0 or not up[i - 1].isalnum()): last = i
        i += 1
    return sql[:last].rstrip() if last >= 0 else sql


dash = {d["slug"]: d["id"] for d in s.call("GET", "/api/v1/dashboard/?q=(page_size:100,columns:!(id,slug))")[1]["result"] if d.get("slug")}


def source_sql(slug, title):
    if slug not in dash: return None
    for c in s.call("GET", f"/api/v1/dashboard/{dash[slug]}/charts")[1]["result"]:
        if c["slice_name"] == title:
            dsid = s.call("GET", f"/api/v1/chart/{c['id']}")[1]["result"]["datasource_id"]
            return strip_order(" ".join(s.call("GET", f"/api/v1/dataset/{dsid}")[1]["result"]["sql"].strip().rstrip(";").split()))
    return None


# ---------- очистка при пересборке: только свои объекты
if REBUILD:
    if SLUG in dash: print("удаляю свой дашборд", s.call("DELETE", f"/api/v1/dashboard/{dash[SLUG]}")[0])
    for d in s.call("GET", "/api/v1/dataset/?q=(page_size:200,columns:!(id,table_name))")[1]["result"]:
        if d["table_name"] == DSNAME:
            for c in s.call("GET", "/api/v1/chart/?q=" + json.dumps({"filters": [{"col": "datasource_id", "opr": "eq", "value": d["id"]}], "page_size": 100}))[1].get("result", []):
                s.call("DELETE", f"/api/v1/chart/{c['id']}")
            print("удаляю свой набор", s.call("DELETE", f"/api/v1/dataset/{d['id']}")[0])
elif SLUG in dash: sys.exit("дашборд уже есть: запустите с --rebuild")

parts, labels = [], []
for label, (slug, title), where, _ in ITEMS:
    sql = source_sql(slug, title)
    if not sql: print(f"  !! «{label}»: не найден источник {slug} / {title}, пропуск"); continue
    parts.append(f"(SELECT COUNT(*) FROM ({sql}) t{' WHERE ' + where if where else ''}) AS [{label}]"); labels.append(label)
if not labels: sys.exit("нет ни одного источника")
SQL = "SELECT " + ", ".join(parts)
st, r = s.call("POST", "/api/v1/sqllab/execute/", {"database_id": DB_ID, "sql": SQL, "runAsync": False, "schema": "dbo"})
if st != 200 or not r.get("data"): sys.exit("запрос сводки не выполнился: " + clean(r)[:400])
row = r["data"][0]; print("значения:", {k: row.get(k) for k in labels})
st, r = s.call("POST", "/api/v1/dataset/", {"database": DB_ID, "schema": "dbo", "table_name": DSNAME, "sql": SQL, "owners": [1]})
if st >= 300: sys.exit("набор данных: " + clean(r)[:300])
DS = r["id"]

st, r = s.call("POST", "/api/v1/dashboard/", {"dashboard_title": TITLE, "slug": SLUG, "published": True, "css": D.dashboard_css(THEME), "owners": [1]})
if st >= 300: sys.exit("дашборд: " + clean(r)[:300])
DASH = r["id"]; print("дашборд создан, id", DASH)


def nice_max(v):
    t = max(abs(v or 0) * 1.3, 10); mag = 10 ** math.floor(math.log10(t))
    for k in (1, 2, 2.5, 5, 10):
        if k * mag >= t: return int(k * mag)
    return int(10 * mag)


gauges = []
for label in labels:
    v = row.get(label) or 0; mx = nice_max(v); a, b = round(mx / 3), round(mx * 2 / 3)
    params = {"viz_type": "gauge_chart", "datasource": f"{DS}__table",
              "metric": {"expressionType": "SQL", "sqlExpression": f"MAX([{label}])", "label": label, "hasCustomLabel": True},
              "groupby": [], "adhoc_filters": [], "row_limit": 10, "min_val": 0, "max_val": mx, "start_angle": 225, "end_angle": -45,
              "color_scheme": SCHEME, "font_size": 16, "number_format": "SMART_NUMBER", "value_formatter": "{value}", "show_pointer": True,
              "animation": True, "show_axis_tick": False, "show_split_line": False, "split_number": 3, "show_progress": True, "overlap": True,
              "intervals": f"{a},{b},{mx}", "interval_color_indices": "1,2,3"}
    st, r = s.call("POST", "/api/v1/chart/", {"slice_name": label, "viz_type": "gauge_chart", "datasource_id": DS, "datasource_type": "table",
                                               "params": json.dumps(params, ensure_ascii=False), "dashboards": [DASH], "owners": [1]})
    print(f"  тахометр «{label}»: HTTP {st}", "" if st < 300 else clean(r)[:200])
    if st < 300: gauges.append((r["id"], label))

pos = {"DASHBOARD_VERSION_KEY": "v2", "ROOT_ID": {"type": "ROOT", "id": "ROOT_ID", "children": ["GRID_ID"]},
       "GRID_ID": {"type": "GRID", "id": "GRID_ID", "children": [], "parents": ["ROOT_ID"]},
       "HEADER_ID": {"id": "HEADER_ID", "type": "HEADER", "meta": {"text": TITLE}}}
rows = []


def add_row(children):
    rid = f"ROW-{len(rows) + 1}"; rows.append(rid)
    pos[rid] = {"type": "ROW", "id": rid, "children": [c[0] for c in children], "parents": ["ROOT_ID", "GRID_ID"], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
    for cid, typ, meta in children: pos[cid] = {"type": typ, "id": cid, "children": [], "parents": ["ROOT_ID", "GRID_ID", rid], "meta": meta}


md = lambda i, html, h: (f"MARKDOWN-{i}", "MARKDOWN", {"width": 12, "height": h, "code": html})
add_row([md(1, D.banner(TITLE, COL, True, 30), 8)])
for i in range(0, len(gauges), 4):
    add_row([(f"CHART-{c}", "CHART", {"chartId": c, "width": 3, "height": 40, "sliceName": n}) for c, n in gauges[i:i + 4]])
add_row([md(2, D.subheader("Где смотреть подробности", THEME), 7)])
seen, links = set(), []
for label, _, _, slug in ITEMS:
    if slug in seen or slug not in dash: continue
    seen.add(slug); links.append(f'<a href="/superset/dashboard/{slug}/?standalone=2" style="display:inline-block;margin:4px 6px;padding:8px 16px;'
                                 f'border-radius:12px;background:{COL[2]};color:{COL[0]};font-weight:600;text-decoration:none;border:1px solid {COL[1]}">'
                                 f'{s.call("GET", f"/api/v1/dashboard/{dash[slug]}")[1]["result"]["dashboard_title"]}</a>')
add_row([md(3, '<div style="text-align:center">' + "".join(links) + '</div>', 12)])
pos["GRID_ID"]["children"] = rows
for c, _ in gauges: s.call("PUT", f"/api/v1/chart/{c}", {"dashboards": [DASH]})
pub = next((o["value"] for o in s.call("GET", "/api/v1/dashboard/related/roles")[1].get("result", []) if o["text"] == "Public"), None)
body = {"position_json": json.dumps(pos, ensure_ascii=False), "published": True, "css": D.dashboard_css(THEME),
        "json_metadata": json.dumps({"color_scheme": COL[3], "refresh_frequency": 300, "label_colors": {}, "cross_filters_enabled": False})}
if pub: body["roles"] = [pub]
st, r = s.call("PUT", f"/api/v1/dashboard/{DASH}", body); print("раскладка и роль Public: HTTP", st, "" if st < 300 else clean(r)[:300])
HERE = os.path.dirname(os.path.abspath(__file__))
subprocess.run(["docker", "cp", os.path.join(HERE, "backfill_query_context.py"), "superset:/tmp/"], check=False)
out = subprocess.run(["docker", "exec", "superset", "python", "/tmp/backfill_query_context.py"], capture_output=True, text=True)
print("query_context:", (out.stdout.strip().splitlines() or ["нет вывода"])[-1])
print(f"\nГОТОВО: {B}/superset/dashboard/{SLUG}/?standalone=2  (тахометров {len(gauges)})")
