# Команды (классификация: [R] чтение, [W] запись/изменение, [D] удаление/остановка)

Выполнять на сервере `wmssql-analytics` под пользователем `user` в папке `/opt/meridian/wms-constructor`.

| Класс | Команда | Что делает / откат |
|---|---|---|
| [R] | `curl -s http://<адрес сервера>:8080/healthz` | проверка живости, число запросов |
| [R] | `docker ps --filter name=wms-constructor` | состояние контейнера |
| [R] | `docker logs --tail 50 wms-constructor` | журнал обращений и ошибок |
| [R] | `git status -sb` и `git log --oneline -5` (в `/opt/meridian`) | состояние репозитория |
| [R] | `docker run --rm --user root -v "$PWD":/work:ro -w /work wms-constructor:dev sh -c 'pip install -q -r requirements-dev.txt; python -m pytest -p no:cacheprovider -q'` | тесты (27), репозиторий смонтирован только для чтения |
| [W] | `docker compose up -d --build` | пересборка и запуск контейнера; откат: `git checkout` нужной версии и снова сборка |
| [W] | `printf 'BIND_ADDR=<адрес сервера>\n' > .env` | адрес публикации порта (в git не попадает, права 600) |
| [W] | `sudo ufw allow from <подсеть>/24 to any port 8080 proto tcp` | правило файрвола (если порт не открывается); откат: `sudo ufw delete allow from <подсеть>/24 to any port 8080 proto tcp` |
| [W] | `git add <файлы> && git commit -m "..." && git push origin main` | фиксация и отправка в GitHub (репозиторий публичный: перед push проверять отсутствие секретов) |
| [W] | `python tools/md_to_yaml.py ...` (см. `docs/CONVERTER.md`) | перезаписывает `queries/*.yaml` |
| [D] | `docker compose down` | остановить и удалить контейнер (образ и данные остаются) |
| [W] | `cd metabase && docker compose up -d` | запуск Metabase и PostgreSQL (секреты: `/opt/wms-constructor-secrets/metabase.env`, вне репозитория; порт 3001, адрес в `metabase/.env`) |
| [R] | `docker logs --tail 50 metabase` | журнал Metabase |
| [W] | на сервере-источнике `docker save <образ> \| gzip \| ssh -i <врем. ключ> user@<приёмник> "cat > файл"`, на приёмнике `docker load -i файл` | перенос образа при медленном Docker Hub; сверить sha256 архива и ID образа; временный ключ удалить с обоих серверов |
| [D] | `cd metabase && docker compose down -v` | остановить Metabase и УДАЛИТЬ его данные (том PostgreSQL: все сохранённые отчёты) |
| [W] | `cd superset && docker compose up -d` | запуск Superset и его PostgreSQL (секреты: `/opt/wms-constructor-secrets/superset.env`; адрес порта: `superset/.env`) |
| [W] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/pilot_tasks.py --rebuild` | пересоздать пробный дашборд «Задачи склада» (старый удаляется) |
| [D] | `cd superset && docker compose down -v` | остановить Superset и УДАЛИТЬ его данные (внутренняя база: все наборы данных, диаграммы, дашборды) |
| [W] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/pilot_tasks.py --rebuild` и `python3 superset/build_home.py` | пересоздать дашборд «Задачи склада» и «Главную» (только свои объекты) |
| [W] | `docker exec -i superset python - < superset/trim_public_role.py` | урезать права анонимной роли Public до просмотра дашбордов и выгрузки таблиц в Excel (оставляет/выдаёт `Superset.can_csv`, остальное убирает); идемпотентно |
| [R] | `docker logs --tail 50 superset-viewer` | журнал входа для просмотра (порт 8090) |
| [R] | `METABASE_URL=http://<адрес>:3001 python3 metabase/hide_unused_tables.py` | пробный прогон: сколько таблиц Metabase останется видимыми (ключ API из файла секретов) |
| [W] | `... hide_unused_tables.py --apply` / `--unhide-all --apply` | скрыть неиспользуемые таблицы / вернуть видимость всем (обратимо) |
| [W] | `METABASE_URL=http://<адрес>:3001 python3 metabase/mark_sensitive_columns.py` (`--revert` снимает) | пометить чувствительные столбцы «не показывать» |
| [W] | `METABASE_URL=http://<адрес>:3001 python3 metabase/build_content.py --rebuild` | создать коллекции, модели, карточки, тахометры, дашборды и публичные ссылки из `queries/*.yaml`; прежняя корневая коллекция уходит в корзину Metabase (ручные правки в ней теряются из рабочей области; восстановимо из корзины); ссылки пишутся в `/opt/wms-constructor-secrets/metabase-public-links.txt` |
| [W] | `docker cp superset/build_stock_dashboard.py superset:/tmp/ && docker exec superset python /tmp/build_stock_dashboard.py` | пересоздать витрину `dm_stock` и дашборд «Остатки склада (параллельный отчёт)» (`wms-stock-parallel`); старые диаграммы «Остатки (параллельно)*» удаляются |
| [W] | `docker cp superset/build_operation_dashboards.py superset:/tmp/ && docker exec superset python /tmp/build_operation_dashboards.py` | пересоздать витрины `dm_movement`, `dm_receipts`, `dm_receipt_lines`, `dm_orders`, `dm_order_lines` и три дашборда: «Движение товара» (`wms-movement`), «Приходы» (`wms-receipts`), «Расход» (`wms-orders`). В конце печатает самопроверку по каждой диаграмме через API |
| [W] | `docker cp superset/build_exchange_dashboard.py superset:/tmp/ && docker exec superset python /tmp/build_exchange_dashboard.py` | собрать витрины `dm_exchange_queue`, `dm_exchange_errors` (обе читают `MRDN_Exchange.dbo.IFC_ExchangeQueue*`) и дашборд «Обмен с 1С: очереди и ошибки» (`wms-exchange`). В конце — самопроверка всех 9 диаграмм |
| [W] | `docker cp superset/russian_labels.py superset:/tmp/ && docker exec superset python /tmp/russian_labels.py` | поставить русские подписи полям витрин (`verbose_name`) из словаря `LV_Messages` (язык 4) и в конце проверить, что все диаграммы по-прежнему отдают данные. **Трогает только подписи, не имена полей** — имена полей в `params` диаграмм должны остаться латиницей, иначе SQL Server ответит `Invalid column name` |
| [W] | `docker cp superset/apply_portal_chrome.py superset:/tmp/ && SUPERSET_URL=http://<адрес>:8088 python3 superset/apply_portal_chrome.py` | вставить шапку с кнопкой «← Главная» и CSS темы во все отчёты (6 дашбордов). Запускать **после** любых пересборок отчётов: построители диаграмм пересоздают дашборды без шапки |
| [W] | `docker cp superset/build_translations.py superset:/tmp/ && docker exec -u root superset python /tmp/build_translations.py && docker restart superset` | собрать русский язык интерфейса: `messages.mo` (серверные строки) и `messages.json` в формате gettext для i18next (подписи «Без фильтрации», «Применить», «Сбросить» и прочие). После сборки нужен перезапуск (~30 с) |
| [W] | `docker cp superset/paint_labels.py superset:/tmp/ && docker exec superset python /tmp/paint_labels.py` | заранее раскрасить подписи метрик, чтобы при открытии отчёта фронтенд не пытался сохранить цвета |
| [W] | `docker cp superset/backfill_query_context.py superset:/tmp/ && docker exec superset python /tmp/backfill_query_context.py` | заполнить пустой `query_context` у диаграмм (без него API отвечает «Chart has no query context saved»); ключ `--force` перезаписывает всем |
| [W] | `docker exec -i superset-db psql -U superset -d superset < superset/fix_fab_permissions.sql && docker restart superset` | вернуть последовательности таблицам прав FAB и выдать `datasource_access` на наборы данных; после — перезапуск Superset (дашборды недоступны ~30 с) |
| [R] | `curl -s -H "Authorization: Bearer <токен>" http://<адрес>:8088/api/v1/chart/<id>/data/?format=json` | проверка, что диаграмма отдаёт данные (в ответе `result[0].error` должно быть `null`) |
| [W] | `docker exec superset-db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' \| gzip > /opt/wms-constructor-secrets/backups/superset_meta_<дата>.sql.gz` (права 600) | резервная копия внутренней базы Superset (наборы, диаграммы, дашборды) перед массовыми правками; откат: восстановить дамп в `superset-db` |
| [W] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/finalize.py` (`--check` — пробный прогон) | довести отчёты до рабочего вида после ЛЮБОГО построителя: правки запросов, снятие TOP, русские имена столбцов, названия без повторов, страницы по 10 строк + сортировка, шапка «← Главная». Идемпотентен |
| [R]/[W] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/number_format.py` (без ключа — пробный прогон, `--apply` — записать, `--restore <файл копии>` — откат) | числа без «k»: «4 912» вместо «4.91k». Ставит формат `,.2~f` числовым столбцам таблиц (`d3NumberFormat`) и заменяет `SMART_NUMBER` у плиток, стрелочных, столбцов и линий; столбцы-коды не трогает. Перед записью копия прежних параметров в `/opt/wms-constructor-secrets/backups/charts_before_numfmt_<время>.json`. Входит в `finalize.py` |
| [R]/[W] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/stock_scopes.py` (без ключа — пробный прогон, `--apply` — записать, `--restore <файл копии>` — откат) | «Остатки склада», «Остатки: проблемные» и «Приходы» (все за один запуск, настройки по слагу в `CONFIGS`): область действия кросс-фильтров (кто кого фильтрует) и исключение главной таблицы из левых фильтров. Пробный прогон завершается кодом 1 (штатно: «ничего не записано»). `--restore` берёт номер дашборда из имени файла копии. Копия json_metadata и position_json в `/opt/wms-constructor-secrets/backups/dashboard<id>_before_scopes_<время>.json`. Входит в `finalize.py` после `add_filters.py` |
| [W] | `cd superset && (SUPERSET_URL=http://<адрес>:8088 nohup python3 finalize.py > /tmp/finalize_<имя>.log 2>&1; echo "EXIT=$?" >> /tmp/finalize_<имя>.log) > /dev/null 2>&1 &`, затем `tail /tmp/finalize_<имя>.log` | `finalize.py` в фоне на сервере (около 2 минут): так не зависит канал связи с сервером (однажды вызов без ответа 4 минуты). Успех: в конце `готово` и `EXIT=0` |
| [R] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/click_log.py <id дашборда> "<ГГГГ-ММ-ДД ЧЧ:ММ>"` | что перерисовалось после кликов на дашборде (по журналу Superset, браузер не нужен): какие блоки перезапрошены и какие фильтры ушли. Время сервера; сеанс администратора в журнале — user=1 |
| [W] | `... python3 superset/dataset_fixes.py` | правки запросов по имени набора (в том числе поставщик и статус в строках приходов, блок 7): номер записи в списках (иначе «сырой» режим склеивает одинаковые строки), переименование «Сумма KMCount», понятное название первым в «Обменных таблицах КМ», заглушка «-» → «(не указан)» у поставщика, клиента и типа документа, окна «последние 90/365 дней» → период из фильтра «Период» (`from_dttm`/`to_dttm`, по умолчанию вся история) |
| [W] | `... python3 superset/untop_datasets.py --apply` | снять обрезающий `SELECT TOP 50/100/200` (TOP 30 «Топ-30» не трогает) |
| [W] | `... python3 superset/add_ru_columns.py` | русские вычисляемые столбцы (список «Search by» в таблицах) |
| [W] | `... python3 superset/tidy_titles.py --apply` | убрать повтор названия дашборда и технические слова из названий графиков и дашбордов |
| [W] | `... python3 superset/paginate_tables.py --apply` | ВСЕ таблицы отчётов постранично и без потолка (по 10 строк, выбор 10/20/50/100/200, счётчик «всего», поиск); сортировка: свой ORDER BY запроса, затем все столбцы. Прежние параметры пишет в `/opt/wms-constructor-secrets/backups/charts_before_pagination_*.json` |
| [W] | `... python3 superset/unlimit_charts.py --apply` | графики не скрывают данные: «Топ поставщиков/клиентов» становятся таблицами со всеми строками (74 и 42), у остальных столбцовых графиков снят лимит категорий; затем пересобирает query_context |
| [W] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/build_stock_zones.py --rebuild` | **В архиве, дашборд удалён 2026-11-29 по решению заказчика** («одна зона за раз» оказалась не нужна: вернулись к «Остаткам склада» с главной таблицей). Скрипт оставлен на случай, если схема понадобится; перед запуском добавить `"wms-stock-zones": "Остатки"` в `apply_portal_chrome.py` |
| [W] | `... python3 superset/receipts_extras.py [--apply]` | «Приходы»: раскладка (строка итога; «По статусам» / «По типам» / «Поставщики»; «Список документов»; «Строки приходов»), параметры блоков, отвязка убранных графиков от дашборда. Без ключа — пробный прогон (код 1 штатно). Входит в `finalize.py` |
| [W] | `... python3 superset/stock_extras.py --apply` | «Остатки склада»: ① ГЛАВНАЯ ТАБЛИЦА «остатки по единицам измерения» — единственная, на которую реагируют клики; ② ПОДРОБНОСТИ (плитки, столбики по зонам, остатки по товарам и по ячейкам) на клики не реагируют; кнопка «↺ Показать весь склад» возвращает исходный вид; тахометр «Всего единиц» заменён плитками. Прежнее состояние сохраняет в `/opt/wms-constructor-secrets/backups/` |
| [W] | `... python3 superset/clean_descriptions.py --apply` | убрать с экрана технические тексты: описания графиков («витрина dm_…», «перенесено из Metabase») и подписи карточек («строки LV_Receipt») |
| [W] | `... python3 superset/add_filters.py --apply` (без ключа — пробный) | фильтры слева на 14 дашбордах (Зона, Статус, Тип, Код товара и т. д.) и фильтр времени «Период» на «Нагрузке по исполнителям», «Движении по товару», «Задачах склада»; «Период» остальных дашбордов не трогает; фильтр действует на графики, где есть столбец с таким именем |
| [W] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/build_attention.py --rebuild` | дашборд «Требует внимания» (`wms-attention`): 8 тахометров-светофоров; числа считаются теми же запросами, что и подробные отчёты. Удаляет и пересоздаёт только свои дашборд, набор и диаграммы. Затем `finalize.py` |
| [W] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/build_pulse.py --rebuild` | дашборд «Пульс склада» (`wms-pulse`): когда в каждой области последний раз что-то происходило, сравнение 7 и 7 дней, динамика по дням. Свои объекты пересоздаёт; затем `finalize.py` |
| [W] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/build_home.py` | пересоздать главную (с карточкой «Требует внимания»); затем `finalize.py` |
| [R] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/check_all.py` | единая самопроверка (только чтение): все графики отдают данные, у каждой таблицы показано столько строк, сколько в запросе, шапка одна на дашборд, обычный пользователь не видит редакторов, нет технических текстов, перевод на месте. Запускать первым делом в новом чате и после любых правок |
| [W] | `... python3 superset/apply_portal_chrome.py` | баннер «← Главная» и CSS темы (в т.ч. снятие рамки-карточки с баннера, подпись «Искать по:») |
| [R] | `f=/opt/wms-constructor-secrets/app.env; SQLCMDPASSWORD="$(grep ^MSSQL_PASSWORD= $f \| cut -d= -f2-)" sqlcmd -S "<хост>,<порт>" -U constructor_ro -C -W -Q "SELECT name, is_read_committed_snapshot_on, snapshot_isolation_state_desc FROM sys.databases WHERE name IN ('LV_MERIDIAN','MRDN_Exchange')"` | режим снимков баз (на 2026-11-28 у обеих выключен: RCSI=0). Пароль не выводить и не писать в командной строке |
| [W] | `PUT /api/v1/database/1` с `{"extra":"{\"engine_params\":{\"isolation_level\":\"READ UNCOMMITTED\"}}"}` (через `sscli.SS`) | чтение отчётов Superset без ожидания блокировок WMS (как NOLOCK). Откат: `{"extra": null}`. Допускает чтение ещё не подтверждённых изменений |
| [W] | правка `superset/superset_config.py` (кэш `FileSystemCache` на томе `superset_home`; `ROW_LIMIT = 100000`) и `docker restart superset` | общий кэш для 2 воркеров, состояние фильтров хранится сутки; перезапуск ~1 минута; откат: вернуть файл из `/opt/wms-constructor-secrets/backups/` и перезапустить |
| [R] | `curl -s -o /dev/null -w '%{http_code}' "http://<адрес>:8090/superset/dashboard/<slug>/?standalone=2"` | проверка анонимного просмотра конкретного отчёта (ждём 200) |
| [R] | `curl -s -o /dev/null -w '%{http_code}' http://<адрес>:8090/api/v1/dataset/18` | проверка, что данные и редакторы для анонима закрыты (ждём 403) |
| [W] | `SUPERSET_URL=http://<адрес>:8088 python3 superset/build_desktop.py` | пересобрать страницу с вкладками `superset/desktop/index.html` (ярлыки из `CARDS` в `build_home.py`); перезапуск контейнера не нужен; откат: `git checkout` прежней версии файла и запуск снова |
| [W] | `docker compose up -d --no-deps --force-recreate superset-desktop` (в `superset/`) | создать или пересоздать только контейнер страницы 8091 (после правки `Caddyfile.desktop` или `docker-compose.yml`; без `--force-recreate` compose может оставить старую конфигурацию); `superset-viewer` и 8090 не затрагивает |
| [R] | `curl -s -o /dev/null -w '%{http_code}' http://<адрес>:8091/` и то же для `/sqllab/` | проверка страницы 8091 и защиты через неё (ждём 200 и 403) |
| [D] | `docker compose rm -sf superset-desktop` (в `superset/`) | остановить и удалить контейнер страницы 8091; 8090 не затрагивается; вернуть: `up -d --no-deps superset-desktop` |

**Порядок полной пересборки отчётов** (важен: шаги 3 и 4 восстанавливают то, что стирают построители):

```
1. build_stock_dashboard.py / build_operation_dashboards.py / build_exchange_dashboard.py / build_mb_reports.py / pilot_tasks.py --rebuild
2. russian_labels.py          — русские подписи полей витрин
3. finalize.py                — страницы и сортировка таблиц, снятие TOP, русские имена столбцов, названия без повторов,
                                фильтры слева, шапки «← Главная» и CSS тем (в него входит apply_portal_chrome.py)
4. paint_labels.py            — цвета подписей метрик
5. build_attention.py --rebuild, build_pulse.py --rebuild — дашборды «Требует внимания» и «Пульс склада» (если пересобирали основные отчёты)
6. build_home.py              — главная страница (ссылки по факту существования отчётов)
7. finalize.py ещё раз        — если пересобирали п. 5 (подхватит шапку и названия новых дашбордов)
```

**Не запускать после п. 3:** `repair_chart_fields.py` — это одноразовый ремонт; он возвращает в диаграммы технические имена полей
(`receipt_code`) и откатил бы русские вычисляемые столбцы («Номер прихода») в таблицах со страницами.

Секреты: `/opt/wms-constructor-secrets/app.env` (права 600, вне репозитория). Создание учётной записи БД `constructor_ro`
выполнял администратор БД: `CREATE LOGIN` + `CREATE USER` + роли `db_datareader` и `db_denydatawriter` в `LV_MERIDIAN` и `MRDN_Exchange`.