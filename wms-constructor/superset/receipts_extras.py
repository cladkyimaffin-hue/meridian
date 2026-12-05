#!/usr/bin/env python3
"""«Приходы» (wms-receipts): «Список документов» — материнская таблица, остальное — её источники и детали (решение заказчика 2026-12-04).

Раскладка сверху вниз:
  «По статусам» | «По типам» | «Поставщики по числу закупок» — источники: клик в любом из трёх оставляет в списке только эти документы
  подсказка-полоска (как пользоваться)
  метка «Показано в списке документов»: что сейчас сужает список (клики по источникам и левые фильтры)
  «Список документов» — материнская (красная, оформление: apply_portal_chrome.py); клик по любой ячейке оставляет в «Строки приходов» только строки с этим значением
  метка «Показано в строках приходов»: что сейчас сужает строки (клик по списку и левые фильтры)
  «Строки приходов»
Убраны с дашборда: «По дням», «Ожидаемое количество по типам и единицам», «Всего документов» (решения заказчика 2026-12-04 и 2026-12-05;
сами графики в Superset не удаляются, число документов видно в строке поиска списка «N records»).
«По типам» — вертикальные столбцы: у горизонтальных клик в этой версии Superset отправляет в фильтр число (количество приходов), а не название типа (журнал 2026-12-05).
Кто кого фильтрует задаёт stock_scopes.py (CONFIGS["wms-receipts"]); флаг emit_filter в этой версии Superset клики не ограничивает.
Идемпотентно, по названиям, не по номерам. Только метаданные Superset. Запуск: SUPERSET_URL=... python3 receipts_extras.py [--apply]
"""
import json, os, subprocess, sys
from sscli import SS, clean
import sdesign as D
APPLY = "--apply" in sys.argv
SLUG = "wms-receipts"
s = SS()
dash = {d["slug"]: d["id"] for d in s.list_all("/api/v1/dashboard/", "id,slug") if d.get("slug")}
if SLUG not in dash: sys.exit(f"нет дашборда {SLUG}")
DID = dash[SLUG]
charts = {c["slice_name"]: c["id"] for c in s.call("GET", f"/api/v1/dashboard/{DID}/charts")[1]["result"]}
ST, TY, SUP, LIST, LINES = "По статусам", "По типам", "Поставщики по числу закупок", "Список документов", "Строки приходов"
missing = [n for n in (ST, TY, SUP, LIST, LINES) if n not in charts]
if missing: sys.exit(f"на дашборде нет графиков: {missing}")
I = {n: charts[n] for n in (ST, TY, SUP, LIST, LINES)}
RED = D.THEMES["Требует внимания"]

# 1) параметры блоков: клики исходят только от источников и списка; «По типам» — вертикальные столбцы (см. выше)
EMIT = {ST: True, TY: True, SUP: True, LIST: True, LINES: False}
# цвета (решение заказчика 2026-12-05): у каждого статуса и типа свой цвет — на графике, в строках списка и в метках; выбор одного столбца сужает таблицу до него,
# и таблица получается цвета выбранного: строка списка тонируется по СТАТУСУ, ячейка «Тип прихода» красится по ТИПУ (больше одного цвета на строку правила Superset не дают)
STATUS_COLORS = {"Выполнен": "#2E8B3E", "В работе": "#2F7FD1", "В ожидании": "#F0A92E", "Приостановлен": "#8A8F98", "Отменен": "#C0392B"}
TYPE_COLORS = {"Закупка у поставщика": "#6A1B9A", "Собственное производство": "#00838F", "Давальческое производство": "#AD1457", "Перемещение": "#5D4037",
               "Комплектация": "#9E9D24", "Возврат": "#E64A19", "Из производства": "#283593", "(не указан)": "#90A4AE"}
def tint(h, a):   # смесь цвета с белым: a — доля цвета
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5)); f = lambda c: round(255 - (255 - c) * a)
    return "#%02X%02X%02X" % (f(r), f(g), f(b))
def cf(column, colors, a, row=False):   # условное форматирование таблицы по тексту ячейки (оператор «содержит»: полные названия друг в друге не встречаются)
    return [{"column": column, "operator": "containing", "targetValue": v, "colorScheme": tint(c, a), "toAllRow": row, "toTextColor": False} for v, c in colors.items()]
CF_LIST = cf("Статус", STATUS_COLORS, 0.28, row=True) + cf("Тип прихода", TYPE_COLORS, 0.5)   # правила типа — после строковых, чтобы ячейка типа была ярче строки
CF_LABEL = cf("Выбран статус", STATUS_COLORS, 0.5) + cf("Выбран тип прихода", TYPE_COLORS, 0.5)
BAR = {"stack": "Stack", "only_total": True, "show_value": True}   # столбец на категорию (ряд = сама категория → свой цвет и настоящая легенда); число над столбцом
PARAMS = {TY: dict(BAR, orientation="vertical", groupby=["Тип прихода"]), ST: dict(BAR, groupby=["Статус"]), LIST: {"conditional_formatting": CF_LIST}}
changed = False
for name, cid in I.items():
    p = json.loads(s.call("GET", f"/api/v1/chart/{cid}")[1]["result"]["params"]); new = dict(p, emit_filter=EMIT[name])
    new.update(PARAMS.get(name, {}))
    if new != p:
        print(f"  обновляю параметры «{name}» (#{cid})"); changed = True
        if APPLY:
            st, r = s.call("PUT", f"/api/v1/chart/{cid}", {"params": json.dumps(new, ensure_ascii=False), "query_context": None})   # контекст пересоберёт backfill
            if st >= 300: print("  ОШИБКА", cid, clean(r)[:200])
    else: print(f"  параметры «{name}» уже такие")

