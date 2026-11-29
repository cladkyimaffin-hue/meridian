#!/usr/bin/env python3
"""Дашборд «Пульс склада»: когда в каждой области последний раз что-то происходило, сравнение последних 7 дней
с предыдущими 7 и динамика по дням за 30 дней. Нужен, чтобы замечать «тишину» (склад работает вхолостую) и всплески.

Источники — те же запросы наборов данных, что у подробных отчётов (журнал операций, приходы, заказы, ошибки обмена),
плюс таблица задач dbo.LV_Task (столбцы tsk_CreateTime и tsk_ActualTime уже используются в «Задачах склада»). Только чтение.

Запуск: SUPERSET_URL=http://<адрес>:8088 python3 build_pulse.py [--rebuild]
--rebuild удаляет и пересоздаёт ТОЛЬКО свой дашборд, свои диаграммы и свои наборы данных. После — python3 finalize.py.
"""
import json, os, subprocess, sys
from sscli import SS, clean, B
import sdesign as D

THEME, TITLE, SLUG = "Движение", "Пульс склада", "wms-pulse"
COL = D.THEMES[THEME]
REBUILD = "--rebuild" in sys.argv
s = SS()
DB_ID = next(d["id"] for d in s.call("GET", "/api/v1/database/")[1]["result"] if d["database_name"] == "LV_MERIDIAN (WMS)")
dash = {d["slug"]: d["id"] for d in s.call("GET", "/api/v1/dashboard/?q=(page_size:100,columns:!(id,slug))")[1]["result"] if d.get("slug")}
dsets = {d["table_name"]: d["id"] for d in s.list_all("/api/v1/dataset/", "id,table_name")}
OWN = {"Пульс: последняя активность", "Пульс: сравнение 7 дней", "Пульс: по дням"}


def sql_of(table):
    """Запрос набора данных по его имени (dm_movement и т. д.) в одну строку, для вложения в подзапрос."""
    if table not in dsets: sys.exit(f"нет набора данных {table}: сначала нужны основные дашборды")
    return " ".join(s.call("GET", f"/api/v1/dataset/{dsets[table]}")[1]["result"]["sql"].strip().rstrip(";").split())


# (подпись, источник FROM, столбец времени, доп. условие)
SRC = [("Операции в журнале", f"({sql_of('dm_movement')}) t", "log_datetime", None),
       ("Приходы (по дате ввода)", f"({sql_of('dm_receipts')}) t", "input_day", None),
       ("Заказы (по дате ввода)", f"({sql_of('dm_orders')}) t", "input_day", None),
       ("Записи обмена в ошибке", f"({sql_of('dm_exchange_errors')}) t", "request_datetime", None),
       ("Задачи созданы", "dbo.LV_Task t", "tsk_CreateTime", None),
       ("Задачи выполнены", "dbo.LV_Task t", "tsk_ActualTime", "t.tsk_ActualTime IS NOT NULL")]


def where(extra): return f" AND {extra}" if extra else ""


last = " UNION ALL ".join(f"SELECT N'{n}' AS [Событие], CAST(MAX(t.{c}) AS datetime) AS [Когда] FROM {f}" + (f" WHERE {w}" if w else "") for n, f, c, w in SRC)
LAST = (f"SELECT [Событие], CONVERT(varchar(16), [Когда], 120) AS [Когда], DATEDIFF(hour, [Когда], GETDATE()) AS [Часов назад], "
        f"DATEDIFF(day, [Когда], GETDATE()) AS [Дней назад] FROM ({last}) x")
cmp_ = " UNION ALL ".join(
    f"SELECT N'{n}' AS [Показатель], "
    f"(SELECT COUNT(*) FROM {f} WHERE t.{c} >= DATEADD(day, -7, GETDATE()){where(w)}) AS [Последние 7 дней], "
    f"(SELECT COUNT(*) FROM {f} WHERE t.{c} >= DATEADD(day, -14, GETDATE()) AND t.{c} < DATEADD(day, -7, GETDATE()){where(w)}) AS [Предыдущие 7 дней]"
    for n, f, c, w in SRC)
