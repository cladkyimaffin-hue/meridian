#!/usr/bin/env python3
"""«Остатки склада» (wms-stock-parallel): единицы измерения не складываются, остатки видны по ячейкам.

Что делает (идемпотентно, по названиям графиков, не по номерам):
  1. Тахометр «Всего единиц» (сумма штук + метров + пар + комплектов, да ещё и с отрицательными остатками — смысла не имеет,
     и нормы у остатка нет) -> три «больших числа»: «Товаров на остатке», «Ячеек занято», «Строк остатка».
  2. Таблица «Остатки по единицам измерения» (товаров, количество, свободно, резерв по каждой единице).
  3. «По зонам» -> «Остатки по зонам и единицам измерения» (столбики сложены по единицам).
  4. «Свободно и резерв» -> «Свободно и резерв по зонам (все единицы вместе)» (честная подпись: единицы здесь смешаны).
  5. «Остатки по товарам»: добавлены «Резерв» и «Ячеек».
  6. Новая таблица «Остатки по ячейкам» (адреса хранения): зона, ячейка, товар, количество, свободно, резерв.
Только метаданные Superset; запросы к базе WMS — только чтение. Запуск: SUPERSET_URL=... python3 stock_extras.py [--apply]
"""
import json, os, subprocess, sys
from sscli import SS, clean
APPLY = "--apply" in sys.argv
SLUG = "wms-stock-parallel"
s = SS()
dash = {d["slug"]: d["id"] for d in s.list_all("/api/v1/dashboard/", "id,slug") if d.get("slug")}
if SLUG not in dash: sys.exit(f"нет дашборда {SLUG}")
DID = dash[SLUG]
DS = next(d["id"] for d in s.list_all("/api/v1/dataset/", "id,table_name") if d["table_name"] == "dm_stock")
charts = {c["slice_name"]: c for c in s.call("GET", f"/api/v1/dashboard/{DID}/charts")[1]["result"]}


def find(*names):
    return next((charts[n]["id"] for n in names if n in charts), None)


def simple(col, agg, label): return {"expressionType": "SIMPLE", "column": {"column_name": col}, "aggregate": agg, "label": label}


def sql_metric(expr, label): return {"expressionType": "SQL", "sqlExpression": expr, "label": label, "hasCustomLabel": True}


def put(cid, name=None, params=None):
    body = {}
    if name: body["slice_name"] = name
    if params is not None: body["params"] = json.dumps(params, ensure_ascii=False)
    if params is not None: body["query_context"] = None   # устаревший контекст пересоберёт backfill_query_context.py (таблицам — paginate_tables.py)
    st, r = s.call("PUT", f"/api/v1/chart/{cid}", body)
    if st >= 300: print("  ОШИБКА", cid, clean(r)[:200])


def get_params(cid): return json.loads(s.call("GET", f"/api/v1/chart/{cid}")[1]["result"]["params"])


def ensure(name, viz, params, old=()):
    """Находит график по названию (или прежнему) и обновляет, иначе создаёт. Возвращает id."""
    cid = find(name, *old)
    params = dict(params, viz_type=viz, datasource=f"{DS}__table", emit_filter=True)
    if cid:
        print(f"  обновляю «{name}» (#{cid})")
        if APPLY: put(cid, name, params)
        return cid
    print(f"  создаю «{name}»")
    if not APPLY: return None
    st, r = s.call("POST", "/api/v1/chart/", {"slice_name": name, "viz_type": viz, "datasource_id": DS, "datasource_type": "table",
                                               "params": json.dumps(params, ensure_ascii=False), "dashboards": [DID], "owners": [1]})
    if st >= 300: print("  ОШИБКА создания", clean(r)[:200]); return None
    return r["id"]


BIG = {"adhoc_filters": [], "header_font_size": 0.4, "subheader_font_size": 0.125, "y_axis_format": "SMART_NUMBER", "time_range": "No filter"}
TABLE = {"adhoc_filters": [], "row_limit": 100_000_000, "server_pagination": True, "server_page_length": 10, "include_search": True,
         "show_cell_bars": True, "color_pn": True, "align_pn": False, "table_timestamp_format": "smart_date", "page_length": 0, "color_scheme": "t_ostatki"}
KEY = lambda e: {"expressionType": "SQL", "sqlExpression": e, "label": "Ключ сортировки", "hasCustomLabel": True}

# 1) большие числа вместо тахометра
big = [ensure("Товаров на остатке", "big_number_total", dict(BIG, metric=simple("product_code", "COUNT_DISTINCT", "Товаров"), subheader="разных кодов товара")),
       ensure("Ячеек занято", "big_number_total", dict(BIG, metric=simple("loc_code", "COUNT_DISTINCT", "Ячеек"), subheader="ячеек с остатком")),
       ensure("Строк остатка", "big_number_total", dict(BIG, metric=sql_metric("COUNT(1)", "Строк"), subheader="записей остатка (товар в ячейке)"))]
