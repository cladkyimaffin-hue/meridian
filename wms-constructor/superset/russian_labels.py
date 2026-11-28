"""Русские названия полей витрин — из словаря самой базы LV_MERIDIAN.

Зачем: на графиках и в таблицах Superset подпись колонки берётся из имени поля
набора данных. Пока имена — латинские ключи (`order_code`, `zone_code`), отчёт
выглядит «полуанглийским». Здесь каждому полю витрины даётся русская подпись.

Откуда берутся слова: не из головы, а из словаря сообщений самой системы —
таблица `LV_Messages`, колонка `msg_Greek` для `msg_languageID = 4` (русский).
Проверено запросом к базе 2026-11-27: там есть, например,
`Code → Код`, `OrderType → Тип расходного заказа`, `InputDate → Дата ввода`,
`LocZone → Зона ячеек`, `Operations → Операции`, `Quantity → Количество`.

Как это работает: `rename` берёт набор данных в Superset (виртуальную
витрину), выставляет `verbose_name` каждой колонки и метрики, и переписывает
подписи внутри сохранённых диаграмм (`y_axis`, `x_axis`, `metrics`, `groupby`).
Без второго шага Superset рисует старое имя, потому что диаграммы хранят своё
form_data с прежними названиями.

Запуск на wmssql-analytics (из папки superset/):
    SUPERSET_URL=http://<адрес>:8088 python3 russian_labels.py
"""

import json
import sys

from sscli import SS, clean

# поле витрины -> (русская подпись, откуда в словаре базы)
LABELS = {
    # --- остатки (dm_stock)
    "product_code": ("Код товара", "Code"),
    "product_name": ("Наименование товара", "Product + Name"),
    "unit": ("Единица измерения", "Unit"),
    "loc_code": ("Код ячейки", "Location + Code"),
    "zone_code": ("Код зоны", "LocZone"),
    "zone": ("Зона ячеек", "LocZone"),
    "qty": ("Количество", "Quantity"),
    "qty_free": ("Свободный остаток", "Quantity"),
    "qty_reserved": ("Резерв", "Quantity"),
    "stock_id": ("Идентификатор остатка", "Stock"),
    # --- приходы и расход
    "receipt_code": ("Номер прихода", "Receipt + Code"),
    "receipt_type": ("Тип прихода", "Receipt + Type"),
    "supplier": ("Поставщик", "Supplier"),
    "input_datetime": ("Дата и время ввода", "InputDate"),
    "input_day": ("Дата ввода", "InputDate"),
    "actual_day": ("Фактическая дата", "ExpectedDate"),
    "expected_day": ("Ожидаемая дата", "ExpectedDate"),
    "status": ("Статус", "Status"),
    "line_count": ("Строк в документе", "LineCount"),
    "lines_with_items": ("Строк с товаром", "LineCount"),
    "net_weight": ("Вес нетто", "NetWeight"),
    "expected_qty": ("Ожидаемое количество", "Quantity"),
    "actual_qty": ("Фактическое количество", "Quantity"),
    "retained_qty": ("Удержано", "Quantity"),
    "order_code": ("Номер заказа", "Order + Code"),
    "order_type": ("Тип расходного заказа", "OrderType"),
    "customer": ("Клиент", "Customer"),
    "expected_ship_day": ("Ожидаемая дата отгрузки", "ExpShipDate"),
    "order_value": ("Стоимость заказа", "Value"),
    "shipped_qty": ("Отгружено", "Quantity"),
    "order_id": ("Идентификатор заказа", "Order"),
    "receipt_id": ("Идентификатор прихода", "Receipt"),
    "line_id": ("Идентификатор строки", "LineCount"),
    # --- движение
    "log_id": ("Идентификатор операции", "Transaction"),
    "log_datetime": ("Дата и время операции", "InputDate"),
    "day": ("Дата операции", "rpt_Day"),
    "hour_of_day": ("Час операции", "InputDate"),
    "operation": ("Операция", "Transaction"),
    "operation_code": ("Код операции", "Transaction + Code"),
    "location_code": ("Код ячейки", "Location + Code"),
    "user_login": ("Пользователь", "User"),
    "qty_abs": ("Количество по модулю", "Quantity"),
    # --- обмен с 1С
    "queue_id": ("Идентификатор записи", "—"),
    "direction_ru": ("Направление обмена", "—"),
    "queue_ru": ("Очередь", "—"),
    "message_type": ("Тип сообщения", "Type"),
    "request_datetime": ("Дата и время запроса", "InputDate"),
    "request_day": ("Дата запроса", "InputDate"),
    "complete_datetime": ("Дата и время обработки", "InputDate"),
    "tries": ("Попыток обработки", "—"),
    "state": ("Состояние записи", "Status"),
    "age_days": ("Возраст, дней", "—"),
    "error_text": ("Текст ошибки", "Ошибка"),
    "error_group": ("Причина ошибки", "Ошибка"),
}

# метрики: имя в наборе -> подпись
METRIC_LABELS = {
    "count": "Количество",
}

