import pytest
from fastapi import HTTPException

from app.api.v1.products import parse_filter_rows
from app.repositories.products_repo import (
    AttributeFilter,
    ProductFilters,
    StockAttributeFilter,
    count_depositors,
    count_products,
    count_suppliers,
    count_units,
    format_label,
    get_product_detail,
    list_depositors,
    list_products,
    list_supplier_attribute_codes,
    list_suppliers,
    list_units,
    order_by_clause,
)
from app.schemas.products import (
    AttributeFilter as AttributeFilterSchema,
    StockAttributeFilter as StockAttributeFilterSchema,
)


class _FakeCursor:
    def __init__(self):
        self.last_sql = None
        self.last_params = None
        self.count_value = 1
        self.rows = [
            (1, "ABC-1", "SEC-1", "Тестовый товар", "Тестовый", 0, None, "Шаблон-А", "Шаблон-Б")
        ]

    def execute(self, sql, *params):
        self.last_sql = sql
        self.last_params = params
        return self

    def fetchone(self):
        return (self.count_value,)

    def fetchall(self):
        return self.rows


class _FakeConn:
    def __init__(self):
        self.cur = _FakeCursor()

    def cursor(self):
        return self.cur


def test_list_products_without_filters_has_no_where():
    conn = _FakeConn()
    list_products(conn, limit=50, offset=0)
    sql = conn.cur.last_sql
    outer_sql = sql.split(") pt ", 1)[1]
    assert "WHERE" not in outer_sql
    assert "SELECT *" not in sql
    assert "OUTER APPLY" in sql
    assert "LEFT JOIN dbo.LV_ProductTemplate rt ON rt.ptn_ID = p.prd_TemplateID" in sql
    assert conn.cur.last_params == (0, 50)


def test_list_products_maps_columns():
    conn = _FakeConn()
    items = list_products(conn, limit=50, offset=0)
    assert items == [
        {
            "prd_id": 1,
            "primary_code": "ABC-1",
            "secondary_code": "SEC-1",
            "description": "Тестовый товар",
            "short_description": "Тестовый",
            "inactive": False,
            "template_flag": False,
            "product_template": "Шаблон-А",
            "item_template": "Шаблон-Б",
        }
    ]


def test_list_products_text_filters_and_params_order():
    conn = _FakeConn()
    filters = ProductFilters(
        search="абв",
        active=True,
        description="опис",
        code="ABC",
        short_description="крат",
        secondary_code="SEC",
    )
    list_products(conn, limit=20, offset=10, filters=filters)
    sql = conn.cur.last_sql
    assert "WHERE" in sql
    assert "(p.prd_PrimaryCode LIKE ? OR pl.prdl_Description LIKE ?)" in sql
    assert "(p.prd_InactiveLED = 0 OR p.prd_InactiveLED IS NULL)" in sql
    assert "pl.prdl_Description LIKE ?" in sql
    assert "p.prd_PrimaryCode LIKE ?" in sql
    assert "pl.prdl_ShortDescription LIKE ?" in sql
    assert "p.prd_SecondaryCode LIKE ?" in sql
    assert conn.cur.last_params == (
        "%абв%",
        "%абв%",
        "%опис%",
        "%ABC%",
        "%крат%",
        "%SEC%",
        10,
        20,
    )


def test_list_products_inactive_filter_without_search():
    conn = _FakeConn()
    list_products(conn, limit=50, offset=0, filters=ProductFilters(active=False))
    assert "p.prd_InactiveLED <> 0" in conn.cur.last_sql
    assert conn.cur.last_params == (0, 50)


def test_list_products_lookup_filters():
    conn = _FakeConn()
    filters = ProductFilters(
        depositor_id=14,
        supplier_id=5,
        barcode="460",
        unit_id=5,
        template_id=3,
        item_type_id=2,
    )
    list_products(conn, limit=50, offset=0, filters=filters)
    sql = conn.cur.last_sql
    assert "pdp.pdp_DepositorID = ?" in sql
    assert "prs.prs_SupplierID = ?" in sql
    assert "LV_ReceiptItem rci" in sql
    assert "rct.rct_ID = rci.rci_ReceiptID" in sql
    assert "rci.rci_ProductID = p.prd_ID AND rct.rct_SupplierID = ?" in sql
    assert "pbc.pbc_String LIKE ?" in sql
    assert "itu.itu_UnitID = ?" in sql
    assert "p.prd_TemplateID = ?" in sql
    assert "tpl.ptn_ProductID = p.prd_ID AND tpl.ptn_ID = ?" in sql
    assert "p.prd_ItemTypeID = ?" in sql
    assert conn.cur.last_params == (14, 5, 5, "%460%", 5, 3, 3, 2, 0, 50)


def test_list_products_ls_flags_and_not_in_stock():
    conn = _FakeConn()
    filters = ProductFilters(
        logistic_site_id=2,
        ship_price=100.5,
        retention_percent=10.0,
        safety_stock_from=1.0,
        safety_stock_to=5.0,
        track_serial=True,
        item_inactive=True,
        bond=True,
        keep_kit_inv=True,
        lot_controlled=True,
        not_in_stock=True,
    )
    list_products(conn, limit=50, offset=0, filters=filters)
    sql = conn.cur.last_sql
    assert "pls.pls_LogisticSiteID = ?" in sql
    assert "pls.pls_SUValue = ?" in sql
    assert "pls.pls_RetentionPercentage = ?" in sql
    assert "pls.pls_SafetyStock >= ?" in sql
    assert "pls.pls_SafetyStock <= ?" in sql
    assert "pls.pls_SNLED <> 0" in sql
    assert "p.prd_InactiveLED <> 0" in sql
    assert "p.prd_BondLED <> 0" in sql
    assert "p.prd_KeepKitInvLED <> 0" in sql
    assert "p.prd_LotControlledLED <> 0" in sql
    assert "NOT EXISTS (SELECT 1 FROM dbo.LV_Stock st" in sql
    assert conn.cur.last_params == (2, 100.5, 10.0, 1.0, 5.0, 0, 50)


def test_list_products_attribute_filters_include_exclude():
    conn = _FakeConn()
    filters = ProductFilters(
        attributes=(
            AttributeFilter(6, "123", True),
            AttributeFilter(12, "46", False),
            AttributeFilter(8, "", True),
        ),
        stock_attributes=(
            StockAttributeFilter(1, True),
            StockAttributeFilter(3, False),
        ),
    )
    list_products(conn, limit=50, offset=0, filters=filters)
    sql = conn.cur.last_sql
    assert "EXISTS (SELECT 1 FROM dbo.LV_ProductAttributesValues pav" in sql
    assert "NOT EXISTS (SELECT 1 FROM dbo.LV_ProductAttributesValues pav" in sql
    assert sql.count("AND pav.pav_Value = ?") == 2
    assert "EXISTS (SELECT 1 FROM dbo.LV_ProductStockAttributes psa" in sql
    assert "NOT EXISTS (SELECT 1 FROM dbo.LV_ProductStockAttributes psa" in sql
    assert conn.cur.last_params == (6, "123", 12, "46", 8, 1, 3, 0, 50)


def test_order_by_clause_default_and_unknown_key():
    assert order_by_clause(None) == "ORDER BY p.prd_ID "
    assert order_by_clause("prd_id") == "ORDER BY p.prd_ID "
    assert order_by_clause("drop table") == "ORDER BY p.prd_ID "


def test_order_by_clause_known_columns_and_direction():
    assert order_by_clause("description") == "ORDER BY pl.prdl_Description ASC, p.prd_ID ASC "
    assert (
        order_by_clause("description", "desc")
        == "ORDER BY pl.prdl_Description DESC, p.prd_ID ASC "
    )


def test_list_products_with_sort_uses_order_by_and_paging_params():
    conn = _FakeConn()
    list_products(conn, limit=50, offset=0, sort="primary_code", direction="desc")
    sql = conn.cur.last_sql
    assert "ORDER BY p.prd_PrimaryCode DESC, p.prd_ID ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" in sql
    assert conn.cur.last_params == (0, 50)


