"""Зависимость FastAPI: текущая сессия из cookie.

Заодно восстанавливает выбранный сервер: он лежит в строке сессии, поэтому
после перезапуска backend запрос пользователя снова возвращает его сервер.
С 2026-12-25 сессия отдаёт ещё язык и складской комплекс, выбранные на входе.
"""
from __future__ import annotations

from fastapi import HTTPException, Request

from app.core import server_state
from app.core.config import load_wms_web_db_settings
from app.core.db_wms_web import connect_wms_web
from app.repositories.sessions_repo import Session, get_session

SESSION_COOKIE_NAME = "wms_session"


def get_current_session(request: Request) -> Session:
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
    server_state.set_current_host(session.server_host)
    return session


def get_current_usr_id(request: Request) -> int:
    return get_current_session(request).usr_id