# 1б) метки «Показано …» (решение заказчика 2026-12-05: видеть, что выбрано кликом, по любому столбцу). Таблицы из ОДНОЙ строки без столбцов-измерений
#     (Handlebars не подходит: политика безопасности этого Superset запрещает выполнять шаблоны, 'unsafe-eval', проверено 2026-12-05).
#     В ячейке — значение столбца, если оно ОДНО на всю показанную выборку, иначе «все»; считают по тому же, что сейчас показано в таблице под ними
#     (клики и левые фильтры; области — stock_scopes.py, CONFIGS["wms-receipts"]). Признак wms_skip_paginate: paginate_tables.py такие таблицы не трогает.
LBL_LIST, LBL_LINES = "Показано в списке документов", "Показано в строках приходов"
dsid = {d["table_name"]: d["id"] for d in s.list_all("/api/v1/dataset/", "id,table_name")}
def met(label, expr): return {"expressionType": "SQL", "sqlExpression": expr, "label": label, "hasCustomLabel": True}
ONEV = lambda col: f"CASE WHEN COUNT(1) = 0 THEN N'—' WHEN COUNT(DISTINCT {col}) = 1 THEN CAST(MAX({col}) AS nvarchar(300)) ELSE N'все' END"
LABEL_TABLE = {"viz_type": "table", "query_mode": "aggregate", "groupby": [], "all_columns": [], "adhoc_filters": [], "row_limit": 10, "server_pagination": False,
               "include_search": False, "page_length": 0, "show_cell_bars": False, "color_pn": False, "align_pn": False, "table_timestamp_format": "smart_date",
               "emit_filter": False, "time_range": "No filter", "order_desc": False, "wms_skip_paginate": True}
def ensure_label(name, ds_name, metrics):
    want = dict(LABEL_TABLE, datasource=f"{dsid[ds_name]}__table", metrics=metrics, conditional_formatting=CF_LABEL)
    cid = charts.get(name)
    if cid:
        ch = s.call("GET", f"/api/v1/chart/{cid}")[1]["result"]; cur = json.loads(ch["params"])
        if ch["viz_type"] == "table" and all(cur.get(k) == v for k, v in want.items()): print(f"  метка «{name}» уже такая"); return cid, False
        print(f"  обновляю метку «{name}» (#{cid}): таблица в одну строку")
        if APPLY:
            st, r = s.call("PUT", f"/api/v1/chart/{cid}", {"viz_type": "table", "params": json.dumps(want, ensure_ascii=False), "query_context": None})
            if st >= 300: print("  ОШИБКА", cid, clean(r)[:200])
        return cid, True
    print(f"  создаю метку «{name}»")
    if not APPLY: return -1 - len(I), True            # пробный прогон: номер-заглушка для раскладки
    st, r = s.call("POST", "/api/v1/chart/", {"slice_name": name, "viz_type": "table", "datasource_id": dsid[ds_name], "datasource_type": "table",
                                               "params": json.dumps(want, ensure_ascii=False), "dashboards": [DID], "owners": [1]})
    if st >= 300: sys.exit("ОШИБКА создания метки: " + clean(r)[:200])
    return r["id"], True
I[LBL_LIST], c1 = ensure_label(LBL_LIST, "dm_receipts",
    [met("Документов в списке", "COUNT(1)"), met("Выбран поставщик", ONEV("supplier")), met("Выбран статус", ONEV("status")), met("Выбран тип прихода", ONEV("receipt_type"))])
I[LBL_LINES], c2 = ensure_label(LBL_LINES, "dm_receipt_lines",
    [met("Строк", "COUNT(1)"), met("Документов", "COUNT(DISTINCT receipt_code)"), met("Выбран документ", ONEV("receipt_code")), met("Выбран поставщик", ONEV("supplier")),
     met("Выбран статус", ONEV("status")), met("Выбран тип прихода", ONEV("receipt_type"))])
changed = changed or c1 or c2

# 1в) цвета на уровне дашборда (label_colors): «Выполнен» зелёный и «Закупка у поставщика» фиолетовый на всех графиках, существующие цвета не трогаем
if True:   # читается всегда, запись только с --apply
    full0 = s.call("GET", f"/api/v1/dashboard/{DID}")[1]["result"]; md0 = json.loads(full0["json_metadata"])
    want_lc = dict(md0.get("label_colors") or {}, **STATUS_COLORS, **TYPE_COLORS)
    if md0.get("label_colors") != want_lc:
        print("  цвета дашборда: добавляю цвета статусов и типов"); changed = True
        if APPLY:
            st, r = s.call("PUT", f"/api/v1/dashboard/{DID}", {"json_metadata": json.dumps(dict(md0, label_colors=want_lc), ensure_ascii=False)}); print("  запись цветов: HTTP", st)
    else: print("  цвета дашборда уже такие")

