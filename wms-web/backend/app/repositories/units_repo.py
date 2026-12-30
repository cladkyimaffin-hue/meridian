"""Справочник единиц измерения (020/021): поиск, карточка, запись.

Чтение — constructor_ro; запись — MSSQL_WRITE_USER одной транзакцией
(решения 2026-12-23/2026-12-24, docs/DECISIONS.md). Спецификация:
docs/modules/02-unit.md.
"""
from __future__ import annotations

from app.repositories.products_repo import (
    _UNIT_FROM,
    ProductSaveConflict,
    _bit,
    _flag,
    _next_id,
    _text,
    _unit_where,
    format_label,
)

# --- Поиск (020) ---

_UNIT_SORT_COLUMNS = {
    "code": "u.unt_Code",
    "description": "ul.untl_Description",
    "short_description": "ul.untl_ShortDescription",
    "type": "m.msg_Greek",
    "dimension": "m2.msg_Greek",
    "conversion": "u.unt_Conversion",
    "conv_exponent": "u.unt_ConvExponent",
    "rounding": "u.unt_Rounding",
    "is_base": "u.unt_DefaultLED",
    "unt_id": "u.unt_ID",
}


def count_unit_search(
    conn,
    q: str | None = None,
    code: str | None = None,
    description: str | None = None,
    type_id: int | None = None,
    dimension_id: int | None = None,
) -> int:
    where, params = _unit_where(q, code, description, type_id, dimension_id)
    row = conn.cursor().execute(
        "SELECT COUNT_BIG(*) " + _UNIT_FROM + where, *params
    ).fetchone()
    return int(row[0]) if row else 0


def list_unit_search(
    conn,
    limit: int = 50,
    offset: int = 0,
    q: str | None = None,
    code: str | None = None,
    description: str | None = None,
    type_id: int | None = None,
    dimension_id: int | None = None,
    sort: str | None = None,
    direction: str = "asc",
) -> list[dict]:
    where, params = _unit_where(q, code, description, type_id, dimension_id)
    order = "u.unt_ID"
    if sort in _UNIT_SORT_COLUMNS:
        way = "DESC" if direction == "desc" else "ASC"
        order = _UNIT_SORT_COLUMNS[sort] + " " + way + ", u.unt_ID"
    sql = (
        "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, ul.untl_ShortDescription, "
        "u.unt_TypeID, ut.utp_Code, m.msg_Greek, "
        "u.unt_DimensionID, dm.dim_Code, m2.msg_Greek, "
        "u.unt_Conversion, u.unt_ConvExponent, u.unt_Rounding, u.unt_DefaultLED "
        + _UNIT_FROM
        + where
        + "ORDER BY "
        + order
        + " OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
    )
    rows = conn.cursor().execute(sql, *params, offset, limit).fetchall()
    return [
        {
            "id": r[0],
            "code": _text(r[1]),
            "description": _text(r[2]),
            "short_description": _text(r[3]),
            "type_id": r[4],
            "type": _text(r[6]) or _text(r[5]),
            "dimension_id": r[7],
            "dimension": _text(r[9]) or (_text(r[8]) and str(r[8])),
            "conversion": r[10],
            "conv_exponent": r[11],
            "rounding": r[12],
            "is_base": _flag(r[13]),
        }
        for r in rows
    ]


# --- Справочники формы ---


def _message_options(cur, table: str, prefix: str) -> list[dict]:
    """Список {id, label} с русской подписью из LV_Messages. Имена — константы."""
    options = []
    for row_id, code, message in cur.execute(
        "SELECT t." + prefix + "_ID, t." + prefix + "_Code, m.msg_Greek "
        "FROM dbo." + table + " t "
        "OUTER APPLY (SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = t." + prefix + "_MessageCode AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID) m "
        "ORDER BY t." + prefix + "_ID"
    ).fetchall():
        label = _text(message) or _text(code) or f"#{row_id}"
        options.append({"id": row_id, "label": label})
    return options


