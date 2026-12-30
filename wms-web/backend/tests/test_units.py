"""Тесты справочника единиц измерения (020/021, docs/modules/02-unit.md)."""
import pytest
from fastapi import HTTPException


class _DictCursor:
    """Фейк под справочник единиц: ответы fetchone/fetchall по фрагменту SQL."""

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


class _DictConn:
    def __init__(self, responses=None):
        self.cur = _DictCursor(responses)
        self.committed = False
        self.rolled_back = False

    def cursor(self):
        return self.cur

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


def _lookup_responses(**overrides):
    responses = {
        "FROM dbo.LV_UnitType WHERE utp_ID": (1,),
        "FROM dbo.LV_Dimension WHERE dim_ID": (1,),
        "FROM dbo.LV_ProductAttributes WHERE pat_ID": (1,),
        "FROM dbo.LV_Unit WITH": (27, 6, 0),
    }
    responses.update(overrides)
    return responses


def _payload(**overrides):
    from app.schemas.units import UnitSaveRequest

    data = {
        "code": "PWTEST",
        "description": "Тестовая единица",
        "short_description": "ТЕСТ",
        "type_id": 2,
        "dimension_id": 6,
    }
    data.update(overrides)
    return UnitSaveRequest(**data)


# --- Поиск и справочники ---


def test_list_unit_search_maps_rows_and_sort_whitelist():
    from app.repositories.units_repo import list_unit_search

    row = (
        13, "m", "метр", "м", 1, "BasicUnit", "Основная единица",
        1, 1, "Дистанция", 1.0, None, 2, 1,
    )
    conn = _DictConn({"SELECT u.unt_ID, u.unt_Code, ul.untl_Description": [row]})
    items = list_unit_search(conn, sort="code", direction="desc")
    assert items == [
        {
            "id": 13,
            "code": "m",
            "description": "метр",
            "short_description": "м",
            "type_id": 1,
            "type": "Основная единица",
            "dimension_id": 1,
            "dimension": "Дистанция",
            "conversion": 1.0,
            "conv_exponent": None,
            "rounding": 2,
            "is_base": True,
        }
    ]
    sql, _ = conn.cur.statements[-1]
    assert "ORDER BY u.unt_Code DESC, u.unt_ID" in sql

    conn = _DictConn({})
    list_unit_search(conn, sort="unt_Code; DROP TABLE")
    sql, _ = conn.cur.statements[-1]
    assert "ORDER BY u.unt_ID" in sql


def test_count_unit_search_uses_filters():
    from app.repositories.units_repo import count_unit_search

    conn = _DictConn({"SELECT COUNT_BIG(*)": [(28,)]})
    assert count_unit_search(conn, code="E", type_id=2, dimension_id=6) == 28
    _, params = conn.cur.statements[-1]
    assert params == ("E%", 2, 6)


def test_unit_dictionaries_buckets_units_by_dimension():
    from app.repositories.units_repo import list_unit_dictionaries

    conn = _DictConn(
        {
            "FROM dbo.LV_UnitType t": [
                (1, "BasicUnit", "Основная единица"),
                (2, "GenericUnit", "Общая единица"),
            ],
            "FROM dbo.LV_Dimension t": [(1, 1, "Дистанция"), (4, 4, "Вес")],
            "FROM dbo.LV_BasePackType t": [(1, "MA", "Паллета")],
            "FROM dbo.LV_Geometry t": [(1, "RECT", "Прямоугольный")],
            "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, u.unt_DimensionID": [
                (13, "m", "метр", 1, 1.0, None, 1),
                (9, "kg", "килограмм", 4, 1.0, None, 1),
                (24, "E-PAL", "европаллета", 6, None, None, 0),
            ],
            "FROM dbo.LV_ProductAttributes pa": [(3, "COLOR", "Цвет")],
            "FROM dbo.LV_ProductAttributeList pal": [(3, 3, "RED", "красный", None)],
            "SELECT pal_ID, pal_AttributeID, pal_Code FROM dbo.LV_ProductAttributeList": [],
            "FROM dbo.LV_Product p": [],
        }
    )
    data = list_unit_dictionaries(conn)
    assert data["unit_types"][0] == {"id": 1, "label": "Основная единица"}
    assert data["dimensions"][1] == {"id": 4, "label": "Вес"}
    assert data["base_pack_types"] == [{"id": 1, "label": "Паллета"}]
    assert data["geometries"] == [{"id": 1, "label": "Прямоугольный"}]
    assert [u["id"] for u in data["length_units"]] == [13]
    assert [u["id"] for u in data["weight_units"]] == [9]
    assert data["volume_units"] == []
    assert len(data["units"]) == 3
    assert data["units"][0]["is_base"] is True
    assert data["units"][0]["label"] == "m - метр"
    assert data["product_attributes"] == [
        {"id": 3, "label": "Цвет", "options": [{"value": "RED", "label": "RED - красный"}]}
    ]
    assert data["bond_products"] == []


