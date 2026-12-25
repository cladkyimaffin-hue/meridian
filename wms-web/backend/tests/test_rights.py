from app.services.rights_service import has_form_right, readable_forms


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


class _FormsCursor:
    """Отдаёт строки (ucr_CategoryID, frm_SecurityCode) для списка форм."""

    def __init__(self, categories, rows):
        self._categories = categories
        self._rows = rows
        self._last_sql = None

    def execute(self, sql, *params):
        self._last_sql = sql
        return self

    def fetchall(self):
        if "LV_UserRoles" in self._last_sql:
            return [(cid,) for cid in self._categories]
        return self._rows


class _FormsConn:
    def __init__(self, categories, rows):
        self._categories = categories
        self._rows = rows

    def cursor(self):
        return _FormsCursor(self._categories, self._rows)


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


def test_readable_forms_empty_without_categories():
    conn = _FormsConn(categories=set(), rows=[])
    assert readable_forms(conn, 1) == []


def test_readable_forms_returns_sorted_codes():
    rows = [(10, "Product"), (10, "Units")]
    conn = _FormsConn(categories={10}, rows=rows)
    assert readable_forms(conn, 1) == ["Product", "Units"]


def test_readable_forms_needs_every_category():
    rows = [(10, "Product"), (10, "Units"), (20, "Product"), (20, "Units")]
    conn = _FormsConn(categories={10, 20}, rows=rows)
    assert readable_forms(conn, 1) == ["Product", "Units"]

    rows = [(10, "Product"), (10, "Units"), (20, "Product")]
    conn = _FormsConn(categories={10, 20}, rows=rows)
    assert readable_forms(conn, 1) == ["Product"]