# наборы, к которым применяем (все витрины Superset, кроме служебных отчётов по задачам,
# они уже названы по-русски)
DATASETS = (
    "dm_stock", "dm_movement", "dm_receipts", "dm_receipt_lines",
    "dm_orders", "dm_order_lines", "dm_exchange_queue", "dm_exchange_errors",
)


def main() -> None:
    s = SS()
    st, r = 200, {"result": s.list_all("/api/v1/dataset/", "id,table_name")}   # сервер отдаёт максимум 100 за раз
    if st >= 300:
        sys.exit("список наборов: " + clean(r)[:300])
    by_name = {(d.get("table_name") or ""): d for d in r.get("result", [])}

    st, charts = s.call("GET", "/api/v1/chart/?q=" + json.dumps({"page_size": 500}))
    if st >= 300:
        sys.exit("список диаграмм: " + clean(r)[:300])
    charts_by_ds = {}
    for c in charts.get("result", []):
        charts_by_ds.setdefault(c.get("datasource_id"), []).append(c)

    total_cols = 0
    total_charts = 0
    for name in DATASETS:
        ds = by_name.get(name)
        if not ds:
            print(f"  {name}: набора нет, пропускаю")
            continue
        # колонки: список наборов их не содержит — читаем набор отдельно
        st, full = s.call("GET", f"/api/v1/dataset/{ds['id']}")
        if st >= 300:
            print(f"  {name}: не прочитался ({st}) {clean(full)[:150]}")
            continue
        full = full.get("result") or {}
        cols = []
        for c in full.get("columns") or []:
            label = LABELS.get(c["column_name"])
            item = {"id": c["id"], "column_name": c["column_name"]}
            if label:
                item["verbose_name"] = label[0]
                total_cols += 1
            cols.append(item)
        metrics = []
        for m in full.get("metrics") or []:
            item = {"id": m["id"], "metric_name": m["metric_name"]}
            if m["metric_name"] in METRIC_LABELS:
                item["verbose_name"] = METRIC_LABELS[m["metric_name"]]
            metrics.append(item)

        st, res = s.call("PUT", f"/api/v1/dataset/{ds['id']}", {
            "columns": cols,
            "metrics": metrics,
            "description": full.get("description"),
        })
        if st >= 300:
            print(f"  {name}: ОШИБКА {clean(res)[:200]}")
            continue
        print(f"  {name}: подписано колонок {sum(1 for c in cols if 'verbose_name' in c)} "
              f"из {len(cols)}")

        # подписи внутри диаграмм этого набора
        for c in charts_by_ds.get(ds["id"], []):
            params = json.loads(c.get("params") or "{}")
            changed = False
            for key in ("x_axis", "granularity_sqla"):
                v = params.get(key)
                if isinstance(v, str) and v in LABELS:
                    params[key] = LABELS[v][0]
                    changed = True
            for key in ("groupby", "all_columns"):
                vals = params.get(key)
                if isinstance(vals, list):
                    new = [LABELS.get(v, v) if isinstance(v, str) else v for v in vals]
                    if new != vals:
                        params[key] = new
                        changed = True
            for key in ("metrics", "metric", "timeseries_limit_metric"):
                vals = params.get(key)
                items = vals if isinstance(vals, list) else ([vals] if isinstance(vals, dict) else [])
                for m in items:
                    if isinstance(m, dict) and m.get("column") and isinstance(m["column"], dict):
                        cn = m["column"].get("column_name")
                        if cn in LABELS:
                            m["column"]["verbose_name"] = LABELS[cn][0]
                            changed = True
            if not changed:
                continue
            # переписываем также сохранённый query_context, иначе Superset
            # покажет старое имя до первого пересохранения диаграммы
            ctx = json.loads(c["query_context"]) if c.get("query_context") else None
            if ctx:
                form = ctx.get("form_data") or {}
                for key in ("x_axis", "groupby", "metrics", "metric"):
                    if key in params:
                        form[key] = params[key]
                ctx["form_data"] = form
                for q in ctx.get("queries") or []:
                    if not isinstance(q, dict):
                        continue
                    cols_q = []
                    xa = params.get("x_axis")
                    if isinstance(xa, str):
                        cols_q.append(xa)
                    cols_q.extend(params.get("groupby") or [])
                    if cols_q:
                        q["columns"] = cols_q
                    if params.get("metrics"):
                        q["metrics"] = params["metrics"]
            body = {"params": json.dumps(params, ensure_ascii=False)}
            if ctx:
                body["query_context"] = json.dumps(ctx, ensure_ascii=False)
            st, res = s.call("PUT", f"/api/v1/chart/{c['id']}", body)
            if st >= 300:
                print(f"      диаграмма {c['id']} {c.get('slice_name')}: ОШИБКА {clean(res)[:150]}")
            else:
                total_charts += 1
                print(f"      диаграмма {c['id']} {c.get('slice_name')}: подписи обновлены")

    print(f"\nИтого: полей подписано {total_cols}, диаграмм обновлено {total_charts}")


if __name__ == "__main__":
    main()
