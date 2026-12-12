#!/usr/bin/env python3
"""Таблицы не должны молча обрезаться.

Большие таблицы: постраничный вывод на стороне сервера (по 50 строк) с общим числом строк в подвале
(«1-50 из M»), поиск и явная сортировка (SQL Server не умеет страницы без ORDER BY — Superset падает с ошибкой 500).
ВСЕ таблицы выводятся постранично и без потолка: сколько бы строк ни было, они доступны листанием и поиском (требование заказчика:
вывод не обрезается). Порядок строк: свой ORDER BY запроса набора, если он есть, затем все столбцы по возрастанию (устойчивые страницы).
Несколько таблиц приведены из «агрегированного» режима к «сырому» (список строк): иначе одинаковые значения
сортировки давали бы неустойчивые страницы.

Идемпотентен. Перед записью сохраняет прежние параметры в /opt/wms-constructor-secrets/backups/.
Запуск: SUPERSET_URL=http://<адрес>:8088 python3 paginate_tables.py [--apply]
"""
import json, sys, time
from sscli import SS, clean
APPLY = "--apply" in sys.argv
PAGE = 10   # строк на странице по умолчанию (в списке «Показать» пользователь может выбрать 20/50/100)
ASC, DESC = True, False
ROWCAP = 100_000_000   # лимит запроса «сколько всего строк» и выгрузки; должен совпадать с ROW_LIMIT / SQL_MAX_ROW в superset_config.py
import re


def outer_order(sql, cols):
    """Порядок из последнего ORDER BY верхнего уровня запроса набора (только по выводимым столбцам-псевдонимам [Имя])."""
    sql = sql or ""; up = sql.upper(); depth, last, instr = 0, -1, False
    for i, ch in enumerate(sql):
        if ch == "'": instr = not instr
        elif not instr:
            if ch == "(": depth += 1
            elif ch == ")": depth -= 1
            elif depth == 0 and up.startswith("ORDER BY", i) and (i == 0 or not up[i - 1].isalnum()): last = i
    if last < 0: return []
    items, cur, depth = [], "", 0
    for ch in sql[last + 8:]:
        if ch == "(": depth += 1
        elif ch == ")": depth -= 1
        if ch == "," and depth == 0: items.append(cur); cur = ""
        else: cur += ch
    items.append(cur); out = []
    for it in items:
        m = re.fullmatch(r"\s*\[([^\]]+)\]\s*(ASC|DESC)?\s*", it, re.I)
        if m and m.group(1) in cols and m.group(1) not in [c for c, _ in out]: out.append((m.group(1), (m.group(2) or "ASC").upper() == "ASC"))
    return out


def default_order(sql, cols):
    first = outer_order(sql, cols); used = {c for c, _ in first}
    return first + [(c, ASC) for c in cols if c not in used]


