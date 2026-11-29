#!/usr/bin/env python3
"""«Остатки склада (новая схема)» (wms-stock-zones): остатки по одной зоне за раз и аналитика по всем зонам.

Принцип «просто и однозначно»:
  вкладка «Одна зона»: вверху выбирается ОДНА зона (обязательный выбор, пустого значения нет) — всё ниже показывает только её.
     Никакие графики и таблицы НЕ реагируют на клики (кросс-фильтры выключены), поэтому «взаимодействия» между таблицами нет:
     единственный переключатель — выбор зоны;
  вкладка «Аналитика по зонам»: всё по складу целиком (выбор зоны на неё не действует): сводка по зонам, количество по зонам
     и единицам измерения, матрица «товар × зона».
Единицы измерения (штуки, метры, пары, комплекты) нигде не складываются между собой.

Источник — набор dm_stock (только чтение). Запуск: SUPERSET_URL=... python3 build_stock_zones.py [--rebuild]
--rebuild пересоздаёт ТОЛЬКО свой дашборд и свои графики. После — python3 finalize.py.
"""
import json, os, subprocess, sys
from sscli import SS, clean, B
import sdesign as D

SLUG, TITLE, THEME = "wms-stock-zones", "Остатки склада (новая схема)", "Остатки"
COL = D.THEMES[THEME]; ROWCAP = 100_000_000; REBUILD = "--rebuild" in sys.argv
s = SS()
dash = {d["slug"]: d["id"] for d in s.list_all("/api/v1/dashboard/", "id,slug") if d.get("slug")}
DS = next(d["id"] for d in s.list_all("/api/v1/dataset/", "id,table_name") if d["table_name"] == "dm_stock")
if SLUG in dash:
    if not REBUILD: sys.exit("дашборд уже есть: запустите с --rebuild")
    for c in s.call("GET", f"/api/v1/dashboard/{dash[SLUG]}/charts")[1]["result"]: s.call("DELETE", f"/api/v1/chart/{c['id']}")
    print("удаляю свой дашборд", s.call("DELETE", f"/api/v1/dashboard/{dash[SLUG]}")[0])

# зона по умолчанию — самая «тяжёлая» по количеству (на момент сборки)
sql = " ".join(s.call("GET", f"/api/v1/dataset/{DS}")[1]["result"]["sql"].strip().rstrip(";").split())
st, r = s.call("POST", "/api/v1/sqllab/execute/", {"database_id": 1, "sql": f"SELECT TOP 1 zone FROM ({sql}) t GROUP BY zone ORDER BY SUM(qty) DESC", "runAsync": False, "schema": "dbo"})
TOPZONE = r["data"][0]["zone"] if st == 200 and r.get("data") else None
if not TOPZONE: sys.exit("не удалось определить зону по умолчанию")
print("зона по умолчанию:", TOPZONE)

st, r = s.call("POST", "/api/v1/dashboard/", {"dashboard_title": TITLE, "slug": SLUG, "published": True, "css": D.dashboard_css(THEME), "owners": [1]})
if st >= 300: sys.exit("дашборд: " + clean(r)[:300])
DID = r["id"]; print("дашборд создан, id", DID)

simple = lambda col, agg, label: {"expressionType": "SIMPLE", "column": {"column_name": col}, "aggregate": agg, "label": label}
sqlm = lambda expr, label: {"expressionType": "SQL", "sqlExpression": expr, "label": label, "hasCustomLabel": True}
KEY = lambda e: {"expressionType": "SQL", "sqlExpression": e, "label": "Ключ сортировки", "hasCustomLabel": True}
BIG = {"adhoc_filters": [], "header_font_size": 0.4, "subheader_font_size": 0.2, "y_axis_format": "SMART_NUMBER", "time_range": "No filter"}
TABLE = {"adhoc_filters": [], "row_limit": ROWCAP, "server_pagination": True, "server_page_length": 10, "include_search": True, "show_cell_bars": True,
         "color_pn": True, "align_pn": False, "table_timestamp_format": "smart_date", "page_length": 0, "color_scheme": "t_ostatki"}
PIVOT = {"metricsLayout": "COLUMNS", "adhoc_filters": [], "row_limit": ROWCAP, "series_limit": 0, "aggregateFunction": "Sum", "rowSubTotals": False,
         "colSubTotals": False, "transposePivot": False, "combineMetric": False, "valueFormat": "SMART_NUMBER", "date_format": "smart_date",
         "rowOrder": "key_a_to_z", "colOrder": "key_a_to_z", "conditional_formatting": [], "color_scheme": "t_ostatki"}
QTY = simple("qty", "SUM", "Количество")


