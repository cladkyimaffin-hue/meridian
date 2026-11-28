#!/usr/bin/env python3
"""Снимает обрезающий `SELECT TOP N` (N = 50/100/200) в начале запроса набора данных: отчёт должен показывать все строки.
TOP 2147483647 оставляет ORDER BY внутри запроса допустимым. Правило, а не список номеров: переживает пересборку наборов.
Не трогает: TOP 30 («Топ-30 товаров» — так задумано в названии), TOP 1 в подзапросах, TOP 40 в генераторе номеров (не в начале).
Идемпотентен. Запуск: SUPERSET_URL=http://<адрес>:8088 python3 untop_datasets.py [--apply]"""
import re, sys
from sscli import SS, clean
APPLY = "--apply" in sys.argv
s = SS()
st, r = s.call("GET", "/api/v1/dataset/?q=(page_size:200,columns:!(id,table_name))")
n = 0
for x in sorted(r["result"], key=lambda x: x["id"]):
    d = s.call("GET", f"/api/v1/dataset/{x['id']}")[1]["result"]; sql = d["sql"] or ""
    m = re.match(r'(\s*SELECT\s+)TOP\s+(50|100|200)\b', sql, re.I)
    if not m: continue
    n += 1; print(x["id"], d["table_name"], f"TOP {m.group(2)} -> без лимита")
    if APPLY:
        new = re.sub(r'^(\s*SELECT\s+)TOP\s+\d+\b', r'\1TOP 2147483647', sql, count=1, flags=re.I)
        st, res = s.call("PUT", f"/api/v1/dataset/{x['id']}", {"sql": new}); print("   ", "ОК" if st < 300 else "ОШИБКА " + clean(res)[:200])
print("наборов с обрезающим TOP:", n)
