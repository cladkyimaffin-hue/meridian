#!/usr/bin/env python3
"""Очистка названий для пользователей: убирает повтор названия дашборда из названий графиков
(они не помещались в узких блоках), технические слова («параллельный», «проба») и латиницу.

Идемпотентен. Режим по умолчанию — пробный (ничего не пишет); запись: `python3 tidy_titles.py --apply`.
Запуск: SUPERSET_URL=http://<адрес>:8088 python3 tidy_titles.py [--apply]
После записи нужно запустить apply_portal_chrome.py, чтобы баннеры взяли новые названия дашбордов.
"""
import json, sys
from sscli import SS, clean

APPLY = "--apply" in sys.argv

# slug -> новое название дашборда (для пользователя)
DASH_RENAME = {
    "wms-stock-parallel": "Остатки склада",
    "home": "Склад «Меридиан»: главная",
}
# явные названия графиков (по id), где простое отрезание префикса даёт неясный текст
NAME_RENAME = {   # прежнее название -> новое (по названию, а не по номеру графика: переживает пересборку)
    "Самая старая незавершённая, дней": "Старейшая задача, дней",   # узкий тахометр: прежнее название не помещалось
    "Остатки (параллельно): товары": "Остатки по товарам",
    "Движение: строки журнала": "Строки журнала операций",
    "Приходы: строки": "Строки приходов",
    "Расход: строки": "Строки заказов",
    "Топ-30 товаров по движению за период": "Товары по движению за период",   # без «Топ»: показываем все товары, не 30
}
# префиксы, которые нужно убрать (кроме названия самого дашборда)
EXTRA_PREFIX = ["Остатки (параллельно): ", "Движение: ", "Приходы: ", "Расход: ", "Обмен: "]

s = SS()
st, r = s.call("GET", "/api/v1/dashboard/?q=(page_size:100,columns:!(id,dashboard_title,slug))")
dashes = r["result"]

EXTRA_SLUGS = {"wms-stock-parallel", "wms-movement", "wms-receipts", "wms-orders", "wms-exchange"}  # где графики названы «<Тема>: …»

def new_name(cid, name, dtitle, slug=""):
    if name in NAME_RENAME: return NAME_RENAME[name]
    for p in [dtitle + ": "] + (EXTRA_PREFIX if slug in EXTRA_SLUGS else []):
        if name.startswith(p) and len(name) > len(p):
            n = name[len(p):]
            return n[0].upper() + n[1:]
    return name

changes_chart = {}; changes_dash = {}
for d in dashes:
    st, ch = s.call("GET", f"/api/v1/dashboard/{d['id']}/charts")
    for c in ch["result"]:
        nn = new_name(c["id"], c["slice_name"], d["dashboard_title"], d["slug"])
        if nn != c["slice_name"]: changes_chart[c["id"]] = (c["slice_name"], nn)
    if d["slug"] in DASH_RENAME and DASH_RENAME[d["slug"]] != d["dashboard_title"]:
        changes_dash[d["id"]] = (d["dashboard_title"], DASH_RENAME[d["slug"]])

# проверка дублей имён внутри одного дашборда
seen = {}
for d in dashes:
    st, ch = s.call("GET", f"/api/v1/dashboard/{d['id']}/charts")
    names = [changes_chart.get(c["id"], (None, c["slice_name"]))[1] for c in ch["result"]]
    dup = {n for n in names if names.count(n) > 1}
    if dup: print("ДУБЛИ в", d["slug"], dup)

print(f"графиков к переименованию: {len(changes_chart)}; дашбордов: {len(changes_dash)}")
for cid, (a, b) in sorted(changes_chart.items()): print(f"  chart {cid}: «{a}» -> «{b}»")
for did, (a, b) in changes_dash.items(): print(f"  dashboard {did}: «{a}» -> «{b}»")

if not APPLY: sys.exit("пробный прогон: ничего не записано")

for cid, (a, b) in changes_chart.items():
    st, res = s.call("PUT", f"/api/v1/chart/{cid}", {"slice_name": b})
    if st >= 300: print("  ОШИБКА chart", cid, clean(res)[:200])
for did, (a, b) in changes_dash.items():
    st, res = s.call("PUT", f"/api/v1/dashboard/{did}", {"dashboard_title": b})
    if st >= 300: print("  ОШИБКА dashboard", did, clean(res)[:200])
# синхронизируем подписи в раскладке дашбордов
for d in dashes:
    st, full = s.call("GET", f"/api/v1/dashboard/{d['id']}"); full = full["result"]
    pos = json.loads(full.get("position_json") or "{}"); ch = False
    for v in pos.values():
        if isinstance(v, dict) and v.get("type") == "CHART":
            cid = v["meta"].get("chartId")
            if cid in changes_chart and v["meta"].get("sliceName") != changes_chart[cid][1]:
                v["meta"]["sliceName"] = changes_chart[cid][1]; ch = True
    if ch:
        st, res = s.call("PUT", f"/api/v1/dashboard/{d['id']}", {"position_json": json.dumps(pos, ensure_ascii=False)})
        print("  раскладка", d["slug"], "ОК" if st < 300 else "ОШИБКА " + clean(res)[:150])
print("записано")