def list_unit_dictionaries(conn) -> dict:
    cur = conn.cursor()
    unit_types = _message_options(cur, "LV_UnitType", "utp")
    dimensions = _message_options(cur, "LV_Dimension", "dim")
    base_pack_types = _message_options(cur, "LV_BasePackType", "bpt")
    geometries = _message_options(cur, "LV_Geometry", "gmt")

    units = []
    length_units = []
    volume_units = []
    weight_units = []
    # Размерности LV_Dimension: 1 — дистанция, 3 — объём, 4 — вес
    # (VERIFIED 2026-12-24, данные тестовой базы).
    by_dimension = {1: length_units, 3: volume_units, 4: weight_units}
    for unit_id, code, description, dim_id, conversion, exponent, default in cur.execute(
        "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, u.unt_DimensionID, "
        "u.unt_Conversion, u.unt_ConvExponent, u.unt_DefaultLED "
        "FROM dbo.LV_Unit u "
        "LEFT JOIN dbo.LV_UnitLang ul ON ul.untl_UnitID = u.unt_ID AND ul.untl_LanguageID = 4 "
        "ORDER BY u.unt_ID"
    ).fetchall():
        option = {
            "id": unit_id,
            "label": format_label(code, description) or f"#{unit_id}",
            "conversion": conversion,
            "conv_exponent": exponent,
            "is_base": _flag(default),
        }
        units.append(option)
        bucket = by_dimension.get(dim_id)
        if bucket is not None:
            bucket.append(option)

    product_attributes = []
    by_id: dict[int, dict] = {}
    for attr_id, code, label in cur.execute(
        "SELECT pa.pat_ID, pa.pat_Code, al.atl_Label "
        "FROM dbo.LV_ProductAttributes pa "
        "OUTER APPLY ("
        "SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
        "WHERE a.atl_PrdAttrID = pa.pat_ID AND a.atl_LanguageID = 4 "
        "ORDER BY a.atl_ID"
        ") al "
        "ORDER BY pa.pat_ID"
    ).fetchall():
        entry = {
            "id": attr_id,
            "label": (label or "").strip() or (code or "").strip() or f"#{attr_id}",
            "options": [],
        }
        product_attributes.append(entry)
        by_id[attr_id] = entry
    rows = cur.execute(
        "SELECT pal.pal_ID, pal.pal_AttributeID, pal.pal_Code, alv.all_Value, "
        "pal.pal_ParentListID "
        "FROM dbo.LV_ProductAttributeList pal "
        "LEFT JOIN dbo.LV_AttributeListValue alv "
        "ON alv.all_PrdAttrListID = pal.pal_ID AND alv.all_LanguageID = 4 "
        "ORDER BY pal.pal_AttributeID, pal.pal_ID"
    ).fetchall()
    # pal_ParentListID ссылается на pal_ID значения другого атрибута: так
    # «Размер» вложен под значения «Типа размера» (эталон вендора, 2026-12-26).
    parent_of: dict[int, tuple[int, str]] = {}
    for list_id, parent_attr_id, parent_code in cur.execute(
        "SELECT pal_ID, pal_AttributeID, pal_Code FROM dbo.LV_ProductAttributeList"
    ).fetchall():
        parent_text = (parent_code or "").strip()
        if parent_text:
            parent_of[list_id] = (parent_attr_id, parent_text)
    for list_id, attr_id, code, value, parent_list_id in rows:
        entry = by_id.get(attr_id)
        if entry is None:
            continue
        code_text = (code or "").strip()
        if not code_text:
            continue
        option = {"value": code_text, "label": format_label(code_text, value) or code_text}
        parent = parent_of.get(parent_list_id) if parent_list_id else None
        if parent is not None and parent[0] != attr_id:
            option["parent_attribute_id"] = parent[0]
            option["parent_value"] = parent[1]
        entry["options"].append(option)

    bond_products = []
    for prd_id, code, description in cur.execute(
        "SELECT p.prd_ID, p.prd_PrimaryCode, pl.prdl_Description "
        "FROM dbo.LV_Product p "
        "LEFT JOIN dbo.LV_ProductLang pl "
        "ON pl.prdl_ProductID = p.prd_ID AND pl.prdl_LanguageID = 4 "
        "WHERE ISNULL(p.prd_BondLED, 0) <> 0 "
        "ORDER BY p.prd_ID"
    ).fetchall():
        label = format_label(code, description) or f"#{prd_id}"
        bond_products.append({"id": prd_id, "label": label})

    return {
        "unit_types": unit_types,
        "dimensions": dimensions,
        "base_pack_types": base_pack_types,
        "geometries": geometries,
        "length_units": length_units,
        "volume_units": volume_units,
        "weight_units": weight_units,
        "units": units,
        "product_attributes": product_attributes,
        "bond_products": bond_products,
    }


# --- Карточка (021, чтение) ---