def chart(name, viz, params, qcols=None, metrics=None):
    params = dict(params, viz_type=viz, datasource=f"{DS}__table", emit_filter=False)   # НИКАКИХ кросс-фильтров по клику
    body = {"slice_name": name, "viz_type": viz, "datasource_id": DS, "datasource_type": "table", "params": json.dumps(params, ensure_ascii=False),
            "dashboards": [DID], "owners": [1]}
    if qcols is not None:   # контекст для сводных таблиц делаем сами: сборщик контекста не знает их поля
        body["query_context"] = json.dumps({"datasource": {"id": DS, "type": "table"}, "force": False, "result_format": "json", "result_type": "full", "form_data": params,
            "queries": [{"columns": qcols, "metrics": metrics, "orderby": [], "row_limit": ROWCAP, "filters": [], "extras": {"having": "", "where": ""},
                         "annotation_layers": [], "url_params": {}, "custom_form_data": {}}]}, ensure_ascii=False)
    st, r = s.call("POST", "/api/v1/chart/", body)
    print(f"  «{name}»: HTTP {st}", "" if st < 300 else clean(r)[:200]); return r["id"] if st < 300 else None


CELLS = ["Код ячейки", "Код товара", "Наименование товара", "Единица измерения", "Количество", "Свободный остаток", "Резерв", "Идентификатор остатка"]
# ---- вкладка 1: одна зона
t1 = [chart("Товаров в зоне", "big_number_total", dict(BIG, metric=simple("product_code", "COUNT_DISTINCT", "Товаров"), subheader="разных кодов товара в выбранной зоне")),
      chart("Ячеек занято", "big_number_total", dict(BIG, metric=simple("loc_code", "COUNT_DISTINCT", "Ячеек"), subheader="ячеек с остатком в выбранной зоне")),
      chart("Строк остатка", "big_number_total", dict(BIG, metric=sqlm("COUNT(1)", "Строк"), subheader="записей остатка (товар в ячейке)"))]
t_units = chart("Единицы измерения в зоне", "table", dict(TABLE, query_mode="aggregate", groupby=["Единица измерения"], timeseries_limit_metric=KEY("MAX([unit])"), order_desc=False,
                metrics=[simple("product_code", "COUNT_DISTINCT", "Товаров"), QTY, simple("qty_free", "SUM", "Свободно"), simple("qty_reserved", "SUM", "Резерв")]))
t_prod = chart("Товары в зоне", "table", dict(TABLE, query_mode="aggregate", groupby=["Код товара", "Наименование товара", "Единица измерения"],
               timeseries_limit_metric=KEY("MAX(CONCAT(product_code, '|', unit))"), order_desc=False,
               metrics=[QTY, simple("qty_free", "SUM", "Свободно"), simple("qty_reserved", "SUM", "Резерв"), simple("loc_code", "COUNT_DISTINCT", "Ячеек")]))
t_cells = chart("Ячейки зоны", "table", dict(TABLE, query_mode="raw", all_columns=CELLS, groupby=[], metrics=[], column_config={"Идентификатор остатка": {"visible": False}}))
# ---- вкладка 2: аналитика по всем зонам
t_zsum = chart("Зоны: ячейки и товары", "table", dict(TABLE, query_mode="aggregate", groupby=["Зона ячеек"], timeseries_limit_metric=KEY("MAX([zone])"), order_desc=False,
               metrics=[simple("loc_code", "COUNT_DISTINCT", "Ячеек"), simple("product_code", "COUNT_DISTINCT", "Товаров"), sqlm("COUNT(1)", "Строк остатка")]))
p_zu = chart("Количество по зонам и единицам измерения", "pivot_table_v2", dict(PIVOT, groupbyRows=["Зона ячеек"], groupbyColumns=["Единица измерения"], metrics=[QTY],
             rowTotals=False, colTotals=True), qcols=["Зона ячеек", "Единица измерения"], metrics=[QTY])
p_pz = chart("Товары по зонам (количество)", "pivot_table_v2", dict(PIVOT, groupbyRows=["Код товара", "Наименование товара", "Единица измерения"], groupbyColumns=["Зона ячеек"], metrics=[QTY],
             rowTotals=True, colTotals=False), qcols=["Код товара", "Наименование товара", "Единица измерения", "Зона ячеек"], metrics=[QTY])
tab2 = [c for c in (t_zsum, p_zu, p_pz) if c]

# ---- раскладка с вкладками
pos = {"DASHBOARD_VERSION_KEY": "v2", "ROOT_ID": {"type": "ROOT", "id": "ROOT_ID", "children": ["GRID_ID"]},
       "GRID_ID": {"type": "GRID", "id": "GRID_ID", "children": ["TABS-main"], "parents": ["ROOT_ID"]},
       "HEADER_ID": {"id": "HEADER_ID", "type": "HEADER", "meta": {"text": TITLE}},
       "TABS-main": {"type": "TABS", "id": "TABS-main", "children": ["TAB-zone", "TAB-analytics"], "parents": ["ROOT_ID", "GRID_ID"], "meta": {}}}
