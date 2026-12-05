#!/usr/bin/env python3
"""«Приходы» (wms-receipts): «Список документов» — материнская таблица, остальное — её источники и детали (решение заказчика 2026-12-04).

Раскладка сверху вниз:
  «По статусам» | «По типам» | «Поставщики по числу закупок» — источники: клик в любом из трёх оставляет в списке только эти документы
  подсказка-полоска (как пользоваться)
  «Список документов» — материнская (красная, оформление: apply_portal_chrome.py); клик по НОМЕРУ ПРИХОДА оставляет в «Строки приходов» только его строки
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

# 2) раскладка
full = s.call("GET", f"/api/v1/dashboard/{DID}")[1]["result"]; pos = json.loads(full["position_json"]); old = json.dumps(pos, sort_keys=True)
for k in [k for k, v in pos.items() if isinstance(v, dict) and (v.get("type") == "CHART" or (v.get("type") == "ROW" and k != "ROW-NAVBAR") or k.startswith("MARKDOWN-receipts-"))]: del pos[k]
rows = [r for r in pos["GRID_ID"]["children"] if r == "ROW-NAVBAR"]
badge = lambda text, bg, fg: f'<span style="display:inline-block;padding:4px 12px;border-radius:10px;font-weight:800;white-space:nowrap;background:{bg};color:{fg}">{text}</span>'
HINT = (f'<div style="border-radius:14px;background:linear-gradient(90deg,{RED[0]},{RED[1]});color:#fff;font-size:15px"><div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:10px 16px">'
        + badge("СПИСОК ДОКУМЕНТОВ", "#fff", RED[0]) + '<span style="flex:1 1 360px">Нажмите на <b>статус</b>, <b>тип</b> или <b>название поставщика</b> сверху — в списке останутся их документы. Нажмите на <b>номер прихода</b> — ниже останутся его строки.</span></div></div>')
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
add_row([("chart", LIST, 12, 60)])                                              # материнская таблица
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
