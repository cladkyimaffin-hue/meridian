from app.core.security import encrypt_lv_password
from app.repositories.users_repo import get_user_by_login
from app.services.auth_service import AuthError, authenticate

_KEY = bytes(range(32))
_IV = bytes(range(16))


class _Crypto:
    key = _KEY
    iv = _IV


class _FakeCursor:
    def __init__(self, row):
        self._row = row

    def execute(self, sql, *params):
        return self

    def fetchone(self):
        return self._row


class _FakeConn:
    def __init__(self, row):
        self._row = row

    def cursor(self):
        return _FakeCursor(self._row)


def _row(usr_id=1, login="ivan", password="x", inactive=0, person_id=5):
    return (usr_id, login, password, inactive, person_id)


def test_get_user_by_login_not_found():
    conn = _FakeConn(None)
    assert get_user_by_login(conn, "ivan") is None


def test_get_user_by_login_maps_columns():
    conn = _FakeConn(_row(usr_id=7, login="ivan", password="h", inactive=1, person_id=42))
    user = get_user_by_login(conn, "ivan")
    assert user.usr_id == 7
    assert user.usr_login == "ivan"
    assert user.usr_password == "h"
    assert user.usr_inactive is True
    assert user.usr_person_id == 42


def test_get_user_by_login_none_password_is_unusable():
    conn = _FakeConn(_row(password=None))
    assert get_user_by_login(conn, "ivan") is None


def test_authenticate_rejects_unknown_login():
    conn = _FakeConn(None)
    try:
        authenticate(conn, "ivan", "secret", _Crypto())
        assert False, "должно было поднять AuthError"
    except AuthError:
        pass


def test_authenticate_rejects_inactive_user():
    stored = encrypt_lv_password("secret", _KEY, _IV)
    conn = _FakeConn(_row(password=stored, inactive=1))
    try:
        authenticate(conn, "ivan", "secret", _Crypto())
        assert False, "должно было поднять AuthError"
    except AuthError:
        pass


def test_authenticate_rejects_wrong_password():
    stored = encrypt_lv_password("secret", _KEY, _IV)
    conn = _FakeConn(_row(password=stored, inactive=0))
    try:
        authenticate(conn, "ivan", "wrong", _Crypto())
        assert False, "должно было поднять AuthError"
    except AuthError:
        pass


def test_authenticate_accepts_correct_password():
    stored = encrypt_lv_password("secret", _KEY, _IV)
    conn = _FakeConn(_row(usr_id=9, login="ivan", password=stored))
    user = authenticate(conn, "ivan", "secret", _Crypto())
    assert user.usr_id == 9