CMP = f"SELECT [Показатель], [Последние 7 дней], [Предыдущие 7 дней], [Последние 7 дней] - [Предыдущие 7 дней] AS [Изменение, шт.] FROM ({cmp_}) x"
DAILY = " UNION ALL ".join(
    f"SELECT CAST(t.{c} AS date) AS [Дата], N'{n}' AS [Показатель], COUNT(*) AS [Количество] FROM {f} "
    f"WHERE t.{c} >= DATEADD(day, -30, CAST(GETDATE() AS date)){where(w)} GROUP BY CAST(t.{c} AS date)" for n, f, c, w in SRC)
DATASETS = {"last": ("Пульс: последняя активность", LAST), "cmp": ("Пульс: сравнение 7 дней", CMP), "daily": ("Пульс: по дням", DAILY)}

if REBUILD:
    if SLUG in dash: print("удаляю свой дашборд", s.call("DELETE", f"/api/v1/dashboard/{dash[SLUG]}")[0])
    for name in OWN:
        if name in dsets:
            for c in s.call("GET", "/api/v1/chart/?q=" + json.dumps({"filters": [{"col": "datasource_id", "opr": "eq", "value": dsets[name]}], "page_size": 100}))[1].get("result", []):
                s.call("DELETE", f"/api/v1/chart/{c['id']}")
            print("удаляю свой набор", name, s.call("DELETE", f"/api/v1/dataset/{dsets[name]}")[0])
elif SLUG in dash: sys.exit("дашборд уже есть: запустите с --rebuild")

ds = {}
for key, (name, sql) in DATASETS.items():
    st, r = s.call("POST", "/api/v1/sqllab/execute/", {"database_id": DB_ID, "sql": sql, "runAsync": False, "schema": "dbo"})
    if st != 200: sys.exit(f"запрос «{name}» не выполнился: " + clean(r)[:400])
    print(f"  «{name}»: строк {len(r.get('data', []))}")
    st, r = s.call("POST", "/api/v1/dataset/", {"database": DB_ID, "schema": "dbo", "table_name": name, "sql": sql, "owners": [1]})
    if st >= 300: sys.exit("набор данных: " + clean(r)[:300])
    ds[key] = r["id"]
st, r = s.call("POST", "/api/v1/dashboard/", {"dashboard_title": TITLE, "slug": SLUG, "published": True, "css": D.dashboard_css(THEME), "owners": [1]})
if st >= 300: sys.exit("дашборд: " + clean(r)[:300])
DASH = r["id"]; print("дашборд создан, id", DASH)


def chart(name, viz, dsid, params):
    params = dict(params); params.update({"viz_type": viz, "datasource": f"{dsid}__table"})
    st, r = s.call("POST", "/api/v1/chart/", {"slice_name": name, "viz_type": viz, "datasource_id": dsid, "datasource_type": "table",
                                               "params": json.dumps(params, ensure_ascii=False), "dashboards": [DASH], "owners": [1]})
    print(f"  «{name}» ({viz}): HTTP {st}", "" if st < 300 else clean(r)[:240]); return r["id"] if st < 300 else None


def cols(dsid): return [c["column_name"] for c in s.call("GET", f"/api/v1/dataset/{dsid}")[1]["result"]["columns"]]


red = COL[1] + "66"
t_last = chart("Когда в последний раз что-то происходило", "table", ds["last"], {
    "query_mode": "raw", "all_columns": cols(ds["last"]), "adhoc_filters": [], "row_limit": 5000, "include_search": False, "show_cell_bars": False,
    "conditional_formatting": [{"column": "Дней назад", "operator": ">", "targetValue": 3, "colorScheme": red}], "color_scheme": COL[3]})
