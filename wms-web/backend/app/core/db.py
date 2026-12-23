"""Подключение к MS SQL через pyodbc.

Чтение — учётная запись constructor_ro (только чтение). Запись в карточку
товара — отдельная учётная запись MSSQL_WRITE_USER: у неё есть INSERT/UPDATE/
DELETE только на таблицы товара, и она работает без autocommit, чтобы карточка
сохранялась одной транзакцией (решение 2026-12-23, docs/DECISIONS.md).
"""
from __future__ import annotations

from app.core.config import Settings


def _esc(value: str) -> str:
    """Значение для строки подключения ODBC: в фигурных скобках, '}' удваивается."""
    return "{" + value.replace("}", "}}") + "}"


def connection_string(s: Settings, *, write: bool = False) -> str:
    trust = "yes" if s.mssql_trust_cert else "no"
    user = s.mssql_write_user if write and s.mssql_write_user else s.mssql_user
    password = (
        s.mssql_write_password
        if write and s.mssql_write_user and s.mssql_write_password
        else s.mssql_password
    )
    return (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={s.mssql_host},{s.mssql_port};"
        f"DATABASE={s.mssql_db};UID={_esc(user)};PWD={_esc(password)};"
        f"Encrypt=yes;TrustServerCertificate={trust};"
    )


def connect(s: Settings):
    import pyodbc  # импорт здесь: модуль не нужен для тестов без БД

    conn = pyodbc.connect(connection_string(s), timeout=10, autocommit=True)
    conn.timeout = s.query_timeout
    return conn


def connect_write(s: Settings):
    """Соединение для записи: своя учётка, без autocommit (одна транзакция)."""
    import pyodbc  # импорт здесь: модуль не нужен для тестов без БД

    if not s.mssql_write_user or not s.mssql_write_password:
        raise RuntimeError("не задана учётная запись для записи (MSSQL_WRITE_USER)")
    conn = pyodbc.connect(
        connection_string(s, write=True), timeout=10, autocommit=False
    )
    conn.timeout = s.query_timeout
    return conn
