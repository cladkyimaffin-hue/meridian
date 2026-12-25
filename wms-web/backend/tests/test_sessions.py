import datetime
import re

from app.repositories.sessions_repo import (
    Session,
    create_session,
    delete_expired_sessions,
    delete_session,
    get_session,
    get_usr_id,
)


class _FakeCursor:
    def __init__(self, store):
        self._store = store
        self._last_params = None
        self.rowcount = 0

    def execute(self, sql, *params):
        self._last_params = (sql, params)
        if sql.startswith("INSERT"):
            session_id, usr_id, expires_at, server_host, language_id, site_id = params
            self._store[session_id] = (usr_id, expires_at, server_host, language_id, site_id)
        elif sql.startswith("DELETE"):
            if params:
                (session_id,) = params
                self._store.pop(session_id, None)
                self.rowcount = 1
            else:
                now = datetime.datetime.now(datetime.timezone.utc)
                expired = [key for key, row in self._store.items() if row[1] <= now]
                for key in expired:
                    del self._store[key]
                self.rowcount = len(expired)
        return self

    def fetchone(self):
        sql, params = self._last_params
        if sql.startswith("SELECT"):
            (session_id,) = params
            row = self._store.get(session_id)
            if row is None:
                return None
            usr_id, expires_at, server_host, language_id, site_id = row
            if expires_at <= datetime.datetime.now(datetime.timezone.utc):
                return None
            return (usr_id, server_host, language_id, site_id)
        return None


class _FakeConn:
    def __init__(self):
        self._store = {}

    def cursor(self):
        return _FakeCursor(self._store)


def test_create_session_returns_urlsafe_token():
    conn = _FakeConn()
    session_id = create_session(conn, usr_id=10, ttl_seconds=3600)
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", session_id)


def test_get_usr_id_roundtrip():
    conn = _FakeConn()
    session_id = create_session(conn, usr_id=10, ttl_seconds=3600)
    assert get_usr_id(conn, session_id) == 10


def test_get_usr_id_unknown_session():
    conn = _FakeConn()
    assert get_usr_id(conn, "does-not-exist") is None


def test_get_usr_id_expired_session():
    conn = _FakeConn()
    session_id = create_session(conn, usr_id=10, ttl_seconds=-1)
    assert get_usr_id(conn, session_id) is None


def test_session_stores_server_host():
    conn = _FakeConn()
    session_id = create_session(conn, usr_id=10, ttl_seconds=3600, server_host="10.0.0.2")
    assert get_session(conn, session_id) == Session(10, "10.0.0.2", None, None)


def test_session_without_server_host():
    conn = _FakeConn()
    session_id = create_session(conn, usr_id=10, ttl_seconds=3600)
    assert get_session(conn, session_id) == Session(10, None, None, None)


def test_session_stores_language_and_site():
    conn = _FakeConn()
    session_id = create_session(
        conn, usr_id=10, ttl_seconds=3600, language_id=4, logistic_site_id=2
    )
    assert get_session(conn, session_id) == Session(10, None, 4, 2)


def test_delete_expired_sessions_removes_only_expired():
    conn = _FakeConn()
    live = create_session(conn, usr_id=10, ttl_seconds=3600)
    dead = create_session(conn, usr_id=10, ttl_seconds=-1)
    assert delete_expired_sessions(conn) == 1
    assert get_usr_id(conn, live) == 10
    assert get_usr_id(conn, dead) is None


def test_delete_expired_sessions_none_expired():
    conn = _FakeConn()
    create_session(conn, usr_id=10, ttl_seconds=3600)
    assert delete_expired_sessions(conn) == 0


def test_delete_session_invalidates_it():
    conn = _FakeConn()
    session_id = create_session(conn, usr_id=10, ttl_seconds=3600)
    delete_session(conn, session_id)
    assert get_usr_id(conn, session_id) is None