def test_count_products_without_filters_has_no_where():
    conn = _FakeConn()
    count_products(conn)
    assert "COUNT_BIG" in conn.cur.last_sql
    assert "WHERE" not in conn.cur.last_sql
    assert conn.cur.last_params == ()


def test_count_products_with_filters_uses_same_params():
    conn = _FakeConn()
    conn.cur.count_value = 15476
    filters = ProductFilters(search="абв", active=True, not_in_stock=True)
    total = count_products(conn, filters)
    assert total == 15476
    assert "WHERE" in conn.cur.last_sql
    assert "(p.prd_InactiveLED = 0 OR p.prd_InactiveLED IS NULL)" in conn.cur.last_sql
    assert "NOT EXISTS (SELECT 1 FROM dbo.LV_Stock st" in conn.cur.last_sql
    assert conn.cur.last_params == ("%абв%", "%абв%")


def test_parse_filter_rows_valid_and_empty():
    assert parse_filter_rows(None, AttributeFilterSchema) == []
    assert parse_filter_rows("  ", AttributeFilterSchema) == []
    rows = parse_filter_rows(
        '[{"attribute_id": 12, "value": "46", "include": false}]', AttributeFilterSchema
    )
    assert len(rows) == 1
    assert rows[0].attribute_id == 12
    assert rows[0].value == "46"
    assert rows[0].include is False
    stock_rows = parse_filter_rows(
        '[{"attribute_id": 3, "include": true}]', StockAttributeFilterSchema
    )
    assert stock_rows[0].attribute_id == 3
    assert stock_rows[0].include is True


@pytest.mark.parametrize(
    "raw,schema",
    [
        ("not json", AttributeFilterSchema),
        ('{"attribute_id": 1}', AttributeFilterSchema),
        ('[{"value": "x"}]', AttributeFilterSchema),
        ('[{"attribute_id": 0}]', AttributeFilterSchema),
        ('[{"attribute_id": 1, "include": "maybe"}]', StockAttributeFilterSchema),
    ],
)
def test_parse_filter_rows_rejects_bad_input(raw, schema):
    with pytest.raises(HTTPException) as exc:
        parse_filter_rows(raw, schema)
    assert exc.value.status_code == 422


def test_parse_filter_rows_limits_count():
    raw = "[" + ",".join('{"attribute_id": 1}' for _ in range(51)) + "]"
    with pytest.raises(HTTPException) as exc:
        parse_filter_rows(raw, StockAttributeFilterSchema)
    assert exc.value.status_code == 422


def test_format_label_skips_empty_parts():
    assert format_label("01", "Полуфабрикаты") == "01 - Полуфабрикаты"
    assert format_label("001", "Москва ") == "001 - Москва"
    assert format_label("", None, "PCS") == "PCS"


def test_list_suppliers_search_and_mapping():
    conn = _FakeConn()
    conn.cur.rows = [(2, "SPL02", "Клиент 2", "603009, ул. Ленина, 1", "Нижегородская", "Нижний Новгород")]
    items = list_suppliers(conn, limit=20, q="Клиент")
    sql = conn.cur.last_sql
    assert "WHERE (s.spl_Code LIKE ? OR c.cmp_ShortName LIKE ? OR c.cmp_FullName LIKE ?)" in sql
    assert "c.cmp_Address, c.cmp_Area, c.cmp_City" in sql
    assert "OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" in sql
    assert conn.cur.last_params == ("%Клиент%", "%Клиент%", "%Клиент%", 0, 20)
    assert items == [
        {
            "id": 2,
            "code": "SPL02",
            "name": "Клиент 2",
            "address": "603009, ул. Ленина, 1",
            "area": "Нижегородская",
            "city": "Нижний Новгород",
        }
    ]


def test_list_suppliers_filters_by_depositor_link():
    conn = _FakeConn()
    conn.cur.rows = []
    list_suppliers(conn, limit=50, depositor_id=14)
    sql = conn.cur.last_sql
    assert "LV_SupplierDepositor spd" in sql
    assert "spd.spd_SupplierID = s.spl_ID AND spd.spd_DepositorID = ?" in sql
    assert "LV_Receipt rct" in sql
    assert "rct.rct_SupplierID = s.spl_ID AND rct.rct_DepositorID = ?" in sql
    assert conn.cur.last_params == (14, 14, 0, 50)


def test_list_depositors_reads_company_address():
    conn = _FakeConn()
    conn.cur.rows = [(14, "DEP01", "АО «Меридиан»", "603009, г. Нижний Новгород", "Нижегородская", "Нижний Новгород")]
    items = list_depositors(conn, limit=25, q="Меридиан")
    sql = conn.cur.last_sql
    assert "FROM dbo.LV_Depositor d" in sql
    assert "LEFT JOIN dbo.LV_Company c ON c.cmp_ID = d.dep_CompanyID" in sql
    assert "OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" in sql
    assert conn.cur.last_params == ("%Меридиан%", "%Меридиан%", "%Меридиан%", 0, 25)
    assert items == [
        {
            "id": 14,
            "code": "DEP01",
            "name": "АО «Меридиан»",
            "address": "603009, г. Нижний Новгород",
            "area": "Нижегородская",
            "city": "Нижний Новгород",
        }
    ]


def test_list_supplier_attribute_codes_joins_values():
    conn = _FakeConn()
    conn.cur.rows = [(7, "INN", "ИНН"), (8, "SITE", None)]
    items = list_supplier_attribute_codes(conn, attribute_id=3)
    sql = conn.cur.last_sql
    assert "FROM dbo.LV_SupplierAttributeList sul" in sql
    assert (
        "LEFT JOIN dbo.LV_AttributeListValue alv "
        "ON alv.all_SplAttrListID = sul.sul_ID AND alv.all_LanguageID = 4" in sql
    )
    assert "WHERE sul.sul_AttributeID = ?" in sql
    assert conn.cur.last_params == (3,)
    assert items == [
        {"id": 7, "code": "INN", "value": "ИНН"},
        {"id": 8, "code": "SITE", "value": None},
    ]


def test_list_units_reads_type_and_dimension():
    conn = _FakeConn()
    conn.cur.rows = [(5, "PCS", "Штука", "шт", 1, "Количество", 2, "Объём", 1.0, 0)]
    items = list_units(conn, limit=10, code="PC")
    sql = conn.cur.last_sql
    assert "LEFT JOIN dbo.LV_UnitType ut ON ut.utp_ID = u.unt_TypeID" in sql
    assert "LEFT JOIN dbo.LV_Dimension dm ON dm.dim_ID = u.unt_DimensionID" in sql
    assert "u.unt_Code LIKE ?" in sql
    assert conn.cur.last_params == ("PC%", 0, 10)
    item = items[0]
    assert item["id"] == 5
    assert item["code"] == "PCS"
    assert item["description"] == "Штука"
    assert item["type"] == "Количество"
    assert item["dimension"] == "Объём"
    assert item["type_code"] == 1
    assert item["dimension_code"] == 2


def test_count_depositors_and_units_use_same_conditions():
    conn = _FakeConn()
    conn.cur.count_value = 3
    assert count_depositors(conn, "Меридиан") == 3
    assert conn.cur.last_params == ("%Меридиан%", "%Меридиан%", "%Меридиан%")
    assert count_units(conn, code="PCS") == 3
    assert "u.unt_Code LIKE ?" in conn.cur.last_sql
    assert conn.cur.last_params == ("PCS%",)


def test_list_units_filters_by_description_type_and_dimension():
    conn = _FakeConn()
    conn.cur.rows = [(5, "PCS", "Штука", "шт", 1, "Количество", 2, "Объём", 1.0, 0)]
    list_units(conn, limit=10, code="PC", description="шт", type_id=1, dimension_id=2)
    sql = conn.cur.last_sql
    assert "u.unt_Code LIKE ?" in sql
    assert "ul.untl_Description LIKE ?" in sql
    assert "u.unt_TypeID = ?" in sql
    assert "u.unt_DimensionID = ?" in sql
    assert conn.cur.last_params == ("PC%", "%шт%", 1, 2, 0, 10)


