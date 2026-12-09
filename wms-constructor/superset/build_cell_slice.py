#!/usr/bin/env python3
"""Дашборд «Срез по ячейкам» (slug wms-cell-slice): таблица ячеек склада.
ИЗМЕНЕНО 2026-12-08 по снимку заказчика: три диаграммы под таблицей и обе полоски-подзаголовка убраны, остаётся одна таблица высотой
TABLE_H = 160 (около 12 строк на экране вместо 6), клик по таблице ничего не рассылает; записи для wms-cell-slice в stock_scopes.py нет
(скрипт останавливается, если в записи указан график, которого нет на дашборде). Абзацы ниже про диаграммы — история.

Решения заказчика 2026-12-08: таблица полностью как в шаблоне «Отчёт срез по ячейкам» (21 столбец), строка на пару
«ячейка + товар»; слева фильтры; под таблицей три диаграммы; тестовые данные не делаем; всплывающее окно по клику
невозможно (Drill to detail у Public закрыт намеренно, trim_public_role.py), вместо него клик по таблице меняет
диаграммы под ней (как «Остатки склада» и «Приходы»).

Что создаёт (только своё, чужие объекты не трогает):
  набор данных dm_cell_slice (SQL — cell_slice_sql.py);
  таблица «Срез по ячейкам» (красная главная: MASTER_TABLE в apply_portal_chrome.py);
  диаграммы «Ячейки по заполненности», «Ячейки по типам», «Ряды хранения: всего ячеек и занято»;
  дашборд «Срез по ячейкам» (slug wms-cell-slice, опубликован, роль Public).
Фильтры слева — add_filters.py, области кликов — stock_scopes.py, страницы — paginate_tables.py: все три запускает finalize.py.

Порядок:  SUPERSET_URL=http://<адрес>:8088 python3 build_cell_slice.py [--rebuild]   ->   python3 finalize.py   (в фоне, ~2,5 мин)
          -> права на данные для анонима (grant_public_data.sql) -> python3 check_all.py -> python3 build_desktop.py (ярлык станет ссылкой).
--rebuild удаляет и пересоздаёт ТОЛЬКО этот дашборд, его диаграммы и набор dm_cell_slice.
"""
import json, os, subprocess, sys

from sscli import SS, clean, B
import sdesign as D
import cell_slice_sql as C

THEME = "Остатки"
COL = D.THEMES[THEME]
TITLE, SLUG, DS_NAME = "Срез по ячейкам", "wms-cell-slice", "dm_cell_slice"
N_TABLE = "Срез по ячейкам"
TABLE_H = 160   # высота таблицы в единицах по 8 px: около 12 строк на экране (решение заказчика 2026-12-08)
s = SS()
REBUILD = "--rebuild" in sys.argv

st, r = s.call("GET", "/api/v1/database/")
DB_ID = next(d["id"] for d in r["result"] if d["database_name"] == "LV_MERIDIAN (WMS)")
st, r = s.call("GET", "/api/v1/dashboard/?q=" + json.dumps({"page_size": 100}))
mine = [d for d in r.get("result", []) if d.get("slug") == SLUG or d["dashboard_title"] == TITLE]
have = {d["table_name"]: d["id"] for d in s.list_all("/api/v1/dataset/", "id,table_name")}   # сервер отдаёт максимум 100 за раз
if (mine or DS_NAME in have) and not REBUILD:
    sys.exit("«%s» уже есть (дашбордов %d, набор %s). Для пересборки: --rebuild (удалит и пересоздаст только своё)." % (TITLE, len(mine), "есть" if DS_NAME in have else "нет"))
if REBUILD:
    for d in mine: print("удаляю свой дашборд", d["id"], s.call("DELETE", f"/api/v1/dashboard/{d['id']}")[0])
    if DS_NAME in have:
        st, r = s.call("GET", "/api/v1/chart/?q=" + json.dumps({"filters": [{"col": "datasource_id", "opr": "eq", "value": have[DS_NAME]}], "page_size": 100}))
        for c in r.get("result", []): s.call("DELETE", f"/api/v1/chart/{c['id']}")
        print("удаляю свой набор", DS_NAME, s.call("DELETE", f"/api/v1/dataset/{have.pop(DS_NAME)}")[0])

