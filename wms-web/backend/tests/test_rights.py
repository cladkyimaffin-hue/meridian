from app.services.rights_service import has_form_right


class _FakeCursor:
    def __init__(self, result):
        self._result = result
        self._last_sql = None

    def execute(self, sql, *params):
        self._last_sql = sql
        return self

    def fetchall(self):
        if "LV_UserRoles" in self._last_sql:
            return [(cid,) for cid in self._result["categories"]]
        return [(cid,) for cid in self._result["allowed"]]


class _FakeConn:
    def __init__(self, categories, allowed):
        self._result = {"categories": categories, "allowed": allowed}

    def cursor(self):
        return _FakeCursor(self._result)


def test_no_categories_denies():
    conn = _FakeConn(categories=set(), allowed=set())
    assert has_form_right(conn, 1, "SEC_Product", "select") is False


def test_single_category_allows():
    conn = _FakeConn(categories={10}, allowed={10})
    assert has_form_right(conn, 1, "SEC_Product", "select") is True


def test_single_category_denies_when_missing_record():
    conn = _FakeConn(categories={10}, allowed=set())
    assert has_form_right(conn, 1, "SEC_Product", "select") is False


def test_two_categories_both_allow():
    conn = _FakeConn(categories={10, 20}, allowed={10, 20})
    assert has_form_right(conn, 1, "SEC_Product", "select") is True


def test_two_categories_one_denies_blocks_everything():
    conn = _FakeConn(categories={10, 20}, allowed={10})
    assert has_form_right(conn, 1, "SEC_Product", "select") is False