t_cmp = chart("Последние 7 дней и предыдущие 7", "table", ds["cmp"], {
    "query_mode": "raw", "all_columns": cols(ds["cmp"]), "adhoc_filters": [], "row_limit": 5000, "include_search": False, "show_cell_bars": False,
    "conditional_formatting": [{"column": "Изменение, шт.", "operator": "<", "targetValue": 0, "colorScheme": red}], "color_scheme": COL[3]})
line = chart("Активность по дням за 30 дней", "echarts_timeseries_line", ds["daily"], {
    "x_axis": "Дата", "metrics": [{"expressionType": "SQL", "sqlExpression": "SUM([Количество])", "label": "Количество", "hasCustomLabel": True}],
    "groupby": ["Показатель"], "adhoc_filters": [], "row_limit": 10000, "color_scheme": COL[3], "show_legend": True, "legendOrientation": "top",
    "markerEnabled": True, "markerSize": 6, "area": False, "x_axis_time_format": "smart_date", "time_grain_sqla": "P1D"})

pos = {"DASHBOARD_VERSION_KEY": "v2", "ROOT_ID": {"type": "ROOT", "id": "ROOT_ID", "children": ["GRID_ID"]},
       "GRID_ID": {"type": "GRID", "id": "GRID_ID", "children": [], "parents": ["ROOT_ID"]}, "HEADER_ID": {"id": "HEADER_ID", "type": "HEADER", "meta": {"text": TITLE}}}
rows = []


def add_row(children):
    rid = f"ROW-{len(rows) + 1}"; rows.append(rid)
    pos[rid] = {"type": "ROW", "id": rid, "children": [c[0] for c in children], "parents": ["ROOT_ID", "GRID_ID"], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
    for cid, typ, meta in children: pos[cid] = {"type": typ, "id": cid, "children": [], "parents": ["ROOT_ID", "GRID_ID", rid], "meta": meta}


md = lambda i, html, h: (f"MARKDOWN-{i}", "MARKDOWN", {"width": 12, "height": h, "code": html})
ch = lambda c, n, w, h: (f"CHART-{c}", "CHART", {"chartId": c, "width": w, "height": h, "sliceName": n})
add_row([md(1, D.banner(TITLE, COL, True, 30), 8)])
add_row([md(2, D.subheader("Когда в последний раз что-то происходило", THEME), 7)])
add_row([ch(t_last, "Когда в последний раз что-то происходило", 12, 30)])
add_row([md(3, D.subheader("Сравнение: последние 7 дней и предыдущие 7", THEME), 7)])
add_row([ch(t_cmp, "Последние 7 дней и предыдущие 7", 12, 30)])
add_row([md(4, D.subheader("Динамика по дням", THEME), 7)])
add_row([ch(line, "Активность по дням за 30 дней", 12, 48)])
pos["GRID_ID"]["children"] = rows
for c in (t_last, t_cmp, line):
    if c: s.call("PUT", f"/api/v1/chart/{c}", {"dashboards": [DASH]})
pub = next((o["value"] for o in s.call("GET", "/api/v1/dashboard/related/roles")[1].get("result", []) if o["text"] == "Public"), None)
body = {"position_json": json.dumps(pos, ensure_ascii=False), "published": True, "css": D.dashboard_css(THEME),
        "json_metadata": json.dumps({"color_scheme": COL[3], "refresh_frequency": 300, "label_colors": {}, "cross_filters_enabled": False})}
if pub: body["roles"] = [pub]
st, r = s.call("PUT", f"/api/v1/dashboard/{DASH}", body); print("раскладка и роль Public: HTTP", st, "" if st < 300 else clean(r)[:300])
HERE = os.path.dirname(os.path.abspath(__file__))
subprocess.run(["docker", "cp", os.path.join(HERE, "backfill_query_context.py"), "superset:/tmp/"], check=False)
out = subprocess.run(["docker", "exec", "superset", "python", "/tmp/backfill_query_context.py"], capture_output=True, text=True)
print("query_context:", (out.stdout.strip().splitlines() or ["нет вывода"])[-1])
print(f"\nГОТОВО: {B}/superset/dashboard/{SLUG}/?standalone=2")
