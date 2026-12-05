#!/usr/bin/env python3
"""Остатки: кто кого фильтрует — область действия кросс-фильтров (два дашборда: «Остатки склада» и «Остатки: проблемные»).

Зачем: в этой версии Superset клик по таблице или графику рассылает фильтр во все блоки, даже при emit_filter=false
(VERIFIED по журналу 2026-12-02). Управляет этим только «Область действия кросс-фильтра» у каждого источника.

«Остатки склада» (wms-stock-parallel), решение заказчика 2026-12-03:
  главная таблица (единицы)  -> все блоки, кроме неё самой;
  «Остатки по товарам»       -> только «Остатки по ячейкам»;
  «Остатки по ячейкам»       -> только «Содержимое выбранной ячейки»;
  «Содержимое выбранной ячейки», оба графика зон -> никуда (клики никого не меняют).
«Остатки: проблемные» (wms-stock-issues), решение заказчика 2026-12-03:
  главная таблица «Проблемные остатки по зонам» -> «Отрицательные остатки», «Непригодный товар», «Резерв: ошибка запаса и другие причины»
  (в «Остатки по причинам» столбца «Зона» нет); эти четыре таблицы -> никуда.
«Приходы» (wms-receipts), решение заказчика 2026-12-04:
  «По статусам», «По типам», «Поставщики по числу закупок» -> «Список документов»; «Список документов» -> «Строки приходов»;
  «Строки приходов» и две метки «Показано в …» -> никуда; метки реагируют на те же клики, что и таблица под ними (блок «Всего документов» убран с дашборда 2026-12-05). Левые фильтры действуют на все блоки (список реагирует и на них).
Левые фильтры (у «Остатков склада» «Зона» и «Код товара», у «Остатков: проблемных» «Зона») главную таблицу не затрагивают.
Идемпотентно, по названиям графиков. Запуск после stock_extras.py и add_filters.py (иначе они сбросят настройки):
  SUPERSET_URL=... python3 stock_scopes.py            # пробный прогон (оба дашборда)
  SUPERSET_URL=... python3 stock_scopes.py --apply    # записать (копия json_metadata/position_json — в backups, права 600)
  SUPERSET_URL=... python3 stock_scopes.py --restore <файл копии>   # номер дашборда берётся из имени файла"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sscli import SS, clean

APPLY = "--apply" in sys.argv
ALL = "*"   # цель «все блоки, кроме источника»
CONFIGS = {
    "wms-stock-parallel": dict(
        master="Главная таблица: остатки по единицам измерения",
        left_filters=("Зона", "Код товара"),
        rules={"Главная таблица: остатки по единицам измерения": ALL,
               "Остатки по товарам": ["Остатки по ячейкам"],
               "Остатки по ячейкам": ["Содержимое выбранной ячейки"],
               "Содержимое выбранной ячейки": [],
               "Остатки по зонам и единицам измерения": [],
               "Свободно и резерв по зонам (все единицы вместе)": []},
        need_hint="Сначала stock_extras.py --apply"),
    "wms-stock-issues": dict(
        master="Проблемные остатки по зонам",
        left_filters=("Зона",),
        rules={"Проблемные остатки по зонам": ["Отрицательные остатки", "Непригодный товар", "Резерв: ошибка запаса и другие причины"],
               "Остатки по причинам": [], "Отрицательные остатки": [], "Непригодный товар": [],
               "Резерв: ошибка запаса и другие причины": []},
        need_hint="Сначала build_mb_reports.py"),
    "wms-receipts": dict(
        master="Список документов",
        left_filters=(),
        rules={"По статусам": ["Список документов", "Показано в списке документов"], "По типам": ["Список документов", "Показано в списке документов"],
               "Поставщики по числу закупок": ["Список документов", "Показано в списке документов"],
               "Список документов": ["Строки приходов", "Показано в строках приходов"], "Строки приходов": [],
               "Показано в списке документов": [], "Показано в строках приходов": []},
        need_hint="Сначала receipts_extras.py --apply"),
}
s = SS()
dash = {x.get("slug"): x["id"] for x in s.list_all("/api/v1/dashboard/", "id,slug")}

if "--restore" in sys.argv:
    f = sys.argv[sys.argv.index("--restore") + 1]
    m = re.search(r"dashboard(\d+)_before_scopes", os.path.basename(f)) or sys.exit("в имени файла нет номера дашборда (dashboard<id>_before_scopes_*)")
    old = json.load(open(f, encoding="utf-8"))
    st, r = s.call("PUT", f"/api/v1/dashboard/{int(m.group(1))}", {"json_metadata": old["json_metadata"], "position_json": old["position_json"]})
    sys.exit(f"восстановлено (дашборд {m.group(1)}): HTTP {st}")

pending = False
for SLUG, cfg in CONFIGS.items():
    print(f"== {SLUG}")
    if SLUG not in dash: sys.exit(f"нет дашборда {SLUG}")
    DID = dash[SLUG]
    full = s.call("GET", f"/api/v1/dashboard/{DID}")[1]["result"]
    md = json.loads(full["json_metadata"])
    ch = {c["slice_name"]: c["id"] for c in s.call("GET", f"/api/v1/dashboard/{DID}/charts")[1]["result"]}
    missing = [n for n in cfg["rules"] if n not in ch]
    if missing: sys.exit(f"на дашборде нет графиков: {missing}. {cfg['need_hint']}")
    ids = sorted(ch.values())
    name_of = {v: k for k, v in ch.items()}
    MASTER = cfg["master"]

    def conf(src, targets):
        return {"id": src, "crossFilters": {"scope": {"rootPath": ["ROOT_ID"], "excluded": [i for i in ids if i not in targets]}, "chartsInScope": sorted(targets)}}

    want_conf = {}
    for src_name, tg in cfg["rules"].items():
        targets = [i for i in ids if i != ch[src_name]] if tg == ALL else [ch[n] for n in tg]
        want_conf[str(ch[src_name])] = conf(ch[src_name], targets)
    new = json.loads(json.dumps(md))
    new["chart_configuration"] = want_conf
    new["cross_filters_enabled"] = True
    for f in new.get("native_filter_configuration", []):
        if f.get("name") in cfg["left_filters"]: f["scope"] = {"rootPath": ["ROOT_ID"], "excluded": [ch[MASTER]]}

    print("кросс-фильтры (кто -> кого меняет):")
    for k, v in want_conf.items():
        tg = v["crossFilters"]["chartsInScope"]
        print(f"  {name_of[int(k)][:46]:<46} -> {', '.join(name_of[i][:28] for i in tg) if tg else 'никого'}")
    if cfg["left_filters"]: print("левые фильтры не меняют:", name_of[ch[MASTER]][:44])
    if new == md: print("уже в нужном виде: изменений нет"); continue
    if not APPLY: pending = True; continue

    bk = "/opt/wms-constructor-secrets/backups/dashboard%d_before_scopes_%d.json" % (DID, time.time())
    json.dump({"json_metadata": full["json_metadata"], "position_json": full["position_json"]}, open(bk, "w", encoding="utf-8"), ensure_ascii=False); os.chmod(bk, 0o600)
    print("прежние настройки сохранены:", bk)
    st, r = s.call("PUT", f"/api/v1/dashboard/{DID}", {"json_metadata": json.dumps(new, ensure_ascii=False)})
    print("запись: HTTP", st, "" if st < 300 else clean(r)[:200])
if pending: sys.exit("пробный прогон: ничего не записано (для записи: --apply)")
