#!/usr/bin/env python3
"""«Остатки склада» (wms-stock-parallel): понятная главная таблица, остальное — подробности.

Схема (одна «материнская» таблица, всё остальное её детали):
  ① ГЛАВНАЯ ТАБЛИЦА «Остатки по единицам измерения» — единственная, на которую реагируют клики: нажимаете на название единицы
     (штука, метр, пара, комплект) — ниже остаются остатки только по ней. Столбцы с числами не кликабельны (это агрегированная таблица).
  ② ПОДРОБНОСТИ — плитки, столбики по зонам, «Остатки по товарам», «Остатки по ячейкам», «Содержимое выбранной ячейки». Кто кого фильтрует, задаёт
     stock_scopes.py (область действия кросс-фильтров; флаг emit_filter в этой версии Superset клики не ограничивает); ничего не выбрано — весь склад.
  Возврат к исходному виду: повторный клик по выбранной единице ИЛИ кнопка «↺ Показать весь склад» (открывает дашборд заново).
  Единицы измерения (штуки, метры, пары, комплекты) нигде не складываются между собой.
Идемпотентно, по названиям, не по номерам. Только метаданные Superset. Запуск: SUPERSET_URL=... python3 stock_extras.py [--apply]
"""
import json, os, subprocess, sys
from sscli import SS, clean
import sdesign as D
APPLY = "--apply" in sys.argv
SLUG = "wms-stock-parallel"
COL = D.THEMES["Остатки"]
RED = D.THEMES["Требует внимания"]   # красная гамма главной таблицы и полосы ① (оформление таблицы — apply_portal_chrome.py)
MASTER = "Главная таблица: остатки по единицам измерения"   # то же название — в apply_portal_chrome.py (MASTER_TABLE)
s = SS()
dash = {d["slug"]: d["id"] for d in s.list_all("/api/v1/dashboard/", "id,slug") if d.get("slug")}
if SLUG not in dash: sys.exit(f"нет дашборда {SLUG}")
DID = dash[SLUG]
DS = next(d["id"] for d in s.list_all("/api/v1/dataset/", "id,table_name") if d["table_name"] == "dm_stock")
charts = {c["slice_name"]: c for c in s.call("GET", f"/api/v1/dashboard/{DID}/charts")[1]["result"]}


def find(*names): return next((charts[n]["id"] for n in names if n in charts), None)
def simple(col, agg, label): return {"expressionType": "SIMPLE", "column": {"column_name": col}, "aggregate": agg, "label": label}
def sql_metric(expr, label): return {"expressionType": "SQL", "sqlExpression": expr, "label": label, "hasCustomLabel": True}
def get_params(cid): return json.loads(s.call("GET", f"/api/v1/chart/{cid}")[1]["result"]["params"])


def put(cid, name=None, params=None):
    body = {}
    if name: body["slice_name"] = name
    if params is not None: body["params"] = json.dumps(params, ensure_ascii=False); body["query_context"] = None   # устаревший контекст пересоберёт backfill / paginate_tables
    st, r = s.call("PUT", f"/api/v1/chart/{cid}", body)
    if st >= 300: print("  ОШИБКА", cid, clean(r)[:200])


def ensure(name, viz, params, old=(), emit=False):
    """Находит график по названию (или прежнему) и обновляет, иначе создаёт. emit=True — только у главной таблицы."""
    cid = find(name, *old)
    params = dict(params, viz_type=viz, datasource=f"{DS}__table", emit_filter=emit)
    if cid:
        print(f"  обновляю «{name}» (#{cid})" + ("  [реагирует на клики]" if emit else ""))
        if APPLY: put(cid, name, params)
        return cid
    print(f"  создаю «{name}»")
    if not APPLY: return None
    st, r = s.call("POST", "/api/v1/chart/", {"slice_name": name, "viz_type": viz, "datasource_id": DS, "datasource_type": "table",
                                               "params": json.dumps(params, ensure_ascii=False), "dashboards": [DID], "owners": [1]})
    if st >= 300: print("  ОШИБКА создания", clean(r)[:200]); return None
    return r["id"]


BIG = {"adhoc_filters": [], "header_font_size": 0.4, "subheader_font_size": 0.2, "y_axis_format": "SMART_NUMBER", "time_range": "No filter"}
TABLE = {"adhoc_filters": [], "row_limit": 100_000_000, "server_pagination": True, "server_page_length": 10, "include_search": True,
         "show_cell_bars": True, "color_pn": True, "align_pn": False, "table_timestamp_format": "smart_date", "page_length": 0, "color_scheme": "t_ostatki"}
