"""POST /api/auth/login, POST /api/auth/logout.

Сессия — серверная (dbo.Sessions в WMS_WEB, решение 2026-12-14): вход
создаёт строку и отдаёт её id браузеру через HttpOnly cookie; logout или
истечение срока делают сессию недействительной."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.core.config import (
    load_password_crypto_settings,
    load_wms_web_db_settings,
    session_cookie_secure,
    session_ttl_seconds,
)
from app.core.db import connect
from app.core import server_state
from app.core.server_state import current_settings
from app.core.db_wms_web import connect_wms_web
from app.deps import SESSION_COOKIE_NAME, get_current_usr_id
from app.repositories.sessions_repo import create_session, delete_session
from app.repositories.users_repo import get_user_login
from app.schemas.auth import LoginRequest, LoginResponse
from app.services.auth_service import AuthError, authenticate

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=LoginResponse)
def login(body: LoginRequest, response: Response) -> LoginResponse:
    try:
        crypto = load_password_crypto_settings()
        conn = connect(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис входа недоступен")
    try:
        user = authenticate(conn, body.login, body.password, crypto)
    except AuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    finally:
        conn.close()

    try:
        web_conn = connect_wms_web(load_wms_web_db_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис входа недоступен")
    try:
        ttl = session_ttl_seconds()
        # Выбранный сервер пишем в сессию: после перезапуска backend он
        # восстановится (app.deps) вместе с входом.
        session_id = create_session(
            web_conn, user.usr_id, ttl, server_host=server_state.current_host()
        )
    finally:
        web_conn.close()

    response.set_cookie(
        SESSION_COOKIE_NAME,
        session_id,
        max_age=ttl,
        httponly=True,
        secure=session_cookie_secure(),
        samesite="lax",
        path="/",
    )
    return LoginResponse(usr_id=user.usr_id, usr_login=user.usr_login)


@router.get("/auth/me", response_model=LoginResponse)
def me(usr_id: int = Depends(get_current_usr_id)) -> LoginResponse:
    """Пользователь текущей сессии — чтобы после перезагрузки не выходить."""
    try:
        conn = connect(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис входа недоступен")
    try:
        login = get_user_login(conn, usr_id)
    finally:
        conn.close()
    if not login:
        raise HTTPException(status_code=401, detail="сессия истекла или недействительна")
    return LoginResponse(usr_id=usr_id, usr_login=login)


@router.post("/auth/logout")
def logout(request: Request, response: Response) -> dict:
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    if session_id:
        try:
            web_conn = connect_wms_web(load_wms_web_db_settings())
        except RuntimeError:
            raise HTTPException(status_code=503, detail="сервис недоступен")
        try:
            delete_session(web_conn, session_id)
        finally:
            web_conn.close()
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return {"status": "ok"}
