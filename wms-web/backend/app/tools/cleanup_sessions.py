"""Очистка истёкших строк WMS_WEB.dbo.Sessions.

Запуск (контейнер backend, см. docs/COMMANDS.md):

    docker exec wms-web-backend python -m app.tools.cleanup_sessions
"""
from __future__ import annotations

from app.core.config import load_wms_web_db_settings
from app.core.db_wms_web import connect_wms_web
from app.repositories.sessions_repo import delete_expired_sessions


def main() -> int:
    conn = connect_wms_web(load_wms_web_db_settings())
    try:
        deleted = delete_expired_sessions(conn)
    finally:
        conn.close()
    print(f"Удалено истёкших сессий: {deleted}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