def test_unit_dictionaries_attribute_parent_and_bond_products():
    from app.repositories.units_repo import list_unit_dictionaries

    conn = _DictConn(
        {
            "FROM dbo.LV_ProductAttributes pa": [
                (8, "SIZE_TYPE", "Тип размера"),
                (9, "SIZE", "Размер"),
            ],
            "FROM dbo.LV_ProductAttributeList pal": [
                (10, 8, "CLOTHES", "Одежда", None),
                (11, 9, "L", "Большой", 10),
            ],
            "SELECT pal_ID, pal_AttributeID, pal_Code FROM dbo.LV_ProductAttributeList": [
                (10, 8, "CLOTHES"),
                (11, 9, "L"),
            ],
            "FROM dbo.LV_Product p": [(501, "BOND", "Возвратный товар")],
        }
    )
    data = list_unit_dictionaries(conn)
    assert data["product_attributes"][0]["options"] == [
        {"value": "CLOTHES", "label": "CLOTHES - Одежда"}
    ]
    assert data["product_attributes"][1]["options"] == [
        {
            "value": "L",
            "label": "L - Большой",
            "parent_attribute_id": 8,
            "parent_value": "CLOTHES",
        }
    ]
    assert data["bond_products"] == [{"id": 501, "label": "BOND - Возвратный товар"}]


# --- Карточка ---


def test_get_unit_maps_three_tabs():
    from app.repositories.units_repo import get_unit

    pack = (
        1, 1, 1.2, 0.8, 0.15, 13, 0.144, 10, 25.0, 9,
        1000.0, None, None, None, None, 0, 1, 0, 1, 0, 0, 0, 0, 0,
        2.5, 1, 501, 1, "LOT",
    )
    conn = _DictConn(
        {
            "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, ul.untl_ShortDescription": [
                (24, "E-PAL", "европаллета", "ЕП", 2, 6, None, None, 0, 0, 1)
            ],
            "FROM dbo.LV_StandardPackType WHERE sdp_UnitID": [pack],
            "FROM dbo.LV_PackProdAttrValue ppv": [(5, 3, "COLOR", "Цвет", "RED")],
            "FROM dbo.LV_Dimension d": [(24, "европаллета")],
        }
    )
    data = get_unit(conn, 24)
    assert data["general"] == {
        "unt_id": 24,
        "code": "E-PAL",
        "description": "европаллета",
        "short_description": "ЕП",
        "type_id": 2,
        "dimension_id": 6,
        "conversion": None,
        "conv_exponent": None,
        "rounding": 0,
        "is_base": False,
        "variable_dead_weight": True,
        "is_dimension_base": True,
        "dimension_base_unit": "европаллета",
    }
    assert data["pack_type"]["base_pack_type_id"] == 1
    assert data["pack_type"]["volume"] == 0.144
    assert data["pack_type"]["container"] is True
    assert data["pack_type"]["retain_empty"] is True
    assert data["pack_type"]["single_item"] is False
    assert data["pack_type"]["weight_deviation"] == 2.5
    assert data["pack_type"]["wdev_percent"] is True
    assert data["pack_type"]["bond_item_id"] == 501
    assert data["pack_type"]["keep_empty_bond_in_loc"] is True
    assert data["pack_type"]["single_attr_per_item"] == "LOT"
    assert data["attributes"] == [
        {"id": 5, "attribute_id": 3, "attribute": "Цвет", "value": "RED"}
    ]


