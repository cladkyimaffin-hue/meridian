"""Настройки только из переменных окружения. Значений по умолчанию для логина и пароля нет.

Настоящие значения лежат вне репозитория (см. .env.example).
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    mssql_host: str
    mssql_port: int
    mssql_user: str
    mssql_password: str
    mssql_db: str
    mssql_trust_cert: bool
    query_timeout: int


def _need(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Не задана переменная окружения {name}")
    return value


def load_settings() -> Settings:
    return Settings(
        mssql_host=_need("MSSQL_HOST"),
        mssql_port=int(os.environ.get("MSSQL_PORT", "1433")),
        mssql_user=_need("MSSQL_USER"),
        mssql_password=_need("MSSQL_PASSWORD"),
        mssql_db=_need("MSSQL_DB"),
        mssql_trust_cert=os.environ.get("MSSQL_TRUST_CERT", "yes").lower() in ("yes", "true", "1"),
        query_timeout=int(os.environ.get("QUERY_TIMEOUT", "60")),
    )