def get_unit(conn, unt_id: int) -> dict | None:
    cur = conn.cursor()
    row = cur.execute(
        "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, ul.untl_ShortDescription, "
        "u.unt_TypeID, u.unt_DimensionID, u.unt_Conversion, u.unt_ConvExponent, "
        "u.unt_Rounding, u.unt_DefaultLED, u.unt_VariableDeadWeightLED "
        "FROM dbo.LV_Unit u "
        "LEFT JOIN dbo.LV_UnitLang ul ON ul.untl_UnitID = u.unt_ID AND ul.untl_LanguageID = 4 "
        "WHERE u.unt_ID = ?",
        unt_id,
    ).fetchone()
    if row is None:
        return None
    general = {
        "unt_id": row[0],
        "code": _text(row[1]),
        "description": _text(row[2]),
        "short_description": _text(row[3]),
        "type_id": row[4],
        "dimension_id": row[5],
        "conversion": row[6],
        "conv_exponent": row[7],
        "rounding": row[8],
        "is_base": _flag(row[9]),
        "variable_dead_weight": _flag(row[10]),
    }

    # Признаки 021: «Базовая единица» — производный от dim_BaseUnitID (только
    # чтение), «Единица по умолчанию» — unt_DefaultLED. Подпись коэффициента —
    # имя базовой единицы размерности (VERIFIED 2026-12-29: dim 6 → E-PAL).
    dim = cur.execute(
        "SELECT d.dim_BaseUnitID, bl.untl_Description "
        "FROM dbo.LV_Dimension d "
        "LEFT JOIN dbo.LV_UnitLang bl ON bl.untl_UnitID = d.dim_BaseUnitID "
        "AND bl.untl_LanguageID = 4 "
        "WHERE d.dim_ID = ?",
        row[5],
    ).fetchone()
    general["is_dimension_base"] = dim is not None and dim[0] == row[0]
    general["dimension_base_unit"] = _text(dim[1]) if dim is not None else None

    # Строка типа упаковки есть не у всех единиц (16 строк на 28 единиц,
    # VERIFIED 2026-12-24). Нет строки — пустые значения (схема даст defaults).
    pack_type: dict = {}
    pack = cur.execute(
        "SELECT TOP 1 sdp_BasePackTypeID, sdp_GeometryID, sdp_Length, sdp_Width, "
        "sdp_Height, sdp_LengthUnitID, sdp_Volume, sdp_VolumeUnitID, sdp_DeadWeight, "
        "sdp_WeightUnitID, sdp_MaxWeight, sdp_PackingVolume, sdp_PackingHeight, "
        "sdp_PackingHeightMargin, sdp_SSCCCode, sdp_EmptyDimensionsLED, sdp_ContainerLED, "
        "sdp_SingleContentLED, sdp_RetainEmptyLED, sdp_MixedLED, sdp_PackingPackTypeLED, "
        "sdp_MultipleBillingPacksLED, sdp_TransportContainerLED, sdp_SingleItemLED, "
        "sdp_WeightDeviation, sdp_WDevPercentLED, sdp_BondItemID, "
        "sdp_KeepEmptyBondInLocLED, sdp_SingleAttrPerItem "
        "FROM dbo.LV_StandardPackType WHERE sdp_UnitID = ? ORDER BY sdp_ID",
        unt_id,
    ).fetchone()
    if pack is not None:
        pack_type = {
            "base_pack_type_id": pack[0],
            "geometry_id": pack[1],
            "length": pack[2],
            "width": pack[3],
            "height": pack[4],
            "length_unit_id": pack[5],
            "volume": pack[6],
            "volume_unit_id": pack[7],
            "dead_weight": pack[8],
            "weight_unit_id": pack[9],
            "max_weight": pack[10],
            "packing_volume": pack[11],
            "packing_height": pack[12],
            "packing_height_margin": pack[13],
            "sscc_code": pack[14],
            "empty_dimensions": _flag(pack[15]),
            "container": _flag(pack[16]),
            "single_content": _flag(pack[17]),
            "retain_empty": _flag(pack[18]),
            "mixed": _flag(pack[19]),
            "packing_pack_type": _flag(pack[20]),
            "multiple_billing_packs": _flag(pack[21]),
            "transport_container": _flag(pack[22]),
            "single_item": _flag(pack[23]),
            "weight_deviation": pack[24],
            "wdev_percent": _flag(pack[25]),
            "bond_item_id": pack[26],
            "keep_empty_bond_in_loc": _flag(pack[27]),
            "single_attr_per_item": _text(pack[28]),
        }

    attributes = [
        {
            "id": r[0],
            "attribute_id": r[1],
            "attribute": _text(r[3]) or _text(r[2]) or (f"#{r[1]}" if r[1] else None),
            "value": _text(r[4]),
        }
        for r in cur.execute(
            "SELECT ppv.ppv_ID, ppv.ppv_ProductAttributeID, pa.pat_Code, al.atl_Label, "
            "ppv.ppv_Value "
            "FROM dbo.LV_PackProdAttrValue ppv "
            "JOIN dbo.LV_StandardPackType sdp ON sdp.sdp_ID = ppv.ppv_PackTypeID "
            "LEFT JOIN dbo.LV_ProductAttributes pa ON pa.pat_ID = ppv.ppv_ProductAttributeID "
            "OUTER APPLY (SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
            "WHERE a.atl_PrdAttrID = ppv.ppv_ProductAttributeID AND a.atl_LanguageID = 4 "
            "ORDER BY a.atl_ID) al "
            "WHERE sdp.sdp_UnitID = ? ORDER BY ppv.ppv_ID",
            unt_id,
        ).fetchall()
    ]

    conversions = [
        {
            "id": r[0],
            "reference_unit_id": r[1],
            "conversion": r[2],
            "conv_exponent": r[3],
        }
        for r in cur.execute(
            "SELECT ucv_ID, ucv_ReferenceUnitID, ucv_Conversion, ucv_ConvExponent "
            "FROM dbo.LV_UnitConversion WHERE ucv_ConvertedUnitID = ? "
            "ORDER BY ucv_ID",
            unt_id,
        ).fetchall()
    ]

    return {
        "general": general,
        "pack_type": pack_type,
        "attributes": attributes,
        "conversions": conversions,
    }


def get_user_domain(conn, usr_id: int) -> int:
    """Домен вошедшего пользователя — домен создаваемых строк справочника
    (INFERRED, docs/modules/02-unit.md §5)."""
    row = conn.cursor().execute(
        "SELECT usr_DomainID FROM dbo.LV_Users WHERE usr_ID = ?", usr_id
    ).fetchone()
    if row is None or row[0] is None:
        return 0
    return int(row[0])


# --- Запись (021) ---

_UNIT_EDIT_COLUMNS = (
    "unt_Code",
    "unt_TypeID",
    "unt_DimensionID",
    "unt_DefaultLED",
    "unt_Conversion",
    "unt_ConvExponent",
    "unt_Rounding",
    "unt_VariableDeadWeightLED",
)