def test_list_dictionaries_includes_unit_types_and_dimensions():
    from app.repositories.products_repo import list_dictionaries

    class _DictCursor:
        def __init__(self):
            self.calls = []
            self.rows = []

        def execute(self, sql, *params):
            self.calls.append(sql)
            if "LV_UnitType" in sql or "LV_Dimension" in sql:
                self.rows = [(1, 1, "Основная единица"), (2, 2, "Дистанция")]
            elif "LV_ItemUnitUseLevel" in sql:
                self.rows = [(1, "OnStockPackType", "Иерархия типов упаковки")]
            elif "LV_Geometry" in sql:
                self.rows = [(1, "GEO_RECTANGLE", "Прямоугольный")]
            elif "LV_TransactionType" in sql:
                self.rows = [(1, "Receipt", "Приход")]
            elif "FROM dbo.LV_Unit u" in sql:
                self.rows = [(1, "mm", "Миллиметр", 1), (5, "PCS", "Штука", 6)]
            elif "LV_ProductTemplate" in sql:
                self.rows = [(2, "1"), (1, "AGRO")]
            elif "LV_StockReserveReason" in sql:
                self.rows = [(1, "01", "ОТК")]
            elif "LV_StorageSystems" in sql:
                self.rows = [(1, "ST", "Стелаж")]
            elif "COM_LogisticUnit" in sql:
                self.rows = [(7, "001", "Подразделение 1", 2)]
            elif "COM_LogisticSite" in sql:
                self.rows = [(2, "001", "Москва", 7)]
            else:
                self.rows = []
            return self

        def fetchall(self):
            return self.rows

        def fetchone(self):
            return self.rows[0] if self.rows else None

    class _DictConn:
        def __init__(self, cursor):
            self.cur = cursor

        def cursor(self):
            return self.cur

    cur = _DictCursor()
    result = list_dictionaries(_DictConn(cur))
    assert [entry["id"] for entry in result["unit_types"]] == [1, 2]
    assert [entry["label"] for entry in result["unit_types"]] == ["Основная единица", "Дистанция"]
    assert [entry["id"] for entry in result["dimensions"]] == [1, 2]
    assert any("LV_UnitType ut" in sql for sql in cur.calls)
    assert any("LV_Dimension dm" in sql for sql in cur.calls)
    assert result["unit_use_levels"] == [
        {"id": 1, "label": "Иерархия типов упаковки"}
    ]
    assert result["geometries"] == [{"id": 1, "label": "Прямоугольный"}]
    assert result["transaction_types"] == [{"id": 1, "label": "Приход"}]
    assert any("trt_OperationLED = 1" in sql for sql in cur.calls)
    assert result["length_units"] == [{"id": 1, "label": "Миллиметр"}]
    assert result["volume_units"] == [] and result["weight_units"] == []
    assert [entry["id"] for entry in result["units"]] == [1, 5]
    assert result["templates"] == [{"id": 2, "label": "1"}, {"id": 1, "label": "AGRO"}]
    tpl_sql = next(sql for sql in cur.calls if "LV_ProductTemplate" in sql)
    assert "ORDER BY ptn_Description, ptn_ID" in tpl_sql  # алфавит как в оригинале
    assert result["reserve_reasons"] == [{"id": 1, "label": "01 - ОТК"}]
    assert result["storage_systems"] == [{"id": 1, "label": "ST - Стелаж"}]
    assert result["logistic_units"] == [
        {"id": 7, "label": "001 - Подразделение 1", "site_id": 2}
    ]
    assert result["logistic_sites"] == [
        {"id": 2, "label": "001 - Москва", "default_lu_id": 7}
    ]


class _DetailCursor:
    def __init__(self, general_row, empty_lists=True):
        self.general_row = general_row
        self.empty_lists = empty_lists
        self.calls = []
        self.rows = []

    def execute(self, sql, *params):
        self.calls.append((sql, params))
        self.rows = [self.general_row] if len(self.calls) == 1 else []
        return self

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows


class _DetailConn:
    def __init__(self, cursor):
        self.cur = cursor

    def cursor(self):
        return self.cur


def _general_row():
    return (
        5, "PRDTEST004", "ALT", "Тестовый товар", "Кратко", 0, 1, None, None, "Шаблон",
        1, "DOM", "Поставляемый", 0, 0, 0, 1, 0, 0, None, 0, 0, 0, 0, 0,
        1, 0, 1, 0, "FORMULA", 7, "REF", "SELECT 1", 0, None, None,
    )


def test_get_product_detail_maps_general_and_reads_parts():
    cur = _DetailCursor(_general_row())
    detail = get_product_detail(_DetailConn(cur), 5)
    assert detail is not None
    general = detail["general"]
    assert general["prd_id"] == 5
    assert general["primary_code"] == "PRDTEST004"
    assert general["item_type"] == "DOM - Поставляемый"
    assert general["template_flag"] is True
    assert general["lot_controlled"] is True
    assert general["keep_kit_inv"] is False
    assert detail["extra"]["keep_pick_tasks_in_su"] is True
    assert detail["extra"]["put_by_fifo"] is False
    assert detail["extra"]["receipt_reserve_reason_id"] is None
    assert detail["extra"]["qty_per_order_label"] is None
    assert detail["formula"] == {"lot_formula": "FORMULA", "lot_seq": 7, "lot_last_seq_ref_val": "REF"}
    assert detail["validation"] == {"script": "SELECT 1", "use_local": False}
    for key in (
        "owners",
        "ls_rows",
        "store_sys_rows",
        "retain_rows",
        "units",
        "unit_conversions",
        "attributes",
        "stock_attributes",
        "barcodes",
        "suppliers",
        "bonds",
        "substitutes",
    ):
        assert detail[key] == []
    assert len(cur.calls) == 13
    assert all(params == (5,) for _, params in cur.calls)
    assert all("SELECT *" not in sql for sql, _ in cur.calls)


def test_get_product_detail_missing_product_returns_none():
    cur = _DetailCursor(_general_row())
    cur.fetchone = lambda: None
    assert get_product_detail(_DetailConn(cur), 99) is None


def test_get_product_detail_skips_select_star_and_uses_lang4():
    cur = _DetailCursor(_general_row())
    get_product_detail(_DetailConn(cur), 5)
    assert "pl.prdl_LanguageID = 4" in cur.calls[0][0]
    assert "msg_languageID = 4" in cur.calls[0][0]


def test_count_suppliers_without_and_with_query():
    conn = _FakeConn()
    count_suppliers(conn)
    assert "WHERE" not in conn.cur.last_sql
    assert conn.cur.last_params == ()
    conn.cur.count_value = 14183
    total = count_suppliers(conn, "SPL")
    assert total == 14183
    assert conn.cur.last_params == ("%SPL%", "%SPL%", "%SPL%")


