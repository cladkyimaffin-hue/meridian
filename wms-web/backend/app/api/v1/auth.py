"""POST /api/auth/login. Сессии (cookie/токен) пока нет — решение не принято
(docs/DECISIONS.md), эндпоинт только проверяет логин/пароль и возвращает
usr_ID. Складской комплекс и права на формы здесь не проверяются."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.core.config import load_password_crypto_settings, load_settings
from app.core.db import connect
from app.schemas.auth import LoginRequest, LoginResponse
from app.services.auth_service import AuthError, authenticate

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=LoginResponse)
def login(body: LoginRequest) -> LoginResponse:
    try:
        crypto = load_password_crypto_settings()
        conn = connect(load_settings())
    except RuntimeError:
        # не настроено окружение — деталей наружу не отдаём
        raise HTTPException(status_code=503, detail="сервис входа недоступен")
    try:
        user = authenticate(conn, body.login, body.password, crypto)
    except AuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    finally:
        conn.close()
    return LoginResponse(usr_id=user.usr_id, usr_login=user.usr_login)