KEY = lambda e: {"expressionType": "SQL", "sqlExpression": e, "label": "Ключ сортировки", "hasCustomLabel": True}

# ① главная таблица — единственная кликабельная
units = ensure(MASTER, "table", dict(TABLE, query_mode="aggregate", groupby=["Единица измерения"],
               metrics=[simple("product_code", "COUNT_DISTINCT", "Товаров"), simple("qty", "SUM", "Количество"), simple("qty_free", "SUM", "Свободно"), simple("qty_reserved", "SUM", "Резерв")],
               timeseries_limit_metric=KEY("MAX([unit])"), order_desc=False, show_cell_bars=False), old=("Остатки по единицам измерения",), emit=True)

# ② подробности: не кликабельны
big = [ensure("Товаров на остатке", "big_number_total", dict(BIG, metric=simple("product_code", "COUNT_DISTINCT", "Товаров"), subheader="разных кодов товара")),
       ensure("Ячеек занято", "big_number_total", dict(BIG, metric=simple("loc_code", "COUNT_DISTINCT", "Ячеек"), subheader="ячеек с остатком")),
       ensure("Строк остатка", "big_number_total", dict(BIG, metric=sql_metric("COUNT(1)", "Строк"), subheader="записей остатка (товар в ячейке)"))]
gauge = find("Всего единиц")
if gauge:
    print(f"  удаляю тахометр «Всего единиц» (#{gauge})")
    if APPLY: s.call("DELETE", f"/api/v1/chart/{gauge}")
zones = find("Остатки по зонам и единицам измерения", "По зонам")
if zones:
    p = get_params(zones); p.update(groupby=["unit"], stack="Stack", show_value=False, emit_filter=False)
    print(f"  «Остатки по зонам и единицам измерения» (#{zones})  [клики выключены]")
    if APPLY: put(zones, "Остатки по зонам и единицам измерения", p)
free = find("Свободно и резерв по зонам (все единицы вместе)", "Свободно и резерв")
if free:
    p = get_params(free); p["emit_filter"] = False
    print(f"  «Свободно и резерв по зонам (все единицы вместе)» (#{free})  [клики выключены]")
    if APPLY: put(free, "Свободно и резерв по зонам (все единицы вместе)", p)
prod = find("Остатки по товарам")
if prod:
    p = get_params(prod)
    p["metrics"] = [simple("qty", "SUM", "Количество"), simple("qty_free", "SUM", "Свободно"), simple("qty_reserved", "SUM", "Резерв"), simple("loc_code", "COUNT_DISTINCT", "Ячеек")]; p["emit_filter"] = False
    print(f"  «Остатки по товарам»: + Резерв, Ячеек; клики выключены (#{prod})")
    if APPLY: put(prod, None, p)
CELL_COLS = ["Зона ячеек", "Код ячейки", "Код товара", "Наименование товара", "Единица измерения", "Количество", "Свободный остаток", "Резерв", "Идентификатор остатка"]
# сводно: одна строка на ячейку + товар + единицу (записи остатка одной ячейки суммируются; отдельные записи — в «Содержимое выбранной ячейки»)
CELL_GROUP = ["Зона ячеек", "Код ячейки", "Код товара", "Наименование товара", "Единица измерения"]
cells = ensure("Остатки по ячейкам", "table", dict(TABLE, query_mode="aggregate", groupby=CELL_GROUP, all_columns=[],
               metrics=[simple("qty", "SUM", "Количество"), simple("qty_free", "SUM", "Свободно"), simple("qty_reserved", "SUM", "Резерв"), sql_metric("COUNT(1)", "Записей")],
               timeseries_limit_metric=KEY("MIN([loc_code])"), order_desc=False, column_config={}))

DETAIL = ensure("Содержимое выбранной ячейки", "table", dict(TABLE, query_mode="raw", all_columns=CELL_COLS, groupby=[], metrics=[], column_config={}))   # отдельные записи остатка, «Идентификатор остатка» виден

if not APPLY: sys.exit("пробный прогон: ничего не записано")

