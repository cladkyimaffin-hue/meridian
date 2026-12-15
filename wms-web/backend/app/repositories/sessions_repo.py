"""Серверные сессии: dbo.Sessions в WMS_WEB (session_id -> usr_id).

Таблица, не подписанный cookie (решение 2026-12-14, docs/DECISIONS.md):
удаление строки = мгновенный выход пользователя."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone


def create_session(conn, usr_id: int, ttl_seconds: int) -> str:
    session_id = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
    conn.cursor().execute(
        "INSERT INTO dbo.Sessions (session_id, usr_id, expires_at) VALUES (?, ?, ?)",
        session_id,
        usr_id,
        expires_at,
    )
    return session_id


def get_usr_id(conn, session_id: str) -> int | None:
    row = conn.cursor().execute(
        "SELECT usr_id FROM dbo.Sessions WHERE session_id = ? AND expires_at > SYSUTCDATETIME()",
        session_id,
    ).fetchone()
    return row[0] if row else None


def delete_session(conn, session_id: str) -> None:
    conn.cursor().execute("DELETE FROM dbo.Sessions WHERE session_id = ?", session_id)