def test_get_unit_without_pack_row_gives_defaults():
    from app.repositories.units_repo import get_unit
    from app.schemas.units import UnitDetailResponse

    conn = _DictConn(
        {
            "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, ul.untl_ShortDescription": [
                (9, "kg", "килограмм", "кг", 1, 4, 1.0, None, 3, 1, 0)
            ],
        }
    )
    data = get_unit(conn, 9)
    assert data["pack_type"] == {} and data["attributes"] == []
    response = UnitDetailResponse(**data)
    assert response.pack_type.container is False
    assert response.pack_type.length is None
    assert response.general.is_base is True


def test_get_unit_dimension_base_fields():
    from app.repositories.units_repo import get_unit

    # E-PAL — базовая единица размерности 6 (dim_BaseUnitID = 24).
    conn = _DictConn(
        {
            "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, ul.untl_ShortDescription": [
                (24, "E-PAL", "евро-паллета", "E-PAL", 1, 6, 1.0, 0, 0, 1, 0)
            ],
            "FROM dbo.LV_Dimension d": [(24, "евро-паллета")],
        }
    )
    data = get_unit(conn, 24)
    assert data["general"]["is_dimension_base"] is True
    assert data["general"]["dimension_base_unit"] == "евро-паллета"

    # BOX не базовая в размерности 6: признак снят, подпись опорной единицы есть.
    conn = _DictConn(
        {
            "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, ul.untl_ShortDescription": [
                (6, "BOX", "короб агрегации", "BOX", 2, 6, 1.0, 0, 0, 0, 0)
            ],
            "FROM dbo.LV_Dimension d": [(24, "евро-паллета")],
        }
    )
    data = get_unit(conn, 6)
    assert data["general"]["is_dimension_base"] is False
    assert data["general"]["dimension_base_unit"] == "евро-паллета"


def test_get_unit_maps_conversions():
    from app.repositories.units_repo import get_unit

    conn = _DictConn(
        {
            "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, ul.untl_ShortDescription": [
                (6, "BOX", "Короб", "КР", 2, 6, 1.0, 0, 0, 0, 0)
            ],
            "FROM dbo.LV_UnitConversion WHERE ucv_ConvertedUnitID": [
                (11, 5, 12.5, 0),
            ],
        }
    )
    data = get_unit(conn, 6)
    assert data["conversions"] == [
        {"id": 11, "reference_unit_id": 5, "conversion": 12.5, "conv_exponent": 0}
    ]


def test_get_unit_missing_returns_none():
    from app.repositories.units_repo import get_unit

    assert get_unit(_DictConn({}), 999) is None


def test_get_user_domain():
    from app.repositories.units_repo import get_user_domain

    conn = _DictConn({"FROM dbo.LV_Users WHERE usr_ID": [(27,)]})
    assert get_user_domain(conn, 10) == 27
    assert get_user_domain(_DictConn({}), 999) == 0


# --- Создание ---


def test_create_unit_inserts_unit_and_lang_without_pack():
    from app.repositories.units_repo import create_unit

    conn = _DictConn(_lookup_responses())
    new_id = create_unit(conn, _payload(), 27)
    assert new_id == 1
    assert conn.committed is True and conn.rolled_back is False
    unit_sql, unit_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_Unit (")
    )
    assert "unt_DomainID" in unit_sql
    assert unit_params[-1] == 27
    lang_sql, lang_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_UnitLang (")
    )
    assert "untl_LanguageID" in lang_sql and ", 4, ?)" in lang_sql
    assert lang_params[2] == "Тестовая единица"
    assert not any(
        sql.startswith("INSERT INTO dbo.LV_StandardPackType")
        for sql, _ in conn.cur.statements
    )


def test_create_unit_duplicate_code_conflict():
    from app.repositories.products_repo import ProductSaveConflict
    from app.repositories.units_repo import create_unit

    conn = _DictConn(
        _lookup_responses(**{"SELECT 1 FROM dbo.LV_Unit WHERE unt_Code": (1,)})
    )
    with pytest.raises(ProductSaveConflict):
        create_unit(conn, _payload(), 27)
    assert conn.rolled_back is True and conn.committed is False


