"""Выбор сервера LV_MERIDIAN в окне «Подключиться к серверу».

Список серверов задаётся окружением: MSSQL_HOST (основной, он же текущий
после запуска) и MSSQL_ALT_HOST (второй сервер). Учётные данные и имя базы
общие. Выбранный сервер хранится в строке сессии (WMS_WEB.dbo.Sessions) и при
каждом запросе восстанавливается из неё в память процесса (см. app.deps).
"""
from __future__ import annotations

import os
import threading
from dataclasses import dataclass, replace

from app.core.config import Settings, load_settings

DEFAULT_OPTION_ID = "default"
ALT_OPTION_ID = "alt"


class ServerNotFoundError(LookupError):
    """Сервера с таким id нет среди заданных окружением."""


class ServerConnectionError(RuntimeError):
    """Подключиться к выбранному серверу не удалось."""


@dataclass(frozen=True)
class ServerOption:
    id: str
    label: str
    host: str


@dataclass(frozen=True)
class ServerState:
    current: ServerOption
    options: tuple[ServerOption, ...]
    database: str
    login: str


_lock = threading.Lock()
_current_host: str | None = None


def _options_from_env() -> tuple[ServerOption, ...]:
    default_host = (os.environ.get("MSSQL_HOST") or "").strip()
    default_label = (os.environ.get("MSSQL_SERVER_LABEL") or "").strip() or "Сервер по умолчанию"
    options: list[ServerOption] = []
    if default_host:
        options.append(ServerOption(id=DEFAULT_OPTION_ID, label=default_label, host=default_host))
    alt_host = (os.environ.get("MSSQL_ALT_HOST") or "").strip()
    if alt_host and alt_host != default_host:
        alt_label = (os.environ.get("MSSQL_ALT_LABEL") or "").strip() or "Другой сервер"
        options.append(ServerOption(id=ALT_OPTION_ID, label=alt_label, host=alt_host))
    return tuple(options)


def _current_option(options: tuple[ServerOption, ...]) -> ServerOption:
    if _current_host:
        for option in options:
            if option.host == _current_host:
                return option
    return options[0]


def current_host() -> str | None:
    """Адрес выбранного сервера; None — сервер по умолчанию."""
    with _lock:
        return _current_host


def set_current_host(host: str | None) -> None:
    """Восстанавливает выбор сервера из сессии.

    Неизвестный адрес (нет в окружении) и адрес по умолчанию дают None.
    """
    global _current_host
    default_host = (os.environ.get("MSSQL_HOST") or "").strip()
    known = any(option.host == host for option in _options_from_env())
    if not host or host == default_host or not known:
        with _lock:
            _current_host = None
        return
    with _lock:
        _current_host = host


def current_settings() -> Settings:
    """Настройки подключения к LV_MERIDIAN с учётом выбранного сервера."""
    settings = load_settings()
    with _lock:
        host = _current_host
    if host and host != settings.mssql_host:
        return replace(settings, mssql_host=host)
    return settings


def get_state() -> ServerState:
    settings = load_settings()
    options = _options_from_env()
    current = _current_option(options)
    return ServerState(
        current=current,
        options=options,
        database=settings.mssql_db,
        login=settings.mssql_user,
    )


def connect_server(option_id: str) -> ServerState:
    """Проверяет подключение к выбранному серверу и делает его текущим."""
    global _current_host
    options = _options_from_env()
    option = next((item for item in options if item.id == option_id), None)
    if option is None:
        raise ServerNotFoundError(option_id)
    settings = replace(load_settings(), mssql_host=option.host)
    from app.core.db import connect

    try:
        conn = connect(settings)
        try:
            conn.cursor().execute("SELECT 1").fetchone()
        finally:
            conn.close()
    except Exception as exc:
        raise ServerConnectionError("connect failed") from exc
    with _lock:
        _current_host = None if option.host == load_settings().mssql_host else option.host
    return get_state()


def reset_current_host() -> None:
    """Сброс выбора (для тестов)."""
    global _current_host
    with _lock:
        _current_host = None
