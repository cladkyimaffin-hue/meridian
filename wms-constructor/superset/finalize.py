#!/usr/bin/env python3
"""Довести отчёты Superset до рабочего вида: один запуск после ЛЮБОГО построителя
(build_mb_reports.py, build_stock_dashboard.py, pilot_tasks.py --rebuild, build_home.py).

Порядок важен и не менять: правки запросов -> снятие TOP -> русские имена столбцов -> названия ->
страницы и сортировка таблиц -> фильтры дашбордов -> шапка с кнопкой «← Главная» (она берёт названия дашбордов).
Все шаги идемпотентны: повторный запуск ничего не портит. Ключ --check: пробный прогон (ничего не пишет).

Запуск: SUPERSET_URL=http://<адрес>:8088 python3 finalize.py [--check]
"""
import os, subprocess, sys
CHECK = "--check" in sys.argv
if not os.environ.get("SUPERSET_URL"): sys.exit("задайте SUPERSET_URL=http://<адрес>:8088")
here = os.path.dirname(os.path.abspath(__file__))
# (скрипт, поддерживает ли --apply, делает ли запись сам)
STEPS = [("dataset_fixes.py", False), ("untop_datasets.py", True), ("add_ru_columns.py", False),
         ("tidy_titles.py", True), ("clean_descriptions.py", True), ("stock_extras.py", True), ("receipts_extras.py", True), ("unlimit_charts.py", True), ("paginate_tables.py", True), ("number_format.py", True), ("add_filters.py", True), ("stock_scopes.py", True), ("apply_portal_chrome.py", False)]
for name, has_apply in STEPS:
    if CHECK and not has_apply:
        print(f"== {name}: пропуск в пробном режиме (нет режима проверки)"); continue
    cmd = [sys.executable, os.path.join(here, name)] + (["--apply"] if has_apply and not CHECK else [])
    print(f"== {name} {'(пробный)' if CHECK else ''}"); r = subprocess.run(cmd, cwd=here)
    if r.returncode not in (0, 1) and not (CHECK and r.returncode): sys.exit(f"шаг {name} завершился с кодом {r.returncode}")
print("готово")
