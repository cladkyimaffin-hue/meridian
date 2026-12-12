#!/usr/bin/env python3
"""Фильтры (панель слева) на всех дашбордах, кроме главной.

Фильтр Superset применяется к графикам, у набора данных которых есть столбец с таким же именем; к остальным он
не применяется и ошибок не даёт (проверено: reason=not_in_datasource). Поэтому фильтр по «Зона» действует сразу на все
графики дашборда, где есть «Зона». Существующий фильтр «Период» не трогается.

Идемпотентен: фильтры с теми же названиями заменяются, чужие остаются. Столбцы, которых нет ни в одном наборе дашборда,
пропускаются с предупреждением. Режим по умолчанию пробный; запись: `--apply`.
Запуск: SUPERSET_URL=http://<адрес>:8088 python3 add_filters.py [--apply]
"""
import hashlib, json, sys
from sscli import SS, clean
APPLY = "--apply" in sys.argv

# slug -> [(название фильтра, [варианты имени столбца])]
SPEC = {
    "tasks-pilot": [("Тип задачи", ["Тип задачи"]), ("Статус", ["Статус"]), ("Период", None)],   # None = фильтр времени (границы подставляются в запросы без окон)
    "wms-stock-parallel": [("Зона", ["Зона", "Зона ячеек", "Зона ячейки", "Код зоны"]), ("Код товара", ["Код товара"])],
    "wms-movement": [("Операция", ["Операция"]), ("Зона", ["Код зоны", "Зона"]), ("Пользователь", ["Пользователь"]), ("Код товара", ["Код товара"])],
    "wms-receipts": [],   # пустой список = свои фильтры не добавлять (только убрать перечисленные в REMOVE); «Период» остаётся
    "wms-orders": [("Тип заказа", ["Тип расходного заказа"]), ("Клиент", ["Клиент"]), ("Статус", ["Статус"])],
    "wms-exchange": [("Направление обмена", ["Направление обмена"]), ("Тип сообщения", ["Тип сообщения"]), ("Причина ошибки", ["Причина ошибки"])],
    "wms-stock-issues": [("Зона", ["Зона"])],
    "wms-places": [("Зона", ["Зона"])],
    "wms-inventory": [("Зона", ["Зона"])],
    "wms-reconcile-receipts": [("Код прихода", ["Код прихода"])],
    "wms-reconcile-orders": [("Код заказа клиента", ["Код заказа клиента"])],
    "wms-staff-workload": [("Исполнитель", ["Исполнитель"]), ("Период", None)],
    "wms-product-movement": [("Код товара", ["Код товара"]), ("Период", None)],
    "wms-km": [("Тип выгрузки", ["Тип выгрузки"]), ("Статус", ["Статус (по логике процедур)"])],
    "wms-cell-slice": [("Тип ячейки", ["Тип ячейки"]), ("Заполненность", ["Заполненность"]), ("Отбор/Хранение", ["Отбор/Хранение"]),
                       ("Причины блокировки", ["Причины блокировки"]), ("Ряд", ["Ряд"]), ("Ячейка", ["Ячейка"]), ("Код товара", ["Код товара"])],
    "wms-system-ops": [("Тип операций", ["Тип операций"]), ("Тип списка", ["Тип списка"]), ("Исполнитель", ["Исполнитель"]), ("Тип расходного заказа", ["Тип расходного заказа"]),
                       ("Клиент заказа", ["Клиент заказа"]), ("Номер PKL/PKF", ["Номер PKL/PKF"]), ("Код расхода", ["Код расхода"]), ("Код 1С", ["Код 1С"])],
    "wms-manual-ops": [("Тип операции", ["Тип операции"]), ("Статус", ["Статус"]), ("Исполнитель", ["Исполнитель"]), ("Владелец товара", ["Владелец товара"]),
                       ("Номер плана", ["Номер плана"]), ("Дополнительный сотрудник 1", ["Дополнительный сотрудник 1"]), ("Дополнительный сотрудник 2", ["Дополнительный сотрудник 2"])],
}

