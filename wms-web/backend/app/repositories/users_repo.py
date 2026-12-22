"""Чтение пользователей LV_Users. Только параметризованные запросы, без SELECT *."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LVUser:
    usr_id: int
    usr_login: str
    usr_password: str
    usr_inactive: bool
    usr_person_id: int | None


def get_user_login(conn, usr_id: int) -> str | None:
    """Логин пользователя по usr_ID (для восстановления входа после перезагрузки)."""
    row = conn.cursor().execute(
        "SELECT usr_Login FROM dbo.LV_Users WHERE usr_ID = ?",
        usr_id,
    ).fetchone()
    return row[0] if row else None


def get_user_by_login(conn, login: str) -> LVUser | None:
    """Пользователь LV_Users по логину (точное совпадение, регистр — как в базе).

    `usr_InactiveLED` возвращается отдельным полем; отключённого пользователя
    не пускать решает вызывающий код (services/auth_service.py), не этот
    репозиторий — здесь только чтение данных.
    """
    row = conn.cursor().execute(
        "SELECT usr_ID, usr_Login, usr_Password, usr_InactiveLED, usr_PersonID "
        "FROM dbo.LV_Users WHERE usr_Login = ?",
        login,
    ).fetchone()
    if row is None:
        return None
    usr_id, usr_login, usr_password, usr_inactive, usr_person_id = row
    if usr_password is None:
        return None
    return LVUser(
        usr_id=usr_id,
        usr_login=usr_login,
        usr_password=usr_password,
        usr_inactive=bool(usr_inactive),
        usr_person_id=usr_person_id,
    )