gauge = find("Всего единиц")
if gauge:
    print(f"  удаляю тахометр «Всего единиц» (#{gauge})")
    if APPLY: s.call("DELETE", f"/api/v1/chart/{gauge}")

# 2) таблица по единицам
units = ensure("Остатки по единицам измерения", "table", dict(TABLE, query_mode="aggregate", groupby=["Единица измерения"],
               metrics=[simple("product_code", "COUNT_DISTINCT", "Товаров"), simple("qty", "SUM", "Количество"), simple("qty_free", "SUM", "Свободно"), simple("qty_reserved", "SUM", "Резерв")],
               timeseries_limit_metric=KEY("MAX([unit])"), order_desc=False))

# 3-4) переименования и разбивка по единицам
zones = find("Остатки по зонам и единицам измерения", "По зонам")
if zones:
    p = get_params(zones); p.update(groupby=["unit"], stack="Stack", show_value=False, emit_filter=True)
    print(f"  «По зонам» -> «Остатки по зонам и единицам измерения» (#{zones})")
    if APPLY: put(zones, "Остатки по зонам и единицам измерения", p)
free = find("Свободно и резерв по зонам (все единицы вместе)", "Свободно и резерв")
if free:
    print(f"  «Свободно и резерв» -> «… по зонам (все единицы вместе)» (#{free})")
    if APPLY: put(free, "Свободно и резерв по зонам (все единицы вместе)")

# 5) таблица по товарам: резерв и ячейки
prod = find("Остатки по товарам")
if prod:
    p = get_params(prod)
    p["metrics"] = [simple("qty", "SUM", "Количество"), simple("qty_free", "SUM", "Свободно"), simple("qty_reserved", "SUM", "Резерв"), simple("loc_code", "COUNT_DISTINCT", "Ячеек")]
    print(f"  «Остатки по товарам»: + Резерв, Ячеек (#{prod})")
    if APPLY: put(prod, None, p)

# 6) остатки по ячейкам
CELL_COLS = ["Зона ячеек", "Код ячейки", "Код товара", "Наименование товара", "Единица измерения", "Количество", "Свободный остаток", "Резерв", "Идентификатор остатка"]
cells = ensure("Остатки по ячейкам", "table", dict(TABLE, query_mode="raw", all_columns=CELL_COLS, groupby=[], metrics=[], column_config={"Идентификатор остатка": {"visible": False}}))

if not APPLY: sys.exit("пробный прогон: ничего не записано")

# раскладка
full = s.call("GET", f"/api/v1/dashboard/{DID}")[1]["result"]; pos = json.loads(full["position_json"])
nav = [r for r in pos["GRID_ID"]["children"] if r == "ROW-NAVBAR"]
for k in [k for k, v in pos.items() if isinstance(v, dict) and (v.get("type") in ("CHART",) or (v.get("type") == "ROW" and k != "ROW-NAVBAR"))]: del pos[k]
rows = list(nav)


def add_row(children):
    rid = f"ROW-S{len(rows)}"; rows.append(rid)
    pos[rid] = {"type": "ROW", "id": rid, "children": [f"CHART-{c[0]}" for c in children], "parents": ["ROOT_ID", "GRID_ID"], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
    for cid, w, h, name in children:
        pos[f"CHART-{cid}"] = {"type": "CHART", "id": f"CHART-{cid}", "children": [], "parents": ["ROOT_ID", "GRID_ID", rid], "meta": {"chartId": cid, "width": w, "height": h, "sliceName": name}}


names = {c: n for n, c in ((c["slice_name"], c["id"]) for c in s.call("GET", f"/api/v1/dashboard/{DID}/charts")[1]["result"])}
nm = lambda cid: names.get(cid, "")
add_row([(b, 4, 18, nm(b)) for b in big if b])
add_row([(c, 6, 50, nm(c)) for c in (zones, free) if c])
add_row([(c, 12, 30, nm(c)) for c in (units,) if c])
add_row([(c, 12, 60, nm(c)) for c in (prod,) if c])
add_row([(c, 12, 60, nm(c)) for c in (cells,) if c])
pos["GRID_ID"]["children"] = rows
st, r = s.call("PUT", f"/api/v1/dashboard/{DID}", {"position_json": json.dumps(pos, ensure_ascii=False)}); print("раскладка: HTTP", st)
# query_context для новых «больших чисел» (таблицам его делает paginate_tables.py)
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run(["docker", "cp", os.path.join(here, "backfill_query_context.py"), "superset:/tmp/"], check=False)
out = subprocess.run(["docker", "exec", "superset", "python", "/tmp/backfill_query_context.py"], capture_output=True, text=True)
print("query_context:", (out.stdout.strip().splitlines() or ["нет вывода"])[-1])