def test_create_unit_unknown_type_or_dimension_conflict():
    from app.repositories.products_repo import ProductSaveConflict
    from app.repositories.units_repo import create_unit

    for fragment in (
        "FROM dbo.LV_UnitType WHERE utp_ID",
        "FROM dbo.LV_Dimension WHERE dim_ID",
    ):
        conn = _DictConn(_lookup_responses(**{fragment: None}))
        with pytest.raises(ProductSaveConflict):
            create_unit(conn, _payload(), 27)


def test_create_unit_base_syncs_dimension_after_insert():
    from app.repositories.units_repo import create_unit

    conn = _DictConn(_lookup_responses())
    create_unit(conn, _payload(dimension_id=4, is_base=True), 27)
    statements = conn.cur.statements
    insert_idx = next(
        i
        for i, (sql, _) in enumerate(statements)
        if sql.startswith("INSERT INTO dbo.LV_Unit (")
    )
    dim_idx = next(
        i
        for i, (sql, _) in enumerate(statements)
        if sql.startswith("UPDATE dbo.LV_Dimension SET dim_BaseUnitID = ?")
    )
    assert insert_idx < dim_idx
    clear_sql, clear_params = next(
        (sql, params)
        for sql, params in statements
        if sql.startswith("UPDATE dbo.LV_Unit SET unt_DefaultLED = 0")
    )
    assert "unt_DimensionID = ?" in clear_sql and clear_params[0] == 4
    assert statements[dim_idx][1] == (1, 4)


def test_create_unit_pack_created_with_base_pack_type_and_gated_flags():
    from app.repositories.units_repo import create_unit
    from app.schemas.units import UnitPackType

    conn = _DictConn(_lookup_responses())
    pack = UnitPackType(
        base_pack_type_id=1,
        container=False,
        sscc_code=5,
        single_content=True,
        packing_pack_type=False,
        multiple_billing_packs=True,
    )
    create_unit(conn, _payload(pack_type=pack), 27)
    pack_sql, pack_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_StandardPackType")
    )
    assert "sdp_DomainID" in pack_sql
    # порядок: sdp_ID, sdp_UnitID, затем _PACK_EDIT_COLUMNS
    assert pack_params[2] == 1  # base_pack_type_id
    assert pack_params[16] is None  # sscc погашен без container
    assert pack_params[19] == 0  # single_content погашен без container
    assert pack_params[23] == 0  # multiple_billing погашен без packing_pack_type
    assert pack_params[-1] == 27


def test_create_unit_persists_extended_pack_fields():
    from app.repositories.units_repo import create_unit
    from app.schemas.units import UnitPackType

    conn = _DictConn(
        _lookup_responses(**{"FROM dbo.LV_Product WHERE prd_ID": (1,)})
    )
    pack = UnitPackType(
        weight_deviation=2.5,
        wdev_percent=True,
        bond_item_id=501,
        keep_empty_bond_in_loc=True,
        single_attr_per_item="  LOT  ",
    )
    create_unit(conn, _payload(pack_type=pack), 27)
    pack_sql, pack_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_StandardPackType")
    )
    assert "sdp_WeightDeviation" in pack_sql
    assert pack_params[26] == 2.5
    assert pack_params[27] == 1
    assert pack_params[28] == 501
    assert pack_params[29] == 1
    assert pack_params[30] == "LOT"


def test_create_unit_bond_product_must_be_returnable():
    from app.repositories.products_repo import ProductSaveConflict
    from app.repositories.units_repo import create_unit
    from app.schemas.units import UnitPackType

    for response in (None, (0,)):
        conn = _DictConn(
            _lookup_responses(**{"FROM dbo.LV_Product WHERE prd_ID": response})
        )
        with pytest.raises(ProductSaveConflict):
            create_unit(
                conn, _payload(pack_type=UnitPackType(bond_item_id=501)), 27
            )
        assert conn.rolled_back is True and conn.committed is False


def test_create_unit_attributes_create_pack_row():
    from app.repositories.units_repo import create_unit
    from app.schemas.units import UnitAttributeSaveRow

    conn = _DictConn(_lookup_responses())
    create_unit(
        conn,
        _payload(attributes=[UnitAttributeSaveRow(attribute_id=3, value="RED")]),
        27,
    )
    assert any(
        sql.startswith("INSERT INTO dbo.LV_StandardPackType")
        for sql, _ in conn.cur.statements
    )
    attr_sql, attr_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_PackProdAttrValue")
    )
    assert attr_params[2] == 3 and attr_params[3] == "RED"


