"""Подключение к MS SQL через pyodbc. Учётная запись приложения: только чтение."""
from __future__ import annotations

from app.core.config import Settings


def _esc(value: str) -> str:
    """Значение для строки подключения ODBC: в фигурных скобках, '}' удваивается."""
    return "{" + value.replace("}", "}}") + "}"


def connection_string(s: Settings) -> str:
    trust = "yes" if s.mssql_trust_cert else "no"
    return (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={s.mssql_host},{s.mssql_port};"
        f"DATABASE={s.mssql_db};UID={_esc(s.mssql_user)};PWD={_esc(s.mssql_password)};"
        f"Encrypt=yes;TrustServerCertificate={trust};"
    )


def connect(s: Settings):
    import pyodbc  # импорт здесь: модуль не нужен для тестов без БД

    conn = pyodbc.connect(connection_string(s), timeout=10, autocommit=True)
    conn.timeout = s.query_timeout
    return conn
