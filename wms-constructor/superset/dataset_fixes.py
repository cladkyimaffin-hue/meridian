#!/usr/bin/env python3
"""Правки запросов наборов данных, привязанные к ИМЕНИ набора (а не к номеру): переживают пересборку построителями.

1. Номер записи (`[Номер записи]`) в списках, где одинаковые строки иначе склеиваются «сырым» режимом Superset
   и теряются (были потеряны 2 строки «Отрицательных остатков», 2 «Непригодного товара», 386 «Истории движения»).
2. «Сумма KMCount» -> «Сумма счётчиков КМ» (без латиницы для пользователя), с правкой столбца в диаграммах.
3. Номер строки операции (log_line_id) в dm_movement — для устойчивой сортировки страниц журнала.
6. Окна «последние 90/365 дней» заменены периодом из фильтра «Период» (по умолчанию — вся история).
5. Заглушка «-» у поставщика, клиента и типа документа заменена на «(не указан)».
4. «Обменные таблицы КМ»: понятное название первым, техническое имя (IFC_…) — последним столбцом «для специалистов».
7. «Приходы»: в строки приходов (dm_receipt_lines) добавлены «Поставщик» и «Статус» документа — чтобы левые фильтры сужали и строки.

Идемпотентен. Запуск: SUPERSET_URL=http://<адрес>:8088 python3 dataset_fixes.py
"""
import json, re
from sscli import SS, clean
s = SS()
st, r = 200, {"result": s.list_all("/api/v1/dataset/", "id,table_name")}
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
    for c in s.list_all("/api/v1/chart/", "id,params,datasource_id"):
        p = json.loads(c["params"])
        if c["datasource_id"] == i and "Сумма KMCount" in (p.get("all_columns") or []):
            p["all_columns"] = [("Сумма счётчиков КМ" if x == "Сумма KMCount" else x) for x in p["all_columns"]]
            s.call("PUT", f"/api/v1/chart/{c['id']}", {"params": json.dumps(p, ensure_ascii=False)}); print("    график", c["id"], "обновлён")

# 4) «Обменные таблицы КМ»: первым столбцом — понятное название, техническое имя таблицы — последним «для специалистов»
i, d = get("dm_rpt_wms_km_06")
OLD_HEAD = "n AS [Таблица], d AS [Что это], c AS [Записей]"
NEW_HEAD = "d AS [Что это], c AS [Записей], n AS [Имя в базе обмена (для специалистов)], o AS [Порядок]"
if d and OLD_HEAD in d["sql"]:
    print("  dm_rpt_wms_km_06: понятное название первым", put_sql(i, d["sql"].replace(OLD_HEAD, NEW_HEAD, 1)))
    for c in s.list_all("/api/v1/chart/", "id,params,datasource_id"):
        p = json.loads(c["params"])
        if c["datasource_id"] == i and (p.get("all_columns") or [])[:1] == ["Таблица"]:
            p["all_columns"] = ["Что это", "Записей", "Имя в базе обмена (для специалистов)"]
            s.call("PUT", f"/api/v1/chart/{c['id']}", {"params": json.dumps(p, ensure_ascii=False)}); print("    график", c["id"], "обновлён")

# 5) заглушка «-» в поставщике, клиенте и типе документа -> «(не указан)»: пропуск в WMS, а не название контрагента
PLACEHOLDERS = {
    "dm_receipts": ["ISNULL(t.rtt_Description, '-')", "ISNULL(s.spl_Code, '-')"],
    "dm_receipt_lines": ["ISNULL(t.rtt_Description, '-')"],
    "dm_orders": ["ISNULL(t.ort_Description, '-')", "ISNULL(u.cus_Code, '-')"],
    "dm_order_lines": ["ISNULL(t.ort_Description, '-')"],
}
for name, pats in PLACEHOLDERS.items():
    i, d = get(name)
    if not d: continue
    new = d["sql"]
    for pat in pats: new = new.replace(pat, pat.replace("'-'", "N'(не указан)'"))
    if new != d["sql"]:
        st, res = s.call("PUT", f"/api/v1/dataset/{i}", {"sql": new})   # без override_columns: русские подписи столбцов сохраняются
        print(f"  {name}: «-» -> «(не указан)»", "ОК" if st < 300 else "ОШИБКА " + clean(res)[:150])
    else: print(f"  {name}: заглушка уже заменена")

