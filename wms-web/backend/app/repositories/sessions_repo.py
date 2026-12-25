"""Серверные сессии: dbo.Sessions в WMS_WEB (session_id -> usr_id).

Таблица, не подписанный cookie (решение 2026-12-14, docs/DECISIONS.md):
удаление строки = мгновенный выход пользователя. С 2026-12-22 в строке
хранится ещё и выбранный сервер (server_host), чтобы выбор переживал
перезапуск backend. С 2026-12-25 — выбранные на входе язык (language_id)
и складской комплекс (logistic_site_id).
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass(frozen=True)
class Session:
    usr_id: int
    server_host: str | None
    language_id: int | None
    logistic_site_id: int | None


def create_session(
    conn,
    usr_id: int,
    ttl_seconds: int,
    server_host: str | None = None,
    language_id: int | None = None,
    logistic_site_id: int | None = None,
) -> str:
    session_id = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
    conn.cursor().execute(
        "INSERT INTO dbo.Sessions (session_id, usr_id, expires_at, server_host,"
        " language_id, logistic_site_id) VALUES (?, ?, ?, ?, ?, ?)",
        session_id,
        usr_id,
        expires_at,
        server_host,
        language_id,
        logistic_site_id,
    )
    return session_id


def get_session(conn, session_id: str) -> Session | None:
    """Сессия из cookie или None."""
    row = conn.cursor().execute(
        "SELECT usr_id, server_host, language_id, logistic_site_id FROM dbo.Sessions"
        " WHERE session_id = ? AND expires_at > SYSUTCDATETIME()",
        session_id,
    ).fetchone()
    if not row:
        return None
    return Session(
        usr_id=row[0],
        server_host=row[1],
        language_id=row[2],
        logistic_site_id=row[3],
    )


def get_usr_id(conn, session_id: str) -> int | None:
    session = get_session(conn, session_id)
    return session.usr_id if session else None


def delete_session(conn, session_id: str) -> None:
    conn.cursor().execute("DELETE FROM dbo.Sessions WHERE session_id = ?", session_id)


def delete_expired_sessions(conn) -> int:
    """Удаляет истёкшие строки сессии, возвращает число удалённых.

    Запуск: ``python -m app.tools.cleanup_sessions`` (в контейнере — см.
    docs/COMMANDS.md). Активные сессии не трогает.
    """
    cursor = conn.cursor()
    cursor.execute("DELETE FROM dbo.Sessions WHERE expires_at <= SYSUTCDATETIME()")
    return cursor.rowcount