# 2) раскладка
full = s.call("GET", f"/api/v1/dashboard/{DID}")[1]["result"]; pos = json.loads(full["position_json"]); old = json.dumps(pos, sort_keys=True)
for k in [k for k, v in pos.items() if isinstance(v, dict) and (v.get("type") == "CHART" or (v.get("type") == "ROW" and k != "ROW-NAVBAR") or k.startswith("MARKDOWN-receipts-"))]: del pos[k]
rows = [r for r in pos["GRID_ID"]["children"] if r == "ROW-NAVBAR"]
badge = lambda text, bg, fg: f'<span style="display:inline-block;padding:4px 12px;border-radius:10px;font-weight:800;white-space:nowrap;background:{bg};color:{fg}">{text}</span>'
HINT = (f'<div style="border-radius:14px;background:linear-gradient(90deg,{RED[0]},{RED[1]});color:#fff;font-size:15px"><div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:10px 16px">'
        + badge("СПИСОК ДОКУМЕНТОВ", "#fff", RED[0]) + '<span style="flex:1 1 360px">Нажмите на <b>статус</b>, <b>тип</b> или <b>название поставщика</b> сверху — в списке останутся их документы. Нажмите на ячейку списка (<b>номер прихода</b>, <b>поставщик</b>, <b>статус</b>, <b>тип</b>) — ниже останутся строки с этим значением. Над таблицами написано, что показано.</span></div></div>')
def add_row(children):
    rid = f"ROW-R{len(rows)}"; rows.append(rid)
    pos[rid] = {"type": "ROW", "id": rid, "children": [], "parents": ["ROOT_ID", "GRID_ID"], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
    for kind, ref, w, h in children:
        if kind == "md": cid = f"MARKDOWN-receipts-{len(rows)}"; meta = {"width": w, "height": h, "code": ref}; typ = "MARKDOWN"
        else: cid = f"CHART-{I[ref]}"; meta = {"chartId": I[ref], "width": w, "height": h, "sliceName": ref}; typ = "CHART"
        pos[cid] = {"type": typ, "id": cid, "children": [], "parents": ["ROOT_ID", "GRID_ID", rid], "meta": meta}
        pos[rid]["children"].append(cid)
add_row([("chart", ST, 4, 60), ("chart", TY, 4, 60), ("chart", SUP, 4, 60)])   # источники: клик сужает «Список документов»; 60 — как нужно таблице поставщиков (ровный нижний край)
add_row([("md", HINT, 12, 8)])                                                  # 8*8 = 64 px: подсказка в 1–2 строки
add_row([("chart", LBL_LIST, 12, 16)])                                           # что сужает список документов
add_row([("chart", LIST, 12, 60)])                                              # материнская таблица
add_row([("chart", LBL_LINES, 12, 16)])                                          # что сужает строки приходов
add_row([("chart", LINES, 12, 60)])                                             # детали
pos["GRID_ID"]["children"] = rows
if json.dumps(pos, sort_keys=True) == old: print("раскладка уже такая: изменений нет")
else:
    print("раскладка: статусы | типы | поставщики; подсказка; список документов; строки приходов (убраны «По дням», «Ожидаемое количество…», «Всего документов»)"); changed = True
    if APPLY:
        st, r = s.call("PUT", f"/api/v1/dashboard/{DID}", {"position_json": json.dumps(pos, ensure_ascii=False)}); print("  запись: HTTP", st)
# 3) убранные из раскладки графики отвязываются от дашборда (сами графики остаются в Superset, их можно добавить обратно)
for name, cid in [(n, c) for n, c in charts.items() if c not in I.values()]:
    ids = [d["id"] for d in s.call("GET", f"/api/v1/chart/{cid}")[1]["result"].get("dashboards", []) if d["id"] != DID]
    print(f"  отвязываю от дашборда «{name}» (#{cid}); график остаётся в Superset"); changed = True
    if APPLY:
        st, r = s.call("PUT", f"/api/v1/chart/{cid}", {"dashboards": ids})
        if st >= 300: print("  ОШИБКА", cid, clean(r)[:200])
if not APPLY:
    sys.exit("пробный прогон: ничего не записано" if changed else None)
if changed:
    here = os.path.dirname(os.path.abspath(__file__))
    subprocess.run(["docker", "cp", os.path.join(here, "backfill_query_context.py"), "superset:/tmp/"], check=False)
    out = subprocess.run(["docker", "exec", "superset", "python", "/tmp/backfill_query_context.py"], capture_output=True, text=True)
    print("query_context:", (out.stdout.strip().splitlines() or ["нет вывода"])[-1])
