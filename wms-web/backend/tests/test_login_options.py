"""Выбор языка и складского комплекса при входе (services/auth_service)."""
from app.services.auth_service import AuthError, resolve_login_choice

_LANGUAGES = [(1, "English"), (4, "РУССКИЙ")]


class _Cursor:
    def __init__(self, context, sites, all_sites):
        self._context = context
        self._sites = sites
        self._all_sites = all_sites
        self._rows = []

    def execute(self, sql, *params):
        if "LV_Users" in sql:
            self._rows = [self._context] if self._context else []
        elif "LV_Languages" in sql:
            self._rows = _LANGUAGES
        elif "COM_LSUserAccess" in sql:
            self._rows = self._sites
        elif "COM_LogisticSite" in sql:
            self._rows = self._all_sites
        else:
            self._rows = []
        return self

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return self._rows


class _Conn:
    def __init__(self, context=(10, 4, 2, 0), sites=((2, "Москва", "001"),), all_sites=()):
        self._args = (context, sites, all_sites)

    def cursor(self):
        return _Cursor(*self._args)


def test_keeps_allowed_choice():
    conn = _Conn()
    assert resolve_login_choice(conn, "a", 1, 2) == (1, 2)


def test_unknown_language_falls_back_to_user_language():
    conn = _Conn()
    assert resolve_login_choice(conn, "a", 99, 2) == (4, 2)


def test_language_without_user_value_takes_first():
    conn = _Conn(context=(10, None, 2, 0))
    assert resolve_login_choice(conn, "a", None, 2) == (1, 2)


def test_site_not_allowed_falls_back_to_user_site():
    conn = _Conn(sites=((2, "Москва", "001"),))
    assert resolve_login_choice(conn, "a", 4, 7) == (4, 2)


def test_all_sites_flag_allows_any_site():
    conn = _Conn(
        context=(10, 4, 2, 1),
        sites=(),
        all_sites=((1, "Питер", "002"), (2, "Москва", "001")),
    )
    assert resolve_login_choice(conn, "a", 4, 1) == (4, 1)


def test_no_sites_gives_none():
    conn = _Conn(context=(10, 4, None, 0), sites=())
    assert resolve_login_choice(conn, "a", 4, None) == (4, None)


def test_unknown_login_raises():
    conn = _Conn(context=None)
    try:
        resolve_login_choice(conn, "ghost", 4, 2)
        assert False, "должно было поднять AuthError"
    except AuthError:
        pass
