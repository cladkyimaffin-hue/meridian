"""Серверные сессии: dbo.Sessions в WMS_WEB (session_id -> usr_id).

Таблица, не подписанный cookie (решение 2026-12-14, docs/DECISIONS.md):
удаление строки = мгновенный выход пользователя. С 2026-12-22 в строке
хранится ещё и выбранный сервер (server_host), чтобы выбор переживал
перезапуск backend.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone


def create_session(conn, usr_id: int, ttl_seconds: int, server_host: str | None = None) -> str:
    session_id = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
    conn.cursor().execute(
        "INSERT INTO dbo.Sessions (session_id, usr_id, expires_at, server_host) VALUES (?, ?, ?, ?)",
        session_id,
        usr_id,
        expires_at,
        server_host,
    )
    return session_id


def get_session(conn, session_id: str) -> tuple[int, str | None] | None:
    """Сессия из cookie: (usr_id, server_host) или None."""
    row = conn.cursor().execute(
        "SELECT usr_id, server_host FROM dbo.Sessions"
        " WHERE session_id = ? AND expires_at > SYSUTCDATETIME()",
        session_id,
    ).fetchone()
    if not row:
        return None
    return row[0], row[1]


def get_usr_id(conn, session_id: str) -> int | None:
    session = get_session(conn, session_id)
    return session[0] if session else None


def delete_session(conn, session_id: str) -> None:
    conn.cursor().execute("DELETE FROM dbo.Sessions WHERE session_id = ?", session_id)
