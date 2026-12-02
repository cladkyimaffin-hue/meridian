#!/usr/bin/env python3
"""Оставляет роли Public (анонимный просмотр) только права просмотра дашбордов. Выполнять ВНУТРИ контейнера:
  docker exec -i superset python - < trim_public_role.py
Идемпотентно. После `superset init` с PUBLIC_ROLE_LIKE права могут вернуться: в конфиге стоит PUBLIC_ROLE_LIKE = None."""
import re
from superset.app import create_app

app = create_app()
REMOVE_VIEWS = {"Explore", "ExploreFormDataRestApi", "ExplorePermalinkRestApi", "Database", "Datasource", "SavedQuery", "RowLevelSecurity",
                "CssTemplate", "Tag", "TagView", "UserRegistrationsRestAPI", "ResetMyPasswordView", "SwaggerView", "OpenApi", "user", "Log"}
REMOVE_PAIRS = {("Chart", "export"), ("Chart", "tag"), ("Chart", "write"), ("CurrentUserRestApi", "write"),
                ("Dashboard", "cache_dashboard_screenshot"), ("Dashboard", "delete_embedded"), ("Dashboard", "export"), ("Dashboard", "export_as_example"),
                ("Dashboard", "put_chart_customizations"), ("Dashboard", "tag"), ("Dashboard", "write"), ("Dashboard", "view_query"), ("Dashboard", "get_embedded"),
                ("DashboardPermalinkRestApi", "write"), ("SQLLab", "export_streaming_csv"), ("Theme", "export"), ("Theme", "write"),
                ("Superset", "explore"), ("Superset", "explore_json"), ("Superset", "share_chart"), ("Superset", "share_dashboard"),
                ("Superset", "file_handler"), ("Superset", "fetch_datasource_metadata"), ("Superset", "slice"),
                ("Dashboard", "drill"), ("Dataset", "get_drill_info")}   # «Перейти к детализации» — технический вывод строк набора, обычному пользователю не нужен
# Выдаётся обычному пользователю: выгрузка таблиц в Excel/CSV из меню «Сохранить» (2026-12-01, требование заказчика).
# Это единственное право, которое нужно и интерфейсу (подменю «Сохранить»), и серверу (/api/v1/chart/data с result_format xlsx/csv).
# Остальные адреса, где Superset проверяет can_csv (/superset/csv, /superset/explore_json), для анонима закрыты белым списком PORTAL_ALLOW.
ADD_PAIRS = (("can_csv", "Superset"),)

with app.app_context():
    from superset import db
    role = app.appbuilder.sm.find_role("Public")
    drop = [pv for pv in list(role.permissions)
            if pv.permission.name == "menu_access" or pv.view_menu.name in REMOVE_VIEWS
            or (pv.view_menu.name, pv.permission.name.replace("can_", "")) in REMOVE_PAIRS]
    for pv in drop: role.permissions.remove(pv)
    db.session.merge(role); db.session.commit()
    added = []
    for perm, view in ADD_PAIRS:
        pv = app.appbuilder.sm.find_permission_view_menu(perm, view)
        assert pv, f"право {view}.{perm} не найдено"
        if pv not in role.permissions: role.permissions.append(pv); added.append(f"{view}.{perm}")
    db.session.merge(role); db.session.commit()
    print("выдано Public:", added or "уже было")
    print("удалено прав у Public:", len(drop), "| осталось:", len(app.appbuilder.sm.find_role("Public").permissions))
