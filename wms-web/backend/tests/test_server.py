"""Тесты списка серверов окна «Подключиться к серверу» (без подключения к БД)."""
import pytest

from app.core import server_state


@pytest.fixture(autouse=True)
def _reset():
    server_state.reset_current_host()
    yield
    server_state.reset_current_host()


def _set_env(monkeypatch):
    monkeypatch.setenv("MSSQL_HOST", "10.0.0.1")
    monkeypatch.setenv("MSSQL_ALT_HOST", "10.0.0.2")
    monkeypatch.setenv("MSSQL_SERVER_LABEL", "Основной")
    monkeypatch.setenv("MSSQL_ALT_LABEL", "Сервер 153")
    monkeypatch.setenv("MSSQL_USER", "reader")
    monkeypatch.setenv("MSSQL_PASSWORD", "secret")
    monkeypatch.setenv("MSSQL_DB", "LV_MERIDIAN")


def test_options_from_env(monkeypatch):
    _set_env(monkeypatch)
    state = server_state.get_state()
    assert [item.id for item in state.options] == ["default", "alt"]
    assert state.options[1].label == "Сервер 153"
    assert state.current.id == "default"
    assert state.database == "LV_MERIDIAN"
    assert state.login == "reader"


def test_alt_option_skipped_without_env(monkeypatch):
    _set_env(monkeypatch)
    monkeypatch.delenv("MSSQL_ALT_HOST")
    state = server_state.get_state()
    assert [item.id for item in state.options] == ["default"]


def test_unknown_server_rejected(monkeypatch):
    _set_env(monkeypatch)
    with pytest.raises(server_state.ServerNotFoundError):
        server_state.connect_server("nope")


def test_restore_selected_host_from_session(monkeypatch):
    _set_env(monkeypatch)
    server_state.set_current_host("10.0.0.2")
    assert server_state.current_host() == "10.0.0.2"
    assert server_state.current_settings().mssql_host == "10.0.0.2"


def test_restore_default_host_from_session(monkeypatch):
    _set_env(monkeypatch)
    server_state.set_current_host("10.0.0.2")
    server_state.set_current_host("10.0.0.1")
    assert server_state.current_host() is None
    assert server_state.current_settings().mssql_host == "10.0.0.1"


def test_restore_unknown_host_falls_back(monkeypatch):
    _set_env(monkeypatch)
    server_state.set_current_host("10.0.0.2")
    server_state.set_current_host(None)
    assert server_state.current_host() is None
    server_state.set_current_host("10.9.9.9")
    assert server_state.current_host() is None


def test_current_settings_follows_selected_host(monkeypatch):
    _set_env(monkeypatch)
    # без реального подключения: подменяем проверку соединения
    import app.core.db as db

    class _StubCursor:
        def execute(self, *args, **kwargs):
            return self

        def fetchone(self):
            return (1,)

    class _StubConn:
        def cursor(self):
            return _StubCursor()

        def close(self):
            pass

    monkeypatch.setattr(db, "connect", lambda settings: _StubConn())
    state = server_state.connect_server("alt")
    assert state.current.id == "alt"
    assert server_state.current_settings().mssql_host == "10.0.0.2"
