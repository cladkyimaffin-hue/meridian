import re

from app.repositories.sessions_repo import create_session, delete_session, get_session, get_usr_id


class _FakeCursor:
    def __init__(self, store):
        self._store = store
        self._last_params = None

    def execute(self, sql, *params):
        self._last_params = (sql, params)
        if sql.startswith("INSERT"):
            session_id, usr_id, expires_at, server_host = params
            self._store[session_id] = (usr_id, expires_at, server_host)
        elif sql.startswith("DELETE"):
            (session_id,) = params
            self._store.pop(session_id, None)
        return self

    def fetchone(self):
        sql, params = self._last_params
        if sql.startswith("SELECT"):
            (session_id,) = params
            row = self._store.get(session_id)
            if row is None:
                return None
            usr_id, expires_at, server_host = row
            import datetime

            if expires_at <= datetime.datetime.now(datetime.timezone.utc):
                return None
            return (usr_id, server_host)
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
    assert get_session(conn, session_id) == (10, "10.0.0.2")


def test_session_without_server_host():
    conn = _FakeConn()
    session_id = create_session(conn, usr_id=10, ttl_seconds=3600)
    assert get_session(conn, session_id) == (10, None)


def test_delete_session_invalidates_it():
    conn = _FakeConn()
    session_id = create_session(conn, usr_id=10, ttl_seconds=3600)
    delete_session(conn, session_id)
    assert get_usr_id(conn, session_id) is None
