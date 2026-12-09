# Тесты страницы со вкладками (порт 8091)

Проверяют `desktop/index.html` в имитации браузера (jsdom), без запуска Superset. Запускать после каждой пересборки `build_desktop.py`.

* `portal_tabs_test.js`: вкладки (открытие, сохранение отчёта при переключении, «← Главная», ссылка на отчёт из «Подробно», закрытие, «↻», предел 8, неизвестный адрес, восстановление списка).
* `portal_pagination_test.js`: клик по кнопке страницы таблицы (`#page-N`) доходит до Superset, ссылка на другой отчёт открывает вкладку, ссылка отчёта на себя не перехватывается (регрессия 2026-12-08).

Запуск (нужен Node 18 и jsdom версии 22; более новая версия на Node 18 не работает; ставится во временный каталог, не в репозиторий):

    mkdir -p /tmp/jt && cd /tmp/jt && npm i jsdom@22 --no-audit --no-fund --silent
    NODE_PATH=/tmp/jt/node_modules node <путь>/superset/tests_portal/portal_tabs_test.js
    NODE_PATH=/tmp/jt/node_modules node <путь>/superset/tests_portal/portal_pagination_test.js

Ожидаемый итог: «ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ». Строки «not implemented» от jsdom (навигация, прокрутка) — норма.
Тесты рассчитаны на текущий состав: опубликованные отчёты `wms-receipts`, `wms-orders`, `wms-pulse` и другие, панель из трёх ярлыков.