def test_create_product_inserts_card_and_commits():
    """Создание пишет товар, язык, владельцев и LS по комплексам одним commit."""
    from app.repositories.products_repo import create_product
    from app.schemas.products import ProductCreateRequest

    conn = _SaveConn((0,))
    payload = ProductCreateRequest(
        primary_code="NEW-1", description="Новый товар", owners=[14, 14]
    )
    assert create_product(conn, payload) == 1
    assert conn.committed is True
    assert conn.rolled_back is False
    sql_text = " ".join(sql for sql, _ in conn.cur.statements)
    assert "INSERT INTO dbo.LV_Product (" in sql_text
    assert "INSERT INTO dbo.LV_ProductLang" in sql_text
    assert "INSERT INTO dbo.LV_ProductLS" in sql_text
    card_insert = next(
        params
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_Product (")
    )
    assert card_insert[-2] is None  # шаблон не выбран — prd_TemplateID NULL
    assert payload.allocate_qc_stock is True  # default как в оригинале (2026-12-25)
    owner_inserts = [
        params
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ProductDepositor")
    ]
    assert len(owner_inserts) == 1  # дубли владельцев схлопываются
    ls_inserts = [
        params
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ProductLS")
    ]
    assert len(ls_inserts) == 1 and ls_inserts[0][2] == 2  # по комплексу из базы


def test_create_product_rejects_duplicate_code():
    from app.repositories.products_repo import ProductSaveConflict, create_product
    from app.schemas.products import ProductCreateRequest

    class _DupCursor(_SaveCursor):
        def fetchone(self):
            return (1,)

    conn = _SaveConn((0,))
    conn.cur = _DupCursor((0,))
    with pytest.raises(ProductSaveConflict):
        create_product(conn, ProductCreateRequest(primary_code="DUP"))
    assert conn.rolled_back is True
    assert conn.committed is False


def test_create_product_writes_template_id():
    """Выбранный шаблон пишется в prd_TemplateID при создании (create-only 011)."""
    from app.repositories.products_repo import create_product
    from app.schemas.products import ProductCreateRequest

    conn = _SaveConn((0,))
    payload = ProductCreateRequest(primary_code="NEW-T", template_id=3)
    assert create_product(conn, payload) == 1
    assert any(
        "FROM dbo.LV_ProductTemplate WHERE ptn_ID" in sql and params == (3,)
        for sql, params in conn.cur.statements
    )
    card_insert = next(
        params
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_Product (")
    )
    assert card_insert[-2] == 3
    assert conn.committed is True


def test_create_product_rejects_unknown_template():
    from app.repositories.products_repo import ProductSaveConflict, create_product
    from app.schemas.products import ProductCreateRequest

    class _NoTplCursor(_SaveCursor):
        def fetchone(self):
            if "FROM dbo.LV_ProductTemplate WHERE ptn_ID" in self.last_sql:
                return None
            return super().fetchone()

    conn = _SaveConn((0,))
    conn.cur = _NoTplCursor((0,))
    with pytest.raises(ProductSaveConflict):
        create_product(conn, ProductCreateRequest(primary_code="NEW-X", template_id=999))
    assert conn.rolled_back is True
    assert conn.committed is False


def test_delete_product_removes_card_and_units():
    """Удаление снимает карточку и единицы после проверок ссылок."""
    from app.repositories.products_repo import delete_product

    conn = _SaveConn((5,))
    assert delete_product(conn, 5) is True
    assert conn.committed is True
    assert conn.rolled_back is False
    sql_text = " ".join(sql for sql, _ in conn.cur.statements)
    assert "SELECT TOP 1 1 FROM dbo.LV_Stock WHERE stk_ProductID = ?" in sql_text
    for table in (
        "LV_ProductLang",
        "LV_ProductLS",
        "LV_ItemPackTypeHierarchy",
        "LV_ItemPackType",
        "LV_ItemUnitPacking",
        "LV_ItemUnitConversion",
        "LV_ItemUnit",
        "LV_Product",
    ):
        assert f"DELETE FROM dbo.{table}" in sql_text


def test_delete_product_missing_returns_false():
    from app.repositories.products_repo import delete_product

    conn = _SaveConn(None)
    assert delete_product(conn, 999) is False
    assert conn.rolled_back is True
    assert conn.committed is False


def test_delete_product_in_use_conflicts():
    """Товар с остатками не удаляется: страж ссылок даёт 409."""
    from app.repositories.products_repo import ProductSaveConflict, delete_product

    class _UsedCursor(_SaveCursor):
        def fetchone(self):
            if "FROM dbo.LV_Stock " in self.last_sql:
                return (1,)
            return super().fetchone()

    conn = _SaveConn((5,))
    conn.cur = _UsedCursor((5,))
    with pytest.raises(ProductSaveConflict):
        delete_product(conn, 5)
    assert conn.rolled_back is True
    assert conn.committed is False
    assert not any(sql.startswith("DELETE") for sql, _ in conn.cur.statements)


class _SaveCursor:
    def __init__(self, product_row):
        self.product_row = product_row
        self.statements = []
        self.rowcount = 1

    def execute(self, sql, *params):
        self.statements.append((sql, params))
        self.last_sql = sql
        return self

    def fetchone(self):
        if "ISNULL(MAX(" in self.last_sql:
            return (1,)
        if "FROM dbo.LV_Product WITH" in self.last_sql:
            return self.product_row
        if "FROM dbo.LV_ProductTemplate WHERE ptn_ID" in self.last_sql:
            return (1,)
        if "FROM dbo.LV_StockReserveReason WHERE srr_ID" in self.last_sql:
            return (1,)
        if "FROM dbo.COM_LogisticUnit WHERE lou_ID" in self.last_sql:
            return (2,)
        if "FROM dbo.COM_LogisticSite WHERE los_ID" in self.last_sql:
            return (1,)
        if "SELECT pls_LogisticSiteID FROM dbo.LV_ProductLS" in self.last_sql:
            return (2,)
        return None

    def fetchall(self):
        if "FROM dbo.COM_LogisticSite" in self.last_sql:
            return [(2,)]
        if "FROM dbo.LV_ProductLS WHERE pls_ProductID" in self.last_sql:
            return [(7,)]
        if "FROM dbo.LV_StorageSystems" in self.last_sql:
            return [(1,), (2,)]
        if "FROM dbo.LV_StockAttributes" in self.last_sql:
            return [(1,), (2,), (3,)]
        if "FROM dbo.LV_ProductStoreSys WHERE pss_ProductID" in self.last_sql:
            return [(9,)]
        return []


class _SaveConn:
    def __init__(self, product_row):
        self.cur = _SaveCursor(product_row)
        self.committed = False
        self.rolled_back = False

    def cursor(self):
        return self.cur

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


def test_save_product_commits_one_transaction():
    """Сохранение пишет карточку и завершается одним commit."""
    from app.repositories.products_repo import save_product
    from app.schemas.products import ProductSaveRequest

    conn = _SaveConn((0,))
    payload = ProductSaveRequest(
        primary_code="PRDTEST004", description="Новое имя", owners=[14]
    )
    assert save_product(conn, 5, payload) is True
    assert conn.committed is True
    assert conn.rolled_back is False
    sql_text = " ".join(sql for sql, _ in conn.cur.statements)
    assert "UPDATE dbo.LV_Product SET" in sql_text
    assert "UPDATE dbo.LV_ProductLang" in sql_text
    assert "INSERT INTO dbo.LV_ProductDepositor" in sql_text
    assert "prd_TemplateID" not in sql_text  # create-only: UPDATE шаблон не трогает


def test_save_product_missing_returns_false():
    from app.repositories.products_repo import save_product
    from app.schemas.products import ProductSaveRequest

    conn = _SaveConn(None)
    assert save_product(conn, 999, ProductSaveRequest()) is False
    assert conn.rolled_back is True
    assert conn.committed is False


def test_save_product_rejects_duplicate_code():
    from app.repositories.products_repo import ProductSaveConflict, save_product
    from app.schemas.products import ProductSaveRequest

    class _DupCursor(_SaveCursor):
        def fetchone(self):
            return (1,)

    conn = _SaveConn((0,))
    conn.cur = _DupCursor((0,))
    with pytest.raises(ProductSaveConflict):
        save_product(conn, 5, ProductSaveRequest(primary_code="DUP"))
    assert conn.rolled_back is True


def test_attribute_order_only_for_several_values():
    from app.repositories.products_repo import attribute_order

    assert attribute_order({1: 1}, 1, 5) is None
    assert attribute_order({1: 2}, 1, 5) == 5
    assert attribute_order({}, None, 3) is None


def test_save_product_writes_template_flag_ref_val_and_site():
    """E1–E3: prd_TemplateLED, prd_LotLastSeqRefVal, pls_LogisticSiteID пишутся."""
    from app.repositories.products_repo import save_product
    from app.schemas.products import ProductSaveLSRow, ProductSaveRequest

    conn = _SaveConn((0,))
    payload = ProductSaveRequest(
        primary_code="PRDTEST004",
        template_flag=True,
        lot_last_seq_ref_val="100",
        ls_rows=[ProductSaveLSRow(id=7, logistic_site_id=2, retention_percent=12.5)],
    )
    assert save_product(conn, 5, payload) is True
    product_sql, product_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("UPDATE dbo.LV_Product SET")
    )
    assert "prd_TemplateLED = ?" in product_sql
    assert "prd_LotLastSeqRefVal = ?" in product_sql
    assert "prd_TemplateID" not in product_sql  # create-only (011), при UPDATE не пишется
    assert 1 in product_params and "100" in product_params
    ls_sql, ls_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("UPDATE dbo.LV_ProductLS SET")
    )
    assert "pls_LogisticSiteID = ?" in ls_sql
    assert ls_params[0] == 2