# --- раскладка: ① главная таблица, ② подробности
badge = lambda text, bg, fg: f'<span style="display:inline-block;padding:4px 12px;border-radius:10px;font-weight:800;white-space:nowrap;background:{bg};color:{fg}">{text}</span>'
# отступы подсказок: padding у внешнего div в Markdown не применяется, поэтому рамка и фон на внешнем div, а отступы через margin внутреннего
# кнопка «↺ Показать весь склад» теперь в правом верхнем углу шапки (apply_portal_chrome.py, RIGHT_BUTTON)
STRIP1 = (f'<div style="border-radius:14px;background:linear-gradient(90deg,{RED[0]},{RED[1]});color:#fff;font-size:15px"><div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:10px 16px">'
          + badge("① ГЛАВНАЯ ТАБЛИЦА", "#fff", RED[0]) + '<span>Нажмите на <b>название единицы</b> — ниже останутся остатки только по ней.</span></div></div>')
STRIP2 = (f'<div style="border-radius:14px;background:{COL[2]};color:{COL[0]};border:2px dashed {COL[1]};font-size:14px;line-height:1.4"><div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:12px 16px">'
          + badge("② ПОДРОБНОСТИ", COL[0], "#fff") + '<span style="flex:1 1 360px">Ниже только выбранное; ничего не выбрано — весь склад. Нажмите на товар — в «Остатки по ячейкам» останутся его ячейки; нажмите на ячейку — в «Содержимое выбранной ячейки» останутся её записи. Главная таблица от этого не меняется. Снять выбор: ещё раз нажмите на то же значение или «↺ Показать весь склад» вверху.</span></div></div>')

full = s.call("GET", f"/api/v1/dashboard/{DID}")[1]["result"]; pos = json.loads(full["position_json"])
for k in [k for k, v in pos.items() if isinstance(v, dict) and (v.get("type") == "CHART" or (v.get("type") == "ROW" and k != "ROW-NAVBAR") or k.startswith("MARKDOWN-stock-"))]: del pos[k]
rows = [r for r in pos["GRID_ID"]["children"] if r == "ROW-NAVBAR"]
names = {c["id"]: c["slice_name"] for c in s.call("GET", f"/api/v1/dashboard/{DID}/charts")[1]["result"]}


def add_row(children):
    rid = f"ROW-S{len(rows)}"; rows.append(rid); pos[rid] = {"type": "ROW", "id": rid, "children": [], "parents": ["ROOT_ID", "GRID_ID"], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
    for kind, ref, w, h in children:
        if kind == "md":
            cid = f"MARKDOWN-stock-{len(rows)}"; meta = {"width": w, "height": h, "code": ref}; typ = "MARKDOWN"
        else:
            cid = f"CHART-{ref}"; meta = {"chartId": ref, "width": w, "height": h, "sliceName": names.get(ref, "")}; typ = "CHART"
        pos[cid] = {"type": typ, "id": cid, "children": [], "parents": ["ROOT_ID", "GRID_ID", rid], "meta": meta}; pos[rid]["children"].append(cid)


add_row([("md", STRIP1, 12, 9)])
add_row([("chart", units, 12, 28)])   # 28*8=224 px: заголовок и 4 единицы (~200 px) без ползунка и с зазором ~25 px; строки поиска нет (paginate_tables.py убирает её у малых таблиц); пятая единица измерения потребует ~30 px (29–31 единицу)
add_row([("md", STRIP2, 12, 14)])   # 14*8=112 px: подсказка в 3–4 строки не обрезается
add_row([("chart", b, 4, 18) for b in big if b])
add_row([("chart", c, 6, 50) for c in (zones, free) if c])
add_row([("chart", prod, 12, 60)] if prod else [])
add_row([("chart", cells, 12, 60)] if cells else [])
add_row([("chart", DETAIL, 12, 60)] if DETAIL else [])
pos["GRID_ID"]["children"] = rows
st, r = s.call("PUT", f"/api/v1/dashboard/{DID}", {"position_json": json.dumps(pos, ensure_ascii=False)}); print("раскладка: HTTP", st)
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run(["docker", "cp", os.path.join(here, "backfill_query_context.py"), "superset:/tmp/"], check=False)
out = subprocess.run(["docker", "exec", "superset", "python", "/tmp/backfill_query_context.py"], capture_output=True, text=True)
print("query_context:", (out.stdout.strip().splitlines() or ["нет вывода"])[-1])
