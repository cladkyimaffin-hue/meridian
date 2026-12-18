# Zabbix — мониторинг MSSQL на wmsDB

Папка создана 2026-12-18 по прямому требованию администратора (чат «настройка MSSQL-мониторинга в Zabbix для wmsBD»). Содержит всё, что было собрано и сделано в этом чате: схему мониторинга, настройки узла `WMSDB-MSSQL`, результаты проверок баз данных на `wmsDB`, открытые вопросы и рабочие скрипты.

**Секретов в папке нет.** Пароли не записаны ни в документы, ни в скрипты, ни в хронику чата — вместо значений стоят плейсхолдеры и ссылка на приватный репозиторий `meridian-secrets` (правило `AI-INSTRUCTIONS.md` раздел 5 и `AI-ADD-DATA-Cloud-INSTRUCTIONS.md` раздел 7а).

---

## 1. Статус папки: не домен-конвейер

По `AI-INSTRUCTIONS.md` раздел 7 и `AI-ADD-DATA-Cloud-INSTRUCTIONS.md` раздел 2а новая папка становится доментом только с полным служебным набором (`START-HERE.md`, `AI-README.md`, `INDEX.md`, файл фактов, `00_Meta/` с `SCHEMA.md`, `TAGS.md`, `registry.csv`, `CHANGELOG.md`, `CONFLICTS.md`, `TEMPLATES/`, `00_Inbox/`). Этот набор не создавался, поэтому:

- `document_id` присвоены предварительно (префикс `ZABBIX-`), реестра домена нет;
- теги взяты из `Monitoring/00_Meta/TAGS.md` — формально нарушено правило «теги одного домена в другом не используются», зафиксировано здесь открыто;
- документы отсутствуют в `registry.csv`, поэтому поиск через реестр домена их не найдёт — навигация только через этот файл;
- сырой чат лежит в `00_Inbox/` с пометкой `NEEDS HUMAN VERIFICATION` (раздел 3а).

Перевод папки в конвейер — отдельное решение администратора.

---

## 2. Состав папки

| Файл | Назначение |
|---|---|
| `README.md` | этот файл: статус, состав, краткая схема |
| `Настройка-MSSQL-мониторинга-WMSDB.md` | что именно сделано: архитектура, узел, шаблон, 21 макрос, триггеры, приглушение, инцидент с потерей макросов |
| `Результаты-проверки-WMSDB-2026-12-18.md` | снимок состояния баз данных и рисков, полученный только чтением |
| `Открытые-вопросы-и-пропуски-WMSDB.md` | что не сделано, что нужно решить администратору, что пропустили |
| `00_Inbox/Chat-2026-12-18-настройка-MSSQL-мониторинга-WMSDB.md` | хроника этого чата (без секретов), сырой материал |
| `scripts/` | рабочие скрипты с плейсхолдерами вместо паролей + `scripts/README.md` |

Связанные документы других доменов (не дублируются здесь): `Monitoring/AI-environment_facts-meridian-monitoring.md` (серверы `wmsDB`, `wmsDB-TEST`, строки про Zabbix), `Monitoring/02_Exporters/Установка windows_exporter на wmsDB.md`, `Monitoring/03_MSSQL/` (LV_MERIDIAN, MRDN_Exchange), `wmsBD/Конфигурация сервера.md`.

---

## 3. Краткая схема (VERIFIED, 2026-12-18)

```text
wmsDB (Windows Server 2022, ВМ Hyper-V, домен BRIG)
  192.168.12.153
  ├─ MSSQLSERVER: 8 баз, из них 4 пользовательских
  │    LV_MERIDIAN, MRDN_Exchange, WMS_WEB, ConnectDB
  ├─ zabbix agent2 7.0.27 (служба, порт 10050)
  │    шаблон «Windows by Zabbix agent»: 131 элемент, 0 ошибок
  │    + 2 собственных UserParameter lvmeridian.backup.*
  └─ SQL Server Agent: службы нет (по файлу фактов Monitoring)

wmswifi = 192.168.12.154 (Ubuntu, ВМ Hyper-V)
  ├─ zabbix-server 7.0.27 (zabbix-server-pgsql) + PostgreSQL
  ├─ фронтенд PHP на Apache, порт 8090
  ├─ zabbix-agent2 7.0.27, Server=127.0.0.1, порт 10050
  └─ zabbix-agent2-plugin-mssql 1:7.0.32-2+ubuntu24.04
       конфиг /etc/zabbix/zabbix_agent2.d/plugins.d/mssql.conf:
       Plugins.MSSQL.System.Path=/usr/sbin/zabbix-agent2-plugin/zabbix-agent2-plugin-mssql

Узел Zabbix «WMSDB-MSSQL» (hostid 10703, группа Databases, groupid 20)
  интерфейс 127.0.0.1:10050  ->  агент на этом же сервере
  шаблон «MSSQL by Zabbix agent 2» (templateid 10609)
  182 элемента, 62 триггера, 21 макрос узла
  плагин подключается к sqlserver://192.168.12.153:1433 под учётной записью MSSQL
```

Итог: MSSQL опрашивается **не с wmsDB**, а плагином на сервере Zabbix по TCP 1433. Агент на wmsDB при этом остаётся и закрывает «железо» (диски C:/D:, службы, ОЗУ, ЦП, сеть).

---

## 4. Как проверить состояние (только чтение, `[R]`)

```bash
# узлы, элементы, ошибки, макросы, активные триггеры
python3 scripts/zbx_report.py

# значения ключевых элементов MSSQL и свежая история
python3 scripts/zbx_items_probe.py

# состояние баз, модели восстановления, бэкапы, % лога (нужен MSSQL)
python3 scripts/mssql_report.py
```

Пароли скрипты берут из плейсхолдеров `__MSSQL_MONITOR_PWD__`, `__WMSDB_SSH_PWD__`, `__ZABBIX_API_PWD__` — порядок подстановки описан в `scripts/README.md`.

---

## 5. Журнал изменений папки

| Дата | Что сделано | Кем |
|---|---|---|
| 2026-12-18 | создана папка `zabbix/`, добавлены 3 документа, хроника чата в `00_Inbox/`, 7 скриптов с вырезанными секретами; запись о конфликте в `Monitoring/00_Meta/CONFLICTS.md` | Qoder (ИИ-агент) по запросу cladkyimaffin-hue |