def test_save_product_rejects_inv_and_extra_inv_together():
    """E6: «в учёте запаса» и «в расширенном учёте» одновременно — отказ (014)."""
    from app.repositories.products_repo import ProductSaveConflict, save_product
    from app.schemas.products import ProductSaveRequest, ProductSaveStockAttributeRow

    conn = _SaveConn((0,))
    payload = ProductSaveRequest(
        stock_attributes=[
            ProductSaveStockAttributeRow(
                attribute_id=1, use_in_inv=True, use_in_extra_inv=True
            )
        ]
    )
    with pytest.raises(ProductSaveConflict):
        save_product(conn, 5, payload)
    assert conn.rolled_back is True
    assert conn.committed is False


def test_save_request_rejects_zero_owner_and_overflow_retention():
    """E5/E7: владелец 0 и процент вне numeric(6,3) отклоняются схемой."""
    from pydantic import ValidationError

    from app.schemas.products import ProductSaveLSRow, ProductSaveRequest

    with pytest.raises(ValidationError):
        ProductSaveRequest(owners=[0])
    with pytest.raises(ValidationError):
        ProductSaveLSRow(id=1, retention_percent=1000)
    assert ProductSaveLSRow(id=1, retention_percent=999.999).retention_percent == 999.999


def test_product_write_rejects_bad_id():
    from app.api.v1.products import delete_product, save_product
    from app.schemas.products import ProductSaveRequest

    with pytest.raises(HTTPException) as save_err:
        save_product(0, ProductSaveRequest())
    assert save_err.value.status_code == 422
    with pytest.raises(HTTPException) as delete_err:
        delete_product(0)
    assert delete_err.value.status_code == 422


# --- «Единицы измерения - Управление» (013): CRUD единицы товара ---


class _UnitCursor:
    """Фейк под CRUD единиц: ответы fetchone/fetchall по фрагменту SQL."""

    def __init__(self, responses=None):
        self.responses = responses or {}
        self.statements = []
        self.last_sql = ""

    def execute(self, sql, *params):
        self.statements.append((sql, params))
        self.last_sql = sql
        return self

    def _match(self):
        for fragment, value in self.responses.items():
            if fragment in self.last_sql:
                return value
        return None

    def fetchone(self):
        if "ISNULL(MAX(" in self.last_sql:
            return (1,)
        value = self._match()
        return value[0] if isinstance(value, list) else value

    def fetchall(self):
        value = self._match()
        return value if isinstance(value, list) else []


class _UnitConn:
    def __init__(self, responses=None):
        self.cur = _UnitCursor(responses)
        self.committed = False
        self.rolled_back = False

    def cursor(self):
        return self.cur

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


def _unit_responses(**overrides):
    responses = {
        "FROM dbo.LV_Product WITH": (0,),
        "FROM dbo.LV_Unit WHERE unt_ID": (1,),
        "FROM dbo.LV_ItemUnitUseLevel WHERE": (1,),
        "SELECT COUNT(*) FROM dbo.LV_ItemUnit": (0,),
        "FROM dbo.LV_ItemUnit WITH": (0, 5),
        "SELECT 1 FROM dbo.LV_ItemUnit WHERE itu_ID = ? AND itu_ProductID": (1,),
    }
    responses.update(overrides)
    return responses


def test_create_product_unit_first_unit_becomes_minimum():
    """Первая единица товара — минимальная; «держать на складе» гасится при
    способе использования 1; создаётся строка типа упаковки."""
    from app.repositories.products_repo import create_product_unit
    from app.schemas.products import ProductUnitSaveRequest

    conn = _UnitConn(_unit_responses())
    payload = ProductUnitSaveRequest(
        unit_id=5, use_level_id=1, alternate_stock=True, is_minimum=False
    )
    assert create_product_unit(conn, 5, payload) == 1
    assert conn.committed is True and conn.rolled_back is False
    insert_sql, insert_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ItemUnit (")
    )
    assert "itu_ConsumerUnitLED" in insert_sql
    # порядок: itu_ID, itu_ProductID, itu_UnitID, itu_UseLevelID,
    # itu_AlternateStockUnitLED, itu_ConsumerUnitLED, ...
    assert insert_params[2] == 5 and insert_params[3] == 1
    assert insert_params[4] == 0  # alternate_stock погашен при уровне 1
    assert insert_params[5] == 1  # первая единица стала минимальной
    assert any(
        sql.startswith("INSERT INTO dbo.LV_ItemPackType (")
        for sql, _ in conn.cur.statements
    )


def test_create_product_unit_duplicate_conflict():
    from app.repositories.products_repo import ProductSaveConflict, create_product_unit
    from app.schemas.products import ProductUnitSaveRequest

    conn = _UnitConn(
        _unit_responses(
            **{
                "SELECT 1 FROM dbo.LV_ItemUnit WHERE itu_ProductID = ? AND itu_UnitID": (1,),
            }
        )
    )
    with pytest.raises(ProductSaveConflict):
        create_product_unit(conn, 5, ProductUnitSaveRequest(unit_id=5, use_level_id=1))
    assert conn.rolled_back is True and conn.committed is False
    assert not any(sql.startswith("INSERT") for sql, _ in conn.cur.statements)


def test_create_product_unit_requires_minimum():
    """Вторая единица без признака минимальной, когда минимальной нет — отказ."""
    from app.repositories.products_repo import ProductSaveConflict, create_product_unit
    from app.schemas.products import ProductUnitSaveRequest

    conn = _UnitConn(
        _unit_responses(**{"SELECT COUNT(*) FROM dbo.LV_ItemUnit": (2,)})
    )
    with pytest.raises(ProductSaveConflict):
        create_product_unit(conn, 5, ProductUnitSaveRequest(unit_id=6, use_level_id=1))
    assert conn.rolled_back is True


def test_create_product_unit_minimum_clears_other_flags():
    from app.repositories.products_repo import create_product_unit
    from app.schemas.products import ProductUnitSaveRequest

    conn = _UnitConn(
        _unit_responses(**{"SELECT COUNT(*) FROM dbo.LV_ItemUnit": (2,)})
    )
    payload = ProductUnitSaveRequest(unit_id=6, use_level_id=1, is_minimum=True)
    assert create_product_unit(conn, 5, payload) == 1
    assert any(
        sql.startswith("UPDATE dbo.LV_ItemUnit SET itu_ConsumerUnitLED = 0")
        for sql, _ in conn.cur.statements
    )


def test_create_product_unit_hierarchy_foreign_child_conflicts():
    from app.repositories.products_repo import ProductSaveConflict, create_product_unit
    from app.schemas.products import (
        ProductUnitHierarchySaveRow,
        ProductUnitSaveRequest,
    )

    conn = _UnitConn(
        _unit_responses(
            **{"SELECT 1 FROM dbo.LV_ItemUnit WHERE itu_ID = ? AND itu_ProductID": None}
        )
    )
    payload = ProductUnitSaveRequest(
        unit_id=5,
        use_level_id=1,
        hierarchy=[ProductUnitHierarchySaveRow(child_item_unit_id=77, quantity=4)],
    )
    with pytest.raises(ProductSaveConflict):
        create_product_unit(conn, 5, payload)
    assert conn.rolled_back is True


def test_create_product_unit_hierarchy_cycle_conflicts():
    """Коробка — предок единицы: подъём по родителям находит цикл."""
    from app.repositories.products_repo import ProductSaveConflict, create_product_unit
    from app.schemas.products import (
        ProductUnitHierarchySaveRow,
        ProductUnitSaveRequest,
    )

    conn = _UnitConn(
        _unit_responses(
            **{"SELECT TOP 1 iph_ParentItemUnitID": (7,)},
        )
    )
    payload = ProductUnitSaveRequest(
        unit_id=5,
        use_level_id=1,
        hierarchy=[ProductUnitHierarchySaveRow(child_item_unit_id=7, quantity=4)],
    )
    with pytest.raises(ProductSaveConflict):
        create_product_unit(conn, 5, payload)
    assert conn.rolled_back is True


