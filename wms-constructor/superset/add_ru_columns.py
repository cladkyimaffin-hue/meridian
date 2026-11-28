#!/usr/bin/env python3
"""Русские имена столбцов в выпадающем списке «Search by» (поиск по таблице).

Superset показывает в списке поиска техническое имя столбца (receipt_code), а не русскую подпись.
Чтобы список был русским, добавляем в наборы данных вычисляемые столбцы: имя = русская подпись,
выражение = исходный столбец. Набор данных остаётся тем же, поэтому фильтры («Период») продолжают работать.
Идемпотентен. Запуск: SUPERSET_URL=http://<адрес>:8088 python3 add_ru_columns.py
"""
from sscli import SS, clean
DATASETS = [10, 15, 16, 17, 18, 19, 21]
s = SS()
for ds in DATASETS:
    st, r = s.call("GET", f"/api/v1/dataset/{ds}"); d = r["result"]
    have = {c["column_name"] for c in d["columns"]}
    keep = ("id", "column_name", "verbose_name", "type", "filterable", "groupby", "is_dttm", "expression", "description")
    cols = [{k: c[k] for k in keep if k in c} for c in d["columns"]]
    added = []
    for c in d["columns"]:
        ru = c.get("verbose_name")
        if not ru or c.get("expression") or ru in have: continue
        cols.append({"column_name": ru, "expression": c["column_name"], "verbose_name": ru, "type": c.get("type") or "VARCHAR",
                     "filterable": True, "groupby": True, "is_dttm": bool(c.get("is_dttm")), "description": "Русское имя столбца " + c["column_name"]})
        added.append(ru); have.add(ru)
    if added:
        st, res = s.call("PUT", f"/api/v1/dataset/{ds}", {"columns": cols})
        print(f"набор {ds} {d['table_name']}: +{len(added)} столбцов", "ОК" if st < 300 else "ОШИБКА " + clean(res)[:200])
    else: print(f"набор {ds}: уже есть")