# id графика -> (колонки или None чтобы оставить, сортировка [(колонка, по возрастанию)])
RAW_CONVERT = {   # были «агрегированными» списками -> сырой список строк
    ('wms-movement', 'Строки журнала операций'): (["log_datetime", "operation", "product_code", "product_name", "qty", "unit", "location_code", "zone_code", "user_login"],
          [("log_datetime", DESC), ("log_id", DESC), ("log_line_id", DESC)]),
    ('wms-receipts', 'Список документов'): (["receipt_code", "receipt_type", "supplier", "input_day", "status", "line_count"],
          [("input_day", DESC), ("receipt_code", DESC)]),
    ('wms-receipts', 'Строки приходов'): (["receipt_code", "product_code", "unit", "expected_qty", "actual_qty"],
          [("receipt_code", DESC), ("line_id", ASC)]),
    ('wms-orders', 'Список заказов'): (["order_code", "order_type", "customer", "input_day", "status", "line_count"],
          [("input_day", DESC), ("order_code", DESC)]),
    ('wms-orders', 'Строки заказов'): (["order_code", "product_code", "unit", "qty", "shipped_qty"],
          [("order_code", DESC), ("line_id", ASC)]),
    ('wms-exchange', 'Записи в ошибке'): (["request_datetime", "direction_ru", "message_type", "error_group", "age_days", "tries"],
          [("age_days", DESC), ("queue_id", ASC)]),
}
ISSUES = "wms-stock-issues"
PAGE_OF = {      # размер страницы по умолчанию для отдельных таблиц (остальные — PAGE); все строки всё равно выводятся, это только стартовая страница
    (ISSUES, 'Проблемные остатки по зонам'): 20,      # 14 зон целиком на одной странице
    (ISSUES, 'Остатки по причинам'): 50, (ISSUES, 'Отрицательные остатки'): 50, (ISSUES, 'Непригодный товар'): 50,
    (ISSUES, 'Резерв: ошибка запаса и другие причины'): 50,
    ('wms-cell-slice', 'Срез по ячейкам'): 25,   # 3 027 строк: 25 на странице
    ('wms-system-ops', 'Системные операции'): 25,   # 191 список
    ('wms-manual-ops', 'Не системные операции'): 25,   # планы подсчёта (инвентаризации) из WMS
}
SHOW_COLS = {    # столбец, скрытый технически, показать пользователю под понятным названием (customColumnName; сортировка идёт по исходному имени)
    (ISSUES, 'Отрицательные остатки'): {"Номер записи": "Номер записи остатка"},
    (ISSUES, 'Непригодный товар'): {"Номер записи": "Номер записи остатка"},
}
RAW_KEEP = {      # уже «сырые» таблицы: только сортировка
    (ISSUES, 'Проблемные остатки по зонам'): [("Ячеек с проблемами", DESC), ("Отрицательных", DESC), ("Непригодных", DESC), ("С причиной резерва", DESC), ("Зона", ASC)],
    ('wms-stock-issues', 'Отрицательные остатки'): [("Количество", ASC), ("Ячейка", ASC), ("Код товара", ASC), ("Номер записи", ASC)],
    ('wms-stock-issues', 'Непригодный товар'): [("Причина непригодности", ASC), ("Количество", DESC), ("Ячейка", ASC), ("Код товара", ASC), ("Номер записи", ASC)],
    ('wms-places', 'Зона: ряды (стеллажи)'): [("Ряд", ASC)],
    ('wms-places', 'Зона: блокировки по причинам'): [("Ячеек", DESC), ("Ряд", ASC), ("Причина блокировки", ASC)],
    ('wms-inventory', 'Ячейки с остатком, которые ещё не пересчитывались'): [("Строк остатка", DESC), ("Ячейка", ASC)],
    ('wms-reconcile-receipts', 'Повторно загруженные приходы'): [("Раз загружен", DESC), ("Код прихода", ASC)],
    ('wms-reconcile-receipts', 'Коды из 1С, которых нет в WMS'): [("Ожидаемая дата (последняя)", DESC), ("Код прихода", ASC)],
    ('wms-product-movement', 'Товары на остатке: давно без движения'): [("Последнее движение", ASC), ("Код товара", ASC)],
    ('wms-product-movement', 'История движения по товару'): [("Время", DESC), ("Номер записи", DESC)],
    ('wms-reconcile-orders', 'Повторно загруженные заказы'): [("Раз загружен", DESC), ("Код заказа клиента", ASC)],
    ('wms-reconcile-orders', 'Смена статуса заказа: очередь выгрузки'): [("Статус выгрузки", ASC), ("Статус заказа", ASC), ("Код выгрузки", ASC)],
    ('wms-km', 'Обменные таблицы КМ: объём'): [("Порядок", ASC)],
    ('wms-product-movement', 'Товары по движению за период'): [("Операций", DESC), ("Код товара", ASC), ("Единица", ASC)],
    ('wms-cell-slice', 'Срез по ячейкам'): [("Ряд", ASC), ("Секция", ASC), ("Уровень", ASC), ("Подсекция", ASC), ("Ячейка", ASC), ("Код товара", ASC)],
    ('wms-system-ops', 'Системные операции'): [("Дата создания", DESC), ("Номер PKL/PKF", DESC), ("Код прихода", DESC)],
    ('wms-manual-ops', 'Не системные операции'): [("Дата начала", DESC), ("Время начала", DESC), ("Номер плана", DESC)],
}
AGG_KEEP = {("wms-stock-parallel", "Остатки по товарам")}  # «Остатки по товарам»: сумма по товару; сортировка скрытой метрикой-ключом
SORT_KEY_200 = {"expressionType": "SQL", "sqlExpression": "MAX(CONCAT(product_code, '|', unit))", "label": "Ключ сортировки", "hasCustomLabel": True}

s = SS()
st, r = 200, {"result": s.list_all("/api/v1/chart/", "id,slice_name,viz_type,params,datasource_id,query_context")}   # не page_size:200: сервер отдаёт максимум 100
charts = {x["id"]: x for x in r["result"] if x["viz_type"] == "table" and not json.loads(x["params"] or "{}").get("wms_skip_paginate")}   # метки «Показано …» (receipts_extras.py) — таблицы из одной строки, им страницы не нужны
# ключ графика = (slug дашборда, название): номера графиков меняются при пересборке построителями
KEY_OF = {}
for _d in s.call("GET", "/api/v1/dashboard/?q=(page_size:100,columns:!(id,slug))")[1]["result"]:
    for _c in s.call("GET", f"/api/v1/dashboard/{_d['id']}/charts")[1]["result"]: KEY_OF[_c["id"]] = (_d["slug"], _c["slice_name"])
