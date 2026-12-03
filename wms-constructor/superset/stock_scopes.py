#!/usr/bin/env python3
"""«Остатки склада» (wms-stock-parallel): кто кого фильтрует — область действия кросс-фильтров.

Зачем: в этой версии Superset клик по таблице или графику рассылает фильтр во все блоки, даже при emit_filter=false
(VERIFIED по журналу 2026-12-02). Управляет этим только «Область действия кросс-фильтра» у каждого источника.
Схема (решение заказчика 2026-12-03):
  главная таблица (единицы)  -> все блоки, кроме неё самой;
  «Остатки по товарам»       -> только «Остатки по ячейкам»;
  «Остатки по ячейкам»       -> только «Содержимое выбранной ячейки»;
  «Содержимое выбранной ячейки», оба графика зон -> никуда (клики никого не меняют).
Левые фильтры «Зона» и «Код товара» главную таблицу не затрагивают (она всегда показывает весь склад).
Идемпотентно, по названиям графиков. Запуск после stock_extras.py и add_filters.py (иначе они сбросят настройки):
  SUPERSET_URL=... python3 stock_scopes.py            # пробный прогон
  SUPERSET_URL=... python3 stock_scopes.py --apply    # записать (копия json_metadata/position_json — в backups, права 600)
  SUPERSET_URL=... python3 stock_scopes.py --restore <файл копии>"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sscli import SS, clean

APPLY = "--apply" in sys.argv
SLUG = "wms-stock-parallel"
MASTER = "Главная таблица: остатки по единицам измерения"
PRODUCTS, CELLS, DETAIL = "Остатки по товарам", "Остатки по ячейкам", "Содержимое выбранной ячейки"
ZONES, FREE = "Остатки по зонам и единицам измерения", "Свободно и резерв по зонам (все единицы вместе)"
LEFT_FILTERS = ("Зона", "Код товара")
s = SS()
d = next((x for x in s.list_all("/api/v1/dashboard/", "id,slug") if x.get("slug") == SLUG), None) or sys.exit(f"нет дашборда {SLUG}")
DID = d["id"]

if "--restore" in sys.argv:
    old = json.load(open(sys.argv[sys.argv.index("--restore") + 1], encoding="utf-8"))
    st, r = s.call("PUT", f"/api/v1/dashboard/{DID}", {"json_metadata": old["json_metadata"], "position_json": old["position_json"]})
    sys.exit(f"восстановлено: HTTP {st}")

full = s.call("GET", f"/api/v1/dashboard/{DID}")[1]["result"]
md = json.loads(full["json_metadata"])
ch = {c["slice_name"]: c["id"] for c in s.call("GET", f"/api/v1/dashboard/{DID}/charts")[1]["result"]}
missing = [n for n in (MASTER, PRODUCTS, CELLS, DETAIL, ZONES, FREE) if n not in ch]
if missing: sys.exit(f"на дашборде нет графиков: {missing}. Сначала stock_extras.py --apply")
ids = sorted(ch.values())
name_of = {v: k for k, v in ch.items()}


def conf(src, targets):
    return {"id": src, "crossFilters": {"scope": {"rootPath": ["ROOT_ID"], "excluded": [i for i in ids if i not in targets]}, "chartsInScope": sorted(targets)}}


want_conf = {
    str(ch[MASTER]): conf(ch[MASTER], [i for i in ids if i != ch[MASTER]]),
    str(ch[PRODUCTS]): conf(ch[PRODUCTS], [ch[CELLS]]),
    str(ch[CELLS]): conf(ch[CELLS], [ch[DETAIL]]),
    str(ch[DETAIL]): conf(ch[DETAIL], []),
    str(ch[ZONES]): conf(ch[ZONES], []),
    str(ch[FREE]): conf(ch[FREE], []),
}
new = json.loads(json.dumps(md))
new["chart_configuration"] = want_conf
new["cross_filters_enabled"] = True
for f in new.get("native_filter_configuration", []):
    if f.get("name") in LEFT_FILTERS: f["scope"] = {"rootPath": ["ROOT_ID"], "excluded": [ch[MASTER]]}

print("кросс-фильтры (кто -> кого меняет):")
for k, v in want_conf.items():
    tg = v["crossFilters"]["chartsInScope"]
    print(f"  {name_of[int(k)][:46]:<46} -> {', '.join(name_of[i][:28] for i in tg) if tg else 'никого'}")
print("левые фильтры не меняют:", name_of[ch[MASTER]][:44])
if new == md: print("уже в нужном виде: изменений нет"); sys.exit(0)
if not APPLY: sys.exit("пробный прогон: ничего не записано (для записи: --apply)")

bk = "/opt/wms-constructor-secrets/backups/dashboard%d_before_scopes_%d.json" % (DID, time.time())
json.dump({"json_metadata": full["json_metadata"], "position_json": full["position_json"]}, open(bk, "w", encoding="utf-8"), ensure_ascii=False); os.chmod(bk, 0o600)
print("прежние настройки сохранены:", bk)
st, r = s.call("PUT", f"/api/v1/dashboard/{DID}", {"json_metadata": json.dumps(new, ensure_ascii=False)})
print("запись: HTTP", st, "" if st < 300 else clean(r)[:200])