def test_create_unit_inserts_conversions():
    from app.repositories.units_repo import create_unit
    from app.schemas.units import UnitConversionSaveRow

    conn = _DictConn(_lookup_responses(**{"FROM dbo.LV_Unit WHERE unt_ID": (1,)}))
    create_unit(
        conn,
        _payload(conversions=[UnitConversionSaveRow(reference_unit_id=5, conversion=4)]),
        27,
    )
    assert conn.committed is True and conn.rolled_back is False
    insert_sql, insert_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("INSERT INTO dbo.LV_UnitConversion")
    )
    assert "ucv_ConvertedUnitID" in insert_sql and "ucv_ReferenceUnitID" in insert_sql
    assert insert_params == (1, 1, 5, 4.0, 0, 27)


def test_create_unit_conversion_conflicts():
    from app.repositories.products_repo import ProductSaveConflict
    from app.repositories.units_repo import create_unit
    from app.schemas.units import UnitConversionSaveRow

    duplicate = [
        UnitConversionSaveRow(reference_unit_id=5, conversion=1),
        UnitConversionSaveRow(reference_unit_id=5, conversion=2),
    ]
    conn = _DictConn(_lookup_responses(**{"FROM dbo.LV_Unit WHERE unt_ID": (1,)}))
    with pytest.raises(ProductSaveConflict):
        create_unit(conn, _payload(conversions=duplicate), 27)
    assert conn.rolled_back is True

    conn = _DictConn(_lookup_responses(**{"FROM dbo.LV_Unit WHERE unt_ID": None}))
    with pytest.raises(ProductSaveConflict):
        create_unit(
            conn,
            _payload(conversions=[UnitConversionSaveRow(reference_unit_id=999, conversion=1)]),
            27,
        )
    assert conn.rolled_back is True


def test_create_unit_duplicate_attribute_conflict():
    from app.repositories.products_repo import ProductSaveConflict
    from app.repositories.units_repo import create_unit
    from app.schemas.units import UnitAttributeSaveRow

    conn = _DictConn(_lookup_responses())
    rows = [
        UnitAttributeSaveRow(attribute_id=3, value="RED"),
        UnitAttributeSaveRow(attribute_id=3, value="BLUE"),
    ]
    with pytest.raises(ProductSaveConflict):
        create_unit(conn, _payload(attributes=rows), 27)


# --- Сохранение ---


def test_save_unit_missing_returns_false():
    from app.repositories.units_repo import save_unit

    conn = _DictConn({"FROM dbo.LV_Unit WITH": None})
    assert save_unit(conn, 999, _payload()) is False
    assert conn.rolled_back is True


def test_save_unit_updates_pack_and_replaces_attributes():
    from app.repositories.units_repo import save_unit
    from app.schemas.units import UnitAttributeSaveRow, UnitPackType

    conn = _DictConn(
        _lookup_responses(
            **{
                "SELECT TOP 1 sdp_ID FROM dbo.LV_StandardPackType": (7,),
                "SELECT TOP 1 untl_ID FROM dbo.LV_UnitLang": (3,),
            }
        )
    )
    payload = _payload(
        pack_type=UnitPackType(base_pack_type_id=2),
        attributes=[UnitAttributeSaveRow(attribute_id=3, value="RED")],
    )
    assert save_unit(conn, 24, payload) is True
    assert conn.committed is True
    statements = conn.cur.statements
    assert any(
        sql.startswith("UPDATE dbo.LV_Unit SET") for sql, _ in statements
    )
    assert any(
        sql.startswith("UPDATE dbo.LV_UnitLang SET") for sql, _ in statements
    )
    assert any(
        sql.startswith("UPDATE dbo.LV_StandardPackType SET") for sql, _ in statements
    )
    delete_sql, delete_params = next(
        (sql, params)
        for sql, params in statements
        if sql.startswith("DELETE FROM dbo.LV_PackProdAttrValue")
    )
    assert delete_params == (7,)
    assert any(
        sql.startswith("INSERT INTO dbo.LV_PackProdAttrValue")
        for sql, _ in statements
    )


