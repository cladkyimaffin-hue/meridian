"""Чтение пользователей LV_Users и их складских комплексов."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LVUser:
    usr_id: int
    usr_login: str
    usr_password: str
    usr_inactive: bool
    usr_person_id: int | None


@dataclass(frozen=True)
class LoginContext:
    """Что форма входа берёт у пользователя: язык и доступные комплексы."""

    usr_id: int
    language_id: int | None
    default_site_id: int | None
    all_sites: bool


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


def get_login_context(conn, login: str) -> LoginContext | None:
    """Язык и комплекс пользователя по логину; None — такого логина нет.

    Пароль здесь не читается: функция нужна форме входа, чтобы заполнить
    «Язык» и «Складской комплекс» до ввода пароля (как клиент вендора).
    """
    row = conn.cursor().execute(
        "SELECT usr_ID, usr_LanguageID, usr_LogisticSiteID, usr_AllLSLED "
        "FROM dbo.LV_Users WHERE usr_Login = ?",
        login,
    ).fetchone()
    if row is None:
        return None
    usr_id, language_id, site_id, all_sites = row
    return LoginContext(
        usr_id=usr_id,
        language_id=language_id,
        default_site_id=site_id,
        all_sites=bool(all_sites),
    )


def list_languages(conn) -> list[tuple[int, str]]:
    """Языки интерфейса из LV_Languages: (lan_ID, подпись).

    Язык по умолчанию базы (`lan_DefaultLed = 1`) идёт первым: он же
    подставляется, если у пользователя `usr_LanguageID` пуст.
    """
    rows = conn.cursor().execute(
        "SELECT lan_ID, lan_Description FROM dbo.LV_Languages "
        "WHERE lan_ActiveLED = 1 ORDER BY lan_DefaultLed DESC, lan_ID"
    ).fetchall()
    return [(row[0], (row[1] or "").strip()) for row in rows]


def list_logistic_sites(conn, usr_id: int, all_sites: bool) -> list[tuple[int, str, str]]:
    """Складские комплексы, доступные пользователю: (los_ID, описание, код).

    `usr_AllLSLED = 1` — все комплексы базы (COM_LogisticSite), иначе только
    связанные с пользователем строки COM_LSUserAccess.
    """
    if all_sites:
        sql = (
            "SELECT ls.los_ID, ls.los_Description, ls.los_Code "
            "FROM dbo.COM_LogisticSite ls ORDER BY ls.los_ID"
        )
        params: list = []
    else:
        sql = (
            "SELECT ls.los_ID, ls.los_Description, ls.los_Code "
            "FROM dbo.COM_LogisticSite ls "
            "JOIN dbo.COM_LSUserAccess a "
            "  ON a.lua_LogisticSiteID = ls.los_ID AND a.lua_UserID = ? "
            "ORDER BY ls.los_ID"
        )
        params = [usr_id]
    rows = conn.cursor().execute(sql, *params).fetchall()
    return [(row[0], (row[1] or "").strip(), row[2] or "") for row in rows]