_PACK_EDIT_COLUMNS = (
    "sdp_BasePackTypeID",
    "sdp_GeometryID",
    "sdp_Length",
    "sdp_Width",
    "sdp_Height",
    "sdp_LengthUnitID",
    "sdp_Volume",
    "sdp_VolumeUnitID",
    "sdp_DeadWeight",
    "sdp_WeightUnitID",
    "sdp_MaxWeight",
    "sdp_PackingVolume",
    "sdp_PackingHeight",
    "sdp_PackingHeightMargin",
    "sdp_SSCCCode",
    "sdp_EmptyDimensionsLED",
    "sdp_ContainerLED",
    "sdp_SingleContentLED",
    "sdp_RetainEmptyLED",
    "sdp_MixedLED",
    "sdp_PackingPackTypeLED",
    "sdp_MultipleBillingPacksLED",
    "sdp_TransportContainerLED",
    "sdp_SingleItemLED",
    "sdp_WeightDeviation",
    "sdp_WDevPercentLED",
    "sdp_BondItemID",
    "sdp_KeepEmptyBondInLocLED",
    "sdp_SingleAttrPerItem",
)


def _unit_edit_values(data) -> tuple:
    return (
        data.code,
        data.type_id,
        data.dimension_id,
        _bit(data.is_base),
        data.conversion,
        data.conv_exponent,
        data.rounding,
        _bit(data.variable_dead_weight),
    )


def _pack_edit_values(pack) -> tuple:
    """SSCC и флаги содержимого — только при «Единица хранения»; «Множество
    биллинговых упаковок» — только при «Тип упаковки» (021)."""
    return (
        pack.base_pack_type_id,
        pack.geometry_id,
        pack.length,
        pack.width,
        pack.height,
        pack.length_unit_id,
        pack.volume,
        pack.volume_unit_id,
        pack.dead_weight,
        pack.weight_unit_id,
        pack.max_weight,
        pack.packing_volume,
        pack.packing_height,
        pack.packing_height_margin,
        pack.sscc_code if pack.container else None,
        _bit(pack.empty_dimensions),
        _bit(pack.container),
        _bit(pack.single_content and pack.container),
        _bit(pack.retain_empty and pack.container),
        _bit(pack.mixed),
        _bit(pack.packing_pack_type),
        _bit(pack.multiple_billing_packs and pack.packing_pack_type),
        _bit(pack.transport_container),
        _bit(pack.single_item and pack.container),
        pack.weight_deviation,
        _bit(pack.wdev_percent),
        pack.bond_item_id,
        _bit(pack.keep_empty_bond_in_loc),
        (pack.single_attr_per_item or "").strip() or None,
    )


def _check_unit_lookups(cur, unt_id: int | None, data) -> None:
    duplicate_sql = "SELECT 1 FROM dbo.LV_Unit WHERE unt_Code = ?"
    params: tuple = (data.code,)
    if unt_id is not None:
        duplicate_sql += " AND unt_ID <> ?"
        params = (data.code, unt_id)
    if cur.execute(duplicate_sql, *params).fetchone() is not None:
        raise ProductSaveConflict("Единица с таким кодом уже есть")
    if cur.execute(
        "SELECT 1 FROM dbo.LV_UnitType WHERE utp_ID = ?", data.type_id
    ).fetchone() is None:
        raise ProductSaveConflict("Неизвестный тип единицы")
    if cur.execute(
        "SELECT 1 FROM dbo.LV_Dimension WHERE dim_ID = ?", data.dimension_id
    ).fetchone() is None:
        raise ProductSaveConflict("Неизвестная размерность")
    seen: set[int] = set()
    for item in data.attributes:
        if item.attribute_id in seen:
            raise ProductSaveConflict("Атрибут повторяется в списке")
        seen.add(item.attribute_id)
        if cur.execute(
            "SELECT 1 FROM dbo.LV_ProductAttributes WHERE pat_ID = ?", item.attribute_id
        ).fetchone() is None:
            raise ProductSaveConflict("Выбранный атрибут отсутствует в справочнике")
    seen_refs: set[int] = set()
    for item in data.conversions:
        ref_id = item.reference_unit_id
        if unt_id is not None and ref_id == unt_id:
            raise ProductSaveConflict("Единица не может преобразовываться сама в себя")
        if ref_id in seen_refs:
            raise ProductSaveConflict("Базовая единица повторяется в списке преобразований")
        seen_refs.add(ref_id)
        if cur.execute(
            "SELECT 1 FROM dbo.LV_Unit WHERE unt_ID = ?", ref_id
        ).fetchone() is None:
            raise ProductSaveConflict("Выбранная базовая единица отсутствует в справочнике")
    bond_item_id = data.pack_type.bond_item_id
    if bond_item_id is not None:
        bond = cur.execute(
            "SELECT prd_BondLED FROM dbo.LV_Product WHERE prd_ID = ?", bond_item_id
        ).fetchone()
        if bond is None or not _flag(bond[0]):
            raise ProductSaveConflict(
                "Выбранный возвращаемый товар отсутствует в справочнике возвращаемых товаров"
            )