def test_save_product_unit_updates_pack_and_hierarchy():
    from app.repositories.products_repo import save_product_unit
    from app.schemas.products import (
        ProductUnitHierarchySaveRow,
        ProductUnitPackType,
        ProductUnitSaveRequest,
    )

    conn = _UnitConn(
        _unit_responses(**{"SELECT TOP 1 ipt_ID": (3,)})
    )
    payload = ProductUnitSaveRequest(
        unit_id=6,
        use_level_id=1,
        is_minimum=True,
        pack_type=ProductUnitPackType(container=True, sscc_code=2, length=120),
        hierarchy=[ProductUnitHierarchySaveRow(child_item_unit_id=7, quantity=4, layers=2)],
    )
    assert save_product_unit(conn, 5, 10, payload) is True
    assert conn.committed is True and conn.rolled_back is False
    sql_text = " ".join(sql for sql, _ in conn.cur.statements)
    assert "UPDATE dbo.LV_ItemUnit SET" in sql_text
    assert "UPDATE dbo.LV_ItemPackType SET" in sql_text
    assert (
        "DELETE FROM dbo.LV_ItemPackTypeHierarchy WHERE iph_ParentItemUnitID = ?"
        in sql_text
    )
    hierarchy_inserts = [
        params
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ItemPackTypeHierarchy")
    ]
    assert len(hierarchy_inserts) == 1
    assert hierarchy_inserts[0][1:5] == (10, 7, 4, 2)


def test_save_product_unit_missing_returns_false():
    from app.repositories.products_repo import save_product_unit
    from app.schemas.products import ProductUnitSaveRequest

    conn = _UnitConn(_unit_responses(**{"FROM dbo.LV_ItemUnit WITH": None}))
    assert (
        save_product_unit(conn, 5, 999, ProductUnitSaveRequest(unit_id=5, use_level_id=1))
        is False
    )
    assert conn.rolled_back is True and conn.committed is False


def test_save_product_unit_cannot_drop_last_minimum():
    from app.repositories.products_repo import ProductSaveConflict, save_product_unit
    from app.schemas.products import ProductUnitSaveRequest

    conn = _UnitConn(
        _unit_responses(**{"SELECT COUNT(*) FROM dbo.LV_ItemUnit": (2,)})
    )
    payload = ProductUnitSaveRequest(unit_id=5, use_level_id=1, is_minimum=False)
    with pytest.raises(ProductSaveConflict):
        save_product_unit(conn, 5, 10, payload)
    assert conn.rolled_back is True


def test_delete_product_unit_removes_rows_after_guards():
    from app.repositories.products_repo import delete_product_unit

    conn = _UnitConn(_unit_responses())
    assert delete_product_unit(conn, 5, 10) is True
    assert conn.committed is True and conn.rolled_back is False
    sql_text = " ".join(sql for sql, _ in conn.cur.statements)
    assert "SELECT TOP 1 1 FROM dbo.LV_Stock WHERE stk_CUItemUnitID = ?" in sql_text
    assert "SELECT TOP 1 1 FROM dbo.LV_ProductBarcode WHERE pbc_ItemUnitID = ?" in sql_text
    assert "SELECT TOP 1 1 FROM dbo.LV_ProductLS WHERE pls_ReplItemUnitID = ?" in sql_text
    for table in (
        "LV_ItemPackTypeHierarchy",
        "LV_ItemPackType",
        "LV_ItemUnitPacking",
        "LV_ItemUnitConversion",
        "LV_ItemUnit",
    ):
        assert f"DELETE FROM dbo.{table}" in sql_text


def test_delete_product_unit_minimum_with_others_conflicts():
    from app.repositories.products_repo import ProductSaveConflict, delete_product_unit

    conn = _UnitConn(
        _unit_responses(
            **{
                "FROM dbo.LV_ItemUnit WITH": (1, 5),
                "SELECT COUNT(*) FROM dbo.LV_ItemUnit": (2,),
            }
        )
    )
    with pytest.raises(ProductSaveConflict):
        delete_product_unit(conn, 5, 10)
    assert conn.rolled_back is True
    assert not any(sql.startswith("DELETE") for sql, _ in conn.cur.statements)


def test_delete_product_unit_in_use_conflicts():
    from app.repositories.products_repo import ProductSaveConflict, delete_product_unit

    conn = _UnitConn(
        _unit_responses(**{"SELECT TOP 1 1 FROM dbo.LV_Stock ": (1,)})
    )
    with pytest.raises(ProductSaveConflict):
        delete_product_unit(conn, 5, 10)
    assert conn.rolled_back is True
    assert not any(sql.startswith("DELETE") for sql, _ in conn.cur.statements)


def test_get_product_unit_maps_three_tabs():
    from app.repositories.products_repo import get_product_unit

    unit_row = (
        10, 5, "PCS", "Штука", 1, "OnStockPackType", "Иерархия типов упаковки",
        0, 1, 0, 0, 0, 0, 0, 0, 0,
        0, 0, 0, 1, 10.5, -2.5, 1, 0, 0, 3.0,
        1, 3, "Receipt", "Приход",
    )
    pack_row = (1, 2, 8, 120, 80, 100, 1, 0.96, 10, 1, 0, 5.5, 100, 9)
    conn = _UnitConn(
        {
            "FROM dbo.LV_ItemUnit itu": unit_row,
            "FROM dbo.LV_ItemPackType WHERE": pack_row,
            "FROM dbo.LV_ItemPackTypeHierarchy h": [(1, 7, "PCS", "Штука", 4, 2)],
        }
    )
    data = get_product_unit(conn, 5, 10)
    assert data is not None
    assert data["general"]["unit"] == "PCS - Штука"
    assert data["general"]["use_level"] == "Иерархия типов упаковки"
    assert data["general"]["is_minimum"] is True
    assert data["extra"]["stock_control"] is True
    assert data["extra"]["var_upper_limit"] == 10.5
    assert data["extra"]["var_percent"] is True
    assert data["extra"]["exceed_order_limit"] == 3.0
    assert data["general"]["record_per_unit"] is True
    assert data["general"]["record_in_trans_type_id"] == 3
    assert data["general"]["record_in_trans_type"] == "Приход"
    assert data["pack_type"]["container"] is True
    assert data["pack_type"]["sscc_code"] == 2
    assert data["pack_type"]["length_unit_id"] == 1
    assert data["pack_type"]["weight_unit_id"] == 9
    assert data["hierarchy"] == [
        {"id": 1, "child_item_unit_id": 7, "child": "PCS - Штука", "quantity": 4, "layers": 2}
    ]
    assert all("SELECT *" not in sql for sql, _ in conn.cur.statements)


def test_get_product_unit_missing_returns_none():
    from app.repositories.products_repo import get_product_unit

    conn = _UnitConn({})
    assert get_product_unit(conn, 5, 999) is None


def test_unit_save_request_bounds():
    from pydantic import ValidationError

    from app.schemas.products import (
        ProductUnitHierarchySaveRow,
        ProductUnitPackType,
        ProductUnitSaveRequest,
    )

    with pytest.raises(ValidationError):
        ProductUnitSaveRequest(unit_id=0, use_level_id=1)
    with pytest.raises(ValidationError):
        ProductUnitHierarchySaveRow(child_item_unit_id=7, quantity=0)
    with pytest.raises(ValidationError):
        ProductUnitSaveRequest(unit_id=5, use_level_id=1, var_upper_limit=1e16)
    with pytest.raises(ValidationError):
        ProductUnitPackType(length=1e14)
    ok = ProductUnitSaveRequest(
        unit_id=5,
        use_level_id=1,
        hierarchy=[ProductUnitHierarchySaveRow(child_item_unit_id=7, quantity=0.5)],
    )
    assert ok.hierarchy[0].quantity == 0.5
    assert ok.pack_type.container is False


