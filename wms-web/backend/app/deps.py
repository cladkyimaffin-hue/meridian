"""Зависимость FastAPI: текущий usr_id из серверной сессии (cookie).

Заодно восстанавливает выбранный сервер: он лежит в строке сессии, поэтому
после перезапуска backend запрос пользователя снова возвращает его сервер.
"""
from __future__ import annotations

from fastapi import HTTPException, Request

from app.core import server_state
from app.core.config import load_wms_web_db_settings
from app.core.db_wms_web import connect_wms_web
from app.repositories.sessions_repo import get_session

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
        session = get_session(conn, session_id)
    finally:
        conn.close()
    if session is None:
        raise HTTPException(status_code=401, detail="сессия истекла или недействительна")
    usr_id, server_host = session
    server_state.set_current_host(server_host)
    return usr_id