def _sync_base_unit(cur, unt_id: int, data, old_dimension_id: int | None, was_base: bool) -> None:
    """Базовая единица размерности: unt_DefaultLED ↔ LV_Dimension.dim_BaseUnitID
    (INFERRED по данным, docs/modules/02-unit.md §5)."""
    if was_base and (not data.is_base or data.dimension_id != old_dimension_id):
        cur.execute(
            "UPDATE dbo.LV_Dimension SET dim_BaseUnitID = NULL "
            "WHERE dim_ID = ? AND dim_BaseUnitID = ?",
            old_dimension_id,
            unt_id,
        )
    if data.is_base:
        cur.execute(
            "UPDATE dbo.LV_Unit SET unt_DefaultLED = 0 "
            "WHERE unt_DimensionID = ? AND unt_ID <> ? AND unt_DefaultLED = 1",
            data.dimension_id,
            unt_id,
        )
        cur.execute(
            "UPDATE dbo.LV_Dimension SET dim_BaseUnitID = ? WHERE dim_ID = ?",
            unt_id,
            data.dimension_id,
        )


def _write_unit_lang(cur, unt_id: int, data, domain_id: int) -> None:
    row = cur.execute(
        "SELECT TOP 1 untl_ID FROM dbo.LV_UnitLang "
        "WHERE untl_UnitID = ? AND untl_LanguageID = 4 ORDER BY untl_ID",
        unt_id,
    ).fetchone()
    if row is None:
        cur.execute(
            "INSERT INTO dbo.LV_UnitLang (untl_ID, untl_UnitID, untl_Description, "
            "untl_ShortDescription, untl_LanguageID, untl_DomainID) "
            "VALUES (?, ?, ?, ?, 4, ?)",
            _next_id(cur, "LV_UnitLang", "untl_ID"),
            unt_id,
            data.description,
            data.short_description,
            domain_id,
        )
    else:
        cur.execute(
            "UPDATE dbo.LV_UnitLang SET untl_Description = ?, untl_ShortDescription = ? "
            "WHERE untl_ID = ?",
            data.description,
            data.short_description,
            row[0],
        )


def _pack_has_data(pack) -> bool:
    """Заполнен ли хотя бы один параметр типа упаковки (кроме габаритов)."""
    for name in (
        "base_pack_type_id",
        "geometry_id",
        "length",
        "width",
        "height",
        "length_unit_id",
        "volume",
        "volume_unit_id",
        "dead_weight",
        "weight_unit_id",
        "max_weight",
        "packing_volume",
        "packing_height",
        "packing_height_margin",
        "weight_deviation",
        "bond_item_id",
    ):
        if getattr(pack, name) is not None:
            return True
    if pack.container and pack.sscc_code is not None:
        return True
    if (pack.single_attr_per_item or "").strip():
        return True
    return any(
        getattr(pack, name)
        for name in (
            "empty_dimensions",
            "container",
            "single_content",
            "retain_empty",
            "mixed",
            "packing_pack_type",
            "multiple_billing_packs",
            "transport_container",
            "single_item",
            "wdev_percent",
            "keep_empty_bond_in_loc",
        )
    )


def _write_unit_pack(cur, unt_id: int, pack, has_attributes: bool, domain_id: int) -> int | None:
    """Строка типа упаковки создаётся только при заполненных параметрах
    (базовый тип, флаги, числовые/текстовые поля) или атрибутах; существующая
    строка обновляется всегда (021)."""
    values = _pack_edit_values(pack)
    row = cur.execute(
        "SELECT TOP 1 sdp_ID FROM dbo.LV_StandardPackType WHERE sdp_UnitID = ? "
        "ORDER BY sdp_ID",
        unt_id,
    ).fetchone()
    if row is None:
        if not has_attributes and not _pack_has_data(pack):
            return None
        new_id = _next_id(cur, "LV_StandardPackType", "sdp_ID")
        cur.execute(
            "INSERT INTO dbo.LV_StandardPackType (sdp_ID, sdp_UnitID, "
            + ", ".join(_PACK_EDIT_COLUMNS)
            + ", sdp_DomainID) VALUES (?, ?, "
            + ", ".join("?" for _ in _PACK_EDIT_COLUMNS)
            + ", ?)",
            new_id,
            unt_id,
            *values,
            domain_id,
        )
        return new_id
    cur.execute(
        "UPDATE dbo.LV_StandardPackType SET "
        + ", ".join(column + " = ?" for column in _PACK_EDIT_COLUMNS)
        + " WHERE sdp_ID = ?",
        *values,
        row[0],
    )
    return int(row[0])


def _replace_pack_attributes(cur, pack_id: int | None, rows, domain_id: int) -> None:
    if pack_id is None:
        return
    cur.execute(
        "DELETE FROM dbo.LV_PackProdAttrValue WHERE ppv_PackTypeID = ?", pack_id
    )
    for item in rows:
        cur.execute(
            "INSERT INTO dbo.LV_PackProdAttrValue (ppv_ID, ppv_PackTypeID, "
            "ppv_ProductAttributeID, ppv_Value, ppv_DomainID) VALUES (?, ?, ?, ?, ?)",
            _next_id(cur, "LV_PackProdAttrValue", "ppv_ID"),
            pack_id,
            item.attribute_id,
            item.value,
            domain_id,
        )


