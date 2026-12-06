"""Настройки Superset (пробная установка). Секреты берутся из переменных окружения (файл вне репозитория)."""
import os
import re

SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]
SQLALCHEMY_DATABASE_URI = "postgresql+psycopg2://superset:%s@superset-db:5432/superset" % os.environ["SUPERSET_DB_PASS"]

# Кэш на общем томе (superset_home): воркеров два, а SimpleCache у каждого свой — из-за этого
# состояние фильтров «терялось» между воркерами и через 5 минут. Файловый кэш общий и переживает перезапуск.
def _fs(sub, timeout):
    return {"CACHE_TYPE": "FileSystemCache", "CACHE_DIR": "/app/superset_home/cache/" + sub,
            "CACHE_DEFAULT_TIMEOUT": timeout, "CACHE_THRESHOLD": 3000}

CACHE_CONFIG = _fs("meta", 300)
DATA_CACHE_CONFIG = _fs("data", 300)                  # данные графиков: 5 минут
FILTER_STATE_CACHE_CONFIG = _fs("filter", 86400)      # состояние фильтров: сутки
EXPLORE_FORM_DATA_CACHE_CONFIG = _fs("explore", 86400)

# Просмотр без пароля: аноним получает роль Public с правами Gamma (потом ограничиваем до нужных наборов данных)
AUTH_ROLE_PUBLIC = "Public"
PUBLIC_ROLE_LIKE = None  # права роли Public заданы вручную (только просмотр), не копировать из Gamma

# Свобода оформления: разрешаем HTML со стилями в Markdown-блоках дашбордов (создаёт только администратор)
HTML_SANITIZATION = False

BABEL_DEFAULT_LOCALE = "ru"
LANGUAGES = {"ru": {"flag": "ru", "name": "Русский"}, "en": {"flag": "us", "name": "English"}}
ROW_LIMIT = 100_000_000  # без потолка: страничные таблицы сами берут по 10-200 строк, потолок резал бы и счётчик «всего строк»
SQL_MAX_ROW = 100_000_000
SQLLAB_TIMEOUT = 90
SUPERSET_WEBSERVER_TIMEOUT = 120

# Права на уровне дашборда: роль Public видит данные только тех дашбордов, где она указана
# Шаблоны Jinja в SQL наборов данных (периоды, фильтры)
FEATURE_FLAGS = {"DASHBOARD_RBAC": True, "ENABLE_TEMPLATE_PROCESSING": True}

# --- Режим «портал»: из отчётов нельзя уйти никуда, кроме главной ----------
# Аноним (роль Public) получает доступ только к страницам дашбордов и к тем
# вызовам API, без которых диаграммы не рисуются. Всё остальное — редакторы,
# списки, SQL Lab, API управления — закрыто на уровне приложения, поэтому
# обойти это через другой порт или прямой запрос нельзя.
#
# Список задан регулярными выражениями: префикс «/api/v1/dashboard/» закрывал
# бы и список дашбордов, а «/api/v1/chart/» — список диаграмм. Поэтому для
# каждого адреса описано ровно то, что нужно странице отчёта.
PORTAL_MODE = os.environ.get("SUPERSET_PORTAL_MODE", "1") != "0"
PORTAL_HOME = "/superset/dashboard/home/?standalone=2"
PORTAL_ALLOW = (
    # страница отчёта
    r"^/superset/dashboard/[^/]+/?$",
    # метаданные дашборда и его состав (чем нарисован отчёт).
    # /colors — запись палитры подписей. Без неё фронтенд Superset при открытии
    # отчёта сам пытается сохранить цвета, получает 403 и оставляет таблицы без
    # цветных полос на числах. Адрес открывает только запись цветов одного
    # дашборда: id или slug стоит в пути, редакторов и данных за ним нет.
    r"^/api/v1/dashboard/[^/]+$",
    r"^/api/v1/dashboard/[^/]+/colors$",
    r"^/api/v1/dashboard/[^/]+/(charts|datasets)$",
    # данные диаграмм (в том числе cross-filter)
    r"^/api/v1/chart/data",
    r"^/api/v1/chart/[0-9]+/data/?$",
    r"^/api/v1/chart/[0-9]+$",
    # пересчёт слов вроде «Последний квартал» в даты: окно фильтра «Период» спрашивает его при открытии, без него кнопка «Применить» неактивна
    # (красная надпись «В режиме просмотра доступны только отчёты портала»). Данных склада не отдаёт, только границы интервала. 2026-12-05
    r"^/api/v1/time_range/?$",
    # описания наборов не открываем: странице отчёта хватает
    # /api/v1/dashboard/<slug>/datasets (см. выше), а в /api/v1/dataset/<id>
    # лежит SQL витрины — анониму он не нужен
    # кто я и меню (фронтенд запрашивает при загрузке; у Public меню пустое)
    r"^/api/v1/me/?$",
    r"^/api/v1/menu/?$",
    # токены для POST-запросов данных
    r"^/api/v1/security/(csrf_token|guest_token|login|refresh)/?$",
    # телеметрия фронтенда и переводы — не данные
    r"^/superset/log/?",
    r"^/superset/language_pack/",
    # вход администратора (нужен, чтобы владелец мог собирать отчёты)
    r"^/login/?$",
    r"^/logout/?$",
    # статика интерфейса
    r"^/static/",
    # проверки живости
    r"^/health",
    r"^/_health",
)
# корень и «приветствие» ведут прямо на портал (без промежуточного редиректа)
PORTAL_LANDING = ("/", "/superset/welcome/", "/superset/welcome")


