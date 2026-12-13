"""Бизнес-логика входа: находим пользователя LV_Users, сверяем пароль.

Права на формы и складские комплексы здесь не проверяются — это отдельный
шаг (см. docs/modules/00-auth.md, «Права после входа»), ещё не реализован.
"""
from __future__ import annotations

from app.core.config import PasswordCryptoSettings
from app.core.security import verify_lv_password
from app.repositories.users_repo import LVUser, get_user_by_login


class AuthError(Exception):
    """Неверный логин, пароль или отключённый пользователь.

    Намеренно один класс ошибки на все три случая: наружу всегда
    уходит одно и то же сообщение, чтобы не подсказывать, что именно неверно.
    """


def authenticate(conn, login: str, password: str, crypto: PasswordCryptoSettings) -> LVUser:
    user = get_user_by_login(conn, login)
    if user is None:
        raise AuthError("неверный логин или пароль")
    if user.usr_inactive:
        raise AuthError("неверный логин или пароль")
    if not verify_lv_password(password, user.usr_password, crypto.key, crypto.iv):
        raise AuthError("неверный логин или пароль")
    return user