def _replace_unit_conversions(cur, unt_id: int, rows, domain_id: int) -> None:
    """Таблица «Преобразование единиц» (LV_UnitConversion): строки текущей
    единицы заменяются целиком. Направление: 1 текущая единица = фактор ×
    10^степень базовой (Converted → Reference), как в LV_ItemUnitConversion
    (INFERRED, docs/modules/02-unit.md §5). Обратные поля не заполняются —
    в строках вендора они NULL."""
    cur.execute(
        "DELETE FROM dbo.LV_UnitConversion WHERE ucv_ConvertedUnitID = ?",
        unt_id,
    )
    for item in rows:
        cur.execute(
            "INSERT INTO dbo.LV_UnitConversion (ucv_ID, ucv_ConvertedUnitID, "
            "ucv_ReferenceUnitID, ucv_Conversion, ucv_ConvExponent, ucv_DomainID) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            _next_id(cur, "LV_UnitConversion", "ucv_ID"),
            unt_id,
            item.reference_unit_id,
            item.conversion,
            item.conv_exponent,
            domain_id,
        )


def create_unit(conn, data, domain_id: int) -> int:
    """Создаёт единицу справочника одной транзакцией, возвращает новый unt_ID.

    data — app.schemas.units.UnitSaveRequest. Проверки — ProductSaveConflict.
    """
    cur = conn.cursor()
    try:
        _check_unit_lookups(cur, None, data)
        new_id = _next_id(cur, "LV_Unit", "unt_ID")
        cur.execute(
            "INSERT INTO dbo.LV_Unit (unt_ID, "
            + ", ".join(_UNIT_EDIT_COLUMNS)
            + ", unt_DomainID) VALUES (?, "
            + ", ".join("?" for _ in _UNIT_EDIT_COLUMNS)
            + ", ?)",
            new_id,
            *_unit_edit_values(data),
            domain_id,
        )
        # После INSERT: dim_BaseUnitID ссылается на уже существующую единицу.
        _sync_base_unit(cur, new_id, data, None, False)
        _write_unit_lang(cur, new_id, data, domain_id)
        pack_id = _write_unit_pack(
            cur, new_id, data.pack_type, bool(data.attributes), domain_id
        )
        _replace_pack_attributes(cur, pack_id, data.attributes, domain_id)
        _replace_unit_conversions(cur, new_id, data.conversions, domain_id)
        conn.commit()
        return new_id
    except Exception:
        conn.rollback()
        raise


def save_unit(conn, unt_id: int, data) -> bool:
    """Сохраняет единицу одной транзакцией. False — единицы нет."""
    cur = conn.cursor()
    try:
        row = cur.execute(
            "SELECT unt_DomainID, unt_DimensionID, unt_DefaultLED "
            "FROM dbo.LV_Unit WITH (UPDLOCK, ROWLOCK) WHERE unt_ID = ?",
            unt_id,
        ).fetchone()
        if row is None:
            conn.rollback()
            return False
        domain_id = row[0] if row[0] is not None else 0
        _check_unit_lookups(cur, unt_id, data)
        _sync_base_unit(cur, unt_id, data, row[1], _flag(row[2]))
        cur.execute(
            "UPDATE dbo.LV_Unit SET "
            + ", ".join(column + " = ?" for column in _UNIT_EDIT_COLUMNS)
            + " WHERE unt_ID = ?",
            *_unit_edit_values(data),
            unt_id,
        )
        _write_unit_lang(cur, unt_id, data, domain_id)
        pack_id = _write_unit_pack(
            cur, unt_id, data.pack_type, bool(data.attributes), domain_id
        )
        _replace_pack_attributes(cur, pack_id, data.attributes, domain_id)
        _replace_unit_conversions(cur, unt_id, data.conversions, domain_id)
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