def _portal_allowed(path: str) -> bool:
    return any(re.match(p, path) for p in PORTAL_ALLOW)


def FLASK_APP_MUTATOR(app):  # noqa: N802 — имя задано конфигом Superset
    """Ограничивает анонимного пользователя страницами дашбордов.

    Проверка стоит на `before_request`, поэтому действует на любые адреса,
    включая прямые вызовы API. Вошедший пользователь (администратор) не
    затрагивается: сборка дашбордов и отладка работают как раньше.
    """
    # Языковой пакет Superset отдаётся с Cache-Control: max-age=31536000 (год) по неизменному адресу, поэтому браузеры не видели правок
    # перевода (build_translations.py): «Search by:» и «50 records…» оставались английскими. «no-cache» = проверять по ETag при каждом открытии.
    from flask import request as _req

    @app.after_request
    def _language_pack_revalidate(resp):
        if _req.path.startswith("/superset/language_pack/"):
            resp.headers["Cache-Control"] = "no-cache"
            resp.headers.pop("Expires", None)
        return resp

    if not PORTAL_MODE:
        return

    from flask import jsonify, redirect, request
    from flask_login import current_user

    @app.before_request
    def _limit_anonymous():
        # вошедший пользователь (администратор) ходит везде
        if current_user and current_user.is_authenticated:
            return None

        path = request.path or "/"
        # Интерфейс Superset 6 при показе дашборда с именованными цветами рядов пытается сохранить карту цветов (PUT /api/v1/dashboard/<id>/colors).
        # У анонима права записи нет: API отвечает 401, а интерфейс на любой 401 уводит на /login (на порту 8090 закрыт) — «Страница недоступна
        # в режиме просмотра» (сбой 2026-12-05 после раскраски «Приходов»). Аноним ничего записать не может, поэтому отвечаем «успешно» и не пишем.
        if request.method == "PUT" and re.match(r"^/api/v1/dashboard/[^/]+/colors/?$", path):
            return jsonify({"message": "OK"}), 200
        if _portal_allowed(path):
            return None

        # всё остальное для анонима закрыто: страницы — на портал, API — отказ
        if path.startswith("/api/"):
            return jsonify({
                "message": "В режиме просмотра доступны только отчёты портала.",
                "redirect": PORTAL_HOME,
            }), 403
        return redirect(PORTAL_HOME, code=302)


# Свои цветовые палитры (для зон тахометров и графиков по темам)
EXTRA_CATEGORICAL_COLOR_SCHEMES = [
    {"id": "svetofor", "label": "Светофор (зелёный-жёлтый-красный)", "colors": ["#84BB4C", "#F9CF48", "#ED6E6E"]},
    {"id": "svetofor_rev", "label": "Светофор наоборот (красный-жёлтый-зелёный)", "colors": ["#ED6E6E", "#F9CF48", "#84BB4C"]},
    {"id": "t_ostatki", "label": "Остатки (синий)", "colors": ["#BFD9F5", "#6FB1F0", "#2D6CB5"]},
    {"id": "t_prihody", "label": "Приходы (зелёный)", "colors": ["#C9EACC", "#7CCB80", "#2E8B3E"]},
    {"id": "t_rashod", "label": "Расход (оранжевый)", "colors": ["#FBE0BC", "#F7B05E", "#D9730D"]},
    {"id": "t_zadachi", "label": "Задачи (фиолетовый)", "colors": ["#DCCBF4", "#B08EE3", "#6C3FB0"]},
    {"id": "t_dvizhenie", "label": "Движение (бирюзовый)", "colors": ["#BDEBE7", "#5CCBC2", "#13867F"]},
    {"id": "t_obmen", "label": "Обмен с 1С (красно-розовый)", "colors": ["#F8CDD5", "#EE8497", "#B23A48"]},
]


# Русские даты и числа в диаграммах: подписи осей «Thu 05 / Mon 09» -> «чт 05 / пн 09»; разделитель тысяч — неразрывный пробел, десятичный — запятая.
D3_TIME_FORMAT = {
    "dateTime": "%A, %e %B %Y г. %X", "date": "%d.%m.%Y", "time": "%H:%M:%S", "periods": ["AM", "PM"],
    "days": ["воскресенье", "понедельник", "вторник", "среда", "четверг", "пятница", "суббота"],
    "shortDays": ["вс", "пн", "вт", "ср", "чт", "пт", "сб"],
    "months": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
    "shortMonths": ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"],
}
D3_FORMAT = {"decimal": ",", "thousands": "\u00a0", "grouping": [3], "currency": ["", " ₽"]}