# русские имена столбцов (вычисляемые столбцы из add_ru_columns.py): иначе в списке «Search by» видны receipt_code и т. п.
RU = {}
for _ds in (10, 15, 16, 17, 18, 19, 21):
    _st, _r = s.call("GET", f"/api/v1/dataset/{_ds}")
    RU[_ds] = {c["column_name"]: c["verbose_name"] for c in _r["result"]["columns"] if c.get("verbose_name") and not c.get("expression")}

def qobj(cols, metrics, orderby, limit, offset=0, rowcount=False, filters=None):
    q = {"columns": cols, "metrics": metrics, "orderby": [[c, a] for c, a in orderby], "row_limit": limit, "row_offset": offset,
         "filters": filters or [], "extras": {"having": "", "where": ""}, "annotation_layers": [], "series_limit": 0, "order_desc": False,
         "url_params": {}, "custom_form_data": {}, "is_timeseries": False, "post_processing": []}
    if rowcount: q["is_rowcount"] = True
    return q

def make_context(p, cols, metrics, orderby, paged):
    ds = {"id": int(p["datasource"].split("__")[0]), "type": "table"}
    # простые фильтры графика («только закупки» и т. п.) должны попадать и в сохранённый контекст запроса (его читают проверки и API);
    # интерфейс строит запрос из настроек графика сам
    flt = [{"col": f["subject"], "op": f["operator"], "val": f["comparator"]} for f in (p.get("adhoc_filters") or [])
           if f.get("expressionType") == "SIMPLE" and f.get("subject") and f.get("operator") and "comparator" in f]
    if paged: qs = [qobj(cols, metrics, orderby, p.get("server_page_length") or PAGE, filters=flt), qobj(cols, metrics, [], ROWCAP, rowcount=True, filters=flt)]
    else: qs = [qobj(cols, metrics, orderby, p["row_limit"], filters=flt)]
    return {"datasource": ds, "force": False, "queries": qs, "form_data": p, "result_format": "json", "result_type": "full"}


plan = {}
for cid, x in charts.items():
    key = KEY_OF.get(cid); p = json.loads(x["params"]); old = dict(p)
    _m = RU.get(int(p["datasource"].split("__")[0]), {}); tr = lambda c: _m.get(c, c)
    if key in RAW_CONVERT:
        cols, order = RAW_CONVERT[key]
        cols = [tr(c) for c in cols]; order = [(tr(c), a) for c, a in order]
        p.update(query_mode="raw", all_columns=cols, groupby=[], metrics=[], order_desc=False,
                 order_by_cols=[json.dumps([c, a]) for c, a in order])
        p.pop("timeseries_limit_metric", None); p.pop("percent_metrics", None)
        orderby, metrics, paged, qcols = order, [], True, cols
    elif key in RAW_KEEP:
        order = RAW_KEEP[key]; p["order_by_cols"] = [json.dumps([c, a]) for c, a in order]
        orderby, metrics, paged, qcols = order, [], True, p["all_columns"]
    elif key in AGG_KEEP:
        p["timeseries_limit_metric"] = SORT_KEY_200; p["order_desc"] = False
        p["groupby"] = [tr(c) for c in p["groupby"]]
        orderby, metrics, paged, qcols = [(SORT_KEY_200, ASC)], p["metrics"], True, p["groupby"]
    else:   # любая другая таблица: тоже постранично и без потолка
        if p.get("query_mode") == "raw":
            qcols = list(p["all_columns"]); orderby, metrics, paged = default_order(s.call("GET", f"/api/v1/dataset/{x['datasource_id']}")[1]["result"]["sql"], qcols), [], True
            p["order_by_cols"] = [json.dumps([c, a]) for c, a in orderby]
        else:   # агрегированная: сортировка метрикой-ключом по измерениям (устойчиво; прежний порядок по метрике не сохраняется)
            gb = [tr(c) for c in p.get("groupby") or []]; p["groupby"] = gb
            if isinstance(p.get("timeseries_limit_metric"), dict) and p["timeseries_limit_metric"].get("label") == "Ключ сортировки":
                key_m = p["timeseries_limit_metric"]   # готовая устойчивая сортировка (unlimit_charts.py): число по убыванию, затем название
                orderby = [(key_m, not p.get("order_desc", False))]
            else:
                key_m = {"expressionType": "SQL", "sqlExpression": "MAX(CONCAT(" + ", '|', ".join(f"[{c}]" for c in gb) + "))", "label": "Ключ сортировки", "hasCustomLabel": True}
                p["timeseries_limit_metric"] = key_m; p["order_desc"] = False; orderby = [(key_m, ASC)]
            metrics, paged, qcols = p.get("metrics") or [], True, gb
    if paged:
        # сортировать можно только по выбранным столбцам: недостающие добавляем скрытыми (в таблице их не видно)
        hidden = [c for c, _ in orderby if isinstance(c, str) and c not in qcols]
        if hidden:
            qcols = list(qcols) + hidden
            if p.get("query_mode") == "raw": p["all_columns"] = qcols
            cc = p.get("column_config") or {}
            for c in hidden: cc[c] = {"visible": False}
            p["column_config"] = cc
        p["column_config"] = {k: v for k, v in (p.get("column_config") or {}).items() if k in qcols}
        # row_limit у страничной таблицы — это лимит запроса «сколько всего строк» (его берёт и выгрузка в Excel): должен быть большим,
        # иначе браузер считает «всего» равным ему и прячет варианты размера страницы. Размер страницы — server_page_length.
        page_n = PAGE_OF.get(key, PAGE)
        for c_, name_ in SHOW_COLS.get(key, {}).items():
            if c_ in qcols: p["column_config"][c_] = dict(p["column_config"].get(c_, {}), visible=True, customColumnName=name_)
        p.update(server_pagination=True, server_page_length=page_n, row_limit=ROWCAP, include_search=True)
    ctx = make_context(p, qcols, metrics, orderby, paged)
    if paged:
        # таблицы, где строк не больше одной страницы, — без страниц и поиска (иначе «Показать 0 записей на странице»). ВСЕ строки всё равно
        # выводятся (лимит 100 млн); страницы включатся сами при следующем запуске finalize.py, когда строк станет больше страницы
        st_, d_ = s.call("POST", "/api/v1/chart/data", dict(ctx, queries=[ctx["queries"][1]]))
        try: n_ = d_["result"][0]["data"][0]["rowcount"]
        except Exception: n_ = page_n + 1
        if n_ <= page_n:
            p.update(server_pagination=False, include_search=False, page_length=0, row_limit=ROWCAP)
            paged = False; ctx = make_context(p, qcols, metrics, orderby, False)
    plan[cid] = (x, old, p, ctx, paged)

