#!/usr/bin/env python3
"""«Приходы» (wms-receipts): «Список документов» — материнская таблица, остальное — её источники и детали (решение заказчика 2026-12-04).

Раскладка сверху вниз:
  строка «Всего документов N» (график «Всего документов», тонкая полоса; число пересчитывается по левым фильтрам, на клики не реагирует)
  «По статусам» | «По типам» | «Поставщики по числу закупок» — источники: клик в любом из трёх оставляет в списке только эти документы
  «Список документов» — материнская (красная, оформление: apply_portal_chrome.py); клик по НОМЕРУ ПРИХОДА оставляет в «Строки приходов» только его строки
  «Строки приходов»
Убраны с дашборда: «По дням», «Ожидаемое количество по типам и единицам» (сами графики в Superset не удаляются).
Кто кого фильтрует задаёт stock_scopes.py (CONFIGS["wms-receipts"]); флаг emit_filter в этой версии Superset клики не ограничивает.
Идемпотентно, по названиям, не по номерам. Только метаданные Superset. Запуск: SUPERSET_URL=... python3 receipts_extras.py [--apply]
"""
import json, os, subprocess, sys
from sscli import SS, clean
APPLY = "--apply" in sys.argv
SLUG = "wms-receipts"
s = SS()
dash = {d["slug"]: d["id"] for d in s.list_all("/api/v1/dashboard/", "id,slug") if d.get("slug")}
if SLUG not in dash: sys.exit(f"нет дашборда {SLUG}")
DID = dash[SLUG]
charts = {c["slice_name"]: c["id"] for c in s.call("GET", f"/api/v1/dashboard/{DID}/charts")[1]["result"]}
TOTAL, ST, TY, SUP, LIST, LINES = "Всего документов", "По статусам", "По типам", "Поставщики по числу закупок", "Список документов", "Строки приходов"
missing = [n for n in (TOTAL, ST, TY, SUP, LIST, LINES) if n not in charts]
if missing: sys.exit(f"на дашборде нет графиков: {missing}")
I = {n: charts[n] for n in (TOTAL, ST, TY, SUP, LIST, LINES)}

# 1) параметры блоков: полоса итога компактнее; клики исходят только от источников и списка
EMIT = {TOTAL: False, ST: True, TY: True, SUP: True, LIST: True, LINES: False}
changed = False
for name, cid in I.items():
    p = json.loads(s.call("GET", f"/api/v1/chart/{cid}")[1]["result"]["params"]); new = dict(p, emit_filter=EMIT[name])
    if name == TOTAL: new.update(header_font_size=0.45, subheader_font_size=0.18)
    if new != p:
        print(f"  обновляю параметры «{name}» (#{cid})"); changed = True
        if APPLY:
            st, r = s.call("PUT", f"/api/v1/chart/{cid}", {"params": json.dumps(new, ensure_ascii=False), "query_context": None})   # контекст пересоберёт backfill
            if st >= 300: print("  ОШИБКА", cid, clean(r)[:200])
    else: print(f"  параметры «{name}» уже такие")

# 2) раскладка
full = s.call("GET", f"/api/v1/dashboard/{DID}")[1]["result"]; pos = json.loads(full["position_json"]); old = json.dumps(pos, sort_keys=True)
for k in [k for k, v in pos.items() if isinstance(v, dict) and (v.get("type") == "CHART" or (v.get("type") == "ROW" and k != "ROW-NAVBAR"))]: del pos[k]
rows = [r for r in pos["GRID_ID"]["children"] if r == "ROW-NAVBAR"]
def add_row(children):
    rid = f"ROW-R{len(rows)}"; rows.append(rid)
    pos[rid] = {"type": "ROW", "id": rid, "children": [], "parents": ["ROOT_ID", "GRID_ID"], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
    for name, w, h in children:
        cid = f"CHART-{I[name]}"
        pos[cid] = {"type": "CHART", "id": cid, "children": [], "parents": ["ROOT_ID", "GRID_ID", rid], "meta": {"chartId": I[name], "width": w, "height": h, "sliceName": name}}
        pos[rid]["children"].append(cid)
add_row([(TOTAL, 12, 14)])                                   # 14*8 = 112 px: заголовок, число и подпись
add_row([(ST, 4, 60), (TY, 4, 60), (SUP, 4, 60)])           # источники: клик сужает «Список документов»; 60 — как нужно таблице поставщиков (ровный нижний край)
add_row([(LIST, 12, 60)])                                    # материнская таблица
add_row([(LINES, 12, 60)])                                   # детали
pos["GRID_ID"]["children"] = rows
if json.dumps(pos, sort_keys=True) == old: print("раскладка уже такая: изменений нет")
else:
    print("раскладка: строка итога; статусы | типы | поставщики; список документов; строки приходов (убраны «По дням» и «Ожидаемое количество…»)"); changed = True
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