# 6) фиксированные окна «последние 90/365 дней» -> период из фильтра «Период» (Superset подставляет границы в from_dttm / to_dttm,
#    даже у запросов без столбца даты; «Без фильтрации» = пусто = вся история). Раньше 82% операций журнала в этих отчётах не видно.
PERIOD_LOW = "'{{ from_dttm or \"1753-01-01T00:00:00\" }}'"
PERIOD_HIGH = "'{{ to_dttm or \"9999-12-31T00:00:00\" }}'"
WINDOW = re.compile(r"(?P<col>[\w.\[\]]+)\s*>=\s*DATEADD\(\s*day\s*,\s*-\s*(?:90|365)\s*,\s*CAST\(GETDATE\(\)\s+AS\s+date\)\s*\)"
                    r"(?P<up>\s+AND\s+(?P=col)\s*<\s*DATEADD\(\s*day\s*,\s*1\s*,\s*CAST\(GETDATE\(\)\s+AS\s+date\)\s*\))?", re.I)
for dd in s.list_all("/api/v1/dataset/", "id,table_name"):
    if dd["table_name"].startswith(("Пульс", "Требует")): continue
    sql0 = s.call("GET", f"/api/v1/dataset/{dd['id']}")[1]["result"]["sql"] or ""
    if not WINDOW.search(sql0): continue
    new = WINDOW.sub(lambda m: f"{m.group('col')} >= {PERIOD_LOW} AND {m.group('col')} < {PERIOD_HIGH}", sql0)
    st, res = s.call("PUT", f"/api/v1/dataset/{dd['id']}", {"sql": new})
    print(f"  {dd['table_name']}: окно -> период из фильтра", "ОК" if st < 300 else "ОШИБКА " + clean(res)[:150])
i, d = get("dm_rpt_wms_product_movement_06")   # «История движения по товару»: условия не было — период добавляем
if d and "WHERE (1=1 )" in d["sql"]:
    new = d["sql"].replace("WHERE (1=1 )", f"WHERE l.log_DateTime >= {PERIOD_LOW} AND l.log_DateTime < {PERIOD_HIGH} ", 1)
    st, res = s.call("PUT", f"/api/v1/dataset/{i}", {"sql": new}); print("  dm_rpt_wms_product_movement_06: период из фильтра", "ОК" if st < 300 else "ОШИБКА " + clean(res)[:150])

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

# 7) «Приходы»: поставщик и статус документа в строках приходов (решение заказчика 2026-12-04): фильтр Superset действует на набор, где есть столбец
#    с таким же именем, поэтому левые фильтры «Поставщик» и «Статус» теперь сужают и «Строки приходов». Те же соединения, что в dm_receipts
#    (там документ даёт ровно одну строку, лишних строк не появляется). Столбцы добавляются отдельно, чтобы сохранились русские подписи.
i, d = get("dm_receipt_lines")
if d and " AS supplier" not in d["sql"]:
    if "AS retained_qty" not in d["sql"] or re.search(r"\b(WHERE|GROUP\s+BY|ORDER\s+BY)\b", d["sql"], re.I):
        print("  dm_receipt_lines: запрос изменился, поставщик/статус НЕ добавлены (нужна ручная правка)")
    else:
        SUP = "ISNULL(NULLIF(c.cmp_FullName, ''), ISNULL(c.cmp_ShortName, ISNULL(s.spl_Code, N'(не указан)')))"
        STA = "LTRIM(RTRIM(ISNULL(m.msg_Greek, ps.pst_MessageCode)))"
        new = d["sql"].replace("AS retained_qty", f"AS retained_qty,\n       {SUP} AS supplier,\n       {STA} AS status", 1).rstrip() + (
            "\nLEFT JOIN dbo.LV_Supplier s ON s.spl_ID = r.rct_SupplierID"
            "\nLEFT JOIN dbo.LV_Company c ON c.cmp_ID = s.spl_CompanyID"
            "\nLEFT JOIN dbo.LV_ProgressStatus ps ON ps.pst_ID = r.rct_ProgressID"
            "\nLEFT JOIN dbo.LV_Messages m ON m.msg_code = ps.pst_MessageCode AND m.msg_languageID = 4")
        keep = ("id", "column_name", "verbose_name", "type", "filterable", "groupby", "is_dttm", "expression", "description")
        cols = [{k: c[k] for k in keep if k in c} for c in d["columns"]]
        cols += [{"column_name": "supplier", "verbose_name": "Поставщик", "type": "VARCHAR", "filterable": True, "groupby": True, "is_dttm": False},
                 {"column_name": "status", "verbose_name": "Статус", "type": "VARCHAR", "filterable": True, "groupby": True, "is_dttm": False}]
        st, res = s.call("PUT", f"/api/v1/dataset/{i}", {"sql": new, "columns": cols})
        print("  dm_receipt_lines: + поставщик, статус", "ОК" if st < 300 else "ОШИБКА " + clean(res)[:200])
elif d: print("  dm_receipt_lines: поставщик и статус уже есть")