# Ссылки на единицу из таблиц вне удаляемого набора: 146 FK на LV_Unit
# (foreign_keys.csv, VERIFIED 2026-12-24) минус 4 удаляемые вместе с единицей
# (LV_UnitLang, LV_StandardPackType.sdp_UnitID, LV_UnitConversion ×2).
# LV_Dimension.dim_BaseUnitID здесь же: базовую единицу размерности удалить
# нельзя, пока она указана базовой.
_UNIT_DELETE_REF_CHECKS = (
    ("BI_WorkOrderContainer", "woc_SizeUnitID"),
    ("BI_WorkOrderContainer", "woc_WeightUnitID"),
    ("CT_CargoOrderContainer", "coo_ContainerUnitID"),
    ("CT_CargoOrderContainer", "coo_ExplosiveWeightUnitID"),
    ("CT_CargoOrderContainer", "coo_VolumeUnitID"),
    ("CT_CargoOrderContainer", "coo_WeightUnitID"),
    ("CT_CargoOrder", "cor_VolumeUnitID"),
    ("CT_CargoOrder", "cor_WeightUnitID"),
    ("CT_CargoOrderProduct", "cou_LengthUnitID"),
    ("CT_CargoOrderProduct", "cou_VolumeUnitID"),
    ("CT_CargoOrderProduct", "cou_WeightUnitID"),
    ("CT_CargoReceiptContainer", "crc_CargoUnitID"),
    ("CT_CargoReceiptContainer", "crc_ContainerUnitID"),
    ("CT_CargoReceiptContainer", "crc_ExplosiveWeightUnitID"),
    ("CT_CargoReceiptContainer", "crc_LengthUnitID"),
    ("CT_CargoReceiptContainer", "crc_VolumeUnitID"),
    ("CT_CargoReceiptContainer", "crc_WeightUnitID"),
    ("CT_CargoReceipt", "cro_VolumeUnitID"),
    ("CT_CargoReceipt", "cro_WeightUnitID"),
    ("CT_CargoReceiptProduct", "crp_LengthUnitID"),
    ("CT_CargoReceiptProduct", "crp_VolumeUnitID"),
    ("CT_CargoReceiptProduct", "crp_WeightUnitID"),
    ("CT_Container", "con_CargoUnitID"),
    ("CT_Container", "con_ContainerUnitID"),
    ("CT_Container", "con_ExplosiveWeightUnitID"),
    ("CT_Container", "con_LengthUnitID"),
    ("CT_Container", "con_VolumeUnitID"),
    ("CT_Container", "con_WeightUnitID"),
    ("FSM_CharacteristicValue", "chv_CharacteristicUnitID"),
    ("FSM_ControlSample", "cos_SampleUnitID"),
    ("FSM_Frequency", "frq_FrequencyUnitID"),
    ("FSM_NutritionTemplate", "ntm_ReferenceUnitID"),
    ("FSM_NutritionValues", "nbt_NutrientUnitID"),
    ("FSM_PRP_JobCheckValue", "jcv_NumericCheckUnitID"),
    ("FSM_TestCharacteristicValue", "tcv_NumericTestUnit"),
    ("FSM_TestOrder", "tod_SampleUnitID"),
    ("GT_ProvidedService", "gps_UnitID"),
    ("GT_TerminalLocation", "gtl_LengthUnitID"),
    ("LV_Activity", "act_UnitID"),
    ("LV_AgencyPack", "agp_UnitID"),
    ("LV_BarcodeLayoutItem", "bli_AreaUnitID"),
    ("LV_BarcodeLayoutItem", "bli_LengthUnitID"),
    ("LV_BarcodeLayoutItem", "bli_VolumeUnitID"),
    ("LV_BarcodeLayoutItem", "bli_WeightUnitID"),
    ("LV_ClarkModel", "clm_WeightUnitID"),
    ("LV_ClarkModelPackType", "cmp_UnitID"),
    ("LV_ConsCargoDetail", "ccg_UnitID"),
    ("LV_Consignment", "cns_VolumeUnitID"),
    ("LV_Consignment", "cns_WeightUnitID"),
    ("LV_CountDtlStockContainer", "csc_LengthUnitID"),
    ("LV_CountDtlStockContainer", "csc_UnitID"),
    ("LV_CountDtlStockContainer", "csc_VolumeUnitID"),
    ("LV_CountDtlStockContainer", "csc_WeightUnitID"),
    ("LV_CountDtlStockDif", "cdd_ContUnitID"),
    ("LV_CountDtlStockDif", "cdd_ExtContUnitID"),
    ("LV_CustomerBranch", "cbr_HeightUnitID"),
    ("LV_Customer", "cus_HeightUnitID"),
    ("LV_DeliveryActivity", "dac_UnitID"),
    ("LV_DepositorPack", "dpk_UnitID"),
    ("LV_Dimension", "dim_BaseUnitID"),
    ("LV_ExpStockContainer", "Esc_LengthUnitID"),
    ("LV_ExpStockContainer", "Esc_UnitID"),
    ("LV_ExpStockContainer", "Esc_VolumeUnitID"),
    ("LV_ExpStockContainer", "Esc_WeightUnitID"),
    ("LV_HZMType", "hzt_InnerContUnitID"),
    ("LV_HZMTypeUnit", "htu_UnitID"),
    ("LV_ItemPackType", "ipt_LengthUnitID"),
    ("LV_ItemPackType", "ipt_VolumeUnitID"),
    ("LV_ItemPackType", "ipt_WeightUnitID"),
    ("LV_ItemUnitConversion", "iuc_ConvertedUnitID"),
    ("LV_ItemUnitConversion", "iuc_ReferenceUnitID"),
    ("LV_ItemUnit", "itu_UnitID"),
    ("LV_ItemUnitPacking", "iup_PackUnitID"),
    ("LV_LoadPlan", "lpl_VolumeUnitID"),
    ("LV_LoadPlan", "lpl_WeightUnitID"),
    ("LV_Location", "loc_LengthUnitID"),
    ("LV_Location", "loc_VolumeUnitID"),
    ("LV_Location", "loc_WeightUnitID"),
    ("LV_LocAttrCapacity", "lcp_UnitID"),
    ("LV_LocDimCombo", "ldc_UnitID"),
    ("LV_LocPackType", "lpt_UnitID"),
    ("LV_LocProdConstraint", "lpc_UnitID"),
    ("LV_LocPutSuggestion", "lps_VolumeUnitID"),
    ("LV_LocPutSuggestion", "lps_WeightUnitID"),
    ("LV_LSLoadUnit", "llu_UnitID"),
    ("LV_ManifestCargoDetail", "mcd_DimWeightUnitID"),
    ("LV_MissingStockLog", "msl_ContainerUnitID"),
    ("LV_OrderItem", "ori_VolumeUnitID"),
    ("LV_OrderItem", "ori_WeightUnitID"),
    ("LV_OrderProfile", "orp_VolumeUnitID"),
    ("LV_OrderProfile", "orp_WeightUnitID"),
    ("LV_OrderShipGroupItem", "ogi_VolumeUnitID"),
    ("LV_OrderShipGroupItem", "ogi_WeightUnitID"),
    ("LV_OrderShipItem", "osi_VolumeUnitID"),
    ("LV_OrderShipItem", "osi_WeightUnitID"),
    ("LV_OrderShipmentLoadUnit", "osu_UnitID"),
    ("LV_OrderShipment", "ost_VolumeUnitID"),
    ("LV_OrderShipment", "ost_WeightUnitID"),
    ("LV_OrderTypePack", "opk_UnitID"),
    ("LV_OverridenLocationLog", "oll_ContainerUnitID"),
    ("LV_PrintLabel", "prl_UnitID"),
    ("LV_PurchaseOrderItem", "poi_VolumeUnitID"),
    ("LV_PurchaseOrderItem", "poi_WeightUnitID"),
    ("LV_PurchaseOrder", "por_VolumeUnitID"),
    ("LV_PurchaseOrder", "por_WeightUnitID"),
    ("LV_ReceiptItem", "rci_VolumeUnitID"),
    ("LV_ReceiptItem", "rci_WeightUnitID"),
    ("LV_ReceiptProductPlan", "rpp_ContUnitID"),
    ("LV_Receipt", "rct_VolumeUnitID"),
    ("LV_Receipt", "rct_WeightUnitID"),
    ("LV_ReturnItem", "rei_VolumeUnitID"),
    ("LV_ReturnItem", "rei_WeightUnitID"),
    ("LV_Return", "ret_VolumeUnitID"),
    ("LV_Return", "ret_WeightUnitID"),
    ("LV_ShipContainer", "shc_LengthUnitID"),
    ("LV_ShipContainer", "shc_UnitID"),
    ("LV_ShipContainer", "shc_VolumeUnitID"),
    ("LV_ShipContainer", "shc_WeightUnitID"),
    ("LV_Shipment", "shp_VolumeUnitID"),
    ("LV_Shipment", "shp_WeightUnitID"),
    ("LV_StandardPackType", "sdp_LengthUnitID"),
    ("LV_StandardPackType", "sdp_VolumeUnitID"),
    ("LV_StandardPackType", "sdp_WeightUnitID"),
    ("LV_StockContainer", "stc_LengthUnitID"),
    ("LV_StockContainer", "stc_UnitID"),
    ("LV_StockContainer", "stc_VolumeUnitID"),
    ("LV_StockContainer", "stc_WeightUnitID"),
    ("LV_SupplierLayoutItem", "sli_AreaUnitID"),
    ("LV_SupplierLayoutItem", "sli_LengthUnitID"),
    ("LV_SupplierLayoutItem", "sli_VolumeUnitID"),
    ("LV_SupplierLayoutItem", "sli_WeightUnitID"),
    ("LV_Task", "tsk_ContUnitID"),
    ("LV_TruckModelCapacity", "tmc_UnitID"),
    ("LV_TruckModel", "trm_LengthUnitID"),
    ("LV_TruckModel", "trm_VolumeUnitID"),
    ("LV_TruckModel", "trm_WeightUnitID"),
    ("ST_DocumentQtyColumnsUnit", "Dqu_UnitID"),
    ("ST_DocumentTrans", "dtr_VolumeUnitID"),
    ("ST_DocumentTrans", "dtr_WeightUnitID"),
    ("ST_DocumentTransItem", "dti_VolumeUnitID"),
    ("ST_DocumentTransItem", "dti_WeightUnitID"),
    ("ST_MyDataUnitUnit", "muu_UnitID"),
)

