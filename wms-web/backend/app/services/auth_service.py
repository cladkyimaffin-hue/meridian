"""Бизнес-логика входа: находим пользователя LV_Users, сверяем пароль.

С 2026-12-25 здесь же выбор языка и складского комплекса: форма входа
показывает только то, что разрешено пользователю (`V_LSUserAccess` /
`COM_LSUserAccess`, `usr_AllLSLED`), а сервер проверяет выбор повторно.
"""
from __future__ import annotations

from app.core.config import PasswordCryptoSettings
from app.core.security import verify_lv_password
from app.repositories.users_repo import (
    LVUser,
    get_login_context,
    get_user_by_login,
    list_languages,
    list_logistic_sites,
)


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


def resolve_login_choice(
    conn,
    login: str,
    language_id: int | None,
    logistic_site_id: int | None,
) -> tuple[int | None, int | None]:
    """Проверить выбор формы входа и вернуть (language_id, logistic_site_id).

    Неизвестный или недоступный вариант заменяется значением пользователя
    из `LV_Users` (`usr_LanguageID`, `usr_LogisticSiteID`), а если и его нет —
    первым доступным. Браузеру не доверяем: список комплексов берётся из базы.
    """
    context = get_login_context(conn, login)
    if context is None:
        raise AuthError("неверный логин или пароль")

    languages = [row[0] for row in list_languages(conn)]
    if language_id not in languages:
        if context.language_id in languages:
            language_id = context.language_id
        else:
            language_id = languages[0] if languages else None

    sites = [row[0] for row in list_logistic_sites(conn, context.usr_id, context.all_sites)]
    if logistic_site_id not in sites:
        if context.default_site_id in sites:
            logistic_site_id = context.default_site_id
        else:
            logistic_site_id = sites[0] if sites else None
    return language_id, logistic_site_id
