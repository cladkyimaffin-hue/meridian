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
PARAMS = {TY: {"orientation": "vertical"}}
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

# 1б) метки «Показано …» (решение заказчика 2026-12-05: видеть, что выбрано кликом, по любому столбцу). Handlebars-график без столбцов: считает по тому,
#     что сейчас показано, и пишет значение столбца только если оно ОДНО на всю выборку (поставщик, статус, тип, номер прихода). Реагируют на те же
#     клики и левые фильтры, что и таблица под ними (области — stock_scopes.py, CONFIGS["wms-receipts"]).
GREEN = D.THEMES["Приходы"]
LBL_LIST, LBL_LINES = "Показано в списке документов", "Показано в строках приходов"
dsid = {d["table_name"]: d["id"] for d in s.list_all("/api/v1/dataset/", "id,table_name")}
def met(label, expr): return {"expressionType": "SQL", "sqlExpression": expr, "label": label, "hasCustomLabel": True}
ONE = lambda col: f"CASE WHEN COUNT(DISTINCT {col}) = 1 THEN MAX({col}) END"
NARROW = lambda cols: "CASE WHEN " + " OR ".join(f"COUNT(DISTINCT {c}) = 1" for c in cols) + " THEN 1 ELSE 0 END"
def tpl(color, count_title, extra, chips):
    chip = lambda t, v: '{{#if %s}}<span style="background:@C@;color:#fff;border-radius:12px;padding:3px 12px;white-space:nowrap">%s: <b>{{%s}}</b></span>{{/if}}' % (v, t, v)
    return ('{{#each data}}<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:14px;padding:2px 4px">'
            '<span style="font-weight:800;color:@C@">ПОКАЗАНО</span>{{#if n}}<span>' + count_title + ': <b>{{n}}</b></span>' + extra
            + "".join(chip(t, v) for t, v in chips)
            + '{{#unless narrowed}}<span style="color:#6b6b6b">выбор не сделан — все</span>{{/unless}}'
            '{{else}}<span style="color:#6b6b6b">под выбор ничего не найдено</span>{{/if}}</div>{{/each}}').replace("@C@", color)
def ensure_label(name, ds_name, metrics, template):
    want = {"viz_type": "handlebars", "datasource": f"{dsid[ds_name]}__table", "query_mode": "aggregate", "groupby": [], "all_columns": [], "metrics": metrics,
            "adhoc_filters": [], "row_limit": 1, "order_desc": True, "handlebars_template": template, "styleTemplate": "", "emit_filter": False, "time_range": "No filter"}
    cid = charts.get(name)
    if cid:
        cur = json.loads(s.call("GET", f"/api/v1/chart/{cid}")[1]["result"]["params"]); new = dict(cur, **want)
        if new == cur: print(f"  метка «{name}» уже такая"); return cid, False
        print(f"  обновляю метку «{name}» (#{cid})")
        if APPLY:
            st, r = s.call("PUT", f"/api/v1/chart/{cid}", {"params": json.dumps(new, ensure_ascii=False), "query_context": None})
            if st >= 300: print("  ОШИБКА", cid, clean(r)[:200])
        return cid, True
    print(f"  создаю метку «{name}»")
    if not APPLY: return -1 - len(I), True            # пробный прогон: номер-заглушка для раскладки
    st, r = s.call("POST", "/api/v1/chart/", {"slice_name": name, "viz_type": "handlebars", "datasource_id": dsid[ds_name], "datasource_type": "table",
                                               "params": json.dumps(want, ensure_ascii=False), "dashboards": [DID], "owners": [1]})
    if st >= 300: sys.exit("ОШИБКА создания метки: " + clean(r)[:200])
    return r["id"], True
I[LBL_LIST], c1 = ensure_label(LBL_LIST, "dm_receipts",
    [met("n", "COUNT(1)"), met("sup", ONE("supplier")), met("st", ONE("status")), met("ty", ONE("receipt_type")), met("narrowed", NARROW(["supplier", "status", "receipt_type"]))],
    tpl(RED[0], "Документов", "", [("Поставщик", "sup"), ("Статус", "st"), ("Тип", "ty")]))
I[LBL_LINES], c2 = ensure_label(LBL_LINES, "dm_receipt_lines",
    [met("n", "COUNT(1)"), met("docs", "COUNT(DISTINCT receipt_code)"), met("doc", ONE("receipt_code")), met("sup", ONE("supplier")), met("st", ONE("status")),
     met("ty", ONE("receipt_type")), met("narrowed", NARROW(["receipt_code", "supplier", "status", "receipt_type"]))],
    tpl(GREEN[0], "Строк", ' · <span>документов: <b>{{docs}}</b></span>', [("Документ", "doc"), ("Поставщик", "sup"), ("Статус", "st"), ("Тип", "ty")]))
changed = changed or c1 or c2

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
add_row([("chart", LBL_LIST, 12, 9)])                                           # что сужает список документов
add_row([("chart", LIST, 12, 60)])                                              # материнская таблица
add_row([("chart", LBL_LINES, 12, 9)])                                          # что сужает строки приходов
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