_UNIT_DELETE_IN_USE = (
    "Единицу нельзя удалить: на неё ссылаются товары, остатки, документы "
    "или настройки склада (в том числе базовая единица размерности)."
)


def delete_unit(conn, unt_id: int) -> bool:
    """Удаляет единицу одной транзакцией вместе с названиями, типом упаковки,
    атрибутами упаковки и пересчётами. False — единицы нет; ссылки — 409."""
    cur = conn.cursor()
    try:
        row = cur.execute(
            "SELECT unt_ID FROM dbo.LV_Unit WITH (UPDLOCK, ROWLOCK) WHERE unt_ID = ?",
            unt_id,
        ).fetchone()
        if row is None:
            conn.rollback()
            return False
        for table, column in _UNIT_DELETE_REF_CHECKS:
            sql = "SELECT TOP 1 1 FROM dbo." + table + " WHERE " + column + " = ?"
            params: tuple = (unt_id,)
            if table == "LV_StandardPackType":
                # Собственная строка упаковки единицы удаляется вместе с ней.
                sql += " AND ISNULL(sdp_UnitID, 0) <> ?"
                params = (unt_id, unt_id)
            if cur.execute(sql, *params).fetchone() is not None:
                raise ProductSaveConflict(_UNIT_DELETE_IN_USE)

        cur.execute(
            "DELETE FROM dbo.LV_PackProdAttrValue WHERE ppv_PackTypeID IN "
            "(SELECT sdp_ID FROM dbo.LV_StandardPackType WHERE sdp_UnitID = ?)",
            unt_id,
        )
        cur.execute(
            "DELETE FROM dbo.LV_StandardPackType WHERE sdp_UnitID = ?", unt_id
        )
        cur.execute(
            "DELETE FROM dbo.LV_UnitConversion "
            "WHERE ucv_ConvertedUnitID = ? OR ucv_ReferenceUnitID = ?",
            unt_id,
            unt_id,
        )
        cur.execute("DELETE FROM dbo.LV_UnitLang WHERE untl_UnitID = ?", unt_id)
        cur.execute("DELETE FROM dbo.LV_Unit WHERE unt_ID = ?", unt_id)
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise