"""Зависимость FastAPI: текущий usr_id из серверной сессии (cookie)."""
from __future__ import annotations

from fastapi import HTTPException, Request

from app.core.config import load_wms_web_db_settings
from app.core.db_wms_web import connect_wms_web
from app.repositories.sessions_repo import get_usr_id

SESSION_COOKIE_NAME = "wms_session"


def get_current_usr_id(request: Request) -> int:
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    if not session_id:
        raise HTTPException(status_code=401, detail="не выполнен вход")
    try:
        conn = connect_wms_web(load_wms_web_db_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        usr_id = get_usr_id(conn, session_id)
    finally:
        conn.close()
    if usr_id is None:
        raise HTTPException(status_code=401, detail="сессия истекла или недействительна"боевая)
    return usr_id
