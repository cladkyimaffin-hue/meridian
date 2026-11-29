#!/usr/bin/env python3
"""Технические тексты не показываем пользователю: описания графиков («витрина dm_receipts (LV_MERIDIAN)»,
«перенесено из отчёта Metabase (дашборд 44)») и подписи карточек («строки LV_Receipt»). Происхождение графиков
описано в репозитории (docs/), а не на экране. Идемпотентен. Запуск: SUPERSET_URL=http://<адрес>:8088 python3 clean_descriptions.py [--apply]"""
import json, re, sys
from sscli import SS, clean
APPLY = "--apply" in sys.argv
TECH = re.compile(r"(?i)\bdm_\w+|\bLV_\w+|\bMRDN_\w+|Metabase|витрин")
SUBHEADER = {"строки LV_Receipt": "приходных документов", "строки LV_Order": "расходных заказов"}
s = SS(); n_desc = n_sub = 0
for c in s.list_all("/api/v1/chart/", "id,slice_name,params,description"):
    body = {}
    if c.get("description") and TECH.search(c["description"]): body["description"] = ""; n_desc += 1
    p = json.loads(c["params"]); sub = p.get("subheader")
    if isinstance(sub, str) and sub in SUBHEADER:
        p["subheader"] = SUBHEADER[sub]; body["params"] = json.dumps(p, ensure_ascii=False); body["query_context"] = None; n_sub += 1
    elif isinstance(sub, str) and TECH.search(sub): print(f"  ВНИМАНИЕ: техническая подпись без замены: #{c['id']} «{sub}»")
    if body and APPLY:
        st, r = s.call("PUT", f"/api/v1/chart/{c['id']}", body)
        if st >= 300: print("  ОШИБКА", c["id"], clean(r)[:150])
print(f"описаний с техническим текстом: {n_desc}; технических подписей карточек: {n_sub}", "" if APPLY else "(пробный прогон)")