_known = set(KEY_OF.values()); _miss = [k for k in list(RAW_CONVERT) + list(RAW_KEEP) + list(AGG_KEEP) if k not in _known]
if _miss: print("ВНИМАНИЕ: не найдены графики для страничного вывода:", _miss)
print(f"таблиц: {len(plan)}; постранично: {sum(1 for v in plan.values() if v[4])}; без страниц (строк не больше страницы): {sum(1 for v in plan.values() if not v[4])}")
for cid, v in plan.items():
    if v[4]: print(f"  страницы: {cid} {v[0]['slice_name'][:48]}")
if not APPLY: sys.exit("пробный прогон: ничего не записано")

bk = "/opt/wms-constructor-secrets/backups/charts_before_pagination_%d.json" % time.time()
json.dump({cid: {"params": v[0]["params"], "query_context": v[0].get("query_context")} for cid, v in plan.items()}, open(bk, "w"), ensure_ascii=False)
import os; os.chmod(bk, 0o600); print("прежние параметры сохранены:", bk)
bad = 0
for cid, (x, old, p, qc, paged) in plan.items():
    body = {"params": json.dumps(p, ensure_ascii=False), "query_context": json.dumps(qc, ensure_ascii=False), "query_context_generation": True}
    st, res = s.call("PUT", f"/api/v1/chart/{cid}", body)
    if st >= 300: bad += 1; print("  ОШИБКА", cid, clean(res)[:200])
print("записано, ошибок:", bad)

# высота блоков: чтобы 10 строк помещались без внутренней прокрутки (единица сетки = 8 px)
paged_ids = {cid for cid, v in plan.items() if v[4]}   # страничными стали только таблицы, где строк больше страницы
st, dl = s.call("GET", "/api/v1/dashboard/?q=(page_size:100,columns:!(id,slug))")
for d in dl["result"]:
    full = s.call("GET", f"/api/v1/dashboard/{d['id']}")[1]["result"]
    pos = json.loads(full.get("position_json") or "{}"); changed = False
    for v in pos.values():
        if isinstance(v, dict) and v.get("type") == "CHART" and v["meta"].get("chartId") in paged_ids and v["meta"].get("height", 0) < 60:
            v["meta"]["height"] = 60; changed = True
    if changed:
        st, res = s.call("PUT", f"/api/v1/dashboard/{d['id']}", {"position_json": json.dumps(pos, ensure_ascii=False)})
        print("  высота блоков:", d["slug"], "ОК" if st < 300 else "ОШИБКА " + clean(res)[:150])