def test_save_unit_replaces_conversions():
    from app.repositories.units_repo import save_unit
    from app.schemas.units import UnitConversionSaveRow

    conn = _DictConn(
        _lookup_responses(
            **{
                "SELECT unt_DomainID, unt_DimensionID, unt_DefaultLED": (27, 6, 0),
                "FROM dbo.LV_Unit WHERE unt_ID": (5,),
            }
        )
    )
    assert (
        save_unit(
            conn,
            6,
            _payload(
                conversions=[
                    UnitConversionSaveRow(reference_unit_id=5, conversion=2, conv_exponent=-1)
                ]
            ),
        )
        is True
    )
    statements = conn.cur.statements
    delete_sql, delete_params = next(
        (sql, params)
        for sql, params in statements
        if sql.startswith("DELETE FROM dbo.LV_UnitConversion")
    )
    assert delete_params == (6,)
    insert_sql, insert_params = next(
        (sql, params)
        for sql, params in statements
        if sql.startswith("INSERT INTO dbo.LV_UnitConversion")
    )
    assert "ucv_ConvertedUnitID" in insert_sql
    assert insert_params == (1, 6, 5, 2.0, -1, 27)


def test_save_unit_self_conversion_conflict():
    from app.repositories.products_repo import ProductSaveConflict
    from app.repositories.units_repo import save_unit
    from app.schemas.units import UnitConversionSaveRow

    conn = _DictConn(_lookup_responses())
    with pytest.raises(ProductSaveConflict):
        save_unit(
            conn,
            5,
            _payload(conversions=[UnitConversionSaveRow(reference_unit_id=5, conversion=1)]),
        )
    assert conn.rolled_back is True


def test_save_unit_dimension_change_clears_old_base_pointer():
    from app.repositories.units_repo import save_unit

    conn = _DictConn(
        _lookup_responses(**{"FROM dbo.LV_Unit WITH": (27, 4, 1)})
    )
    assert save_unit(conn, 9, _payload(dimension_id=6, is_base=True)) is True
    null_sql, null_params = next(
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("UPDATE dbo.LV_Dimension SET dim_BaseUnitID = NULL")
    )
    assert null_params == (4, 9)
    assert any(
        sql.startswith("UPDATE dbo.LV_Dimension SET dim_BaseUnitID = ?")
        and params == (9, 6)
        for sql, params in conn.cur.statements
    )


def test_save_unit_dropping_base_clears_pointer():
    from app.repositories.units_repo import save_unit

    conn = _DictConn(
        _lookup_responses(**{"FROM dbo.LV_Unit WITH": (27, 4, 1)})
    )
    assert save_unit(conn, 9, _payload(dimension_id=4, is_base=False)) is True
    assert any(
        sql.startswith("UPDATE dbo.LV_Dimension SET dim_BaseUnitID = NULL")
        and params == (4, 9)
        for sql, params in conn.cur.statements
    )
    assert not any(
        sql.startswith("UPDATE dbo.LV_Dimension SET dim_BaseUnitID = ?")
        for sql, _ in conn.cur.statements
    )


# --- Удаление ---


def test_delete_unit_cascades_after_guards():
    from app.repositories.units_repo import delete_unit

    conn = _DictConn(_lookup_responses())
    assert delete_unit(conn, 5) is True
    assert conn.committed is True
    deletes = [
        sql for sql, _ in conn.cur.statements if sql.startswith("DELETE FROM")
    ]
    assert deletes == [
        "DELETE FROM dbo.LV_PackProdAttrValue WHERE ppv_PackTypeID IN "
        "(SELECT sdp_ID FROM dbo.LV_StandardPackType WHERE sdp_UnitID = ?)",
        "DELETE FROM dbo.LV_StandardPackType WHERE sdp_UnitID = ?",
        "DELETE FROM dbo.LV_UnitConversion "
        "WHERE ucv_ConvertedUnitID = ? OR ucv_ReferenceUnitID = ?",
        "DELETE FROM dbo.LV_UnitLang WHERE untl_UnitID = ?",
        "DELETE FROM dbo.LV_Unit WHERE unt_ID = ?",
    ]


def test_delete_unit_missing_returns_false():
    from app.repositories.units_repo import delete_unit

    conn = _DictConn({"FROM dbo.LV_Unit WITH": None})
    assert delete_unit(conn, 999) is False
    assert conn.rolled_back is True