def test_unit_api_rejects_bad_ids():
    from app.api.v1.products import (
        create_product_unit,
        delete_product_unit,
        get_product_unit_card,
        save_product_unit,
    )
    from app.schemas.products import ProductUnitSaveRequest

    payload = ProductUnitSaveRequest(unit_id=5, use_level_id=1)
    for call, args in (
        (get_product_unit_card, (0, 1)),
        (create_product_unit, (0, payload)),
        (save_product_unit, (1, 0, payload)),
        (delete_product_unit, (1, 0)),
    ):
        with pytest.raises(HTTPException) as err:
            call(*args)
        assert err.value.status_code == 422


def test_save_product_writes_extra_tab_fields_and_tables():
    """Вкладка «Дополнительно»: причина блокировки, этикетка, подразделение,
    приоритет типов ячеек и значения атрибутов блокировки (2026-12-28)."""
    from app.repositories.products_repo import save_product
    from app.schemas.products import (
        ProductSaveLSRow,
        ProductSaveRequest,
        ProductSaveRetainRow,
        ProductSaveStoreSysRow,
    )

    conn = _SaveConn((0,))
    payload = ProductSaveRequest(
        primary_code="PRDTEST004",
        receipt_reserve_reason_id=1,
        qty_per_order_label=2.5,
        ls_rows=[ProductSaveLSRow(id=7, logistic_site_id=2, default_lu_id=7)],
        store_sys_rows=[
            ProductSaveStoreSysRow(storage_system_id=1, priority=3),
            ProductSaveStoreSysRow(id=9, storage_system_id=2, priority=2),
        ],
        retain_rows=[ProductSaveRetainRow(attribute_id=1, code="01", value="X")],
    )
    assert save_product(conn, 5, payload) is True
    assert conn.committed is True
    sql_text = " ".join(sql for sql, _ in conn.cur.statements)
    assert "prd_ReceiptReserveReasonID = ?" in sql_text
    assert "prd_QtyPerOrderLabel = ?" in sql_text
    assert "pls_DefaultLUID = ?" in sql_text
    assert "INSERT INTO dbo.LV_ProductStoreSys" in sql_text
    assert "UPDATE dbo.LV_ProductStoreSys" in sql_text
    assert "INSERT INTO dbo.LV_ProdStockAttrValRetain" in sql_text
    store_insert = next(
        params for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ProductStoreSys")
    )
    assert store_insert[2:4] == (1, 3)  # тип ячейки и «Приоритеты» из payload
    store_update = next(
        params for sql, params in conn.cur.statements
        if sql.startswith("UPDATE dbo.LV_ProductStoreSys")
    )
    assert store_update == (2, 2, 9, 5)
    retain_insert = next(
        params for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ProdStockAttrValRetain")
    )
    assert retain_insert[2:5] == (1, "01", "X")


def test_save_product_rejects_unknown_reserve_reason():
    from app.repositories.products_repo import ProductSaveConflict, save_product
    from app.schemas.products import ProductSaveRequest

    class _NoReasonCursor(_SaveCursor):
        def fetchone(self):
            if "FROM dbo.LV_StockReserveReason WHERE srr_ID" in self.last_sql:
                return None
            return super().fetchone()

    conn = _SaveConn((0,))
    conn.cur = _NoReasonCursor((0,))
    with pytest.raises(ProductSaveConflict):
        save_product(conn, 5, ProductSaveRequest(receipt_reserve_reason_id=99))
    assert conn.rolled_back is True


def test_save_product_rejects_department_of_other_site():
    from app.repositories.products_repo import ProductSaveConflict, save_product
    from app.schemas.products import ProductSaveLSRow, ProductSaveRequest

    class _OtherSiteCursor(_SaveCursor):
        def fetchone(self):
            if "FROM dbo.COM_LogisticUnit WHERE lou_ID" in self.last_sql:
                return (99,)
            return super().fetchone()

    conn = _SaveConn((0,))
    conn.cur = _OtherSiteCursor((0,))
    with pytest.raises(ProductSaveConflict):
        save_product(
            conn,
            5,
            ProductSaveRequest(
                ls_rows=[ProductSaveLSRow(id=7, logistic_site_id=2, default_lu_id=7)]
            ),
        )
    assert conn.rolled_back is True


def test_save_product_inserts_and_deletes_ls_rows():
    """*-строка комплексов: INSERT новой строки и DELETE убранной (2026-12-28)."""
    from app.repositories.products_repo import save_product
    from app.schemas.products import ProductSaveLSRow, ProductSaveRequest

    conn = _SaveConn((0,))
    payload = ProductSaveRequest(
        ls_rows=[ProductSaveLSRow(logistic_site_id=2, default_lu_id=7)],
    )
    assert save_product(conn, 5, payload) is True
    sql_text = " ".join(sql for sql, _ in conn.cur.statements)
    assert "INSERT INTO dbo.LV_ProductLS" in sql_text
    assert "DELETE FROM dbo.LV_ProductLS WHERE pls_ID = ?" in sql_text
    ls_insert = next(
        params for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ProductLS")
    )
    assert ls_insert[2] == 2 and ls_insert[13] == 7


def test_save_product_rejects_duplicate_site():
    from app.repositories.products_repo import ProductSaveConflict, save_product
    from app.schemas.products import ProductSaveLSRow, ProductSaveRequest

    conn = _SaveConn((0,))
    with pytest.raises(ProductSaveConflict):
        save_product(
            conn,
            5,
            ProductSaveRequest(
                ls_rows=[
                    ProductSaveLSRow(id=7, logistic_site_id=2),
                    ProductSaveLSRow(logistic_site_id=2),
                ]
            ),
        )
    assert conn.rolled_back is True


def test_save_product_rejects_ls_delete_with_stock():
    from app.repositories.products_repo import ProductSaveConflict, save_product
    from app.schemas.products import ProductSaveRequest

    class _StockCursor(_SaveCursor):
        def fetchone(self):
            if "FROM dbo.LV_Stock WHERE stk_ProductID" in self.last_sql:
                return (1,)
            return super().fetchone()

    conn = _SaveConn((0,))
    conn.cur = _StockCursor((0,))
    with pytest.raises(ProductSaveConflict):
        save_product(conn, 5, ProductSaveRequest(ls_rows=[]))
    assert conn.rolled_back is True


def test_create_product_writes_extra_tab_rows():
    from app.repositories.products_repo import create_product
    from app.schemas.products import (
        ProductCreateRequest,
        ProductSaveLSRow,
        ProductSaveRetainRow,
        ProductSaveStoreSysRow,
    )

    conn = _SaveConn((0,))
    payload = ProductCreateRequest(
        primary_code="PWEXTRA01",
        ls_rows=[ProductSaveLSRow(logistic_site_id=2, default_lu_id=7, safety_stock=5)],
        store_sys_rows=[ProductSaveStoreSysRow(storage_system_id=2, priority=4)],
        retain_rows=[ProductSaveRetainRow(attribute_id=3, code="02", value="Y")],
    )
    new_id = create_product(conn, payload)
    assert new_id == 1
    ls_insert = next(
        params for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ProductLS")
    )
    assert ls_insert[2] == 2 and ls_insert[6] == 5 and ls_insert[13] == 7
    store_insert = next(
        params for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ProductStoreSys")
    )
    assert store_insert[2:4] == (2, 4)
    retain_insert = next(
        params for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ProdStockAttrValRetain")
    )
    assert retain_insert[2:5] == (3, "02", "Y")
    assert conn.committed is True


def test_create_product_rejects_unknown_storage_system():
    from app.repositories.products_repo import ProductSaveConflict, create_product
    from app.schemas.products import ProductCreateRequest, ProductSaveStoreSysRow

    class _NoSysCursor(_SaveCursor):
        def fetchall(self):
            if "FROM dbo.LV_StorageSystems" in self.last_sql:
                return []
            return super().fetchall()

    conn = _SaveConn((0,))
    conn.cur = _NoSysCursor((0,))
    with pytest.raises(ProductSaveConflict):
        create_product(
            conn,
            ProductCreateRequest(
                primary_code="PWEXTRA02",
                store_sys_rows=[ProductSaveStoreSysRow(storage_system_id=99)],
            ),
        )
    assert conn.rolled_back is True


