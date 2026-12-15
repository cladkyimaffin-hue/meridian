"""Подключение к собственной БД WMS_WEB через pyodbc. Учётка wms_web_app."""
from __future__ import annotations


def _esc(value: str) -> str:
    return "{" + value.replace("}", "}}") + "}"


def _connection_string(host: str, port: int, db: str, user: str, password: str, trust_cert: bool) -> str:
    trust = "yes" if trust_cert else "no"
    return (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={host},{port};"
        f"DATABASE={db};UID={_esc(user)};PWD={_esc(password)};"
        f"Encrypt=yes;TrustServerCertificate={trust};"
    )


def connect_wms_web(s):
    import pyodbc  # импорт здесь: модуль не нужен для тестов без БД

    conn_str = _connection_string(s.host, s.port, s.db, s.user, s.password, s.trust_cert)
    conn = pyodbc.connect(conn_str, timeout=10, autocommit=True)
    return conn