# фильтры, которые надо УБРАТЬ из дашборда (заменены другим способом выбора)
REMOVE = {"wms-stock-parallel": ["Единица измерения"],
          "wms-receipts": ["Тип прихода", "Поставщик", "Статус"]}   # дублировали клики по «По статусам», «По типам», «Поставщики» и мешали им (решение заказчика 2026-12-05)   # выбор единицы теперь делается кликом по главной таблице

s = SS()
dl = s.call("GET", "/api/v1/dashboard/?q=(page_size:100,columns:!(id,slug))")[1]["result"]
for d in sorted(dl, key=lambda d: d["id"]):
    spec = SPEC.get(d["slug"])
    if spec is None: continue
    full = s.call("GET", f"/api/v1/dashboard/{d['id']}")[1]["result"]
    meta = json.loads(full.get("json_metadata") or "{}")
    dsets = s.call("GET", f"/api/v1/dashboard/{d['id']}/datasets")[1]["result"]
    where = {}   # имя столбца -> id первого набора дашборда, где он есть
    for ds in dsets:   # полный список столбцов набора (эндпоинт дашборда отдаёт только уже используемые графиками)
        for c in s.call("GET", f"/api/v1/dataset/{ds['id']}")[1]["result"]["columns"]: where.setdefault(c["column_name"], ds["id"])
    mine, made = {}, []
    for name, cands in spec:
        if cands is None:   # фильтр времени: действует на запросы, где в SQL есть from_dttm / to_dttm (см. dataset_fixes.py)
            fid = "NATIVE_FILTER-ru-period"
            mine[fid] = {"id": fid, "name": name, "filterType": "filter_time", "description": "Период: по умолчанию вся история; выберите период, чтобы ограничить",
                         "targets": [{}], "defaultDataMask": {"extraFormData": {}, "filterState": {}, "ownState": {}}, "controlValues": {},
                         "cascadeParentIds": [], "scope": {"rootPath": ["ROOT_ID"], "excluded": []}, "type": "NATIVE_FILTER"}
            made.append(f"{name} (время)"); continue
        col = next((c for c in cands if c in where), None)
        if not col: print(f"  {d['slug']}: фильтр «{name}» — столбца нет ни в одном наборе {cands}, пропуск"); continue
        fid = "NATIVE_FILTER-ru-" + hashlib.md5(name.encode()).hexdigest()[:8]
        mine[fid] = {"id": fid, "name": name, "filterType": "filter_select", "description": "",
                     "targets": [{"datasetId": where[col], "column": {"name": col}}],
                     "defaultDataMask": {"extraFormData": {}, "filterState": {}, "ownState": {}},
                     "controlValues": {"multiSelect": True, "enableEmptyFilter": False, "defaultToFirstItem": False,
                                       "inverseSelection": False, "searchAllOptions": True},
                     "cascadeParentIds": [], "scope": {"rootPath": ["ROOT_ID"], "excluded": []}, "type": "NATIVE_FILTER"}
        made.append(f"{name} ({col})")
    keep = [f for f in meta.get("native_filter_configuration", []) if f["id"] not in mine and f.get("name") not in REMOVE.get(d["slug"], [])]
    new = keep + list(mine.values())
    changed = meta.get("native_filter_configuration") != new
    print(f"{d['slug']}: фильтров {len(new)} (мои: {', '.join(made) or '—'})", "" if changed else "— без изменений")
    if APPLY and changed:
        meta["native_filter_configuration"] = new; meta["cross_filters_enabled"] = True
        st, res = s.call("PUT", f"/api/v1/dashboard/{d['id']}", {"json_metadata": json.dumps(meta, ensure_ascii=False)})
        print("   ", "записано" if st < 300 else "ОШИБКА " + clean(res)[:200])