def test_delete_unit_in_use_conflicts():
    from app.repositories.products_repo import ProductSaveConflict
    from app.repositories.units_repo import delete_unit

    conn = _DictConn(
        _lookup_responses(**{"FROM dbo.LV_ItemUnit WHERE itu_UnitID": (1,)})
    )
    with pytest.raises(ProductSaveConflict):
        delete_unit(conn, 5)
    assert conn.rolled_back is True
    assert not any(
        sql.startswith("DELETE FROM") for sql, _ in conn.cur.statements
    )


def test_delete_unit_base_dimension_conflicts():
    from app.repositories.products_repo import ProductSaveConflict
    from app.repositories.units_repo import delete_unit

    conn = _DictConn(
        _lookup_responses(**{"FROM dbo.LV_Dimension WHERE dim_BaseUnitID": (1,)})
    )
    with pytest.raises(ProductSaveConflict):
        delete_unit(conn, 9)


def test_delete_unit_own_pack_row_excluded_from_guard():
    from app.repositories.units_repo import delete_unit

    conn = _DictConn(_lookup_responses())
    delete_unit(conn, 5)
    sdp_guards = [
        (sql, params)
        for sql, params in conn.cur.statements
        if sql.startswith("SELECT TOP 1 1 FROM dbo.LV_StandardPackType")
    ]
    assert len(sdp_guards) == 3
    for sql, params in sdp_guards:
        assert "ISNULL(sdp_UnitID, 0) <> ?" in sql
        assert params == (5, 5)


# --- Границы схем и API ---


def test_unit_save_request_bounds():
    from pydantic import ValidationError

    from app.schemas.units import (
        UnitAttributeSaveRow,
        UnitPackType,
        UnitSaveRequest,
    )

    for bad in (
        {"code": ""},
        {"code": "X" * 51},
        {"short_description": "X" * 9},
        {"description": "X" * 65},
        {"type_id": 0},
        {"dimension_id": 0},
        {"conversion": 0},
        {"conversion": 1e13},
        {"rounding": 19},
        {"rounding": -1},
    ):
        with pytest.raises(ValidationError):
            _payload(**bad)
    with pytest.raises(ValidationError):
        UnitPackType(length=1e14)
    with pytest.raises(ValidationError):
        UnitPackType(dead_weight=-1)
    with pytest.raises(ValidationError):
        UnitPackType(weight_deviation=-1)
    with pytest.raises(ValidationError):
        UnitPackType(weight_deviation=1e13)
    with pytest.raises(ValidationError):
        UnitPackType(bond_item_id=0)
    with pytest.raises(ValidationError):
        UnitPackType(single_attr_per_item="X" * 513)
    extended = UnitPackType(
        weight_deviation=0,
        wdev_percent=True,
        bond_item_id=1,
        keep_empty_bond_in_loc=True,
        single_attr_per_item="X" * 512,
    )
    assert extended.keep_empty_bond_in_loc is True
    with pytest.raises(ValidationError):
        UnitAttributeSaveRow(attribute_id=0, value="x")
    with pytest.raises(ValidationError):
        UnitAttributeSaveRow(attribute_id=3, value="X" * 257)
    from app.schemas.units import UnitConversionSaveRow

    with pytest.raises(ValidationError):
        UnitConversionSaveRow(reference_unit_id=0, conversion=1)
    with pytest.raises(ValidationError):
        UnitConversionSaveRow(reference_unit_id=5, conversion=0)
    with pytest.raises(ValidationError):
        UnitConversionSaveRow(reference_unit_id=5, conversion=1e13)
    ok = _payload(conversion=0.001, conv_exponent=-9)
    assert ok.pack_type.container is False
    assert ok.rounding == 0
    assert UnitSaveRequest(code="A", type_id=1, dimension_id=1).attributes == []
    assert UnitSaveRequest(code="A", type_id=1, dimension_id=1).conversions == []


def test_unit_api_rejects_bad_ids():
    from app.api.v1.units import delete_unit, get_unit_card, save_unit

    payload = _payload()
    for call, args in (
        (get_unit_card, (0,)),
        (save_unit, (0, payload)),
        (delete_unit, (0,)),
    ):
        with pytest.raises(HTTPException) as err:
            call(*args)
        assert err.value.status_code == 422