def test_delete_product_removes_extra_tab_tables():
    from app.repositories.products_repo import delete_product

    conn = _SaveConn((5,))
    assert delete_product(conn, 5) is True
    sql_text = " ".join(sql for sql, _ in conn.cur.statements)
    assert "DELETE FROM dbo.LV_ProductStoreSys WHERE pss_ProductID = ?" in sql_text
    assert "DELETE FROM dbo.LV_ProdStockAttrValRetain WHERE psr_ProductID = ?" in sql_text


# --- Задача 7: «Ввести на единицу» / «Тип складской операции» (013)
# и «Преобразование единиц» вкладки товара (012, LV_ItemUnitConversion). ---


def test_create_product_unit_writes_record_fields():
    from app.repositories.products_repo import create_product_unit
    from app.schemas.products import ProductUnitSaveRequest

    conn = _UnitConn(
        _unit_responses(**{"FROM dbo.LV_TransactionType WHERE trt_ID": (1,)})
    )
    payload = ProductUnitSaveRequest(
        unit_id=5, use_level_id=1, record_per_unit=True, record_in_trans_type_id=3
    )
    assert create_product_unit(conn, 5, payload) == 1
    insert_sql, insert_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ItemUnit (")
    )
    assert "itu_RecordPerUnitLED" in insert_sql
    assert "itu_RecordInTransTypeID" in insert_sql
    assert insert_params[13] == 1 and insert_params[14] == 3


def test_create_product_unit_record_off_clears_trans_type():
    from app.repositories.products_repo import create_product_unit
    from app.schemas.products import ProductUnitSaveRequest

    conn = _UnitConn(_unit_responses())
    payload = ProductUnitSaveRequest(
        unit_id=5, use_level_id=1, record_per_unit=False, record_in_trans_type_id=3
    )
    assert create_product_unit(conn, 5, payload) == 1
    insert_params = next(
        params
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ItemUnit (")
    )
    assert insert_params[13] == 0 and insert_params[14] is None


def test_create_product_unit_unknown_trans_type_conflicts():
    from app.repositories.products_repo import ProductSaveConflict, create_product_unit
    from app.schemas.products import ProductUnitSaveRequest

    conn = _UnitConn(_unit_responses())
    payload = ProductUnitSaveRequest(
        unit_id=5, use_level_id=1, record_per_unit=True, record_in_trans_type_id=99
    )
    with pytest.raises(ProductSaveConflict):
        create_product_unit(conn, 5, payload)
    assert conn.rolled_back is True and conn.committed is False


class _ConvCursor(_SaveCursor):
    def __init__(self, product_row, product_units, conv_rows, unit_exists):
        super().__init__(product_row)
        self.product_units = product_units
        self.conv_rows = conv_rows
        self.unit_exists = unit_exists

    def fetchone(self):
        if "FROM dbo.LV_Unit WHERE unt_ID" in self.last_sql:
            return (1,) if self.unit_exists else None
        return super().fetchone()

    def fetchall(self):
        if "SELECT itu_UnitID FROM dbo.LV_ItemUnit WHERE itu_ProductID" in self.last_sql:
            return self.product_units
        if "SELECT iuc_ID FROM dbo.LV_ItemUnitConversion WHERE iuc_ProductID" in self.last_sql:
            return self.conv_rows
        return super().fetchall()


class _ConvConn(_SaveConn):
    def __init__(self, product_units=None, conv_rows=None, unit_exists=True):
        super().__init__((0,))
        self.cur = _ConvCursor(
            (0,), product_units if product_units is not None else [(5,)],
            conv_rows if conv_rows is not None else [], unit_exists,
        )


def _conv_row(**overrides):
    from app.schemas.products import ProductSaveUnitConversionRow

    values = {
        "id": None,
        "converted_unit_id": 5,
        "reference_unit_id": 1,
        "conversion": 12,
        "conv_exponent": 0,
    }
    values.update(overrides)
    return ProductSaveUnitConversionRow(**values)


def test_save_product_syncs_unit_conversions():
    from app.repositories.products_repo import save_product
    from app.schemas.products import ProductSaveRequest

    conn = _ConvConn(product_units=[(5,)], conv_rows=[(9,)])
    payload = ProductSaveRequest(
        primary_code="PRDTEST004", unit_conversion_rows=[_conv_row()]
    )
    assert save_product(conn, 5, payload) is True
    assert conn.committed is True and conn.rolled_back is False
    insert_sql, insert_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_ItemUnitConversion")
    )
    assert "iuc_ConvertedUnitID" in insert_sql and "iuc_ConvExponent" in insert_sql
    assert insert_params == (1, 5, 5, 1, 12, 0, 0)
    delete_params = next(
        params
        for sql, params in conn.cur.statements
        if sql.startswith("DELETE FROM dbo.LV_ItemUnitConversion")
    )
    assert delete_params == (9, 5)


def test_save_product_conversions_update_keeps_row():
    from app.repositories.products_repo import save_product
    from app.schemas.products import ProductSaveRequest

    conn = _ConvConn(product_units=[(5,)], conv_rows=[(9,)])
    payload = ProductSaveRequest(
        primary_code="PRDTEST004",
        unit_conversion_rows=[_conv_row(id=9, conversion=24)],
    )
    assert save_product(conn, 5, payload) is True
    sql_text = " ".join(sql for sql, _ in conn.cur.statements)
    assert "UPDATE dbo.LV_ItemUnitConversion SET" in sql_text
    assert "DELETE FROM dbo.LV_ItemUnitConversion" not in sql_text
    assert "INSERT INTO dbo.LV_ItemUnitConversion" not in sql_text


def test_save_product_conversions_reject_foreign_unit():
    from app.repositories.products_repo import ProductSaveConflict, save_product
    from app.schemas.products import ProductSaveRequest

    conn = _ConvConn(product_units=[(5,)])
    payload = ProductSaveRequest(
        primary_code="PRDTEST004",
        unit_conversion_rows=[_conv_row(converted_unit_id=77)],
    )
    with pytest.raises(ProductSaveConflict):
        save_product(conn, 5, payload)
    assert conn.rolled_back is True and conn.committed is False


def test_save_product_conversions_reject_self_pair():
    from app.repositories.products_repo import ProductSaveConflict, save_product
    from app.schemas.products import ProductSaveRequest

    conn = _ConvConn(product_units=[(5,)])
    payload = ProductSaveRequest(
        primary_code="PRDTEST004",
        unit_conversion_rows=[_conv_row(reference_unit_id=5)],
    )
    with pytest.raises(ProductSaveConflict):
        save_product(conn, 5, payload)
    assert conn.rolled_back is True


def test_save_product_conversions_reject_duplicate_pair():
    from app.repositories.products_repo import ProductSaveConflict, save_product
    from app.schemas.products import ProductSaveRequest

    conn = _ConvConn(product_units=[(5,)])
    payload = ProductSaveRequest(
        primary_code="PRDTEST004",
        unit_conversion_rows=[_conv_row(), _conv_row(conversion=6)],
    )
    with pytest.raises(ProductSaveConflict):
        save_product(conn, 5, payload)
    assert conn.rolled_back is True


def test_save_product_conversions_reject_missing_reference():
    from app.repositories.products_repo import ProductSaveConflict, save_product
    from app.schemas.products import ProductSaveRequest

    conn = _ConvConn(product_units=[(5,)], unit_exists=False)
    payload = ProductSaveRequest(
        primary_code="PRDTEST004", unit_conversion_rows=[_conv_row()]
    )
    with pytest.raises(ProductSaveConflict):
        save_product(conn, 5, payload)
    assert conn.rolled_back is True


def test_unit_conversion_row_bounds():
    from pydantic import ValidationError

    from app.schemas.products import ProductSaveUnitConversionRow

    with pytest.raises(ValidationError):
        ProductSaveUnitConversionRow(
            converted_unit_id=5, reference_unit_id=1, conversion=0
        )
    with pytest.raises(ValidationError):
        ProductSaveUnitConversionRow(
            converted_unit_id=5, reference_unit_id=1, conversion=1e13
        )
    with pytest.raises(ValidationError):
        ProductSaveUnitConversionRow(
            converted_unit_id=0, reference_unit_id=1, conversion=1
        )