st, r = s.call("POST", "/api/v1/dataset/", {"database": DB_ID, "schema": "dbo", "table_name": DS_NAME, "sql": C.SQL, "owners": [1]})
print(f"набор «{DS_NAME}»: HTTP {st}", "" if st < 300 else clean(r)[:400])
if st >= 300: sys.exit("набор не создан")
DS = r["id"]
st, r = s.call("GET", f"/api/v1/dataset/{DS}")
got = [c["column_name"] for c in r["result"]["columns"]]
lack = [c for c in C.COLUMNS + ["cell_id", "occupied"] if c not in got]
if lack: sys.exit(f"в наборе нет столбцов: {lack} (есть: {got})")
print("столбцов в наборе:", len(got))

st, r = s.call("POST", "/api/v1/dashboard/", {"dashboard_title": TITLE, "slug": SLUG, "published": True, "css": D.dashboard_css(THEME), "owners": [1]})
if st >= 300: sys.exit("дашборд: " + clean(r)[:300])
DASH = r["id"]; print("дашборд создан, id", DASH)


def chart(name, viz, params):
    params = dict(params); params.update({"viz_type": viz, "datasource": f"{DS}__table", "time_range": "No filter"})
    st, r = s.call("POST", "/api/v1/chart/", {"slice_name": name, "viz_type": viz, "datasource_id": DS, "datasource_type": "table",
                                               "params": json.dumps(params, ensure_ascii=False), "dashboards": [DASH], "owners": [1]})
    print(f"  диаграмма «{name}» ({viz}): HTTP {st}", "" if st < 300 else clean(r)[:240])
    return r["id"] if st < 300 else None


t_id = chart(N_TABLE, "table", {
    "query_mode": "raw", "all_columns": C.COLUMNS, "adhoc_filters": [], "row_limit": 10000, "order_desc": False, "include_search": True,
    "page_length": 25, "show_cell_bars": False, "color_pn": False, "align_pn": False, "conditional_formatting": [], "emit_filter": False})
if not t_id: sys.exit("таблица не создана")

# ---------- раскладка (единица высоты = 8 px)
pos = {"DASHBOARD_VERSION_KEY": "v2", "ROOT_ID": {"type": "ROOT", "id": "ROOT_ID", "children": ["GRID_ID"]},
       "GRID_ID": {"type": "GRID", "id": "GRID_ID", "children": [], "parents": ["ROOT_ID"]},
       "HEADER_ID": {"id": "HEADER_ID", "type": "HEADER", "meta": {"text": TITLE}}}
rows = []


def add_row(children):
    rid = f"ROW-{len(rows) + 1}"; rows.append(rid)
    pos[rid] = {"type": "ROW", "id": rid, "children": [c[0] for c in children], "parents": ["ROOT_ID", "GRID_ID"], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
    for cid, typ, meta in children: pos[cid] = {"type": typ, "id": cid, "children": [], "parents": ["ROOT_ID", "GRID_ID", rid], "meta": meta}


def md(i, html, h):
    return (f"MARKDOWN-{i}", "MARKDOWN", {"width": 12, "height": h, "code": html})


def ch(cid, name, w, h):
    return (f"CHART-{cid}", "CHART", {"chartId": cid, "width": w, "height": h, "sliceName": name})


add_row([md(1, D.banner(TITLE, COL, True, 30), 10)])
add_row([ch(t_id, N_TABLE, 12, TABLE_H)])
pos["GRID_ID"]["children"] = rows
for cid in (t_id,): s.call("PUT", f"/api/v1/chart/{cid}", {"dashboards": [DASH]})
st, rel = s.call("GET", "/api/v1/dashboard/related/roles")
pub = next((o["value"] for o in rel.get("result", []) if o["text"] == "Public"), None)
body = {"position_json": json.dumps(pos, ensure_ascii=False), "published": True, "css": D.dashboard_css(THEME),
        "json_metadata": json.dumps({"color_scheme": COL[3], "refresh_frequency": 0, "label_colors": {}, "cross_filters_enabled": False})}
if pub: body["roles"] = [pub]
st, r = s.call("PUT", f"/api/v1/dashboard/{DASH}", body)
print("раскладка и роль Public: HTTP", st, "" if st < 300 else clean(r)[:300])
# диаграммы, созданные через API, без query_context не отдают данные: заполняем (скрипт идемпотентен)
HERE = os.path.dirname(os.path.abspath(__file__))
subprocess.run(["docker", "cp", os.path.join(HERE, "backfill_query_context.py"), "superset:/tmp/"], check=False)
out = subprocess.run(["docker", "exec", "superset", "python", "/tmp/backfill_query_context.py"], capture_output=True, text=True)
print("query_context:", (out.stdout.strip().splitlines() or ["нет вывода"])[-1])
print(f"\nГОТОВО: {B}/superset/dashboard/{SLUG}/?standalone=2  (набор id {DS}, дашборд id {DASH}). Дальше: finalize.py (в фоне).")
