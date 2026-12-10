#!/usr/bin/env python3
"""Шапка-навигация в каждом отчёте: баннер с названием и кнопкой «← Главная».

Зачем отдельный скрипт: дашборды собираются своими построителями, и каждый
раз вставлять баннер в трёх местах — лишний риск. Здесь это делается один раз
для всех отчётов сразу и идемпотентно.

Что делает для каждого отчёта из MAP:
  1. ставит в раскладку первую строку с Markdown-баннером:
     название отчёта + кнопка «← Главная» (ведёт на портал);
  2. применяет CSS темы — он же скрывает верхнее меню Superset и служебную
     шапку дашборда, чтобы у пользователя не было других путей, кроме
     портала и ссылок внутри отчёта.

Повторный запуск обновляет баннер и CSS, а не добавляет второй.

Запуск на wmssql-analytics:
    docker cp sdesign.py apply_portal_chrome.py superset:/tmp/
    docker exec superset python /tmp/apply_portal_chrome.py
или снаружи: SUPERSET_URL=http://<адрес>:8088 python3 apply_portal_chrome.py
"""

import json
import sys

from sscli import SS, clean, B
import sdesign as D

# slug отчёта -> тема оформления
MAP = {
    "wms-attention": "Требует внимания",
    "wms-pulse": "Движение",
    "wms-stock-parallel": "Остатки",
    "wms-stock-issues": "Остатки",
    "wms-places": "Остатки",
    "wms-inventory": "Остатки",
    "wms-receipts": "Приходы",
    "wms-reconcile-receipts": "Приходы",
    "wms-orders": "Расход и заказы",
    "tasks-pilot": "Задачи",
    "wms-staff-workload": "Задачи",
    "wms-movement": "Движение",
    "wms-product-movement": "Движение",
    "wms-exchange": "Обмен с 1С",
    "wms-reconcile-orders": "Обмен с 1С",
    "wms-km": "Обмен с 1С",
    "wms-cell-slice": "1С",   # тема «1С»: оформление по образцу 1С, решение заказчика 2026-12-09 (sdesign.py)
    "wms-system-ops": "1С",
    "wms-manual-ops": "1С",   # будущая таблица «Не системные операции»: пока дашборда нет, он пропускается
}

BANNER_ID = "MARKDOWN-NAVBAR"
BANNER_ROW = "ROW-NAVBAR"

s = SS()

st, r = s.call("GET", "/api/v1/dashboard/?q=" + json.dumps({"page_size": 100}))
if st >= 300:
    sys.exit("список дашбордов: " + clean(r)[:300])
by_slug = {d["slug"]: d for d in r.get("result", []) if d.get("slug")}


# Особые элементы шапки и оформления отдельных дашбордов
RIGHT_BUTTON = {"wms-stock-parallel": ("↺ Показать весь склад", "/superset/dashboard/wms-stock-parallel/?standalone=2"),
                "wms-receipts": ("↺ Показать все приходы", "/superset/dashboard/wms-receipts/?standalone=2")}   # возврат к исходному виду
MASTER_TABLE = {"wms-stock-parallel": ("Главная таблица: остатки по единицам измерения", "Требует внимания"),
                "wms-stock-issues": ("Проблемные остатки по зонам", "Требует внимания"),
                "wms-receipts": ("Список документов", "Требует внимания"),
                "wms-cell-slice": ("Срез по ячейкам", "1С"),
                "wms-system-ops": ("Системные операции", "1С"),
                "wms-manual-ops": ("Не системные операции", "1С")}   # (название графика, тема цветов): красная гамма

def put_banner(slug, theme):
    dash = by_slug.get(slug)
    if dash is None:
        print(f"  {slug}: дашборда нет, пропускаю")
        return False

    st, full = s.call("GET", f"/api/v1/dashboard/{dash['id']}")
    if st >= 300:
        print(f"  {slug}: не прочитался ({st})")
        return False
    # API отдаёт объект в обёртке {"result": {...}}
    full = full.get("result") or {}

    pos = json.loads(full.get("position_json") or "{}")
    if not pos:
        print(f"  {slug}: пустая раскладка, пропускаю")
        return False

    title = full.get("dashboard_title") or theme
    colors = None if theme == D.ONEC else D.THEMES[theme]

    pos[BANNER_ID] = {
        "type": "MARKDOWN",
        "id": BANNER_ID,
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", BANNER_ROW],
        "meta": {"width": 12, "height": 8,
                 "code": (D.banner_1c(title, back=True, size=22, right=RIGHT_BUTTON.get(slug)) if theme == D.ONEC
                          else D.banner(title, colors, back=True, size=24, right=RIGHT_BUTTON.get(slug)))},
    }
    pos[BANNER_ROW] = {
        "type": "ROW",
        "id": BANNER_ROW,
        "children": [BANNER_ID],
        "parents": ["ROOT_ID", "GRID_ID"],
        "meta": {"background": "BACKGROUND_TRANSPARENT"},
    }

    grid = pos.get("GRID_ID") or {}
    children = [c for c in (grid.get("children") or []) if c != BANNER_ROW]
    grid["children"] = [BANNER_ROW] + children
    pos["GRID_ID"] = grid

    # дубль шапки: построители (build_attention/build_pulse/pilot_tasks) когда-то клали свою шапку «← Главная»; общая — MARKDOWN-NAVBAR, остальные убираем
    dups = [k for k, v in pos.items() if isinstance(v, dict) and v.get("type") == "MARKDOWN" and k != BANNER_ID and "← Главная" in (v.get("meta", {}).get("code") or "")]
    for k in dups:
        del pos[k]
        for v in pos.values():
            if isinstance(v, dict) and k in (v.get("children") or []): v["children"].remove(k)
    for k in [k for k, v in pos.items() if isinstance(v, dict) and v.get("type") == "ROW" and not v.get("children") and k != BANNER_ROW]:
        del pos[k]
        for v in pos.values():
            if isinstance(v, dict) and k in (v.get("children") or []): v["children"].remove(k)
    if dups: print(f"  {slug}: убрано лишних шапок: {len(dups)}")

    css = D.dashboard_css(theme)
    if slug in MASTER_TABLE:   # главная таблица: красное оформление по номеру графика, найденному по названию
        mname, mtheme = MASTER_TABLE[slug]
        for c in s.call("GET", f"/api/v1/dashboard/{dash['id']}/charts")[1].get("result", []):
            if c["slice_name"] == mname: css += (D.master_css_1c(c["id"]) if mtheme == D.ONEC else D.master_css(c["id"], D.THEMES[mtheme])); break
    body = {
        "position_json": json.dumps(pos, ensure_ascii=False),
        "css": css,
    }
    st, res = s.call("PUT", f"/api/v1/dashboard/{dash['id']}", body)
    ok = st < 300
    print(f"  {slug}: {'баннер и оформление обновлены' if ok else 'ОШИБКА ' + clean(res)[:200]}")
    return ok


print("шапка с кнопкой «← Главная»:")
done = 0
for slug, theme in MAP.items():
    if put_banner(slug, theme):
        done += 1

print()
print(f"обновлено отчётов: {done} из {len(MAP)}")
print(f"портал: {B}/superset/dashboard/home/?standalone=2")