names = {c["id"]: c["slice_name"] for c in s.call("GET", f"/api/v1/dashboard/{DID}/charts")[1]["result"]}


def tab(tid, title, content):
    rows = []; pos[tid] = {"type": "TAB", "id": tid, "children": rows, "parents": ["ROOT_ID", "GRID_ID", "TABS-main"], "meta": {"text": title, "defaultText": "Tab title", "placeholder": "Tab title"}}
    for k, row in enumerate(content):
        rid = f"{tid}-ROW{k}"; rows.append(rid)
        pos[rid] = {"type": "ROW", "id": rid, "children": [], "parents": ["ROOT_ID", "GRID_ID", "TABS-main", tid], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
        for kind, ref, w, h in row:
            if kind == "md":
                cid = f"MARKDOWN-{tid}-{k}"; pos[cid] = {"type": "MARKDOWN", "id": cid, "children": [], "parents": pos[rid]["parents"] + [rid], "meta": {"width": w, "height": h, "code": ref}}
            else:
                cid = f"CHART-{ref}"; pos[cid] = {"type": "CHART", "id": cid, "children": [], "parents": pos[rid]["parents"] + [rid], "meta": {"chartId": ref, "width": w, "height": h, "sliceName": names.get(ref, "")}}
            pos[rid]["children"].append(cid)


hint = lambda text: ('<div style="margin:2px 8px 6px;padding:10px 14px;border-radius:12px;background:%s;color:%s;font-size:14px;line-height:1.4">%s</div>' % (COL[2], COL[0], text))
tab("TAB-zone", "Одна зона", [
    [("md", D.subheader("Остатки одной зоны", THEME), 12, 7)],
    [("md", hint("<b>Как смотреть:</b> вверху выберите <b>одну зону</b> в поле «Зона». Всё ниже показывает остатки <b>только этой зоны</b>. Смените зону — сменится всё. "
                 "Нажатия на строки и столбики ничего не меняют: единственный переключатель — выбор зоны. Количество по разным единицам измерения не складывается."), 12, 9)],
    [("chart", c, 4, 18) for c in t1 if c],
    [("chart", t_units, 12, 30)], [("chart", t_prod, 12, 60)], [("chart", t_cells, 12, 60)]])
tab("TAB-analytics", "Аналитика по зонам", [
    [("md", D.subheader("Весь склад по зонам", THEME), 12, 7)],
    [("md", hint("Эта вкладка показывает <b>весь склад</b>, выбор зоны на неё не действует. Здесь удобно сравнивать зоны между собой и искать, в каких зонах лежит товар."), 12, 8)],
    [("chart", t_zsum, 12, 40)], [("chart", p_zu, 12, 40)], [("chart", p_pz, 12, 70)]])

flt = {"id": "NATIVE_FILTER-zone-one", "name": "Зона", "filterType": "filter_select", "description": "Выберите одну зону: таблицы вкладки «Одна зона» покажут только её",
       "targets": [{"datasetId": DS, "column": {"name": "Зона ячеек"}}],
       "defaultDataMask": {"extraFormData": {"filters": [{"col": "Зона ячеек", "op": "IN", "val": [TOPZONE]}]}, "filterState": {"value": [TOPZONE], "label": TOPZONE}, "ownState": {}},
       "controlValues": {"multiSelect": False, "enableEmptyFilter": True, "defaultToFirstItem": False, "inverseSelection": False, "searchAllOptions": False, "sortAscending": True},
       "cascadeParentIds": [], "scope": {"rootPath": ["ROOT_ID"], "excluded": tab2}, "type": "NATIVE_FILTER"}
pub = next((o["value"] for o in s.call("GET", "/api/v1/dashboard/related/roles")[1].get("result", []) if o["text"] == "Public"), None)
body = {"position_json": json.dumps(pos, ensure_ascii=False), "published": True, "css": D.dashboard_css(THEME),
        "json_metadata": json.dumps({"color_scheme": COL[3], "refresh_frequency": 0, "label_colors": {}, "cross_filters_enabled": False,
                                     "filter_bar_orientation": "HORIZONTAL", "native_filter_configuration": [flt]}, ensure_ascii=False)}
if pub: body["roles"] = [pub]
st, r = s.call("PUT", f"/api/v1/dashboard/{DID}", body); print("раскладка, фильтр «Зона», роль Public: HTTP", st, "" if st < 300 else clean(r)[:300])
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run(["docker", "cp", os.path.join(here, "backfill_query_context.py"), "superset:/tmp/"], check=False)
out = subprocess.run(["docker", "exec", "superset", "python", "/tmp/backfill_query_context.py"], capture_output=True, text=True)
print("query_context:", (out.stdout.strip().splitlines() or ["нет вывода"])[-1])
print(f"\nГОТОВО: {B}/superset/dashboard/{SLUG}/?standalone=2")
