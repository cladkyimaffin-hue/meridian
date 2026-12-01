#!/usr/bin/env python3
"""Графики не скрывают данные базы.

1. «Топ поставщиков» / «Топ клиентов» (15 из 74 и 15 из 42 — остальные скрыты) становятся таблицами «Поставщики по числу приходов» /
   «Клиенты по числу заказов»: все строки, по 10 на странице, с поиском; сортировка по числу (убывание) и по названию (устойчивые страницы).
2. У остальных столбцовых/линейных графиков снимается лимит числа категорий (стояло 15–100): при росте данных они не обрежутся.
   Тахометры и «большие числа» не трогаются (они показывают одно значение).

Идемпотентен. Запуск: SUPERSET_URL=http://<адрес>:8088 python3 unlimit_charts.py [--apply]. После записи заполняет query_context
у изменённых графиков (docker exec, как построители).
"""
import json, os, subprocess, sys
from sscli import SS, clean
APPLY = "--apply" in sys.argv
ROWCAP = 100_000_000   # = ROW_LIMIT / SQL_MAX_ROW в superset_config.py
# (slug дашборда, возможные названия графика, новое название, русское имя столбца, метрика, настоящий столбец набора для ключа сортировки, фильтры:
#  поставщики считаются ТОЛЬКО по закупкам — иначе в рейтинг попадают производство, перемещения и приходы без контрагента;
#  внутри агрегата SQL Server не видит русский псевдоним)
CONVERT = [("wms-receipts", ("Топ поставщиков", "Поставщики по числу приходов", "Поставщики по числу закупок"), "Поставщики по числу закупок", "Поставщик", "Закупок", "supplier",
     [{"expressionType": "SIMPLE", "clause": "WHERE", "subject": "receipt_type", "operator": "==", "comparator": "Закупка у поставщика"}]),
           ("wms-orders", ("Топ клиентов", "Клиенты по числу заказов"), "Клиенты по числу заказов", "Клиент", "Заказов", "customer", [])]
s = SS()
KEY = {}
for d in s.call("GET", "/api/v1/dashboard/?q=(page_size:100,columns:!(id,slug))")[1]["result"]:
    for c in s.call("GET", f"/api/v1/dashboard/{d['id']}/charts")[1]["result"]: KEY[(d["slug"], c["slice_name"])] = c["id"]
changed_bars = []

for slug, names, new_name, dim, metric, base, extra_filters in CONVERT:
    cid = next((KEY[(slug, n)] for n in names if (slug, n) in KEY), None)
    if not cid: print(f"  {slug}: график {names} не найден, пропуск"); continue
    ch = s.call("GET", f"/api/v1/chart/{cid}")[1]["result"]; p = json.loads(ch["params"])
    # метрика — составная (adhoc) «COUNT(1)» с подписью, как была в исходных столбчатых графиках (нельзя ссылаться на неё по имени)
    expr = "COUNT(1)"; metric_obj = {"expressionType": "SQL", "sqlExpression": expr, "label": metric, "hasCustomLabel": True}
    sort_key = {"expressionType": "SQL", "label": "Ключ сортировки", "hasCustomLabel": True,
                "sqlExpression": f"RIGHT('0000000000' + CAST(({expr}) AS varchar(10)), 10) + '|' + MAX([{base}])"}
    new = {"viz_type": "table", "datasource": p["datasource"], "query_mode": "aggregate", "groupby": [dim], "metrics": [metric_obj],
           "all_columns": [], "percent_metrics": [], "adhoc_filters": extra_filters, "timeseries_limit_metric": sort_key, "order_desc": True,
           "server_pagination": True, "server_page_length": 10, "row_limit": ROWCAP, "include_search": True, "show_cell_bars": True,
           "emit_filter": True, "color_pn": True, "align_pn": False, "table_timestamp_format": "smart_date", "page_length": 0,
           "color_scheme": p.get("color_scheme", "supersetColors")}
    print(f"  {ch['slice_name']} -> таблица «{new_name}» (ВСЕ строки)")
    if APPLY:
        st, res = s.call("PUT", f"/api/v1/chart/{cid}", {"slice_name": new_name, "viz_type": "table", "params": json.dumps(new, ensure_ascii=False)})
        print("   ", "ОК" if st < 300 else "ОШИБКА " + clean(res)[:200])

for c in s.list_all("/api/v1/chart/", "id,slice_name,viz_type,params"):
    if c["viz_type"] in ("table", "gauge_chart", "big_number_total"): continue
    p = json.loads(c["params"]); rl = p.get("row_limit")
    if rl and int(rl) < ROWCAP:
        print(f"  лимит {rl} -> без лимита: {c['id']} {c['slice_name'][:40]}"); changed_bars.append(c["id"])
        if APPLY:
            p["row_limit"] = ROWCAP
            s.call("PUT", f"/api/v1/chart/{c['id']}", {"params": json.dumps(p, ensure_ascii=False), "query_context": None})
if APPLY and changed_bars:
    here = os.path.dirname(os.path.abspath(__file__))
    subprocess.run(["docker", "cp", os.path.join(here, "backfill_query_context.py"), "superset:/tmp/"], check=False)
    out = subprocess.run(["docker", "exec", "superset", "python", "/tmp/backfill_query_context.py"], capture_output=True, text=True)
    print("query_context:", (out.stdout.strip().splitlines() or ["нет вывода"])[-1])
print(f"графиков без лимита: {len(changed_bars)}", "" if APPLY else "(пробный прогон)")
