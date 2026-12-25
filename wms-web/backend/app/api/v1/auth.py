"""GET /api/auth/login-options, POST /api/auth/login, POST /api/auth/logout.

Сессия — серверная (dbo.Sessions в WMS_WEB, решение 2026-12-14): вход
создаёт строку и отдаёт её id браузеру через HttpOnly cookie; logout или
истечение срока делают сессию недействительной. С 2026-12-25 в строке
сессии лежат выбранные на входе язык и складской комплекс.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response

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
from app.deps import SESSION_COOKIE_NAME, get_current_session
from app.repositories.sessions_repo import create_session, delete_session
from app.repositories.users_repo import (
    get_login_context,
    get_user_login,
    list_languages,
    list_logistic_sites,
)
from app.schemas.auth import (
    LoginOption,
    LoginOptionsResponse,
    LoginRequest,
    LoginResponse,
)
from app.services.auth_service import AuthError, authenticate, resolve_login_choice

router = APIRouter(tags=["auth"])


@router.get("/auth/login-options", response_model=LoginOptionsResponse)
def login_options(login: str = Query(..., max_length=20)) -> LoginOptionsResponse:
    """Списки «Язык» и «Складской комплекс» для введённого логина.

    Пароль не нужен: показываем только подписи языков и комплексов. Для
    незнакомого логина ответ пустой и без ошибки, чтобы форма не подсказывала,
    какие логины существуют.
    """
    try:
        conn = connect(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис входа недоступен")
    try:
        context = get_login_context(conn, login)
        if context is None:
            return LoginOptionsResponse(languages=[], sites=[])
        languages = [LoginOption(id=row[0], name=row[1]) for row in list_languages(conn)]
        sites = [
            LoginOption(id=row[0], name=row[1], code=row[2])
            for row in list_logistic_sites(conn, context.usr_id, context.all_sites)
        ]
    finally:
        conn.close()

    language_ids = [item.id for item in languages]
    language_id = (
        context.language_id
        if context.language_id in language_ids
        else (language_ids[0] if language_ids else None)
    )
    site_ids = [item.id for item in sites]
    logistic_site_id = (
        context.default_site_id
        if context.default_site_id in site_ids
        else (site_ids[0] if site_ids else None)
    )
    return LoginOptionsResponse(
        languages=languages,
        sites=sites,
        language_id=language_id,
        logistic_site_id=logistic_site_id,
    )


@router.post("/auth/login", response_model=LoginResponse)
def login(body: LoginRequest, response: Response) -> LoginResponse:
    try:
        crypto = load_password_crypto_settings()
        conn = connect(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис входа недоступен")
    try:
        user = authenticate(conn, body.login, body.password, crypto)
        language_id, logistic_site_id = resolve_login_choice(
            conn, body.login, body.language_id, body.logistic_site_id
        )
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
            web_conn,
            user.usr_id,
            ttl,
            server_host=server_state.current_host(),
            language_id=language_id,
            logistic_site_id=logistic_site_id,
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
    return LoginResponse(
        usr_id=user.usr_id,
        usr_login=user.usr_login,
        language_id=language_id,
        logistic_site_id=logistic_site_id,
    )


@router.get("/auth/me", response_model=LoginResponse)
def me(session=Depends(get_current_session)) -> LoginResponse:
    """Пользователь текущей сессии — чтобы после перезагрузки не выходить."""
    try:
        conn = connect(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис входа недоступен")
    try:
        login = get_user_login(conn, session.usr_id)
    finally:
        conn.close()
    if not login:
        raise HTTPException(status_code=401, detail="сессия истекла или недействительна")
    return LoginResponse(
        usr_id=session.usr_id,
        usr_login=login,
        language_id=session.language_id,
        logistic_site_id=session.logistic_site_id,
    )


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
