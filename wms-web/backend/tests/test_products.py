from app.repositories.products_repo import count_products, list_products


class _FakeCursor:
    def __init__(self):
        self.last_sql = None
        self.last_params = None
        self.count_value = 1

    def execute(self, sql, *params):
        self.last_sql = sql
        self.last_params = params
        return self

    def fetchone(self):
        return (self.count_value,)

    def fetchall(self):
        return [(1, "ABC-1", "SEC-1", 0, "Тестовый товар")]


class _FakeConn:
    def __init__(self):
        self.cur = _FakeCursor()

    def cursor(self):
        return self.cur


def test_list_products_without_search_has_no_where():
    conn = _FakeConn()
    list_products(conn, limit=50, offset=0, search=None)
    assert "WHERE" not in conn.cur.last_sql
    assert conn.cur.last_params == (0, 50)


def test_list_products_with_search_has_where_and_params():
    conn = _FakeConn()
    list_products(conn, limit=20, offset=10, search="абв")
    assert "WHERE" in conn.cur.last_sql
    assert conn.cur.last_params == ("%абв%", "%абв%", 10, 20)


def test_list_products_active_filter_with_search():
    conn = _FakeConn()
    list_products(conn, limit=50, offset=0, search="абв", active=True)
    sql = conn.cur.last_sql
    assert "WHERE" in sql
    assert "AND" in sql
    assert "p.prd_InactiveLED = 0 OR p.prd_InactiveLED IS NULL" in sql
    assert conn.cur.last_params == ("%абв%", "%абв%", 0, 50)


def test_list_products_inactive_filter_without_search():
    conn = _FakeConn()
    list_products(conn, limit=50, offset=0, search=None, active=False)
    assert "p.prd_InactiveLED <> 0" in conn.cur.last_sql
    assert conn.cur.last_params == (0, 50)


def test_list_products_maps_columns():
    conn = _FakeConn()
    items = list_products(conn, limit=50, offset=0, search=None)
    assert items == [
        {
            "prd_id": 1,
            "primary_code": "ABC-1",
            "secondary_code": "SEC-1",
            "inactive": False,
            "description": "Тестовый товар",
        }
    ]


def test_count_products_without_conditions_has_no_where():
    conn = _FakeConn()
    count_products(conn)
    assert "COUNT_BIG" in conn.cur.last_sql
    assert "WHERE" not in conn.cur.last_sql
    assert conn.cur.last_params == ()


def test_count_products_with_filters_uses_same_params():
    conn = _FakeConn()
    conn.cur.count_value = 15476
    total = count_products(conn, search="абв", active=True)
    assert total == 15476
    assert "WHERE" in conn.cur.last_sql
    assert "p.prd_InactiveLED = 0 OR p.prd_InactiveLED IS NULL" in conn.cur.last_sql
    assert conn.cur.last_params == ("%абв%", "%абв%")
