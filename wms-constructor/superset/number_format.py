#!/usr/bin/env python3
"""Числа без «k»: «4 910» вместо «4.91k» во всех графиках Superset (запуск на сервере wmssql, снаружи контейнера).

  SUPERSET_URL=http://<адрес>:8088 python3 superset/number_format.py            # пробный прогон, ничего не пишет
  SUPERSET_URL=http://<адрес>:8088 python3 superset/number_format.py --apply    # записать

Что меняет (только params графика, запрос и данные не трогает):
  * плитки, стрелочные, столбцы, линии: SMART_NUMBER -> FMT (y_axis_format / number_format);
  * таблицы: у каждого числового столбца d3NumberFormat = FMT (столбцы-коды и идентификаторы не трогает).
Разделитель тысяч (неразрывный пробел) и десятичная запятая заданы в superset_config.py (D3_FORMAT).
Идемпотентно. Перед записью сохраняет прежние params в /opt/wms-constructor-secrets/backups/charts_before_numfmt_<время>.json (права 600).
Откат: python3 superset/number_format.py --restore <файл копии>"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sscli import SS, clean

FMT = ",.2~f"          # 4 910 · 1 190 · 52 100 · 4 910,5 (лишние нули справа убираются)
APPLY = "--apply" in sys.argv
NUMERIC = 0            # GenericDataType.NUMERIC в ответе /chart/data (coltypes)
CODE_WORDS = re.compile(r"(идентификатор|\bid\b|код|номер|№|sscc|ШК|штрих)", re.I)   # числовые по типу, но по смыслу коды
SIMPLE_KEYS = ("y_axis_format", "number_format")

s = SS()

if "--restore" in sys.argv:
    path = sys.argv[sys.argv.index("--restore") + 1]
    old = json.load(open(path, encoding="utf-8"))
    for cid, params in old.items():
        st, r = s.call("PUT", f"/api/v1/chart/{cid}", {"params": params})
        print("восстановлен", cid, "HTTP", st)
    sys.exit(0)

charts = s.list_all("/api/v1/chart/", "id,slice_name,viz_type,params")
plan, skipped_codes = {}, []
for x in charts:
    p = json.loads(x["params"] or "{}"); new = json.loads(x["params"] or "{}"); note = []
    for k in SIMPLE_KEYS:
        if new.get(k) == "SMART_NUMBER": new[k] = FMT; note.append(k)
    if x["viz_type"] == "table":
        st, d = s.call("GET", f"/api/v1/chart/{x['id']}/data/")
        try: res = d["result"][0]; names, types = res["colnames"], res["coltypes"]
        except Exception: print("  нет данных для таблицы", x["id"], x["slice_name"][:40], "HTTP", st); continue
        cc = new.get("column_config") or {}
        for name, t in zip(names, types):
            if t != NUMERIC: continue
            if CODE_WORDS.search(name): skipped_codes.append((x["id"], name)); continue
            if (cc.get(name) or {}).get("d3NumberFormat") != FMT:
                cc.setdefault(name, {})["d3NumberFormat"] = FMT; note.append("столбец «%s»" % name)
        new["column_config"] = cc
    if new != p: plan[x["id"]] = (x, p, new, note)

print(f"графиков: {len(charts)}; к изменению: {len(plan)}")
for cid, (x, p, new, note) in plan.items():
    print(f"  {cid:>4} {x['viz_type']:<24} {x['slice_name'][:46]:<46} -> {', '.join(note)[:110]}")
if skipped_codes: print("не форматируются (похоже на коды):", skipped_codes[:20])
if not APPLY: sys.exit("пробный прогон: ничего не записано (для записи: --apply)")

bk = "/opt/wms-constructor-secrets/backups/charts_before_numfmt_%d.json" % time.time()
json.dump({cid: v[1] and json.dumps(v[1], ensure_ascii=False) for cid, v in plan.items()}, open(bk, "w"), ensure_ascii=False); os.chmod(bk, 0o600)
print("прежние параметры сохранены:", bk)
bad = 0
for cid, (x, p, new, note) in plan.items():
    st, res = s.call("PUT", f"/api/v1/chart/{cid}", {"params": json.dumps(new, ensure_ascii=False)})
    if st >= 300: bad += 1; print("  ОШИБКА", cid, clean(res)[:200])
print("записано:", len(plan) - bad, "из", len(plan), "ошибок:", bad)
