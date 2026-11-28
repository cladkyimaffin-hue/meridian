#!/usr/bin/env python3
"""Правки запросов наборов данных, привязанные к ИМЕНИ набора (а не к номеру): переживают пересборку построителями.

1. Номер записи (`[Номер записи]`) в списках, где одинаковые строки иначе склеиваются «сырым» режимом Superset
   и теряются (были потеряны 2 строки «Отрицательных остатков», 2 «Непригодного товара», 386 «Истории движения»).
2. «Сумма KMCount» -> «Сумма счётчиков КМ» (без латиницы для пользователя), с правкой столбца в диаграммах.
3. Номер строки операции (log_line_id) в dm_movement — для устойчивой сортировки страниц журнала.

Идемпотентен. Запуск: SUPERSET_URL=http://<адрес>:8088 python3 dataset_fixes.py
"""
import json, re
from sscli import SS, clean
s = SS()
st, r = s.call("GET", "/api/v1/dataset/?q=(page_size:200,columns:!(id,table_name))")
ID = {d["table_name"]: d["id"] for d in r["result"]}

def get(name):
    if name not in ID: print(f"  {name}: набора нет, пропуск"); return None, None
    d = s.call("GET", f"/api/v1/dataset/{ID[name]}")[1]["result"]; return ID[name], d

def put_sql(i, sql):
    st, res = s.call("PUT", f"/api/v1/dataset/{i}?override_columns=true", {"sql": sql})
    return "ОК" if st < 300 else "ОШИБКА " + clean(res)[:150]

# 1) номер записи
ADD = [("dm_rpt_wms_stock_issues_03", "prefix", "s.stk_ID AS [Номер записи], "),
       ("dm_rpt_wms_stock_issues_04", "prefix", "s.stk_ID AS [Номер записи], "),
       ("dm_rpt_wms_stock_issues_05", "prefix", "s.stk_ID AS [Номер записи], "),
       ("dm_rpt_wms_product_movement_06", "after:AS [Код задачи]", ", ls.lsk_ID AS [Номер записи]")]
for name, how, text in ADD:
    i, d = get(name)
    if not d: continue
    sql = d["sql"]
    if "[Номер записи]" in sql: print(f"  {name}: номер записи уже есть"); continue
    if how == "prefix":
        new = re.sub(r'^(\s*SELECT\s+TOP\s+2147483647\s+)', lambda m: m.group(1) + text, sql, count=1, flags=re.I)
    else:
        a = how.split(":", 1)[1]; new = sql.replace(a, a + text, 1)
    if new == sql: print(f"  {name}: НЕ УДАЛОСЬ вставить номер записи (структура запроса изменилась)"); continue
    print(f"  {name}: + номер записи", put_sql(i, new))

# 2) переименование столбца
i, d = get("dm_rpt_wms_km_07")
if d and "[Сумма KMCount]" in d["sql"]:
    print("  dm_rpt_wms_km_07: переименование столбца", put_sql(i, d["sql"].replace("[Сумма KMCount]", "[Сумма счётчиков КМ]")))
    for c in s.call("GET", "/api/v1/chart/?q=(page_size:200,columns:!(id,params,datasource_id))")[1]["result"]:
        p = json.loads(c["params"])
        if c["datasource_id"] == i and "Сумма KMCount" in (p.get("all_columns") or []):
            p["all_columns"] = [("Сумма счётчиков КМ" if x == "Сумма KMCount" else x) for x in p["all_columns"]]
            s.call("PUT", f"/api/v1/chart/{c['id']}", {"params": json.dumps(p, ensure_ascii=False)}); print("    график", c["id"], "обновлён")

# 3) log_line_id в dm_movement (с русской подписью; override_columns стёр бы подписи, поэтому добавляем столбец отдельно)
i, d = get("dm_movement")
if d and "log_line_id" not in d["sql"]:
    new = d["sql"].replace("SELECT g.log_ID AS log_id,", "SELECT g.log_ID AS log_id,\n       ls.lsk_ID AS log_line_id,", 1)
    if new == d["sql"]: print("  dm_movement: НЕ УДАЛОСЬ добавить log_line_id")
    else:
        keep = ("id", "column_name", "verbose_name", "type", "filterable", "groupby", "is_dttm", "expression", "description")
        cols = [{k: c[k] for k in keep if k in c} for c in d["columns"]]
        cols.append({"column_name": "log_line_id", "verbose_name": "Номер строки операции", "type": "BIGINT", "filterable": True, "groupby": True, "is_dttm": False})
        st, res = s.call("PUT", f"/api/v1/dataset/{i}", {"sql": new, "columns": cols}); print("  dm_movement: + log_line_id", "ОК" if st < 300 else "ОШИБКА " + clean(res)[:150])
elif d: print("  dm_movement: log_line_id уже есть")
