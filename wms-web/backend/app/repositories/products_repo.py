"""Репозиторий экрана «Товар - Поиск»: фильтры, список товаров и справочники.

Чтение — LV_MERIDIAN (constructor_ro). Запись — только карточка товара
(`save_product`, учётная запись MSSQL_WRITE_USER, одна транзакция). Запросы параметризованные, без
SELECT *; постраничная выдача — OFFSET/FETCH с ORDER BY по первичному ключу
prd_ID. Условия соответствуют вкладкам «Общие сведения», «Дополнительно»,
«Атрибуты» и «Атрибуты хранения» (docs/modules/00-shell-login.md).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AttributeFilter:
    attribute_id: int
    value: str = ""
    include: bool = True


@dataclass(frozen=True)
class StockAttributeFilter:
    attribute_id: int
    include: bool = True


@dataclass(frozen=True)
class ProductFilters:
    """Условия поиска товаров. Пустые/False-значения условием не являются."""

    search: str | None = None
    active: bool | None = None
    depositor_id: int | None = None
    supplier_id: int | None = None
    description: str | None = None
    code: str | None = None
    short_description: str | None = None
    secondary_code: str | None = None
    barcode: str | None = None
    unit_id: int | None = None
    template_id: int | None = None
    logistic_site_id: int | None = None
    ship_price: float | None = None
    retention_percent: float | None = None
    safety_stock_from: float | None = None
    safety_stock_to: float | None = None
    track_serial: bool = False
    item_type_id: int | None = None
    item_inactive: bool = False
    bond: bool = False
    keep_kit_inv: bool = False
    lot_controlled: bool = False
    not_in_stock: bool = False
    attributes: tuple[AttributeFilter, ...] = field(default_factory=tuple)
    stock_attributes: tuple[StockAttributeFilter, ...] = field(default_factory=tuple)


_FROM = (
    "FROM dbo.LV_Product p "
    "LEFT JOIN dbo.LV_ProductLang pl ON pl.prdl_ProductID = p.prd_ID AND pl.prdl_LanguageID = 4 "
    "LEFT JOIN dbo.LV_ProductTemplate rt ON rt.ptn_ID = p.prd_TemplateID "
)

_TEMPLATE_APPLY = (
    "OUTER APPLY ("
    "SELECT TOP 1 t.ptn_Description "
    "FROM dbo.LV_ProductTemplate t "
    "WHERE t.ptn_ProductID = p.prd_ID "
    "ORDER BY t.ptn_ID"
    ") pt "
)


def _build_where(filters: ProductFilters | None) -> tuple[str, list]:
    """WHERE по условиям экрана поиска; параметры в порядке появления в SQL."""
    f = filters or ProductFilters()
    conditions: list[str] = []
    params: list = []

    if f.search:
        like = f"%{f.search}%"
        conditions.append("(p.prd_PrimaryCode LIKE ? OR pl.prdl_Description LIKE ?)")
        params.extend([like, like])
    if f.active is True:
        conditions.append("(p.prd_InactiveLED = 0 OR p.prd_InactiveLED IS NULL)")
    elif f.active is False:
        conditions.append("p.prd_InactiveLED <> 0")

    if f.depositor_id is not None:
        conditions.append(
            "EXISTS (SELECT 1 FROM dbo.LV_ProductDepositor pdp "
            "WHERE pdp.pdp_ProductID = p.prd_ID AND pdp.pdp_DepositorID = ?)"
        )
        params.append(f.depositor_id)
    if f.supplier_id is not None:
        # Связка LV_ProductSupplier в этой базе пуста, поэтому поставщик
        # товара берётся ещё и из приёмок: товар в LV_ReceiptItem, поставщик
        # в шапке LV_Receipt.
        conditions.append(
            "(EXISTS (SELECT 1 FROM dbo.LV_ProductSupplier prs "
            "WHERE prs.prs_ProductID = p.prd_ID AND prs.prs_SupplierID = ?) "
            "OR EXISTS (SELECT 1 FROM dbo.LV_ReceiptItem rci "
            "JOIN dbo.LV_Receipt rct ON rct.rct_ID = rci.rci_ReceiptID "
            "WHERE rci.rci_ProductID = p.prd_ID AND rct.rct_SupplierID = ?))"
        )
        params.extend([f.supplier_id, f.supplier_id])
    if f.description:
        conditions.append("pl.prdl_Description LIKE ?")
        params.append(f"%{f.description}%")
    if f.code:
        conditions.append("p.prd_PrimaryCode LIKE ?")
        params.append(f"%{f.code}%")
    if f.short_description:
        conditions.append("pl.prdl_ShortDescription LIKE ?")
        params.append(f"%{f.short_description}%")
    if f.secondary_code:
        conditions.append("p.prd_SecondaryCode LIKE ?")
        params.append(f"%{f.secondary_code}%")
    if f.barcode:
        conditions.append(
            "EXISTS (SELECT 1 FROM dbo.LV_ProductBarcode pbc "
            "WHERE pbc.pbc_ProductID = p.prd_ID AND pbc.pbc_String LIKE ?)"
        )
        params.append(f"%{f.barcode}%")
    if f.unit_id is not None:
        conditions.append(
            "EXISTS (SELECT 1 FROM dbo.LV_ItemUnit itu "
            "WHERE itu.itu_ProductID = p.prd_ID AND itu.itu_UnitID = ?)"
        )
        params.append(f.unit_id)
    if f.template_id is not None:
        # «Шаблон товара» — запись LV_ProductTemplate, привязанная к товару
        # через ptn_ProductID; значение p.prd_TemplateID проверяется тоже.
        conditions.append(
            "(p.prd_TemplateID = ? OR EXISTS (SELECT 1 FROM dbo.LV_ProductTemplate tpl "
            "WHERE tpl.ptn_ProductID = p.prd_ID AND tpl.ptn_ID = ?))"
        )
        params.extend([f.template_id, f.template_id])

    ls_conditions: list[str] = []
    ls_params: list = []
    if f.logistic_site_id is not None:
        ls_conditions.append("pls.pls_LogisticSiteID = ?")
        ls_params.append(f.logistic_site_id)
    if f.ship_price is not None:
        ls_conditions.append("pls.pls_SUValue = ?")
        ls_params.append(f.ship_price)
    if f.retention_percent is not None:
        ls_conditions.append("pls.pls_RetentionPercentage = ?")
        ls_params.append(f.retention_percent)
    if f.safety_stock_from is not None:
        ls_conditions.append("pls.pls_SafetyStock >= ?")
        ls_params.append(f.safety_stock_from)
    if f.safety_stock_to is not None:
        ls_conditions.append("pls.pls_SafetyStock <= ?")
        ls_params.append(f.safety_stock_to)
    if f.track_serial:
        ls_conditions.append("pls.pls_SNLED <> 0")
    if ls_conditions:
        conditions.append(
            "EXISTS (SELECT 1 FROM dbo.LV_ProductLS pls "
            "WHERE pls.pls_ProductID = p.prd_ID AND "
            + " AND ".join(ls_conditions)
            + ")"
        )
        params.extend(ls_params)

    if f.item_type_id is not None:
        conditions.append("p.prd_ItemTypeID = ?")
        params.append(f.item_type_id)
    if f.item_inactive:
        conditions.append("p.prd_InactiveLED <> 0")
    if f.bond:
        conditions.append("p.prd_BondLED <> 0")
    if f.keep_kit_inv:
        conditions.append("p.prd_KeepKitInvLED <> 0")
    if f.lot_controlled:
        conditions.append("p.prd_LotControlledLED <> 0")
    if f.not_in_stock:
        conditions.append(
            "NOT EXISTS (SELECT 1 FROM dbo.LV_Stock st "
            "WHERE st.stk_ProductID = p.prd_ID AND st.stk_CUQuantity > 0)"
        )

    for row in f.attributes:
        inner = (
            "SELECT 1 FROM dbo.LV_ProductAttributesValues pav "
            "WHERE pav.pav_ProductID = p.prd_ID AND pav.pav_attributeID = ?"
        )
        row_params: list = [row.attribute_id]
        if row.value:
            inner += " AND pav.pav_Value = ?"
            row_params.append(row.value)
        conditions.append(("EXISTS" if row.include else "NOT EXISTS") + " (" + inner + ")")
        params.extend(row_params)

    for row in f.stock_attributes:
        inner = (
            "SELECT 1 FROM dbo.LV_ProductStockAttributes psa "
            "WHERE psa.psa_ProductID = p.prd_ID AND psa.psa_AttributeID = ?"
        )
        conditions.append(("EXISTS" if row.include else "NOT EXISTS") + " (" + inner + ")")
        params.append(row.attribute_id)

    if not conditions:
        return "", []
    return "WHERE " + " AND ".join(conditions) + " ", params


def count_products(conn, filters: ProductFilters | None = None) -> int:
    where, params = _build_where(filters)
    row = conn.cursor().execute("SELECT COUNT_BIG(*) " + _FROM + where, *params).fetchone()
    return int(row[0]) if row else 0


# Сортировка таблицы результатов: только известные ключи (белый список),
# чтобы значение параметра не попадало в SQL.
_SORT_COLUMNS = {
    "primary_code": "p.prd_PrimaryCode",
    "description": "pl.prdl_Description",
    "short_description": "pl.prdl_ShortDescription",
    "product_template": "pt.ptn_Description",
    "item_template": "rt.ptn_Description",
    "prd_id": "p.prd_ID",
}


def order_by_clause(sort: str | None, direction: str = "asc") -> str:
    """ORDER BY для списка товаров. Неизвестный ключ — по prd_ID."""
    column = _SORT_COLUMNS.get(sort or "")
    if column is None or column == "p.prd_ID":
        return "ORDER BY p.prd_ID "
    keyword = "DESC" if direction.lower() == "desc" else "ASC"
    return f"ORDER BY {column} {keyword}, p.prd_ID ASC "


def list_products(
    conn,
    limit: int,
    offset: int,
    filters: ProductFilters | None = None,
    sort: str | None = None,
    direction: str = "asc",
) -> list[dict]:
    where, params = _build_where(filters)
    sql = (
        "SELECT p.prd_ID, p.prd_PrimaryCode, p.prd_SecondaryCode, pl.prdl_Description, "
        "pl.prdl_ShortDescription, p.prd_InactiveLED, p.prd_TemplateLED, "
        "pt.ptn_Description, rt.ptn_Description "
        + _FROM
        + _TEMPLATE_APPLY
        + where
        + order_by_clause(sort, direction)
        + "OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
    )
    rows = conn.cursor().execute(sql, *params, offset, limit).fetchall()
    return [
        {
            "prd_id": r[0],
            "primary_code": r[1],
            "secondary_code": r[2],
            "description": r[3],
            "short_description": r[4],
            "inactive": bool(r[5]) if r[5] is not None else False,
            "template_flag": bool(r[6]) if r[6] is not None else False,
            "product_template": r[7],
            "item_template": r[8],
        }
        for r in rows
    ]


def format_label(*parts: object) -> str:
    """Склеивает непустые части подписи через « - »."""
    cleaned = [str(part).strip() for part in parts if part is not None and str(part).strip()]
    return " - ".join(cleaned)


def list_dictionaries(conn) -> dict:
    """Справочники для полей формы поиска (русские подписи, LanguageID=4)."""
    cur = conn.cursor()

    depositors = []
    for dep_id, code, name in cur.execute(
        "SELECT d.dep_ID, d.dep_Code, c.cmp_ShortName "
        "FROM dbo.LV_Depositor d "
        "LEFT JOIN dbo.LV_Company c ON c.cmp_ID = d.dep_CompanyID "
        "ORDER BY d.dep_ID"
    ).fetchall():
        depositors.append({"id": dep_id, "label": format_label(code, name) or f"#{dep_id}"})

    logistic_sites = []
    for site_id, code, description, default_lu_id in cur.execute(
        "SELECT los_ID, los_Code, los_Description, los_WMSLogisticUnitID "
        "FROM dbo.COM_LogisticSite ORDER BY los_ID"
    ).fetchall():
        logistic_sites.append(
            {
                "id": site_id,
                "label": format_label(code, description) or f"#{site_id}",
                "default_lu_id": default_lu_id,
            }
        )

    reserve_reasons = []
    for reason_id, code, description in cur.execute(
        "SELECT srr_ID, srr_Code, srr_Description "
        "FROM dbo.LV_StockReserveReason ORDER BY srr_Code, srr_ID"
    ).fetchall():
        reserve_reasons.append(
            {"id": reason_id, "label": format_label(code, description) or f"#{reason_id}"}
        )

    storage_systems = []
    for system_id, code, description in cur.execute(
        "SELECT sts_ID, sts_Code, sts_Description "
        "FROM dbo.LV_StorageSystems ORDER BY sts_ID"
    ).fetchall():
        storage_systems.append(
            {"id": system_id, "label": format_label(code, description) or f"#{system_id}"}
        )

    logistic_units = []
    for unit_id, code, name, site_id in cur.execute(
        "SELECT lou_ID, lou_Code, lou_Name, lou_LogisticSiteID "
        "FROM dbo.COM_LogisticUnit ORDER BY lou_Code, lou_ID"
    ).fetchall():
        logistic_units.append(
            {
                "id": unit_id,
                "label": format_label(code, name) or f"#{unit_id}",
                "site_id": site_id,
            }
        )

    units = []
    length_units = []
    volume_units = []
    weight_units = []
    # Размерности LV_Dimension: 1 — дистанция, 3 — объём, 4 — вес
    # (VERIFIED 2026-12-24, данные тестовой базы).
    by_dimension = {1: length_units, 3: volume_units, 4: weight_units}
    for unit_id, code, description, dim_id in cur.execute(
        "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, u.unt_DimensionID "
        "FROM dbo.LV_Unit u "
        "LEFT JOIN dbo.LV_UnitLang ul ON ul.untl_UnitID = u.unt_ID AND ul.untl_LanguageID = 4 "
        "ORDER BY u.unt_ID"
    ).fetchall():
        label = (description or "").strip() or (code or "").strip() or f"#{unit_id}"
        option = {"id": unit_id, "label": label}
        units.append(option)
        bucket = by_dimension.get(dim_id)
        if bucket is not None:
            bucket.append(option)

    templates = []
    for tpl_id, description in cur.execute(
        "SELECT ptn_ID, ptn_Description FROM dbo.LV_ProductTemplate "
        "ORDER BY ptn_Description, ptn_ID"
    ).fetchall():
        templates.append(
            {"id": tpl_id, "label": (description or "").strip() or f"#{tpl_id}"}
        )

    item_types = []
    for type_id, code, message in cur.execute(
        "SELECT it.itt_ID, it.itt_Code, m.msg_Greek "
        "FROM dbo.SYS_ItemType it "
        "OUTER APPLY ("
        "SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = it.itt_MessageCode AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID"
        ") m "
        "ORDER BY it.itt_ID"
    ).fetchall():
        label = (message or "").strip() or (code or "").strip() or f"#{type_id}"
        item_types.append({"id": type_id, "label": label})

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

    stock_attributes = []
    for attr_id, code, label in cur.execute(
        "SELECT sa.sat_ID, sa.sat_Code, al.atl_Label "
        "FROM dbo.LV_StockAttributes sa "
        "OUTER APPLY ("
        "SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
        "WHERE a.atl_StkAttrID = sa.sat_ID AND a.atl_LanguageID = 4 "
        "ORDER BY a.atl_ID"
        ") al "
        "ORDER BY sa.sat_ID"
    ).fetchall():
        stock_attributes.append(
            {
                "id": attr_id,
                "label": (label or "").strip() or (code or "").strip() or f"#{attr_id}",
            }
        )

    barcode_types = []
    for type_id, code, message in cur.execute(
        "SELECT bt.btp_ID, bt.btp_Code, m.msg_Greek "
        "FROM dbo.LV_BarcodeType bt "
        "OUTER APPLY ("
        "SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = bt.btp_MessageCode AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID"
        ") m "
        "ORDER BY bt.btp_ID"
    ).fetchall():
        label = (message or "").strip() or (code or "").strip() or f"#{type_id}"
        barcode_types.append({"id": type_id, "label": label})

    unit_types = []
    for type_id, code, message in cur.execute(
        "SELECT ut.utp_ID, ut.utp_Code, m.msg_Greek "
        "FROM dbo.LV_UnitType ut "
        "OUTER APPLY ("
        "SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = ut.utp_MessageCode AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID"
        ") m "
        "ORDER BY ut.utp_ID"
    ).fetchall():
        label = _text(message) or (str(code).strip() if code is not None else "") or f"#{type_id}"
        unit_types.append({"id": type_id, "label": label})

    dimensions = []
    for dim_id, code, message in cur.execute(
        "SELECT dm.dim_ID, dm.dim_Code, m.msg_Greek "
        "FROM dbo.LV_Dimension dm "
        "OUTER APPLY ("
        "SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = dm.dim_MessageCode AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID"
        ") m "
        "ORDER BY dm.dim_ID"
    ).fetchall():
        label = _text(message) or (str(code).strip() if code is not None else "") or f"#{dim_id}"
        dimensions.append({"id": dim_id, "label": label})

    unit_use_levels = []
    for level_id, code, message in cur.execute(
        "SELECT iuu.iuu_ID, iuu.iuu_Code, m.msg_Greek "
        "FROM dbo.LV_ItemUnitUseLevel iuu "
        "OUTER APPLY ("
        "SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = iuu.iuu_Message_Code AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID"
        ") m "
        "ORDER BY iuu.iuu_ID"
    ).fetchall():
        label = _text(message) or (str(code).strip() if code is not None else "") or f"#{level_id}"
        unit_use_levels.append({"id": level_id, "label": label})

    # Фильтр trt_OperationLED = 1 — INFERRED (NEEDS HUMAN VERIFICATION):
    # операции склада, а не типы заданий.
    transaction_types = []
    for trt_id, code, message in cur.execute(
        "SELECT trt.trt_ID, trt.trt_Code, m.msg_Greek "
        "FROM dbo.LV_TransactionType trt "
        "OUTER APPLY ("
        "SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = trt.trt_MessageCode AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID"
        ") m "
        "WHERE trt.trt_OperationLED = 1 "
        "ORDER BY trt.trt_ID"
    ).fetchall():
        label = _text(message) or (str(code).strip() if code is not None else "") or f"#{trt_id}"
        transaction_types.append({"id": trt_id, "label": label})

    geometries = []
    for geometry_id, code, message in cur.execute(
        "SELECT g.gmt_ID, g.gmt_Code, m.msg_Greek "
        "FROM dbo.LV_Geometry g "
        "OUTER APPLY ("
        "SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = g.gmt_MessageCode AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID"
        ") m "
        "ORDER BY g.gmt_ID"
    ).fetchall():
        label = _text(message) or (str(code).strip() if code is not None else "") or f"#{geometry_id}"
        geometries.append({"id": geometry_id, "label": label})

    return {
        "depositors": depositors,
        "logistic_sites": logistic_sites,
        "units": units,
        "templates": templates,
        "item_types": item_types,
        "product_attributes": product_attributes,
        "stock_attributes": stock_attributes,
        "reserve_reasons": reserve_reasons,
        "storage_systems": storage_systems,
        "logistic_units": logistic_units,
        "barcode_types": barcode_types,
        "unit_types": unit_types,
        "dimensions": dimensions,
        "unit_use_levels": unit_use_levels,
        "transaction_types": transaction_types,
        "geometries": geometries,
        "length_units": length_units,
        "volume_units": volume_units,
        "weight_units": weight_units,
    }


_SUPPLIER_FROM = (
    "FROM dbo.LV_Supplier s "
    "LEFT JOIN dbo.LV_Company c ON c.cmp_ID = s.spl_CompanyID "
)

_SUPPLIER_NAME = (
    "COALESCE(NULLIF(LTRIM(RTRIM(c.cmp_ShortName)), N''), c.cmp_FullName)"
)


# Владелец товара у поставщика хранится в связке LV_SupplierDepositor
# (spd_SupplierID -> LV_Supplier, spd_DepositorID -> LV_Depositor).
# В этой базе связка пуста, поэтому владелец берётся ещё и из приёмок:
# у приёмки есть и поставщик (rct_SupplierID), и владелец (rct_DepositorID).
_SUPPLIER_DEPOSITOR = (
    "(EXISTS (SELECT 1 FROM dbo.LV_SupplierDepositor spd "
    "WHERE spd.spd_SupplierID = s.spl_ID AND spd.spd_DepositorID = ?) "
    "OR EXISTS (SELECT 1 FROM dbo.LV_Receipt rct "
    "WHERE rct.rct_SupplierID = s.spl_ID AND rct.rct_DepositorID = ?))"
)


def _supplier_where(
    q: str | None = None,
    depositor_id: int | None = None,
    code: str | None = None,
    description: str | None = None,
) -> tuple[str, list]:
    conditions: list[str] = []
    params: list = []
    if q:
        like = f"%{q}%"
        conditions.append("(s.spl_Code LIKE ? OR c.cmp_ShortName LIKE ? OR c.cmp_FullName LIKE ?)")
        params.extend([like, like, like])
    if depositor_id is not None:
        conditions.append(_SUPPLIER_DEPOSITOR)
        params.extend([depositor_id, depositor_id])
    if code:
        conditions.append("s.spl_Code LIKE ?")
        params.append(f"{code}%")
    if description:
        like = f"%{description}%"
        conditions.append("(c.cmp_ShortName LIKE ? OR c.cmp_FullName LIKE ?)")
        params.extend([like, like])
    if not conditions:
        return "", []
    return "WHERE " + " AND ".join(conditions) + " ", params


def count_suppliers(
    conn,
    q: str | None = None,
    depositor_id: int | None = None,
    code: str | None = None,
    description: str | None = None,
) -> int:
    where, params = _supplier_where(q, depositor_id, code, description)
    row = conn.cursor().execute(
        "SELECT COUNT_BIG(*) " + _SUPPLIER_FROM + where, *params
    ).fetchone()
    return int(row[0]) if row else 0


def list_suppliers(
    conn,
    limit: int = 50,
    q: str | None = None,
    depositor_id: int | None = None,
    offset: int = 0,
    code: str | None = None,
    description: str | None = None,
) -> list[dict]:
    where, params = _supplier_where(q, depositor_id, code, description)
    sql = (
        "SELECT s.spl_ID, s.spl_Code, "
        + _SUPPLIER_NAME
        + ", c.cmp_Address, c.cmp_Area, c.cmp_City "
        + _SUPPLIER_FROM
        + where
        + "ORDER BY s.spl_ID OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
    )
    rows = conn.cursor().execute(sql, *params, offset, limit).fetchall()
    return [
        {
            "id": r[0],
            "code": r[1],
            "name": r[2],
            "address": _text(r[3]),
            "area": _text(r[4]),
            "city": _text(r[5]),
        }
        for r in rows
    ]


def list_supplier_attributes(conn, supplier_id: int) -> list[dict]:
    """Вкладка «Атрибуты» окна «Поставщики - Поиск»: строки значений атрибутов
    выбранного поставщика (LV_SupplierAttributesValues) с кодом и русским
    названием атрибута (LV_AttributeLabel, язык 4, связь atl_SplAttrID)."""
    rows = conn.cursor().execute(
        "SELECT suv.suv_ID, suv.suv_AttributeID, sua.sua_Code, al.atl_Label, "
        "suv.suv_value "
        "FROM dbo.LV_SupplierAttributesValues suv "
        "JOIN dbo.LV_SupplierAttributes sua ON sua.sua_ID = suv.suv_AttributeID "
        "OUTER APPLY (SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
        "WHERE a.atl_SplAttrID = sua.sua_ID AND a.atl_LanguageID = 4 "
        "ORDER BY a.atl_ID) al "
        "WHERE suv.suv_SupplierID = ? "
        "ORDER BY suv.suv_ID",
        supplier_id,
    ).fetchall()
    return [
        {
            "id": r[0],
            "attribute_id": r[1],
            "code": r[2],
            "name": _text(r[3]) or _text(r[2]),
            "value": _text(r[4]),
        }
        for r in rows
    ]


def list_supplier_attribute_options(conn) -> list[dict]:
    """Словарь атрибутов поставщика для списка «Название атрибута»
    (код - название, как в серверном клиенте)."""
    rows = conn.cursor().execute(
        "SELECT sua.sua_ID, sua.sua_Code, al.atl_Label "
        "FROM dbo.LV_SupplierAttributes sua "
        "OUTER APPLY (SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
        "WHERE a.atl_SplAttrID = sua.sua_ID AND a.atl_LanguageID = 4 "
        "ORDER BY a.atl_ID) al "
        "ORDER BY sua.sua_DisplayPriority, sua.sua_ID"
    ).fetchall()
    return [
        {"id": r[0], "code": r[1], "name": _text(r[2]) or _text(r[1])}
        for r in rows
    ]


def list_supplier_attribute_codes(conn, attribute_id: int) -> list[dict]:
    """Список «Код» выбранного атрибута поставщика: LV_SupplierAttributeList
    с русскими значениями LV_AttributeListValue (язык 4)."""
    rows = conn.cursor().execute(
        "SELECT sul.sul_ID, sul.sul_Code, alv.all_Value "
        "FROM dbo.LV_SupplierAttributeList sul "
        "LEFT JOIN dbo.LV_AttributeListValue alv "
        "ON alv.all_SplAttrListID = sul.sul_ID AND alv.all_LanguageID = 4 "
        "WHERE sul.sul_AttributeID = ? "
        "ORDER BY sul.sul_ID",
        attribute_id,
    ).fetchall()
    return [
        {"id": r[0], "code": r[1], "value": _text(r[2])}
        for r in rows
    ]


# --- Окно «Владельцы товара - Поиск» ---

_DEPOSITOR_FROM = (
    "FROM dbo.LV_Depositor d "
    "LEFT JOIN dbo.LV_Company c ON c.cmp_ID = d.dep_CompanyID "
)


def _depositor_where(q: str | None = None, code: str | None = None) -> tuple[str, list]:
    conditions: list[str] = []
    params: list = []
    if q:
        like = f"%{q}%"
        conditions.append(
            "(d.dep_Code LIKE ? OR c.cmp_ShortName LIKE ? OR c.cmp_FullName LIKE ?)"
        )
        params.extend([like, like, like])
    if code:
        conditions.append("d.dep_Code LIKE ?")
        params.append(f"{code}%")
    if not conditions:
        return "", []
    return "WHERE " + " AND ".join(conditions) + " ", params


def count_depositors(conn, q: str | None = None, code: str | None = None) -> int:
    where, params = _depositor_where(q, code)
    row = conn.cursor().execute(
        "SELECT COUNT_BIG(*) " + _DEPOSITOR_FROM + where, *params
    ).fetchone()
    return int(row[0]) if row else 0


def list_depositors(
    conn,
    limit: int = 50,
    offset: int = 0,
    q: str | None = None,
    code: str | None = None,
) -> list[dict]:
    where, params = _depositor_where(q, code)
    sql = (
        "SELECT d.dep_ID, d.dep_Code, "
        "COALESCE(NULLIF(LTRIM(RTRIM(c.cmp_ShortName)), N''), c.cmp_FullName), "
        "c.cmp_Address, c.cmp_Area, c.cmp_City "
        + _DEPOSITOR_FROM
        + where
        + "ORDER BY d.dep_ID OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
    )
    rows = conn.cursor().execute(sql, *params, offset, limit).fetchall()
    return [
        {
            "id": r[0],
            "code": r[1],
            "name": r[2],
            "address": _text(r[3]),
            "area": _text(r[4]),
            "city": _text(r[5]),
        }
        for r in rows
    ]


# Признаки карточки «Владельцы товара - Управление»: ключ ответа ->
# столбец LV_Depositor.
_DEPOSITOR_FLAGS = (
    ("generate_sscc", "dep_GenerateSSCCLED"),
    ("print_pallet_label", "dep_PrintPaletLabelLED"),
    ("create_putaway_task", "dep_CreatePutawayTaskLED"),
    ("can_modify_order", "dep_CanModifyOrderLED"),
    ("confirm_backorder", "dep_ConfirmBackorderLED"),
    ("use_order_line_in_return", "dep_UseOrdLineInRetLineLED"),
    ("forbid_new_receipt_lines", "dep_ForbidNewRctLinesLED"),
    ("allow_duplicate_barcodes", "dep_AllowDuplicateBarcodesLED"),
    ("use_pattern_matching", "dep_UsePatternMatchingLED"),
    ("propose_receipt_alt_unit", "dep_ProposeRctAltUnitLED"),
    ("check_sn_quantity", "dep_CheckSNQuantityLED"),
    ("check_sn_quantity_out", "dep_CheckSNQuantityOutLED"),
    ("find_put_location_on_creation", "dep_FindPutLocOnCreationLED"),
    ("retain_mixed_by_content", "dep_RetainMixedByContentLED"),
    ("force_task_stock", "dep_ForceTaskStockLED"),
    ("forbid_transfer_reserved", "dep_ForbidTransferResevedLED"),
    ("confirm_new_shipment", "dep_ConfirmNewShipmentLED"),
    ("forbid_new_return_lines", "dep_ForbidNewRetLinesLED"),
    ("allow_rsv_reason_on_alloc", "dep_AllowRsvReasonOnAllocLED"),
    ("pod_signature_required", "dep_PODSignatureRequiredLED"),
    ("limit_cons_ref_to_carrier", "dep_LimitConsRefToCarrierLED"),
    ("receipt_retention", "dep_ReceiptRetentionLED"),
)


def get_depositor_detail(conn, dep_id: int) -> dict | None:
    """Карточка владельца товара: код, компания, тип расходного заказа,
    признаки и памятка. dep_id = 0 — пустая карточка для «Новый»."""
    cur = conn.cursor()
    row = None
    if dep_id > 0:
        row = cur.execute(
            "SELECT d.dep_ID, d.dep_Code, d.dep_CompanyID, "
            "COALESCE(NULLIF(LTRIM(RTRIM(c.cmp_ShortName)), N''), c.cmp_FullName), "
            "d.dep_DefaultOrderTypeID, ot.ort_Code, ot.ort_Description, "
            "d.dep_Memo, d.dep_Validation, "
            + ", ".join(column for _, column in _DEPOSITOR_FLAGS)
            + " FROM dbo.LV_Depositor d "
            "LEFT JOIN dbo.LV_Company c ON c.cmp_ID = d.dep_CompanyID "
            "LEFT JOIN dbo.LV_OrderType ot ON ot.ort_ID = d.dep_DefaultOrderTypeID "
            "WHERE d.dep_ID = ?",
            dep_id,
        ).fetchone()
        if row is None:
            return None

    flags = {
        key: bool(row[9 + index]) if row is not None else False
        for index, (key, _column) in enumerate(_DEPOSITOR_FLAGS)
    }
    companies = [
        {"id": r[0], "label": format_label(r[1], r[2]) or f"#{r[0]}"}
        for r in cur.execute(
            "SELECT TOP 1000 c.cmp_ID, c.cmp_Code, c.cmp_ShortName "
            "FROM dbo.LV_Company c ORDER BY c.cmp_ID"
        ).fetchall()
    ]
    order_types = [
        {"id": r[0], "label": format_label(r[1], r[2]) or f"#{r[0]}"}
        for r in cur.execute(
            "SELECT ort.ort_ID, ort.ort_Code, ort.ort_Description "
            "FROM dbo.LV_OrderType ort ORDER BY ort.ort_ID"
        ).fetchall()
    ]
    logistic_sites = [
        {"id": r[0], "label": _text(r[2]) or format_label(r[1], None) or f"#{r[0]}"}
        for r in cur.execute(
            "SELECT los_ID, los_Code, los_Description "
            "FROM dbo.COM_LogisticSite ORDER BY los_ID"
        ).fetchall()
    ]

    def _locations(flag: str) -> list[dict]:
        return [
            {"id": r[0], "label": format_label(r[1], _text(r[2])) or f"#{r[0]}"}
            for r in cur.execute(
                "SELECT loc_ID, loc_Code, loc_Description FROM dbo.LV_Location "
                "WHERE " + flag + " = 1 ORDER BY loc_Code"
            ).fetchall()
        ]

    receipt_locations = _locations("loc_ReceivingLED")
    return_locations = _locations("loc_ReturnsLED")
    picking_locations = _locations("loc_PickingLED")

    putaway_scenarios = [
        {"id": r[0], "label": format_label(r[1], _text(r[2])) or f"#{r[0]}"}
        for r in cur.execute(
            "SELECT psc_ID, psc_Code, psc_Description FROM dbo.LV_PutawayScenario "
            "ORDER BY psc_ID"
        ).fetchall()
    ]

    location_rows = []
    if dep_id > 0:
        for r in cur.execute(
            "SELECT dpl.dpl_ID, dpl.dpl_LogisticSiteID, ls.los_Description, "
            "dpl.dpl_ReceiptLocationID, ri.loc_Code, "
            "dpl.dpl_ReturnLocationID, rr.loc_Code, "
            "dpl.dpl_PickingLocationID, rp.loc_Code, "
            "dpl.dpl_PutawayScenarioID, ps.psc_Code, ps.psc_Description, "
            "dpl.dpl_LeavePickingPriorityLED "
            "FROM dbo.LV_DepositorParameterLS dpl "
            "LEFT JOIN dbo.COM_LogisticSite ls ON ls.los_ID = dpl.dpl_LogisticSiteID "
            "LEFT JOIN dbo.LV_Location ri ON ri.loc_ID = dpl.dpl_ReceiptLocationID "
            "LEFT JOIN dbo.LV_Location rr ON rr.loc_ID = dpl.dpl_ReturnLocationID "
            "LEFT JOIN dbo.LV_Location rp ON rp.loc_ID = dpl.dpl_PickingLocationID "
            "LEFT JOIN dbo.LV_PutawayScenario ps ON ps.psc_ID = dpl.dpl_PutawayScenarioID "
            "WHERE dpl.dpl_DepositorID = ? ORDER BY dpl.dpl_ID",
            dep_id,
        ).fetchall():
            location_rows.append(
                {
                    "id": r[0],
                    "logistic_site_id": r[1],
                    "logistic_site": _text(r[2]),
                    "receipt_location_id": r[3],
                    "receipt_location": _text(r[4]),
                    "return_location_id": r[5],
                    "return_location": _text(r[6]),
                    "picking_location_id": r[7],
                    "picking_location": _text(r[8]),
                    "putaway_scenario_id": r[9],
                    "putaway_scenario": format_label(r[10], _text(r[11])) or None,
                    "leave_picking_priority": bool(r[12]),
                }
            )

    stock_attributes = [
        {
            "id": r[0],
            "label": (r[2] or "").strip() or (r[1] or "").strip() or f"#{r[0]}",
        }
        for r in cur.execute(
            "SELECT sa.sat_ID, sa.sat_Code, al.atl_Label "
            "FROM dbo.LV_StockAttributes sa "
            "OUTER APPLY ("
            "SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
            "WHERE a.atl_StkAttrID = sa.sat_ID AND a.atl_LanguageID = 4 "
            "ORDER BY a.atl_ID"
            ") al ORDER BY sa.sat_ID"
        ).fetchall()
    ]

    stock_attribute_rows = []
    if dep_id > 0:
        for r in cur.execute(
            "SELECT dsa.dsa_ID, dsa.dsa_StockAttributeID, "
            "COALESCE(al.atl_Label, sa.sat_Code) "
            "FROM dbo.LV_DepositorStockAttribute dsa "
            "LEFT JOIN dbo.LV_StockAttributes sa "
            "ON sa.sat_ID = dsa.dsa_StockAttributeID "
            "OUTER APPLY ("
            "SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
            "WHERE a.atl_StkAttrID = dsa.dsa_StockAttributeID "
            "AND a.atl_LanguageID = 4 ORDER BY a.atl_ID"
            ") al WHERE dsa.dsa_DepositorID = ? ORDER BY dsa.dsa_ID",
            dep_id,
        ).fetchall():
            stock_attribute_rows.append(
                {
                    "id": r[0],
                    "attribute_id": r[1],
                    "label": _text(r[2]),
                }
            )

    order_attribute_rows = []
    if dep_id > 0:
        for r in cur.execute(
            "SELECT doa.doa_ID, doa.doa_StockAttributeID, "
            "COALESCE(al.atl_Label, sa.sat_Code), "
            "doa.doa_RequiredLED, doa.doa_UseDefaultValueLED "
            "FROM dbo.LV_DepositorOrderAttribute doa "
            "LEFT JOIN dbo.LV_StockAttributes sa "
            "ON sa.sat_ID = doa.doa_StockAttributeID "
            "OUTER APPLY ("
            "SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
            "WHERE a.atl_StkAttrID = doa.doa_StockAttributeID "
            "AND a.atl_LanguageID = 4 ORDER BY a.atl_ID"
            ") al WHERE doa.doa_DepositorID = ? ORDER BY doa.doa_ID",
            dep_id,
        ).fetchall():
            order_attribute_rows.append(
                {
                    "id": r[0],
                    "attribute_id": r[1],
                    "label": _text(r[2]),
                    "required": bool(r[3]),
                    "use_default_value": bool(r[4]),
                }
            )

    return {
        "id": row[0] if row is not None else 0,
        "code": row[1] if row is not None else None,
        "company_id": row[2] if row is not None else None,
        "company": _text(row[3]) if row is not None else None,
        "order_type_id": row[4] if row is not None else None,
        "order_type": (
            (format_label(row[5], row[6]) or None) if row is not None else None
        ),
        "memo": row[7] if row is not None else None,
        "validation": row[8] if row is not None else None,
        "flags": flags,
        "companies": companies,
        "order_types": order_types,
        "location_rows": location_rows,
        "stock_attribute_rows": stock_attribute_rows,
        "stock_attributes": stock_attributes,
        "order_attribute_rows": order_attribute_rows,
        "logistic_sites": logistic_sites,
        "receipt_locations": receipt_locations,
        "return_locations": return_locations,
        "picking_locations": picking_locations,
        "putaway_scenarios": putaway_scenarios,
    }


# --- Сохранение карточки «Владельцы товара - Управление» ---
#
# 2026-12-26 администратор разрешил запись справочника владельцев товара в
# тестовую LV_MERIDIAN. Пишем LV_Depositor и строки размещения
# LV_DepositorParameterLS одной транзакцией учётной записью MSSQL_WRITE_USER
# (wms_web_rw, db_datawriter). Домен новой записи — 0, как у товаров.


class DepositorSaveConflict(ValueError):
    """Сохранение отклонено проверкой данных (например, повтор кода)."""


_DEPOSITOR_EDIT_COLUMNS = (
    "dep_Code",
    "dep_CompanyID",
    "dep_DefaultOrderTypeID",
    "dep_Memo",
    "dep_Validation",
) + tuple(column for _, column in _DEPOSITOR_FLAGS)

# Таблицы вне удаляемого набора, которые ссылаются на владельца товара
# (foreign_keys.csv: 88 пар). Собственные таблицы LV_DepositorParameterLS,
# LV_DepositorStockAttribute и LV_DepositorOrderAttribute (3 пары) в список не
# входят: их строки удаляются вместе с владельцем, остальные 85 пар
# проверяются перед удалением.
_DEPOSITOR_REF_CHECKS = (
    ("LV_AgencyTemp", "agyt_DepositorID"),
    ("LV_BonusPolicy", "bop_DepositorID"),
    ("LV_BonusStrategy", "bos_DepositorID"),
    ("CT_CargoOrder", "cor_DepositorID"),
    ("CT_CargoReceipt", "cro_DepositorID"),
    ("FSM_ControlGroupProduct", "cgp_DepositorID"),
    ("CT_Container", "con_DepositorID"),
    ("LV_CountDetailStock", "cds_DepositorID"),
    ("LV_Customer", "cus_DepositorID"),
    ("LV_CustomerTemp", "cust_DepositorID"),
    ("LV_DepositorAttributeValues", "dev_DepositorID"),
    ("LV_DepContainerAttribute", "daa_DepositorID"),
    ("LV_DepositorFSAttribute", "dfa_DepositorID"),
    ("LV_DepositorOrderExecute", "doe_DepositorID"),
    ("LV_DepOrderMasterAttr", "dom_DepositorID"),
    ("LV_DepOrderOrdAttr", "doo_DepositorID"),
    ("LV_DepositorAgency", "dag_DepositorID"),
    ("LV_DepositorBarcodeLayout", "dbl_DepositorID"),
    ("LV_DepositorPack", "dpk_DepositorID"),
    ("LV_DepPOMasterAttr", "dpm_DepositorID"),
    ("LV_DepPORctAttr", "dpa_DepositorID"),
    ("LV_DepositorReceiptAttribute", "dca_DepositorID"),
    ("LV_DepReceiptMasterAttr", "dcm_DepositorID"),
    ("LV_DepReceiptRctAttr", "drr_DepositorID"),
    ("LV_DepReqProdAttr", "drq_DepositorID"),
    ("LV_DepReturnMasterAttr", "dtm_DepositorID"),
    ("LV_DepositorReturnAttribute", "dta_DepositorID"),
    ("LV_DepReturnRctAttr", "drc_DepositorID"),
    ("LV_DepositorSNPattern", "dsn_DepositorID"),
    ("LV_DepositorSSCCBarcode", "dsb_DepositorID"),
    ("ST_DocumentDepBridgeSort", "ddb_DepositorID"),
    ("ST_DocumentDepParameters", "tdp_DepositorID"),
    ("ST_DocumentFixedColumnsDep", "dfc_DepositorID"),
    ("ST_DocumentTrans", "dtr_DepositorID"),
    ("ST_DocumentTransAttrDep", "dtd_DepositorID"),
    ("ST_DocumentTransStockAttrDep", "dsd_DepositorID"),
    ("ST_DocumentTransTotalProduct", "tot_DepositorID"),
    ("ST_DocumentTransTotalPeriod", "tpo_DepositorID"),
    ("LV_ERPInventory", "eri_DepositorID"),
    ("COM_FormReportDepositor", "frd_DepositorID"),
    ("FSM_NutritionValues", "nbt_DepositorID"),
    ("FSM_TestOrderReference", "tor_DepositorID"),
    ("FSM_HazardsByItem", "hbi_DepositorID"),
    ("LV_ImpDepModRights", "idm_DepositorID"),
    ("LV_ImportFile", "imp_DepositorID"),
    ("COM_Inventory", "inv_DepositorID"),
    ("COM_InventoryExt", "invx_DepositorID"),
    ("LV_Location", "loc_DepositorID"),
    ("FSM_ControlObject", "cob_DepositorID"),
    ("BI_MeasurementDepLS", "mdl_DepositorID"),
    ("BI_MSRByDimension", "msb_DepositorID"),
    ("LV_Order", "ord_DepositorID"),
    ("LV_Order", "ord_ToDepositorID"),
    ("LV_OrderTemp", "ordt_DepositorID"),
    ("BI_PNLMsrByDimension", "pmr_DepositorID"),
    ("BI_PriceListDepositorLS", "pdl_DepositorID"),
    ("LV_PrintLabel", "prl_DepositorID"),
    ("PRO_MaterialsByPS", "bol_DepositorID"),
    ("LV_ProductDepositor", "pdp_DepositorID"),
    ("LV_ProductTemp", "prdt_DepositorID"),
    ("FSM_PRP_JobObject", "joo_DepositorID"),
    ("LV_PurchaseOrder", "por_DepositorID"),
    ("LV_Receipt", "rct_DepositorID"),
    ("LV_ReplenishmentAdvice", "rpa_DepositorID"),
    ("LV_ShipStock", "shs_DepositorID"),
    ("LV_SN", "snr_DepositorID"),
    ("ST_SeriesDepositor", "dse_DepositorID"),
    ("LV_Stock", "stk_DepositorID"),
    ("LV_SupplierDepositor", "spd_DepositorID"),
    ("BI_ServiceContract", "svc_DepositorID"),
    ("LV_Task", "tsk_DepositorID"),
    ("ST_TransAccountTypeReqAttr", "aca_DepositorID"),
    ("ST_TransAccountTypeCopies", "tcp_DepositorID"),
    ("ST_TransAccountTypeDepositor", "tad_DepositorID"),
    ("LV_UserDepositor", "usd_DepositorID"),
    ("LV_UserOrderTemplate", "uot_DepositorID"),
    ("BI_WorkOrder", "woo_DepositorID"),
    ("PRO_InventoryLogProduction", "ilp_DepositorID"),
    ("PRO_IntItemsFlowByProdOrder", "pif_DepositorID"),
    ("PRO_ProductionOrder", "pod_RefDepositorID"),
    ("PRO_MaterialsByProdOrder", "pol_DepositorID"),
    ("PRO_ProdItemsByProdOrder", "ppi_DepositorID"),
    ("PRO_ProductionSpecification", "psp_RefDepositorID"),
    ("PRO_IntItemsFlowByPS", "sif_DepositorID"),
    ("PRO_ProdItemsByPS", "spi_DepositorID"),
)

_DEPOSITOR_DELETE_IN_USE = (
    "Владельца товара нельзя удалить: на него ссылаются товары, остатки, "
    "документы или настройки склада."
)


def _depositor_values(data) -> list:
    values: list = [
        data.code,
        data.company_id,
        data.order_type_id,
        data.memo,
        data.validation,
    ]
    for key, _column in _DEPOSITOR_FLAGS:
        values.append(_bit(bool(data.flags.get(key, False))))
    return values


def _depositor_code_taken(cur, code: str | None, dep_id: int | None = None) -> bool:
    if not code:
        return False
    if dep_id is None:
        row = cur.execute(
            "SELECT 1 FROM dbo.LV_Depositor WHERE dep_Code = ?", code
        ).fetchone()
    else:
        row = cur.execute(
            "SELECT 1 FROM dbo.LV_Depositor WHERE dep_Code = ? AND dep_ID <> ?",
            code,
            dep_id,
        ).fetchone()
    return row is not None


def _save_depositor_rows(cur, dep_id: int, rows) -> None:
    """Синхронизирует строки LV_DepositorParameterLS с телом карточки."""
    existing = {
        r[0]
        for r in cur.execute(
            "SELECT dpl_ID FROM dbo.LV_DepositorParameterLS WHERE dpl_DepositorID = ?",
            dep_id,
        ).fetchall()
    }
    kept: set[int] = set()
    for row in rows:
        values = (
            row.logistic_site_id,
            row.receipt_location_id,
            row.return_location_id,
            row.picking_location_id,
            row.putaway_scenario_id,
            _bit(bool(row.leave_picking_priority)),
        )
        if row.id is not None and row.id in existing and row.id not in kept:
            cur.execute(
                "UPDATE dbo.LV_DepositorParameterLS SET dpl_LogisticSiteID = ?, "
                "dpl_ReceiptLocationID = ?, dpl_ReturnLocationID = ?, "
                "dpl_PickingLocationID = ?, dpl_PutawayScenarioID = ?, "
                "dpl_LeavePickingPriorityLED = ? "
                "WHERE dpl_ID = ? AND dpl_DepositorID = ?",
                *values,
                row.id,
                dep_id,
            )
            kept.add(row.id)
        else:
            cur.execute(
                "INSERT INTO dbo.LV_DepositorParameterLS (dpl_ID, dpl_DepositorID, "
                "dpl_LogisticSiteID, dpl_ReceiptLocationID, dpl_ReturnLocationID, "
                "dpl_PickingLocationID, dpl_PutawayScenarioID, "
                "dpl_LeavePickingPriorityLED, dpl_DomainID) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)",
                _next_id(cur, "LV_DepositorParameterLS", "dpl_ID"),
                dep_id,
                *values,
            )
    for row_id in existing - kept:
        cur.execute(
            "DELETE FROM dbo.LV_DepositorParameterLS "
            "WHERE dpl_ID = ? AND dpl_DepositorID = ?",
            row_id,
            dep_id,
        )


def _save_depositor_stock_attributes(cur, dep_id: int, rows) -> None:
    """Синхронизирует строки LV_DepositorStockAttribute с телом карточки."""
    existing = {
        r[0]
        for r in cur.execute(
            "SELECT dsa_ID FROM dbo.LV_DepositorStockAttribute "
            "WHERE dsa_DepositorID = ?",
            dep_id,
        ).fetchall()
    }
    kept: set[int] = set()
    for row in rows:
        if row.attribute_id is None and row.id not in existing:
            continue
        if row.id is not None and row.id in existing and row.id not in kept:
            cur.execute(
                "UPDATE dbo.LV_DepositorStockAttribute SET dsa_StockAttributeID = ? "
                "WHERE dsa_ID = ? AND dsa_DepositorID = ?",
                row.attribute_id,
                row.id,
                dep_id,
            )
            kept.add(row.id)
        elif row.attribute_id is not None:
            cur.execute(
                "INSERT INTO dbo.LV_DepositorStockAttribute (dsa_ID, "
                "dsa_DepositorID, dsa_StockAttributeID, dsa_DomainID) "
                "VALUES (?, ?, ?, 0)",
                _next_id(cur, "LV_DepositorStockAttribute", "dsa_ID"),
                dep_id,
                row.attribute_id,
            )
    for row_id in existing - kept:
        cur.execute(
            "DELETE FROM dbo.LV_DepositorStockAttribute "
            "WHERE dsa_ID = ? AND dsa_DepositorID = ?",
            row_id,
            dep_id,
        )


def _save_depositor_order_attributes(cur, dep_id: int, rows) -> None:
    """Синхронизирует строки LV_DepositorOrderAttribute с телом карточки."""
    existing = {
        r[0]
        for r in cur.execute(
            "SELECT doa_ID FROM dbo.LV_DepositorOrderAttribute "
            "WHERE doa_DepositorID = ?",
            dep_id,
        ).fetchall()
    }
    kept: set[int] = set()
    for row in rows:
        values = (
            row.attribute_id,
            _bit(bool(row.required)),
            _bit(bool(row.use_default_value)),
        )
        if row.id is not None and row.id in existing and row.id not in kept:
            cur.execute(
                "UPDATE dbo.LV_DepositorOrderAttribute SET "
                "doa_StockAttributeID = ?, doa_RequiredLED = ?, "
                "doa_UseDefaultValueLED = ? "
                "WHERE doa_ID = ? AND doa_DepositorID = ?",
                *values,
                row.id,
                dep_id,
            )
            kept.add(row.id)
        elif row.attribute_id is not None:
            cur.execute(
                "INSERT INTO dbo.LV_DepositorOrderAttribute (doa_ID, "
                "doa_DepositorID, doa_StockAttributeID, doa_RequiredLED, "
                "doa_UseDefaultValueLED, doa_DomainID) VALUES (?, ?, ?, ?, ?, 0)",
                _next_id(cur, "LV_DepositorOrderAttribute", "doa_ID"),
                dep_id,
                *values,
            )
    for row_id in existing - kept:
        cur.execute(
            "DELETE FROM dbo.LV_DepositorOrderAttribute "
            "WHERE doa_ID = ? AND doa_DepositorID = ?",
            row_id,
            dep_id,
        )


def save_depositor(conn, dep_id: int, data) -> bool:
    """Сохраняет карточку владельца товара одной транзакцией.

    Возвращает False, если владельца нет. Повтор кода — DepositorSaveConflict.
    """
    cur = conn.cursor()
    try:
        row = cur.execute(
            "SELECT dep_ID FROM dbo.LV_Depositor WITH (UPDLOCK, ROWLOCK) "
            "WHERE dep_ID = ?",
            dep_id,
        ).fetchone()
        if row is None:
            conn.rollback()
            return False
        if _depositor_code_taken(cur, data.code, dep_id):
            raise DepositorSaveConflict("Код владельца товара уже занят: " + data.code)
        cur.execute(
            "UPDATE dbo.LV_Depositor SET "
            + ", ".join(column + " = ?" for column in _DEPOSITOR_EDIT_COLUMNS)
            + " WHERE dep_ID = ?",
            *_depositor_values(data),
            dep_id,
        )
        _save_depositor_rows(cur, dep_id, data.location_rows)
        _save_depositor_stock_attributes(cur, dep_id, data.stock_attribute_rows)
        _save_depositor_order_attributes(cur, dep_id, data.order_attribute_rows)
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


def create_depositor(conn, data) -> int:
    """Создаёт владельца товара одной транзакцией, возвращает новый dep_ID."""
    cur = conn.cursor()
    try:
        if _depositor_code_taken(cur, data.code):
            raise DepositorSaveConflict("Код владельца товара уже занят: " + data.code)
        new_id = _next_id(cur, "LV_Depositor", "dep_ID")
        cur.execute(
            "INSERT INTO dbo.LV_Depositor (dep_ID, "
            + ", ".join(_DEPOSITOR_EDIT_COLUMNS)
            + ", dep_DomainID) VALUES (?, "
            + ", ".join("?" for _ in _DEPOSITOR_EDIT_COLUMNS)
            + ", 0)",
            new_id,
            *_depositor_values(data),
        )
        _save_depositor_rows(cur, new_id, data.location_rows)
        _save_depositor_stock_attributes(cur, new_id, data.stock_attribute_rows)
        _save_depositor_order_attributes(cur, new_id, data.order_attribute_rows)
        conn.commit()
        return new_id
    except Exception:
        conn.rollback()
        raise


def delete_depositor(conn, dep_id: int) -> bool:
    """Удаляет владельца товара и его строки размещения одной транзакцией.

    Возвращает False, если владельца нет; при ссылках из других таблиц —
    DepositorSaveConflict, ничего не удаляется.
    """
    cur = conn.cursor()
    try:
        row = cur.execute(
            "SELECT dep_ID FROM dbo.LV_Depositor WITH (UPDLOCK, ROWLOCK) "
            "WHERE dep_ID = ?",
            dep_id,
        ).fetchone()
        if row is None:
            conn.rollback()
            return False
        for table, column in _DEPOSITOR_REF_CHECKS:
            used = cur.execute(
                "SELECT TOP 1 1 FROM dbo." + table + " WHERE " + column + " = ?",
                dep_id,
            ).fetchone()
            if used is not None:
                raise DepositorSaveConflict(_DEPOSITOR_DELETE_IN_USE)
        cur.execute(
            "DELETE FROM dbo.LV_DepositorParameterLS WHERE dpl_DepositorID = ?",
            dep_id,
        )
        cur.execute(
            "DELETE FROM dbo.LV_DepositorStockAttribute WHERE dsa_DepositorID = ?",
            dep_id,
        )
        cur.execute(
            "DELETE FROM dbo.LV_DepositorOrderAttribute WHERE doa_DepositorID = ?",
            dep_id,
        )
        cur.execute("DELETE FROM dbo.LV_Depositor WHERE dep_ID = ?", dep_id)
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


# --- Окно «Единица - Поиск» ---

_UNIT_FROM = (
    "FROM dbo.LV_Unit u "
    "LEFT JOIN dbo.LV_UnitLang ul ON ul.untl_UnitID = u.unt_ID AND ul.untl_LanguageID = 4 "
    "LEFT JOIN dbo.LV_UnitType ut ON ut.utp_ID = u.unt_TypeID "
    "LEFT JOIN dbo.LV_Dimension dm ON dm.dim_ID = u.unt_DimensionID "
    "OUTER APPLY (SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
    "WHERE msg.msg_code = ut.utp_MessageCode AND msg.msg_languageID = 4 "
    "ORDER BY msg.msg_ID) m "
    "OUTER APPLY (SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
    "WHERE msg.msg_code = dm.dim_MessageCode AND msg.msg_languageID = 4 "
    "ORDER BY msg.msg_ID) m2 "
)


def _unit_where(
    q: str | None = None,
    code: str | None = None,
    description: str | None = None,
    type_id: int | None = None,
    dimension_id: int | None = None,
) -> tuple[str, list]:
    conditions: list[str] = []
    params: list = []
    if q:
        like = f"%{q}%"
        conditions.append("(u.unt_Code LIKE ? OR ul.untl_Description LIKE ?)")
        params.extend([like, like])
    if code:
        conditions.append("u.unt_Code LIKE ?")
        params.append(f"{code}%")
    if description:
        conditions.append("ul.untl_Description LIKE ?")
        params.append(f"%{description}%")
    if type_id:
        conditions.append("u.unt_TypeID = ?")
        params.append(type_id)
    if dimension_id:
        conditions.append("u.unt_DimensionID = ?")
        params.append(dimension_id)
    if not conditions:
        return "", []
    return "WHERE " + " AND ".join(conditions) + " ", params


def count_units(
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


def list_units(
    conn,
    limit: int = 50,
    offset: int = 0,
    q: str | None = None,
    code: str | None = None,
    description: str | None = None,
    type_id: int | None = None,
    dimension_id: int | None = None,
) -> list[dict]:
    where, params = _unit_where(q, code, description, type_id, dimension_id)
    sql = (
        "SELECT u.unt_ID, u.unt_Code, ul.untl_Description, ul.untl_ShortDescription, "
        "ut.utp_Code, m.msg_Greek, dm.dim_Code, m2.msg_Greek, "
        "u.unt_Conversion, u.unt_ConvExponent "
        + _UNIT_FROM
        + where
        + "ORDER BY u.unt_ID OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
    )
    rows = conn.cursor().execute(sql, *params, offset, limit).fetchall()
    return [
        {
            "id": r[0],
            "code": r[1],
            "description": _text(r[2]),
            "short_description": _text(r[3]),
            "type": _text(r[5]) or _text(r[4]),
            "dimension": _text(r[7]) or (_text(r[6]) and str(r[6])),
            "conversion": r[8],
            "conv_exponent": r[9],
            "type_code": r[4],
            "dimension_code": r[6],
        }
        for r in rows
    ]


# --- Карточка «Товар - Управление» (чтение) ---

_UNIT_LABEL = (
    "LEFT JOIN dbo.LV_UnitLang ul ON ul.untl_UnitID = u.unt_ID AND ul.untl_LanguageID = 4 "
)


def _flag(value: object) -> bool:
    return bool(value) if value is not None else False


def _text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def get_product_detail(conn, prd_id: int) -> dict | None:
    """Карточка товара: общие сведения, владельцы, площадки, единицы,
    атрибуты, штрихкоды, поставщики, возвратная тара, заменители, формула."""
    cur = conn.cursor()
    row = cur.execute(
        "SELECT p.prd_ID, p.prd_PrimaryCode, p.prd_SecondaryCode, pl.prdl_Description, "
        "pl.prdl_ShortDescription, p.prd_InactiveLED, p.prd_TemplateLED, p.prd_TemplateID, "
        "rt.ptn_Description, pt.ptn_Description, p.prd_ItemTypeID, it.itt_Code, m.msg_Greek, "
        "p.prd_PackingMaterialLED, p.prd_BondLED, p.prd_AllowFreeStockAttrLED, "
        "p.prd_LotControlledLED, p.prd_VariantControlledLED, p.prd_VarCodeGenerateLED, "
        "p.prd_VariantSeq, p.prd_UseWholeUnitLED, p.prd_UseExtInvLED, "
        "p.prd_AllocateQCStockLED, p.prd_KeepKitInvLED, p.prd_NoAccountStockLED, "
        "p.prd_KeepPickTasksInSULED, p.prd_PutByFIFOLED, p.prd_TryPutInPickingSectorLED, "
        "p.prd_MergeDifAltQtyLED, p.prd_LotFormula, p.prd_LotSeq, p.prd_LotLastSeqRefVal, "
        "p.prd_Validation, p.prd_UseLocalValidationLED, "
        "p.prd_ReceiptReserveReasonID, p.prd_QtyPerOrderLabel "
        "FROM dbo.LV_Product p "
        "LEFT JOIN dbo.LV_ProductLang pl ON pl.prdl_ProductID = p.prd_ID AND pl.prdl_LanguageID = 4 "
        "LEFT JOIN dbo.LV_ProductTemplate rt ON rt.ptn_ID = p.prd_TemplateID "
        "OUTER APPLY (SELECT TOP 1 t.ptn_Description FROM dbo.LV_ProductTemplate t "
        "WHERE t.ptn_ProductID = p.prd_ID ORDER BY t.ptn_ID) pt "
        "LEFT JOIN dbo.SYS_ItemType it ON it.itt_ID = p.prd_ItemTypeID "
        "OUTER APPLY (SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = it.itt_MessageCode AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID) m "
        "WHERE p.prd_ID = ?",
        prd_id,
    ).fetchone()
    if row is None:
        return None

    general = {
        "prd_id": row[0],
        "primary_code": row[1],
        "secondary_code": row[2],
        "description": row[3],
        "short_description": row[4],
        "inactive": _flag(row[5]),
        "template_flag": _flag(row[6]),
        "template_id": row[7],
        "product_template": row[8],
        "item_template": row[9],
        "item_type_id": row[10],
        "item_type": format_label(row[11], row[12]) or _text(row[12]),
        "packing_material": _flag(row[13]),
        "bond": _flag(row[14]),
        "allow_free_stock_attr": _flag(row[15]),
        "lot_controlled": _flag(row[16]),
        "variant_controlled": _flag(row[17]),
        "var_code_generate": _flag(row[18]),
        "variant_seq": row[19],
        "use_whole_unit": _flag(row[20]),
        "use_ext_inv": _flag(row[21]),
        "allocate_qc_stock": _flag(row[22]),
        "keep_kit_inv": _flag(row[23]),
        "no_account_stock": _flag(row[24]),
    }
    extra = {
        "keep_pick_tasks_in_su": _flag(row[25]),
        "put_by_fifo": _flag(row[26]),
        "try_put_in_picking_sector": _flag(row[27]),
        "merge_dif_alt_qty": _flag(row[28]),
        "receipt_reserve_reason_id": row[34],
        "qty_per_order_label": row[35],
    }
    formula = {
        "lot_formula": row[29],
        "lot_seq": row[30],
        "lot_last_seq_ref_val": row[31],
    }
    validation = {
        "script": row[32],
        "use_local": _flag(row[33]),
    }

    owners = [
        {"id": r[0], "depositor_id": r[0], "label": format_label(r[1], r[2]) or f"#{r[0]}"}
        for r in cur.execute(
            "SELECT d.dep_ID, d.dep_Code, c.cmp_ShortName "
            "FROM dbo.LV_ProductDepositor pdp "
            "JOIN dbo.LV_Depositor d ON d.dep_ID = pdp.pdp_DepositorID "
            "LEFT JOIN dbo.LV_Company c ON c.cmp_ID = d.dep_CompanyID "
            "WHERE pdp.pdp_ProductID = ? ORDER BY d.dep_ID",
            prd_id,
        ).fetchall()
    ]

    ls_rows = [
        {
            "id": r[0],
            "logistic_site_id": r[1],
            "logistic_site": format_label(r[2], r[3]) or f"#{r[1]}",
            "track_serial": _flag(r[4]),
            "sn_top_pack": _flag(r[5]),
            "sn_per_sscc": _flag(r[6]),
            "safety_stock": r[7],
            "retention_percent": r[8],
            "ship_price": r[9],
            "reorder_review_period": r[10],
            "po_lead_time": r[11],
            "replenishment_qty": r[12],
            "replenishment_unit": (r[14] or r[13]),
            "replenishment_unit_id": r[15],
            "default_lu_id": r[16],
            "default_lu": format_label(r[17], r[18]),
        }
        for r in cur.execute(
            "SELECT pls.pls_ID, pls.pls_LogisticSiteID, lo.los_Code, lo.los_Description, "
            "pls.pls_SNLED, pls.pls_TopQtySNLED, pls.pls_SNPerSSCCLED, pls.pls_SafetyStock, "
            "pls.pls_RetentionPercentage, pls.pls_SUValue, pls.pls_ReorderReviewPeriod, "
            "pls.pls_POLeadTime, pls.pls_MinReplQty, u.unt_Code, ul.untl_Description, "
            "pls.pls_ReplItemUnitID, pls.pls_DefaultLUID, lu.lou_Code, lu.lou_Name "
            "FROM dbo.LV_ProductLS pls "
            "LEFT JOIN dbo.COM_LogisticSite lo ON lo.los_ID = pls.pls_LogisticSiteID "
            "LEFT JOIN dbo.COM_LogisticUnit lu ON lu.lou_ID = pls.pls_DefaultLUID "
            "LEFT JOIN dbo.LV_ItemUnit rui ON rui.itu_ID = pls.pls_ReplItemUnitID "
            "LEFT JOIN dbo.LV_Unit u ON u.unt_ID = rui.itu_UnitID "
            + _UNIT_LABEL
            + "WHERE pls.pls_ProductID = ? ORDER BY pls.pls_ID",
            prd_id,
        ).fetchall()
    ]

    store_sys_rows = [
        {
            "id": r[0],
            "storage_system_id": r[1],
            "storage_system": format_label(r[2], r[3]),
            "priority": r[4],
        }
        for r in cur.execute(
            "SELECT pss.pss_ID, pss.pss_StorageSystemID, sts.sts_Code, sts.sts_Description, "
            "pss.pss_Priority "
            "FROM dbo.LV_ProductStoreSys pss "
            "LEFT JOIN dbo.LV_StorageSystems sts ON sts.sts_ID = pss.pss_StorageSystemID "
            "WHERE pss.pss_ProductID = ? ORDER BY pss.pss_Priority, pss.pss_ID",
            prd_id,
        ).fetchall()
    ]

    retain_rows = [
        {
            "id": r[0],
            "attribute_id": r[1],
            "attribute": (r[3] or r[2]),
            "code": r[4],
            "value": r[5],
        }
        for r in cur.execute(
            "SELECT psr.psr_ID, psr.psr_AttributeID, sa.sat_Code, al.atl_Label, "
            "psr.psr_Code, psr.psr_Value "
            "FROM dbo.LV_ProdStockAttrValRetain psr "
            "LEFT JOIN dbo.LV_StockAttributes sa ON sa.sat_ID = psr.psr_AttributeID "
            "OUTER APPLY (SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
            "WHERE a.atl_StkAttrID = psr.psr_AttributeID AND a.atl_LanguageID = 4 "
            "ORDER BY a.atl_ID) al "
            "WHERE psr.psr_ProductID = ? ORDER BY psr.psr_ID",
            prd_id,
        ).fetchall()
    ]

    units = [
        {
            "id": r[0],
            "code": r[1],
            "label": _text(r[2]) or _text(r[3]) or _text(r[1]),
            "use_level": r[5] or r[4],
            "is_minimum": _flag(r[6]),
            "parent_id": r[7],
            "parent_quantity": r[8],
            "unit_id": r[9],
        }
        for r in cur.execute(
            "SELECT itu.itu_ID, u.unt_Code, ul.untl_Description, ul.untl_ShortDescription, "
            "iuu.iuu_Message_Code, m.msg_Greek, itu.itu_ConsumerUnitLED, "
            "h.iph_ParentItemUnitID, h.iph_Quantity, u.unt_ID "
            "FROM dbo.LV_ItemUnit itu "
            "LEFT JOIN dbo.LV_Unit u ON u.unt_ID = itu.itu_UnitID "
            + _UNIT_LABEL
            + "LEFT JOIN dbo.LV_ItemUnitUseLevel iuu ON iuu.iuu_ID = itu.itu_UseLevelID "
            "OUTER APPLY (SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
            "WHERE msg.msg_code = iuu.iuu_Message_Code AND msg.msg_languageID = 4 "
            "ORDER BY msg.msg_ID) m "
            "OUTER APPLY (SELECT TOP 1 iph.iph_ParentItemUnitID, iph.iph_Quantity "
            "FROM dbo.LV_ItemPackTypeHierarchy iph "
            "WHERE iph.iph_ChildItemUnitID = itu.itu_ID ORDER BY iph.iph_ID) h "
            "WHERE itu.itu_ProductID = ? ORDER BY itu.itu_ID",
            prd_id,
        ).fetchall()
    ]

    unit_conversions = [
        {
            "id": r[0],
            "converted_unit_id": r[1],
            "converted_unit": format_label(r[2], r[3]) or _text(r[2]),
            "reference_unit_id": r[4],
            "reference_unit": format_label(r[5], r[6]) or _text(r[5]),
            "conversion": r[7],
            "conv_exponent": r[8],
        }
        for r in cur.execute(
            "SELECT iuc.iuc_ID, iuc.iuc_ConvertedUnitID, cu.unt_Code, cul.untl_Description, "
            "iuc.iuc_ReferenceUnitID, ru.unt_Code, rul.untl_Description, "
            "iuc.iuc_Conversion, iuc.iuc_ConvExponent "
            "FROM dbo.LV_ItemUnitConversion iuc "
            "LEFT JOIN dbo.LV_Unit cu ON cu.unt_ID = iuc.iuc_ConvertedUnitID "
            "LEFT JOIN dbo.LV_UnitLang cul ON cul.untl_UnitID = cu.unt_ID "
            "AND cul.untl_LanguageID = 4 "
            "LEFT JOIN dbo.LV_Unit ru ON ru.unt_ID = iuc.iuc_ReferenceUnitID "
            "LEFT JOIN dbo.LV_UnitLang rul ON rul.untl_UnitID = ru.unt_ID "
            "AND rul.untl_LanguageID = 4 "
            "WHERE iuc.iuc_ProductID = ? ORDER BY iuc.iuc_ID",
            prd_id,
        ).fetchall()
    ]

    attributes = [
        {
            "id": r[0],
            "attribute_id": r[8],
            "code": r[1],
            "label": _text(r[2]) or _text(r[1]),
            "value": r[3],
            "value_label": r[4],
            "order": r[5],
            "required_for_storage": _flag(r[6]),
            "not_for_putting": _flag(r[7]),
        }
        for r in cur.execute(
            "SELECT pav.pav_ID, pa.pat_Code, al.atl_Label, pav.pav_Value, alv.all_Value, "
            "pav.pav_Order, pav.pav_RequiredForStorageLed, pav.pav_NotForPuttingLED, "
            "pav.pav_attributeID "
            "FROM dbo.LV_ProductAttributesValues pav "
            "LEFT JOIN dbo.LV_ProductAttributes pa ON pa.pat_ID = pav.pav_attributeID "
            "OUTER APPLY (SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
            "WHERE a.atl_PrdAttrID = pa.pat_ID AND a.atl_LanguageID = 4 "
            "ORDER BY a.atl_ID) al "
            "OUTER APPLY (SELECT TOP 1 v.all_Value FROM dbo.LV_ProductAttributeList pal "
            "JOIN dbo.LV_AttributeListValue v ON v.all_PrdAttrListID = pal.pal_ID "
            "AND v.all_LanguageID = 4 "
            "WHERE pal.pal_AttributeID = pa.pat_ID AND pal.pal_Code = pav.pav_Value "
            "ORDER BY pal.pal_ID) alv "
            "WHERE pav.pav_ProductID = ? ORDER BY pa.pat_ID, pav.pav_ID",
            prd_id,
        ).fetchall()
    ]

    stock_attributes = [
        {
            "id": r[0],
            "attribute_id": r[11],
            "code": r[1],
            "label": _text(r[2]) or _text(r[1]),
            "multiple_values": _flag(r[3]),
            "unique_per_cu": _flag(r[4]),
            "use_in_variant": _flag(r[5]),
            "use_in_lot": _flag(r[6]),
            "use_in_inv": _flag(r[7]),
            "use_in_extra_inv": _flag(r[8]),
            "order_preference": _flag(r[9]),
            "policy_priority": r[10],
        }
        for r in cur.execute(
            "SELECT psa.psa_ID, sa.sat_Code, al.atl_Label, psa.psa_MultipleValuesLED, "
            "psa.psa_UniquePerCULED, psa.psa_UseInVariantLED, psa.psa_UseInLotLED, "
            "psa.psa_UseInInvLED, psa.psa_UseInInvExtLED, psa.psa_OrderPreferenceLED, "
            "psa.psa_PolicyPriority, psa.psa_AttributeID "
            "FROM dbo.LV_ProductStockAttributes psa "
            "LEFT JOIN dbo.LV_StockAttributes sa ON sa.sat_ID = psa.psa_AttributeID "
            "OUTER APPLY (SELECT TOP 1 a.atl_Label FROM dbo.LV_AttributeLabel a "
            "WHERE a.atl_StkAttrID = sa.sat_ID AND a.atl_LanguageID = 4 "
            "ORDER BY a.atl_ID) al "
            "WHERE psa.psa_ProductID = ? ORDER BY sa.sat_ID, psa.psa_ID",
            prd_id,
        ).fetchall()
    ]

    barcodes = [
        {
            "id": r[0],
            "barcode": r[1],
            "unit": (r[3] or r[2]),
            "barcode_type": format_label(r[4], r[5]) or _text(r[5]) or _text(r[4]),
            "multiplier": r[6],
            "memo": r[7],
            "use_in_cont_label": _flag(r[8]),
            "barcode_type_id": r[9],
            "unit_id": r[10],
        }
        for r in cur.execute(
            "SELECT pbc.pbc_ID, pbc.pbc_String, u.unt_Code, ul.untl_Description, "
            "bt.btp_Code, m.msg_Greek, pbc.pbc_Multiplier, pbc.pbc_Memo, "
            "pbc.pbc_UseInContLabelLED, pbc.pbc_BarcodeTypeID, pbc.pbc_ItemUnitID "
            "FROM dbo.LV_ProductBarcode pbc "
            "LEFT JOIN dbo.LV_ItemUnit iu ON iu.itu_ID = pbc.pbc_ItemUnitID "
            "LEFT JOIN dbo.LV_Unit u ON u.unt_ID = iu.itu_UnitID "
            + _UNIT_LABEL
            + "LEFT JOIN dbo.LV_BarcodeType bt ON bt.btp_ID = pbc.pbc_BarcodeTypeID "
            "OUTER APPLY (SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
            "WHERE msg.msg_code = bt.btp_MessageCode AND msg.msg_languageID = 4 "
            "ORDER BY msg.msg_ID) m "
            "WHERE pbc.pbc_ProductID = ? ORDER BY pbc.pbc_ID",
            prd_id,
        ).fetchall()
    ]

    suppliers = [
        {
            "id": r[0],
            "supplier": format_label(r[1], r[2]) or f"#{r[0]}",
            "product_code": r[3],
            "product_description": r[4],
        }
        for r in cur.execute(
            "SELECT prs.prs_ID, s.spl_Code, c.cmp_ShortName, prs.prs_ProductCode, "
            "prs.prs_ProductDescription "
            "FROM dbo.LV_ProductSupplier prs "
            "LEFT JOIN dbo.LV_Supplier s ON s.spl_ID = prs.prs_SupplierID "
            "LEFT JOIN dbo.LV_Company c ON c.cmp_ID = s.spl_CompanyID "
            "WHERE prs.prs_ProductID = ? ORDER BY prs.prs_ID",
            prd_id,
        ).fetchall()
    ]

    bonds = [
        {
            "id": r[0],
            "product_id": r[1],
            "product": format_label(r[2], r[3]) or f"#{r[1]}",
            "quantity": r[4],
            "bond_quantity": r[5],
            "unit": (r[7] or r[6]),
        }
        for r in cur.execute(
            "SELECT pbd.pbd_ID, bp.prd_ID, bp.prd_PrimaryCode, bpl.prdl_Description, "
            "pbd.pbd_Quantity, pbd.pbd_BondQuantity, u.unt_Code, ul.untl_Description "
            "FROM dbo.LV_ProductBond pbd "
            "LEFT JOIN dbo.LV_Product bp ON bp.prd_ID = pbd.pbd_BondProductID "
            "LEFT JOIN dbo.LV_ProductLang bpl ON bpl.prdl_ProductID = bp.prd_ID "
            "AND bpl.prdl_LanguageID = 4 "
            "LEFT JOIN dbo.LV_ItemUnit iu ON iu.itu_ID = pbd.pbd_ItemUnitID "
            "LEFT JOIN dbo.LV_Unit u ON u.unt_ID = iu.itu_UnitID "
            + _UNIT_LABEL
            + "WHERE pbd.pbd_ProductID = ? ORDER BY pbd.pbd_ID",
            prd_id,
        ).fetchall()
    ]

    substitutes = [
        {
            "id": r[0],
            "product_id": r[1],
            "product": format_label(r[2], r[3]) or f"#{r[1]}",
            "replaced_qty": r[4],
            "substitute_qty": r[5],
            "priority": r[6],
            "use_attributes": _flag(r[7]),
        }
        for r in cur.execute(
            "SELECT psu.psu_ID, sp.prd_ID, sp.prd_PrimaryCode, spl.prdl_Description, "
            "psu.psu_ReplacedSUqty, psu.psu_SubstituteSUqty, psu.psu_Priority, "
            "psu.psu_UseAttributesLED "
            "FROM dbo.LV_ProductSubstitute psu "
            "LEFT JOIN dbo.LV_Product sp ON sp.prd_ID = psu.psu_SubstProductID "
            "LEFT JOIN dbo.LV_ProductLang spl ON spl.prdl_ProductID = sp.prd_ID "
            "AND spl.prdl_LanguageID = 4 "
            "WHERE psu.psu_ProductID = ? ORDER BY psu.psu_Priority, psu.psu_ID",
            prd_id,
        ).fetchall()
    ]

    return {
        "general": general,
        "extra": extra,
        "formula": formula,
        "validation": validation,
        "owners": owners,
        "ls_rows": ls_rows,
        "store_sys_rows": store_sys_rows,
        "retain_rows": retain_rows,
        "units": units,
        "unit_conversions": unit_conversions,
        "attributes": attributes,
        "stock_attributes": stock_attributes,
        "barcodes": barcodes,
        "suppliers": suppliers,
        "bonds": bonds,
        "substitutes": substitutes,
    }


# --- Сохранение карточки «Товар - Управление» ---
#
# Решение 2026-12-23 (docs/DECISIONS.md): администратор разрешил прямую запись
# в тестовую LV_MERIDIAN. Пишем только таблицы товара, одной транзакцией, через
# отдельную учётную запись без прав на другие таблицы и без DDL.


class ProductSaveConflict(ValueError):
    """Сохранение отклонено проверкой данных (например, повтор кода товара)."""


def _next_id(cur, table: str, column: str) -> int:
    """Следующий ключ таблицы. Имена таблицы и колонки — только константы."""
    row = cur.execute(
        "SELECT ISNULL(MAX("
        + column
        + "), 0) + 1 FROM dbo."
        + table
        + " WITH (UPDLOCK, HOLDLOCK)"
    ).fetchone()
    return int(row[0])


def _bit(value: bool) -> int:
    return 1 if value else 0


def attribute_order(
    counts: dict[int, int], attribute_id: int | None, order: int | None
) -> int | None:
    """`pav_Order` разрешён только когда у атрибута больше одного значения."""
    if attribute_id is None or counts.get(attribute_id, 0) < 2:
        return None
    return order


# Поля карточки со статусом edit (011). Общий список для UPDATE (save_product)
# и INSERT (create_product), чтобы создание и сохранение не расходились.
# prd_TemplateID сюда не входит: create-only (011) — пишется только в create_product.
_PRODUCT_EDIT_COLUMNS = (
    "prd_PrimaryCode",
    "prd_SecondaryCode",
    "prd_ItemTypeID",
    "prd_TemplateLED",
    "prd_InactiveLED",
    "prd_LotControlledLED",
    "prd_VariantControlledLED",
    "prd_VarCodeGenerateLED",
    "prd_AllowFreeStockAttrLED",
    "prd_NoAccountStockLED",
    "prd_PackingMaterialLED",
    "prd_KeepKitInvLED",
    "prd_AllocateQCStockLED",
    "prd_UseExtInvLED",
    "prd_UseWholeUnitLED",
    "prd_BondLED",
    "prd_KeepPickTasksInSULED",
    "prd_PutByFIFOLED",
    "prd_TryPutInPickingSectorLED",
    "prd_MergeDifAltQtyLED",
    "prd_LotFormula",
    "prd_LotLastSeqRefVal",
    "prd_Validation",
    "prd_UseLocalValidationLED",
    "prd_ReceiptReserveReasonID",
    "prd_QtyPerOrderLabel",
)


def _product_edit_values(data) -> tuple:
    """Значения полей _PRODUCT_EDIT_COLUMNS в том же порядке."""
    return (
        data.primary_code,
        data.secondary_code,
        data.item_type_id,
        _bit(data.template_flag),
        _bit(data.inactive),
        _bit(data.lot_controlled),
        _bit(data.variant_controlled),
        _bit(data.var_code_generate),
        _bit(data.allow_free_stock_attr),
        _bit(data.no_account_stock),
        _bit(data.packing_material),
        _bit(data.keep_kit_inv),
        _bit(data.allocate_qc_stock),
        _bit(data.use_ext_inv),
        _bit(data.use_whole_unit),
        _bit(data.bond),
        _bit(data.keep_pick_tasks_in_su),
        _bit(data.put_by_fifo),
        _bit(data.try_put_in_picking_sector),
        _bit(data.merge_dif_alt_qty),
        data.lot_formula,
        data.lot_last_seq_ref_val,
        data.validation,
        _bit(data.use_local_validation),
        data.receipt_reserve_reason_id,
        data.qty_per_order_label,
    )


def _check_stock_attribute_flags(data) -> None:
    """Запрет 014: атрибут хранения не может быть в обоих учётах сразу."""
    for item in data.stock_attributes:
        if item.use_in_inv and item.use_in_extra_inv:
            raise ProductSaveConflict(
                "Атрибут хранения не может одновременно использоваться "
                "в учёте запаса и в расширенном учёте"
            )


def _check_extra_refs(cur, data) -> None:
    """Ссылочные стражи вкладки «Дополнительно» (решение 2026-12-28)."""
    if data.receipt_reserve_reason_id is not None:
        found = cur.execute(
            "SELECT 1 FROM dbo.LV_StockReserveReason WHERE srr_ID = ?",
            data.receipt_reserve_reason_id,
        ).fetchone()
        if found is None:
            raise ProductSaveConflict("Причина блокировки прихода не найдена")
    seen_sites: set[int] = set()
    for ls in data.ls_rows:
        if ls.logistic_site_id is not None:
            if ls.logistic_site_id in seen_sites:
                raise ProductSaveConflict(
                    "Складской комплекс уже указан в другой строке"
                )
            seen_sites.add(ls.logistic_site_id)
            found = cur.execute(
                "SELECT 1 FROM dbo.COM_LogisticSite WHERE los_ID = ?",
                ls.logistic_site_id,
            ).fetchone()
            if found is None:
                raise ProductSaveConflict("Складской комплекс не найден")
        if ls.default_lu_id is None:
            continue
        row = cur.execute(
            "SELECT lou_LogisticSiteID FROM dbo.COM_LogisticUnit WHERE lou_ID = ?",
            ls.default_lu_id,
        ).fetchone()
        if row is None:
            raise ProductSaveConflict("Подразделение не найдено")
        if ls.logistic_site_id is not None and row[0] != ls.logistic_site_id:
            raise ProductSaveConflict(
                "Подразделение не принадлежит выбранному складскому комплексу"
            )
    if any(item.storage_system_id is not None for item in data.store_sys_rows):
        valid = {
            r[0] for r in cur.execute("SELECT sts_ID FROM dbo.LV_StorageSystems").fetchall()
        }
        for item in data.store_sys_rows:
            if item.storage_system_id is not None and item.storage_system_id not in valid:
                raise ProductSaveConflict("Тип ячейки не найден")
    if any(item.attribute_id is not None for item in data.retain_rows):
        valid = {
            r[0] for r in cur.execute("SELECT sat_ID FROM dbo.LV_StockAttributes").fetchall()
        }
        for item in data.retain_rows:
            if item.attribute_id is not None and item.attribute_id not in valid:
                raise ProductSaveConflict("Атрибут блокировки запаса не найден")


def _sync_unit_conversions(cur, prd_id: int, rows, domain_id: int) -> None:
    """«Преобразование единиц» вкладки «Единицы измерения» (012):
    LV_ItemUnitConversion, строки товара. Единица строки — единица товара,
    базовая — любая единица справочника (FK на LV_Unit). Направление и
    обратные поля — как в units_repo._replace_unit_conversions (INFERRED)."""
    product_units = {r[0] for r in cur.execute(
        "SELECT itu_UnitID FROM dbo.LV_ItemUnit WHERE itu_ProductID = ?", prd_id
    ).fetchall()}
    conv_ids = {r[0] for r in cur.execute(
        "SELECT iuc_ID FROM dbo.LV_ItemUnitConversion WHERE iuc_ProductID = ?",
        prd_id,
    ).fetchall()}
    kept: set[int] = set()
    seen_pairs: set[tuple[int, int]] = set()
    for item in rows:
        if item.converted_unit_id not in product_units:
            raise ProductSaveConflict(
                "Единица преобразования должна быть единицей товара"
            )
        if item.converted_unit_id == item.reference_unit_id:
            raise ProductSaveConflict(
                "Единица и базовая единица преобразования должны различаться"
            )
        pair = (item.converted_unit_id, item.reference_unit_id)
        if pair in seen_pairs:
            raise ProductSaveConflict(
                "Преобразование этой пары единиц уже указано в другой строке"
            )
        seen_pairs.add(pair)
        if cur.execute(
            "SELECT 1 FROM dbo.LV_Unit WHERE unt_ID = ?", item.reference_unit_id
        ).fetchone() is None:
            raise ProductSaveConflict("Базовая единица отсутствует в справочнике")
        values = (
            item.converted_unit_id,
            item.reference_unit_id,
            item.conversion,
            item.conv_exponent,
        )
        if item.id is not None and item.id in conv_ids and item.id not in kept:
            cur.execute(
                "UPDATE dbo.LV_ItemUnitConversion SET iuc_ConvertedUnitID = ?, "
                "iuc_ReferenceUnitID = ?, iuc_Conversion = ?, iuc_ConvExponent = ? "
                "WHERE iuc_ID = ? AND iuc_ProductID = ?",
                *values,
                item.id,
                prd_id,
            )
            kept.add(item.id)
        else:
            cur.execute(
                "INSERT INTO dbo.LV_ItemUnitConversion (iuc_ID, iuc_ProductID, "
                "iuc_ConvertedUnitID, iuc_ReferenceUnitID, iuc_Conversion, "
                "iuc_ConvExponent, iuc_DomainID) VALUES (?, ?, ?, ?, ?, ?, ?)",
                _next_id(cur, "LV_ItemUnitConversion", "iuc_ID"),
                prd_id,
                *values,
                domain_id,
            )
    for conv_id in conv_ids - kept:
        cur.execute(
            "DELETE FROM dbo.LV_ItemUnitConversion "
            "WHERE iuc_ID = ? AND iuc_ProductID = ?",
            conv_id,
            prd_id,
        )


def save_product(conn, prd_id: int, data) -> bool:
    """Сохраняет карточку товара одной транзакцией.

    data — app.schemas.products.ProductSaveRequest. Возвращает False, если
    товара нет. При нарушении проверок бросает ProductSaveConflict.
    """
    cur = conn.cursor()
    try:
        row = cur.execute(
            "SELECT prd_DomainID FROM dbo.LV_Product WITH (UPDLOCK, ROWLOCK) "
            "WHERE prd_ID = ?",
            prd_id,
        ).fetchone()
        if row is None:
            conn.rollback()
            return False
        domain_id = row[0]
        if data.primary_code:
            duplicate = cur.execute(
                "SELECT 1 FROM dbo.LV_Product WHERE prd_PrimaryCode = ? AND prd_ID <> ?",
                data.primary_code,
                prd_id,
            ).fetchone()
            if duplicate is not None:
                raise ProductSaveConflict("Код товара уже занят: " + data.primary_code)
        _check_stock_attribute_flags(data)
        _check_extra_refs(cur, data)

        cur.execute(
            "UPDATE dbo.LV_Product SET "
            + ", ".join(column + " = ?" for column in _PRODUCT_EDIT_COLUMNS)
            + ", prd_LastUpdateTime = GETDATE() WHERE prd_ID = ?",
            *_product_edit_values(data),
            prd_id,
        )

        # Описание хранится в LV_ProductLang, язык 4.
        cur.execute(
            "UPDATE dbo.LV_ProductLang SET prdl_Description = ?, "
            "prdl_ShortDescription = ? WHERE prdl_ProductID = ? AND prdl_LanguageID = 4",
            data.description,
            data.short_description,
            prd_id,
        )
        if cur.rowcount == 0:
            cur.execute(
                "INSERT INTO dbo.LV_ProductLang (prdl_ID, prdl_ProductID, "
                "prdl_Description, prdl_ShortDescription, prdl_LanguageID, "
                "prdl_DomainID) VALUES (?, ?, ?, ?, 4, ?)",
                _next_id(cur, "LV_ProductLang", "prdl_ID"),
                prd_id,
                data.description,
                data.short_description,
                domain_id,
            )

        # Владельцы: строки только добавляются и удаляются, поля у них не меняются.
        owners = {r[0]: r[1] for r in cur.execute(
            "SELECT pdp_ID, pdp_DepositorID FROM dbo.LV_ProductDepositor "
            "WHERE pdp_ProductID = ?",
            prd_id,
        ).fetchall()}
        wanted_owners = list(dict.fromkeys(data.owners))
        for owner_id, depositor_id in owners.items():
            if depositor_id not in wanted_owners:
                cur.execute(
                    "DELETE FROM dbo.LV_ProductDepositor WHERE pdp_ID = ? AND pdp_ProductID = ?",
                    owner_id,
                    prd_id,
                )
        for depositor_id in wanted_owners:
            if depositor_id not in owners.values():
                cur.execute(
                    "INSERT INTO dbo.LV_ProductDepositor (pdp_ID, pdp_ProductID, "
                    "pdp_DepositorID, pdp_DomainID) VALUES (?, ?, ?, ?)",
                    _next_id(cur, "LV_ProductDepositor", "pdp_ID"),
                    prd_id,
                    depositor_id,
                    domain_id,
                )

        # Складские комплексы: строки добавляются (*-строка) и удаляются (Delete).
        ls_ids = {r[0] for r in cur.execute(
            "SELECT pls_ID FROM dbo.LV_ProductLS WHERE pls_ProductID = ?",
            prd_id,
        ).fetchall()}
        kept_ls: set[int] = set()
        for ls in data.ls_rows:
            if ls.logistic_site_id is None:
                continue
            values = (
                ls.logistic_site_id,
                ls.safety_stock,
                _bit(ls.track_serial),
                _bit(ls.sn_top_pack),
                _bit(ls.sn_per_sscc),
                ls.retention_percent,
                ls.ship_price,
                ls.reorder_review_period,
                ls.po_lead_time,
                ls.replenishment_qty,
                ls.replenishment_unit_id,
                ls.default_lu_id,
            )
            if ls.id is not None and ls.id in ls_ids and ls.id not in kept_ls:
                cur.execute(
                    "UPDATE dbo.LV_ProductLS SET pls_LogisticSiteID = ?, "
                    "pls_SafetyStock = ?, pls_SNLED = ?, "
                    "pls_TopQtySNLED = ?, pls_SNPerSSCCLED = ?, "
                    "pls_RetentionPercentage = ?, pls_SUValue = ?, "
                    "pls_ReorderReviewPeriod = ?, pls_POLeadTime = ?, "
                    "pls_MinReplQty = ?, pls_ReplItemUnitID = ?, pls_DefaultLUID = ? "
                    "WHERE pls_ID = ? AND pls_ProductID = ?",
                    *values,
                    ls.id,
                    prd_id,
                )
                kept_ls.add(ls.id)
            else:
                cur.execute(
                    "INSERT INTO dbo.LV_ProductLS (pls_ID, pls_ProductID, "
                    "pls_LogisticSiteID, pls_SNLED, pls_TopQtySNLED, pls_SNPerSSCCLED, "
                    "pls_SafetyStock, pls_RetentionPercentage, pls_SUValue, "
                    "pls_ReorderReviewPeriod, pls_POLeadTime, pls_MinReplQty, "
                    "pls_ReplItemUnitID, pls_DefaultLUID, pls_DomainID) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    _next_id(cur, "LV_ProductLS", "pls_ID"),
                    prd_id,
                    *values,
                    domain_id,
                )
        for ls_id in ls_ids - kept_ls:
            site_row = cur.execute(
                "SELECT pls_LogisticSiteID FROM dbo.LV_ProductLS "
                "WHERE pls_ID = ? AND pls_ProductID = ?",
                ls_id,
                prd_id,
            ).fetchone()
            site_id = site_row[0] if site_row else None
            used = cur.execute(
                "SELECT TOP 1 1 FROM dbo.LV_Stock WHERE stk_ProductID = ?",
                prd_id,
            ).fetchone()
            if used is None and site_id is not None:
                used = cur.execute(
                    "SELECT TOP 1 1 FROM dbo.LV_OrderItem oi "
                    "JOIN dbo.LV_Order o ON o.ord_ID = oi.ori_OrderID "
                    "WHERE oi.ori_ProductID = ? AND o.ord_LogisticSiteID = ?",
                    prd_id,
                    site_id,
                ).fetchone()
            if used is None and site_id is not None:
                used = cur.execute(
                    "SELECT TOP 1 1 FROM dbo.LV_ReceiptItem ri "
                    "JOIN dbo.LV_Receipt r ON r.rct_ID = ri.rci_ReceiptID "
                    "WHERE ri.rci_ProductID = ? AND r.rct_LogisticSiteID = ?",
                    prd_id,
                    site_id,
                ).fetchone()
            if used is not None:
                raise ProductSaveConflict(
                    "Нельзя удалить строку складского комплекса: "
                    "по товару есть остатки или документы этого комплекса"
                )
            cur.execute(
                "DELETE FROM dbo.LV_ProductLS WHERE pls_ID = ? AND pls_ProductID = ?",
                ls_id,
                prd_id,
            )

        # Приоритет типов ячеек: «Приоритеты» — редактируемая колонка pss_Priority.
        store_ids = {r[0] for r in cur.execute(
            "SELECT pss_ID FROM dbo.LV_ProductStoreSys WHERE pss_ProductID = ?",
            prd_id,
        ).fetchall()}
        kept_store: set[int] = set()
        for item in data.store_sys_rows:
            if item.storage_system_id is None:
                continue
            if item.id is not None and item.id in store_ids and item.id not in kept_store:
                cur.execute(
                    "UPDATE dbo.LV_ProductStoreSys SET pss_StorageSystemID = ?, "
                    "pss_Priority = ? WHERE pss_ID = ? AND pss_ProductID = ?",
                    item.storage_system_id,
                    item.priority,
                    item.id,
                    prd_id,
                )
                kept_store.add(item.id)
            else:
                cur.execute(
                    "INSERT INTO dbo.LV_ProductStoreSys (pss_ID, pss_ProductID, "
                    "pss_StorageSystemID, pss_Priority, pss_DomainID) "
                    "VALUES (?, ?, ?, ?, ?)",
                    _next_id(cur, "LV_ProductStoreSys", "pss_ID"),
                    prd_id,
                    item.storage_system_id,
                    item.priority,
                    domain_id,
                )
        for store_id in store_ids - kept_store:
            cur.execute(
                "DELETE FROM dbo.LV_ProductStoreSys WHERE pss_ID = ? AND pss_ProductID = ?",
                store_id,
                prd_id,
            )

        # Значения атрибутов для блокировки товарного запаса.
        retain_ids = {r[0] for r in cur.execute(
            "SELECT psr_ID FROM dbo.LV_ProdStockAttrValRetain WHERE psr_ProductID = ?",
            prd_id,
        ).fetchall()}
        kept_retain: set[int] = set()
        for item in data.retain_rows:
            if item.attribute_id is None:
                continue
            values = (item.attribute_id, item.code, item.value)
            if item.id is not None and item.id in retain_ids and item.id not in kept_retain:
                cur.execute(
                    "UPDATE dbo.LV_ProdStockAttrValRetain SET psr_AttributeID = ?, "
                    "psr_Code = ?, psr_Value = ? WHERE psr_ID = ? AND psr_ProductID = ?",
                    *values,
                    item.id,
                    prd_id,
                )
                kept_retain.add(item.id)
            else:
                cur.execute(
                    "INSERT INTO dbo.LV_ProdStockAttrValRetain (psr_ID, psr_ProductID, "
                    "psr_AttributeID, psr_Code, psr_Value, psr_DomainID) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    _next_id(cur, "LV_ProdStockAttrValRetain", "psr_ID"),
                    prd_id,
                    *values,
                    domain_id,
                )
        for retain_id in retain_ids - kept_retain:
            cur.execute(
                "DELETE FROM dbo.LV_ProdStockAttrValRetain "
                "WHERE psr_ID = ? AND psr_ProductID = ?",
                retain_id,
                prd_id,
            )

        # Атрибуты: приоритет (pav_Order) только для атрибута с > 1 значением.
        attr_counts: dict[int, int] = {}
        for item in data.attributes:
            if item.attribute_id is not None:
                attr_counts[item.attribute_id] = attr_counts.get(item.attribute_id, 0) + 1
        attr_ids = {r[0] for r in cur.execute(
            "SELECT pav_ID FROM dbo.LV_ProductAttributesValues WHERE pav_ProductID = ?",
            prd_id,
        ).fetchall()}
        kept_attrs: set[int] = set()
        for item in data.attributes:
            if item.attribute_id is None:
                continue
            values = (
                item.attribute_id,
                item.value,
                attribute_order(attr_counts, item.attribute_id, item.order),
                _bit(item.required_for_storage),
                _bit(item.not_for_putting),
            )
            if item.id is not None and item.id in attr_ids and item.id not in kept_attrs:
                cur.execute(
                    "UPDATE dbo.LV_ProductAttributesValues SET pav_attributeID = ?, "
                    "pav_Value = ?, pav_Order = ?, pav_RequiredForStorageLed = ?, "
                    "pav_NotForPuttingLED = ? WHERE pav_ID = ? AND pav_ProductID = ?",
                    *values,
                    item.id,
                    prd_id,
                )
                kept_attrs.add(item.id)
            else:
                cur.execute(
                    "INSERT INTO dbo.LV_ProductAttributesValues (pav_ID, "
                    "pav_ProductID, pav_attributeID, pav_Value, pav_Order, "
                    "pav_RequiredForStorageLed, pav_NotForPuttingLED, pav_DomainID) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    _next_id(cur, "LV_ProductAttributesValues", "pav_ID"),
                    prd_id,
                    *values,
                    domain_id,
                )
        for attr_id in attr_ids - kept_attrs:
            cur.execute(
                "DELETE FROM dbo.LV_ProductAttributesValues "
                "WHERE pav_ID = ? AND pav_ProductID = ?",
                attr_id,
                prd_id,
            )

        # Атрибуты хранения.
        stock_ids = {r[0] for r in cur.execute(
            "SELECT psa_ID FROM dbo.LV_ProductStockAttributes WHERE psa_ProductID = ?",
            prd_id,
        ).fetchall()}
        kept_stock: set[int] = set()
        for item in data.stock_attributes:
            if item.attribute_id is None:
                continue
            values = (
                item.attribute_id,
                _bit(item.multiple_values),
                _bit(item.unique_per_cu),
                _bit(item.use_in_variant),
                _bit(item.use_in_lot),
                _bit(item.use_in_inv),
                _bit(item.use_in_extra_inv),
                _bit(item.order_preference),
                item.policy_priority,
            )
            if item.id is not None and item.id in stock_ids and item.id not in kept_stock:
                cur.execute(
                    "UPDATE dbo.LV_ProductStockAttributes SET psa_AttributeID = ?, "
                    "psa_MultipleValuesLED = ?, psa_UniquePerCULED = ?, "
                    "psa_UseInVariantLED = ?, psa_UseInLotLED = ?, "
                    "psa_UseInInvLED = ?, psa_UseInInvExtLED = ?, "
                    "psa_OrderPreferenceLED = ?, psa_PolicyPriority = ? "
                    "WHERE psa_ID = ? AND psa_ProductID = ?",
                    *values,
                    item.id,
                    prd_id,
                )
                kept_stock.add(item.id)
            else:
                cur.execute(
                    "INSERT INTO dbo.LV_ProductStockAttributes (psa_ID, "
                    "psa_ProductID, psa_AttributeID, psa_MultipleValuesLED, "
                    "psa_UniquePerCULED, psa_UseInVariantLED, psa_UseInLotLED, "
                    "psa_UseInInvLED, psa_UseInInvExtLED, psa_OrderPreferenceLED, "
                    "psa_PolicyPriority, psa_DomainID) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    _next_id(cur, "LV_ProductStockAttributes", "psa_ID"),
                    prd_id,
                    *values,
                    domain_id,
                )
        for stock_id in stock_ids - kept_stock:
            cur.execute(
                "DELETE FROM dbo.LV_ProductStockAttributes "
                "WHERE psa_ID = ? AND psa_ProductID = ?",
                stock_id,
                prd_id,
            )

        # Штрихкоды.
        barcode_ids = {r[0] for r in cur.execute(
            "SELECT pbc_ID FROM dbo.LV_ProductBarcode WHERE pbc_ProductID = ?",
            prd_id,
        ).fetchall()}
        kept_barcodes: set[int] = set()
        for item in data.barcodes:
            values = (
                item.barcode,
                item.unit_id,
                item.barcode_type_id,
                item.multiplier,
                item.memo,
                _bit(item.use_in_cont_label),
            )
            if item.id is not None and item.id in barcode_ids and item.id not in kept_barcodes:
                cur.execute(
                    "UPDATE dbo.LV_ProductBarcode SET pbc_String = ?, "
                    "pbc_ItemUnitID = ?, pbc_BarcodeTypeID = ?, pbc_Multiplier = ?, "
                    "pbc_Memo = ?, pbc_UseInContLabelLED = ? "
                    "WHERE pbc_ID = ? AND pbc_ProductID = ?",
                    *values,
                    item.id,
                    prd_id,
                )
                kept_barcodes.add(item.id)
            else:
                cur.execute(
                    "INSERT INTO dbo.LV_ProductBarcode (pbc_ID, pbc_ProductID, "
                    "pbc_String, pbc_ItemUnitID, pbc_BarcodeTypeID, pbc_Multiplier, "
                    "pbc_Memo, pbc_UseInContLabelLED, pbc_DomainID) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    _next_id(cur, "LV_ProductBarcode", "pbc_ID"),
                    prd_id,
                    *values,
                    domain_id,
                )
        for barcode_id in barcode_ids - kept_barcodes:
            cur.execute(
                "DELETE FROM dbo.LV_ProductBarcode WHERE pbc_ID = ? AND pbc_ProductID = ?",
                barcode_id,
                prd_id,
            )

        _sync_unit_conversions(cur, prd_id, data.unit_conversion_rows, domain_id)
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


# Ссылки на товар и его единицы из таблиц вне удаляемого набора — белый список
# из docs/db/generated/foreign_keys.csv (выгрузка 2026-12-21). Удаление товара
# возможно, только если ни одна из этих таблиц не ссылается на товар или его
# единицы: остатки, документы и настройки склада не трогаем.
_PRODUCT_REF_CHECKS = (
    ("BI_ChargeItem", "chi_ProductID"),
    ("COM_Inventory", "inv_ProductID"),
    ("COM_InventoryExt", "invx_ProductID"),
    ("COM_Lot", "lot_ProductID"),
    ("COM_Variant", "var_ProductID"),
    ("COM_VariantStockAttrValues", "vsv_ProductID"),
    ("CT_CargoOrderProduct", "cou_ProductID"),
    ("CT_CargoReceiptProduct", "crp_ProductID"),
    ("FSM_ControlGroupProduct", "cgp_ItemID"),
    ("FSM_ControlObject", "cob_ItemID"),
    ("FSM_NutritionValues", "nbt_ItemID"),
    ("FSM_PRP_JobObject", "joo_ItemID"),
    ("FSM_TestOrderReference", "tor_ItemID"),
    ("LV_ABCChangeLog", "abl_ProductID"),
    ("LV_ABCRawData", "ard_ProductID"),
    ("LV_ABCResult", "abr_ProductID"),
    ("LV_BonusPolicyItem", "bpi_BonusItemID"),
    ("LV_BonusPolicyItem", "bpi_OrderItemID"),
    ("LV_ConsCargoItem", "cai_ProductID"),
    ("LV_CountDetailStock", "cds_ProductID"),
    ("LV_CountDtlStockDif", "cdd_ProductID"),
    ("LV_CountPlanItem", "cpi_ProductID"),
    ("LV_CountSN", "csn_ProductID"),
    ("LV_CountStock", "csk_ProductID"),
    ("LV_CountStockDif", "csd_ProductID"),
    ("LV_CustomerQuota", "cqt_ProductID"),
    ("LV_ERPInventory", "eri_ProductID"),
    ("LV_ItemQuota", "iqt_ProductID"),
    ("LV_LocAttrCoexist", "lac_ProductID"),
    ("LV_LocAttrConstraint", "lco_ProductID"),
    ("LV_LocProdConstraint", "lpc_ProductID"),
    ("LV_MissingStockLog", "msl_ProductID"),
    ("LV_OrderItem", "ori_ProductID"),
    ("LV_OrderShipGroupItem", "ogi_ProductID"),
    ("LV_OverridenLocationLog", "oll_ProductID"),
    ("LV_ProductBond", "pbd_BondProductID"),
    ("LV_ProductBond", "pbd_ProductID"),
    ("LV_ProductSubstitute", "psu_ProductID"),
    ("LV_ProductSubstitute", "psu_SubstProductID"),
    ("LV_ProductSupplier", "prs_ProductID"),
    ("LV_ProductTemp", "prdt_ProductID"),
    ("LV_PurchaseOrderItem", "poi_ProductID"),
    ("LV_ReceiptItem", "rci_ProductID"),
    ("LV_ReceiptProductPlan", "rpp_ProductID"),
    ("LV_ReceiptStatistics", "rst_ProductID"),
    ("LV_ReplenishmentAdvice", "rpa_ProductID"),
    ("LV_SN", "snr_ProductID"),
    ("LV_SNSSCC", "sns_ProductID"),
    ("LV_ShipContainerCheck", "sch_ProductID"),
    ("LV_ShipStock", "shs_ProductID"),
    ("LV_ShipStockDelivery", "ssd_ProductID"),
    ("LV_StandardPackType", "sdp_BondItemID"),
    ("LV_Stock", "stk_ProductID"),
    ("LV_StoreSysAttrCoexist", "ssc_ProductID"),
    ("LV_Task", "tsk_ProductID"),
    ("PRO_IntItemsFlowByPS", "sif_ItemID"),
    ("PRO_IntItemsFlowByProdOrder", "pif_ItemID"),
    ("PRO_InventoryLogProduction", "ilp_ItemID"),
    ("PRO_InventoryLogProduction", "ilp_RefItemID"),
    ("PRO_MaterialsByPS", "bol_ItemID"),
    ("PRO_MaterialsByProdOrder", "pol_ItemID"),
    ("PRO_ProdItemsByPS", "spi_ItemID"),
    ("PRO_ProdItemsByProdOrder", "ppi_ItemID"),
    ("PRO_ProductionOrder", "pod_RefItemID"),
    ("PRO_ProductionSpecification", "psp_RefItemID"),
    ("ST_DocumentTransItem", "dti_ProductID"),
    ("ST_DocumentTransParameters", "tpr_ContainerProductID"),
    ("ST_DocumentTransTotalPeriod", "tpo_ProductID"),
    ("ST_DocumentTransTotalProduct", "tot_ProductID"),
    ("TestManageTable", "tst_ProductID"),
)


_UNIT_REF_CHECKS = (
    ("COM_Inventory", "inv_ItemUnitID"),
    ("COM_InventoryExt", "invx_ItemUnitID"),
    ("COM_LotGenealogy", "lge_FromLotUnitID"),
    ("CT_CargoOrderProduct", "cou_ItemUnitID"),
    ("CT_CargoReceiptProduct", "crp_ItemUnitID"),
    ("LV_BonusPolicyItem", "bpi_BonusItemUnitID"),
    ("LV_BonusPolicyItem", "bpi_OrderItemUnitID"),
    ("LV_ConsCargoItem", "cai_ItemUnitID"),
    ("LV_CountDetailStock", "cds_AreaUnitID"),
    ("LV_CountDetailStock", "cds_CUItemUnitID"),
    ("LV_CountDetailStock", "cds_LengthUnitID"),
    ("LV_CountDetailStock", "cds_VolumeUnitID"),
    ("LV_CountDetailStock", "cds_WeightUnitID"),
    ("LV_CountDtlStockDif", "cdd_CUItemUnitID"),
    ("LV_CountDtlStockDif", "cdd_ItemUnitID"),
    ("LV_CountDtlStockPackType", "cpt_ItemUnitID"),
    ("LV_CountStock", "csk_ItemUnitID"),
    ("LV_CountStockDif", "csd_ItemUnitID"),
    ("LV_CustomerQuota", "cqt_MaxOrderItemUnitID"),
    ("LV_CustomerQuota", "cqt_MinOrderItemUnitID"),
    ("LV_CustomerQuota", "cqt_OrderGrainItemUnitID"),
    ("LV_ERPInventory", "eri_ItemUnitID"),
    ("LV_ExpStock", "Esk_CUItemUnitID"),
    ("LV_ExpStockPackType", "Ept_ItemUnitID"),
    ("LV_ItemQuota", "iqt_MaxOrderItemUnitID"),
    ("LV_ItemQuota", "iqt_MinOrderItemUnitID"),
    ("LV_ItemQuota", "iqt_OrderGrainItemUnitID"),
    ("LV_MissingStockLog", "msl_ItemUnitID"),
    ("LV_OrderItem", "ori_ItemUnitID"),
    ("LV_OrderItem", "ori_SUItemUnitID"),
    ("LV_OrderShipGroupItem", "ogi_SUItemUnitID"),
    ("LV_OrderShipGroupItemAnalysis", "oga_ItemUnitID"),
    ("LV_OrderShipItemAnalysis", "oia_ItemUnitID"),
    ("LV_OrderShipItemProdItem", "opi_ItemUnitID"),
    ("LV_OrderShipItemShipStock", "osk_SUItemUnitID"),
    ("LV_OrderShipItemStock", "oss_SUItemUnitID"),
    ("LV_OverridenLocationLog", "oll_ItemUnitID"),
    ("LV_ProductBond", "pbd_ItemUnitID"),
    ("LV_PurchaseOrderItem", "poi_ExpectedItemUnitID"),
    ("LV_PurchaseOrderItem", "poi_ReceiptItemUnitID"),
    ("LV_ReceiptItem", "rci_ActItemUnitID"),
    ("LV_ReceiptItem", "rci_DocItemUnitID"),
    ("LV_ReceiptItem", "rci_InputItemUnitID"),
    ("LV_ReceiptItemAllocation", "ria_ItemUnitID"),
    ("LV_ReceiptProductPlan", "rpp_ItemUnitID"),
    ("LV_ReceiptStatistics", "rst_InputItemUnitID"),
    ("LV_ReceiptStatistics", "rst_ReceiptItemUnitID"),
    ("LV_ReplenishmentAdvice", "rpa_CUItemUnitID"),
    ("LV_ReplenishmentAdvice", "rpa_POItemUnitID"),
    ("LV_ReturnItem", "rei_DocItemUnitID"),
    ("LV_ReturnItem", "rei_InputItemUnitID"),
    ("LV_ReturnItem", "rei_ItemUnitID"),
    ("LV_ShipContainerCheck", "sch_ItemUnitID"),
    ("LV_ShipStock", "shs_AreaUnitID"),
    ("LV_ShipStock", "shs_CUItemUnitID"),
    ("LV_ShipStock", "shs_LengthUnitID"),
    ("LV_ShipStock", "shs_VolumeUnitID"),
    ("LV_ShipStock", "shs_WeightUnitID"),
    ("LV_ShipStockDelivery", "ssd_ItemUnitID"),
    ("LV_ShipStockPackType", "ssp_ItemUnitID"),
    ("LV_Stock", "stk_AreaUnitID"),
    ("LV_Stock", "stk_CUItemUnitID"),
    ("LV_Stock", "stk_LengthUnitID"),
    ("LV_Stock", "stk_VolumeUnitID"),
    ("LV_Stock", "stk_WeightUnitID"),
    ("LV_StockPackType", "spt_ItemUnitID"),
    ("LV_Task", "tsk_ItemUnitID"),
    ("LV_TaskPackType", "tpt_ItemUnitID"),
    ("PRO_IntItemsFlowByPS", "sif_ItemCUnitID"),
    ("PRO_IntItemsFlowByPS", "sif_ItemUnitID"),
    ("PRO_IntItemsFlowByProdOrder", "pif_ItemCUnitID"),
    ("PRO_IntItemsFlowByProdOrder", "pif_ItemUnitID"),
    ("PRO_InventoryLogProduction", "ilp_CUUnitID"),
    ("PRO_InventoryLogProduction", "ilp_IssueItemUnitID"),
    ("PRO_InventoryLogProduction", "ilp_ReceiptItemUnitID"),
    ("PRO_MaterialsByPS", "bol_ReqNetQtyItemCUnitID"),
    ("PRO_MaterialsByPS", "bol_ReqNetQtyItemUnitID"),
    ("PRO_MaterialsByProdOrder", "pol_ItemCUnitID"),
    ("PRO_MaterialsByProdOrder", "pol_ItemUnitID"),
    ("PRO_ProdItemsByPS", "spi_ItemCUnitID"),
    ("PRO_ProdItemsByPS", "spi_ItemUnitID"),
    ("PRO_ProdItemsByProdOrder", "ppi_ItemCUnitID"),
    ("PRO_ProdItemsByProdOrder", "ppi_ItemUnitID"),
    ("PRO_ProductionOrder", "pod_RefItemCUnitID"),
    ("PRO_ProductionOrder", "pod_RefItemUnitID"),
    ("PRO_ProductionSpecification", "psp_RefItemCUnitID"),
    ("PRO_ProductionSpecification", "psp_RefItemUnitID"),
    ("ST_DocumentTransItem", "dti_AUItemUnitID"),
    ("ST_DocumentTransItemQTY", "Dtq_ItemUnitID"),
)

_DELETE_IN_USE = (
    "Товар нельзя удалить: на него ссылаются остатки, документы или настройки "
    "склада. Удаление возможно только для товара без следов использования."
)

_UNIT_IDS_SUBQUERY = "(SELECT itu_ID FROM dbo.LV_ItemUnit WHERE itu_ProductID = ?)"


def create_product(conn, data) -> int:
    """Создаёт товар одной транзакцией, возвращает новый prd_ID.

    data — app.schemas.products.ProductCreateRequest. Строки складских
    комплексов создаются по одной на каждый COM_LogisticSite (как у
    существующих товаров, проверено 2026-12-24); значения строк из ls_rows
    применяются по logistic_site_id (2026-12-28).
    Единицы измерения создаются отдельно: create_product_unit (форма 013).
    При нарушении проверок — ProductSaveConflict.
    """
    cur = conn.cursor()
    try:
        duplicate = cur.execute(
            "SELECT 1 FROM dbo.LV_Product WHERE prd_PrimaryCode = ?",
            data.primary_code,
        ).fetchone()
        if duplicate is not None:
            raise ProductSaveConflict("Код товара уже занят: " + data.primary_code)
        _check_stock_attribute_flags(data)
        if data.template_id is not None:
            tpl = cur.execute(
                "SELECT 1 FROM dbo.LV_ProductTemplate WHERE ptn_ID = ?",
                data.template_id,
            ).fetchone()
            if tpl is None:
                raise ProductSaveConflict("Шаблон товара не найден")
        _check_extra_refs(cur, data)

        new_id = _next_id(cur, "LV_Product", "prd_ID")
        # Домен 0 — как у подавляющего большинства товаров базы (2026-12-24).
        domain_id = 0
        cur.execute(
            "INSERT INTO dbo.LV_Product (prd_ID, "
            + ", ".join(_PRODUCT_EDIT_COLUMNS)
            + ", prd_TemplateID, prd_DomainID, prd_LastUpdateTime) VALUES (?, "
            + ", ".join("?" for _ in _PRODUCT_EDIT_COLUMNS)
            + ", ?, ?, GETDATE())",
            new_id,
            *_product_edit_values(data),
            data.template_id,
            domain_id,
        )
        cur.execute(
            "INSERT INTO dbo.LV_ProductLang (prdl_ID, prdl_ProductID, "
            "prdl_Description, prdl_ShortDescription, prdl_LanguageID, "
            "prdl_DomainID) VALUES (?, ?, ?, ?, 4, ?)",
            _next_id(cur, "LV_ProductLang", "prdl_ID"),
            new_id,
            data.description,
            data.short_description,
            domain_id,
        )
        for depositor_id in dict.fromkeys(data.owners):
            cur.execute(
                "INSERT INTO dbo.LV_ProductDepositor (pdp_ID, pdp_ProductID, "
                "pdp_DepositorID, pdp_DomainID) VALUES (?, ?, ?, ?)",
                _next_id(cur, "LV_ProductDepositor", "pdp_ID"),
                new_id,
                depositor_id,
                domain_id,
            )
        ls_by_site: dict[int, object] = {}
        for ls in data.ls_rows:
            if ls.logistic_site_id is not None and ls.logistic_site_id not in ls_by_site:
                ls_by_site[ls.logistic_site_id] = ls
        for (site_id,) in cur.execute(
            "SELECT los_ID FROM dbo.COM_LogisticSite ORDER BY los_ID"
        ).fetchall():
            ls = ls_by_site.get(site_id)
            cur.execute(
                "INSERT INTO dbo.LV_ProductLS (pls_ID, pls_ProductID, "
                "pls_LogisticSiteID, pls_SNLED, pls_TopQtySNLED, pls_SNPerSSCCLED, "
                "pls_SafetyStock, pls_RetentionPercentage, pls_SUValue, "
                "pls_ReorderReviewPeriod, pls_POLeadTime, pls_MinReplQty, "
                "pls_ReplItemUnitID, pls_DefaultLUID, pls_DomainID) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                _next_id(cur, "LV_ProductLS", "pls_ID"),
                new_id,
                site_id,
                _bit(ls.track_serial) if ls else 0,
                _bit(ls.sn_top_pack) if ls else 0,
                _bit(ls.sn_per_sscc) if ls else 0,
                ls.safety_stock if ls else 0,
                ls.retention_percent if ls else 0,
                ls.ship_price if ls else 0,
                ls.reorder_review_period if ls else None,
                ls.po_lead_time if ls else None,
                ls.replenishment_qty if ls else None,
                ls.replenishment_unit_id if ls else None,
                ls.default_lu_id if ls else None,
                domain_id,
            )
        for item in data.store_sys_rows:
            if item.storage_system_id is None:
                continue
            cur.execute(
                "INSERT INTO dbo.LV_ProductStoreSys (pss_ID, pss_ProductID, "
                "pss_StorageSystemID, pss_Priority, pss_DomainID) VALUES (?, ?, ?, ?, ?)",
                _next_id(cur, "LV_ProductStoreSys", "pss_ID"),
                new_id,
                item.storage_system_id,
                item.priority,
                domain_id,
            )
        for item in data.retain_rows:
            if item.attribute_id is None:
                continue
            cur.execute(
                "INSERT INTO dbo.LV_ProdStockAttrValRetain (psr_ID, psr_ProductID, "
                "psr_AttributeID, psr_Code, psr_Value, psr_DomainID) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                _next_id(cur, "LV_ProdStockAttrValRetain", "psr_ID"),
                new_id,
                item.attribute_id,
                item.code,
                item.value,
                domain_id,
            )

        attr_counts: dict[int, int] = {}
        for item in data.attributes:
            if item.attribute_id is not None:
                attr_counts[item.attribute_id] = attr_counts.get(item.attribute_id, 0) + 1
        for item in data.attributes:
            if item.attribute_id is None:
                continue
            cur.execute(
                "INSERT INTO dbo.LV_ProductAttributesValues (pav_ID, "
                "pav_ProductID, pav_attributeID, pav_Value, pav_Order, "
                "pav_RequiredForStorageLed, pav_NotForPuttingLED, pav_DomainID) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                _next_id(cur, "LV_ProductAttributesValues", "pav_ID"),
                new_id,
                item.attribute_id,
                item.value,
                attribute_order(attr_counts, item.attribute_id, item.order),
                _bit(item.required_for_storage),
                _bit(item.not_for_putting),
                domain_id,
            )
        for item in data.stock_attributes:
            if item.attribute_id is None:
                continue
            cur.execute(
                "INSERT INTO dbo.LV_ProductStockAttributes (psa_ID, "
                "psa_ProductID, psa_AttributeID, psa_MultipleValuesLED, "
                "psa_UniquePerCULED, psa_UseInVariantLED, psa_UseInLotLED, "
                "psa_UseInInvLED, psa_UseInInvExtLED, psa_OrderPreferenceLED, "
                "psa_PolicyPriority, psa_DomainID) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                _next_id(cur, "LV_ProductStockAttributes", "psa_ID"),
                new_id,
                item.attribute_id,
                _bit(item.multiple_values),
                _bit(item.unique_per_cu),
                _bit(item.use_in_variant),
                _bit(item.use_in_lot),
                _bit(item.use_in_inv),
                _bit(item.use_in_extra_inv),
                _bit(item.order_preference),
                item.policy_priority,
                domain_id,
            )
        for item in data.barcodes:
            cur.execute(
                "INSERT INTO dbo.LV_ProductBarcode (pbc_ID, pbc_ProductID, "
                "pbc_String, pbc_ItemUnitID, pbc_BarcodeTypeID, pbc_Multiplier, "
                "pbc_Memo, pbc_UseInContLabelLED, pbc_DomainID) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                _next_id(cur, "LV_ProductBarcode", "pbc_ID"),
                new_id,
                item.barcode,
                item.unit_id,
                item.barcode_type_id,
                item.multiplier,
                item.memo,
                _bit(item.use_in_cont_label),
                domain_id,
            )
        _sync_unit_conversions(cur, new_id, data.unit_conversion_rows, domain_id)
        conn.commit()
        return new_id
    except Exception:
        conn.rollback()
        raise


def delete_product(conn, prd_id: int) -> bool:
    """Удаляет товар одной транзакцией вместе со строками карточки и единицами.

    Возвращает False, если товара нет. Если на товар или его единицы ссылаются
    таблицы вне удаляемого набора (остатки, документы, настройки) —
    ProductSaveConflict, ничего не удаляется.
    """
    cur = conn.cursor()
    try:
        row = cur.execute(
            "SELECT prd_ID FROM dbo.LV_Product WITH (UPDLOCK, ROWLOCK) "
            "WHERE prd_ID = ?",
            prd_id,
        ).fetchone()
        if row is None:
            conn.rollback()
            return False
        for table, column in _PRODUCT_REF_CHECKS:
            used = cur.execute(
                "SELECT TOP 1 1 FROM dbo." + table + " WHERE " + column + " = ?",
                prd_id,
            ).fetchone()
            if used is not None:
                raise ProductSaveConflict(_DELETE_IN_USE)
        for table, column in _UNIT_REF_CHECKS:
            used = cur.execute(
                "SELECT TOP 1 1 FROM dbo." + table + " WHERE " + column
                + " IN " + _UNIT_IDS_SUBQUERY,
                prd_id,
            ).fetchone()
            if used is not None:
                raise ProductSaveConflict(_DELETE_IN_USE)

        cur.execute("DELETE FROM dbo.LV_ProductBarcode WHERE pbc_ProductID = ?", prd_id)
        cur.execute("DELETE FROM dbo.LV_ProductLS WHERE pls_ProductID = ?", prd_id)
        cur.execute("DELETE FROM dbo.LV_ProductStoreSys WHERE pss_ProductID = ?", prd_id)
        cur.execute(
            "DELETE FROM dbo.LV_ProdStockAttrValRetain WHERE psr_ProductID = ?", prd_id
        )
        cur.execute(
            "DELETE FROM dbo.LV_ProductAttributesValues WHERE pav_ProductID = ?", prd_id
        )
        cur.execute(
            "DELETE FROM dbo.LV_ProductStockAttributes WHERE psa_ProductID = ?", prd_id
        )
        cur.execute("DELETE FROM dbo.LV_ProductDepositor WHERE pdp_ProductID = ?", prd_id)
        cur.execute("DELETE FROM dbo.LV_ProductLang WHERE prdl_ProductID = ?", prd_id)
        cur.execute(
            "DELETE FROM dbo.LV_ItemPackTypeHierarchy WHERE iph_ChildItemUnitID IN "
            + _UNIT_IDS_SUBQUERY + " OR iph_ParentItemUnitID IN " + _UNIT_IDS_SUBQUERY,
            prd_id,
            prd_id,
        )
        cur.execute(
            "DELETE FROM dbo.LV_ItemPackType WHERE ipt_ItemUnitID IN " + _UNIT_IDS_SUBQUERY,
            prd_id,
        )
        cur.execute(
            "DELETE FROM dbo.LV_ItemUnitPacking WHERE iup_ItemUnitID IN " + _UNIT_IDS_SUBQUERY,
            prd_id,
        )
        cur.execute("DELETE FROM dbo.LV_ItemUnitConversion WHERE iuc_ProductID = ?", prd_id)
        cur.execute("DELETE FROM dbo.LV_ItemUnit WHERE itu_ProductID = ?", prd_id)
        cur.execute("DELETE FROM dbo.LV_Product WHERE prd_ID = ?", prd_id)
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


# --- «Единицы измерения - Управление» (013): CRUD единицы товара ---

# Поля единицы со статусом edit (013). Общий список для INSERT и UPDATE.
_UNIT_EDIT_COLUMNS = (
    "itu_UnitID",
    "itu_UseLevelID",
    "itu_AlternateStockUnitLED",
    "itu_ConsumerUnitLED",
    "itu_SaleUnitLED",
    "itu_OrderUnitLED",
    "itu_ReceivingUnitLED",
    "itu_BalanceLED",
    "itu_POrderUnitLED",
    "itu_MinReceivingUnitLED",
    "itu_InputUnitLED",
    "itu_RecordPerUnitLED",
    "itu_RecordInTransTypeID",
    "itu_PickWholeLED",
    "itu_PickFromStockLED",
    "itu_QtyNotDefaultedLED",
    "itu_StockControlLED",
    "itu_VarUpperLimit",
    "itu_VarLowerLimit",
    "itu_VarPercentLED",
    "itu_UseAsNetWeightLED",
    "itu_VariableDeadWeightLED",
    "itu_ExceedOrderLimit",
)

_PACK_EDIT_COLUMNS = (
    "ipt_ContainerLED",
    "ipt_SSCCCode",
    "ipt_StowageFactor",
    "ipt_Length",
    "ipt_Width",
    "ipt_Height",
    "ipt_LengthUnitID",
    "ipt_Volume",
    "ipt_VolumeUnitID",
    "ipt_GeometryID",
    "ipt_EmptyDimensionsLED",
    "ipt_DeadWeight",
    "ipt_NetWeight",
    "ipt_WeightUnitID",
)

# Ссылки на ОДНУ единицу из таблиц вне удаляемого набора. К _UNIT_REF_CHECKS
# добавлены штрихкоды и строки складских комплексов: при удалении товара они
# удаляются раньше единиц, а при удалении одной единицы остаются и запрещают
# удаление (foreign_keys.csv, VERIFIED 2026-12-24).
_UNIT_DELETE_REF_CHECKS = _UNIT_REF_CHECKS + (
    ("LV_ProductBarcode", "pbc_ItemUnitID"),
    ("LV_ProductLS", "pls_ReplItemUnitID"),
    ("LV_ProductLS", "pls_CustValueItemUnitID"),
    ("LV_ProductLS", "pls_PrimCustItemUnitID"),
)

_UNIT_DELETE_IN_USE = (
    "Единицу нельзя удалить: на неё ссылаются остатки, документы, штрихкоды "
    "или настройки склада."
)


def _unit_edit_values(data) -> tuple:
    """Значения _UNIT_EDIT_COLUMNS. «Держать на складе» недоступно при способе
    использования 1 «Иерархия типов упаковки» (013) — флаг гасится."""
    alternate = data.alternate_stock and data.use_level_id != 1
    return (
        data.unit_id,
        data.use_level_id,
        _bit(alternate),
        _bit(data.is_minimum),
        _bit(data.is_ship),
        _bit(data.is_order_default),
        _bit(data.is_receiving_default),
        _bit(data.is_balance),
        _bit(data.is_porder_default),
        _bit(data.is_min_receiving),
        _bit(data.is_input),
        _bit(data.record_per_unit),
        data.record_in_trans_type_id if data.record_per_unit else None,
        _bit(data.pick_whole),
        _bit(data.pick_from_stock),
        _bit(data.qty_not_defaulted),
        _bit(data.stock_control),
        data.var_upper_limit,
        data.var_lower_limit,
        _bit(data.var_percent),
        _bit(data.use_as_net_weight),
        _bit(data.variable_dead_weight),
        data.exceed_order_limit,
    )


def _pack_edit_values(pack) -> tuple:
    """Значения _PACK_EDIT_COLUMNS. SSCC и коэффициент укладки доступны только
    при признаке «Единица хранения» (013)."""
    return (
        _bit(pack.container),
        pack.sscc_code if pack.container else None,
        pack.stowage_factor if pack.container else None,
        pack.length,
        pack.width,
        pack.height,
        pack.length_unit_id,
        pack.volume,
        pack.volume_unit_id,
        pack.geometry_id,
        _bit(pack.empty_dimensions),
        pack.dead_weight,
        pack.net_weight,
        pack.weight_unit_id,
    )


def _check_unit_dictionaries(cur, prd_id: int, itu_id: int | None, data) -> None:
    """Справочники и запрет второй строки с той же единицей у товара."""
    if cur.execute(
        "SELECT 1 FROM dbo.LV_Unit WHERE unt_ID = ?", data.unit_id
    ).fetchone() is None:
        raise ProductSaveConflict("Выбранная единица отсутствует в справочнике")
    if cur.execute(
        "SELECT 1 FROM dbo.LV_ItemUnitUseLevel WHERE iuu_ID = ?", data.use_level_id
    ).fetchone() is None:
        raise ProductSaveConflict("Неизвестный способ использования единицы")
    if data.record_per_unit and data.record_in_trans_type_id is not None:
        if cur.execute(
            "SELECT 1 FROM dbo.LV_TransactionType WHERE trt_ID = ?",
            data.record_in_trans_type_id,
        ).fetchone() is None:
            raise ProductSaveConflict("Неизвестный тип складской операции")
    duplicate_sql = (
        "SELECT 1 FROM dbo.LV_ItemUnit WHERE itu_ProductID = ? AND itu_UnitID = ?"
    )
    params: tuple = (prd_id, data.unit_id)
    if itu_id is not None:
        duplicate_sql += " AND itu_ID <> ?"
        params = (prd_id, data.unit_id, itu_id)
    if cur.execute(duplicate_sql, *params).fetchone() is not None:
        raise ProductSaveConflict("Такая единица у товара уже есть")


def _check_unit_hierarchy(cur, prd_id: int, itu_id: int, rows) -> None:
    """Иерархия: коробка — единица того же товара, не сама эта единица,
    без повторов, один родитель на единицу, без циклов."""
    ancestors: set[int] = set()
    current: int | None = itu_id
    while current is not None and current not in ancestors:
        ancestors.add(current)
        row = cur.execute(
            "SELECT TOP 1 iph_ParentItemUnitID FROM dbo.LV_ItemPackTypeHierarchy "
            "WHERE iph_ChildItemUnitID = ? ORDER BY iph_ID",
            current,
        ).fetchone()
        current = row[0] if row is not None else None

    seen: set[int] = set()
    for item in rows:
        child = item.child_item_unit_id
        if child == itu_id:
            raise ProductSaveConflict("Единица не может быть вложенной в саму себя")
        if child in seen:
            raise ProductSaveConflict("Единица повторяется в иерархии упаковки")
        seen.add(child)
        if cur.execute(
            "SELECT 1 FROM dbo.LV_ItemUnit WHERE itu_ID = ? AND itu_ProductID = ?",
            child,
            prd_id,
        ).fetchone() is None:
            raise ProductSaveConflict("Коробка должна быть единицей этого же товара")
        if child in ancestors:
            raise ProductSaveConflict("Иерархия упаковки образует цикл")
        if cur.execute(
            "SELECT 1 FROM dbo.LV_ItemPackTypeHierarchy "
            "WHERE iph_ChildItemUnitID = ? AND iph_ParentItemUnitID <> ?",
            child,
            itu_id,
        ).fetchone() is not None:
            raise ProductSaveConflict(
                "Коробка уже подчинена другой единице товара"
            )


def _write_unit_pack_type(cur, itu_id: int, pack, domain_id: int) -> None:
    """У каждой единицы товара есть строка типа упаковки (проверено по данным
    2026-12-24): обновляем существующую или создаём."""
    values = _pack_edit_values(pack)
    row = cur.execute(
        "SELECT TOP 1 ipt_ID FROM dbo.LV_ItemPackType WHERE ipt_ItemUnitID = ? "
        "ORDER BY ipt_ID",
        itu_id,
    ).fetchone()
    if row is None:
        cur.execute(
            "INSERT INTO dbo.LV_ItemPackType (ipt_ID, ipt_ItemUnitID, "
            + ", ".join(_PACK_EDIT_COLUMNS)
            + ", ipt_DomainID) VALUES (?, ?, "
            + ", ".join("?" for _ in _PACK_EDIT_COLUMNS)
            + ", ?)",
            _next_id(cur, "LV_ItemPackType", "ipt_ID"),
            itu_id,
            *values,
            domain_id,
        )
    else:
        cur.execute(
            "UPDATE dbo.LV_ItemPackType SET "
            + ", ".join(column + " = ?" for column in _PACK_EDIT_COLUMNS)
            + " WHERE ipt_ID = ?",
            *values,
            row[0],
        )


def _replace_unit_hierarchy(cur, itu_id: int, rows, domain_id: int) -> None:
    cur.execute(
        "DELETE FROM dbo.LV_ItemPackTypeHierarchy WHERE iph_ParentItemUnitID = ?",
        itu_id,
    )
    for item in rows:
        cur.execute(
            "INSERT INTO dbo.LV_ItemPackTypeHierarchy (iph_ID, iph_ParentItemUnitID, "
            "iph_ChildItemUnitID, iph_Quantity, iph_Layers, iph_DomainID) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            _next_id(cur, "LV_ItemPackTypeHierarchy", "iph_ID"),
            itu_id,
            item.child_item_unit_id,
            item.quantity,
            item.layers,
            domain_id,
        )


def get_product_unit(conn, prd_id: int, itu_id: int) -> dict | None:
    """Карточка единицы товара: три вкладки формы 013 + иерархия упаковки."""
    cur = conn.cursor()
    row = cur.execute(
        "SELECT itu.itu_ID, itu.itu_UnitID, u.unt_Code, ul.untl_Description, "
        "itu.itu_UseLevelID, iuu.iuu_Message_Code, m.msg_Greek, "
        "itu.itu_AlternateStockUnitLED, itu.itu_ConsumerUnitLED, itu.itu_SaleUnitLED, "
        "itu.itu_OrderUnitLED, itu.itu_ReceivingUnitLED, itu.itu_BalanceLED, "
        "itu.itu_POrderUnitLED, itu.itu_MinReceivingUnitLED, itu.itu_InputUnitLED, "
        "itu.itu_PickWholeLED, itu.itu_PickFromStockLED, itu.itu_QtyNotDefaultedLED, "
        "itu.itu_StockControlLED, itu.itu_VarUpperLimit, itu.itu_VarLowerLimit, "
        "itu.itu_VarPercentLED, itu.itu_UseAsNetWeightLED, itu.itu_VariableDeadWeightLED, "
        "itu.itu_ExceedOrderLimit, itu.itu_RecordPerUnitLED, "
        "itu.itu_RecordInTransTypeID, trt.trt_Code, mt.msg_Greek "
        "FROM dbo.LV_ItemUnit itu "
        "LEFT JOIN dbo.LV_Unit u ON u.unt_ID = itu.itu_UnitID "
        + _UNIT_LABEL
        + "LEFT JOIN dbo.LV_ItemUnitUseLevel iuu ON iuu.iuu_ID = itu.itu_UseLevelID "
        "OUTER APPLY (SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = iuu.iuu_Message_Code AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID) m "
        "LEFT JOIN dbo.LV_TransactionType trt ON trt.trt_ID = itu.itu_RecordInTransTypeID "
        "OUTER APPLY (SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
        "WHERE msg.msg_code = trt.trt_MessageCode AND msg.msg_languageID = 4 "
        "ORDER BY msg.msg_ID) mt "
        "WHERE itu.itu_ID = ? AND itu.itu_ProductID = ?",
        itu_id,
        prd_id,
    ).fetchone()
    if row is None:
        return None

    general = {
        "itu_id": row[0],
        "unit_id": row[1],
        "unit": format_label(row[2], row[3]) or _text(row[2]),
        "use_level_id": row[4],
        "use_level": _text(row[6]) or _text(row[5]),
        "alternate_stock": _flag(row[7]),
        "is_minimum": _flag(row[8]),
        "is_ship": _flag(row[9]),
        "is_order_default": _flag(row[10]),
        "is_receiving_default": _flag(row[11]),
        "is_balance": _flag(row[12]),
        "is_porder_default": _flag(row[13]),
        "is_min_receiving": _flag(row[14]),
        "is_input": _flag(row[15]),
        "record_per_unit": _flag(row[26]),
        "record_in_trans_type_id": row[27],
        "record_in_trans_type": _text(row[29]) or _text(row[28]),
    }
    extra = {
        "pick_whole": _flag(row[16]),
        "pick_from_stock": _flag(row[17]),
        "qty_not_defaulted": _flag(row[18]),
        "stock_control": _flag(row[19]),
        "var_upper_limit": row[20],
        "var_lower_limit": row[21],
        "var_percent": _flag(row[22]),
        "use_as_net_weight": _flag(row[23]),
        "variable_dead_weight": _flag(row[24]),
        "exceed_order_limit": row[25],
    }

    pack_row = cur.execute(
        "SELECT TOP 1 ipt_ContainerLED, ipt_SSCCCode, ipt_StowageFactor, "
        "ipt_Length, ipt_Width, ipt_Height, ipt_LengthUnitID, ipt_Volume, "
        "ipt_VolumeUnitID, ipt_GeometryID, ipt_EmptyDimensionsLED, ipt_DeadWeight, "
        "ipt_NetWeight, ipt_WeightUnitID "
        "FROM dbo.LV_ItemPackType WHERE ipt_ItemUnitID = ? ORDER BY ipt_ID",
        itu_id,
    ).fetchone()
    if pack_row is None:
        pack_type = {
            "container": False,
            "sscc_code": None,
            "stowage_factor": None,
            "length": None,
            "width": None,
            "height": None,
            "length_unit_id": None,
            "volume": None,
            "volume_unit_id": None,
            "geometry_id": None,
            "empty_dimensions": False,
            "dead_weight": None,
            "net_weight": None,
            "weight_unit_id": None,
        }
    else:
        pack_type = {
            "container": _flag(pack_row[0]),
            "sscc_code": pack_row[1],
            "stowage_factor": pack_row[2],
            "length": pack_row[3],
            "width": pack_row[4],
            "height": pack_row[5],
            "length_unit_id": pack_row[6],
            "volume": pack_row[7],
            "volume_unit_id": pack_row[8],
            "geometry_id": pack_row[9],
            "empty_dimensions": _flag(pack_row[10]),
            "dead_weight": pack_row[11],
            "net_weight": pack_row[12],
            "weight_unit_id": pack_row[13],
        }

    hierarchy = [
        {
            "id": r[0],
            "child_item_unit_id": r[1],
            "child": format_label(r[2], r[3]) or f"#{r[1]}",
            "quantity": r[4],
            "layers": r[5],
        }
        for r in cur.execute(
            "SELECT h.iph_ID, h.iph_ChildItemUnitID, cu.unt_Code, cul.untl_Description, "
            "h.iph_Quantity, h.iph_Layers "
            "FROM dbo.LV_ItemPackTypeHierarchy h "
            "LEFT JOIN dbo.LV_ItemUnit ciu ON ciu.itu_ID = h.iph_ChildItemUnitID "
            "LEFT JOIN dbo.LV_Unit cu ON cu.unt_ID = ciu.itu_UnitID "
            "LEFT JOIN dbo.LV_UnitLang cul ON cul.untl_UnitID = cu.unt_ID "
            "AND cul.untl_LanguageID = 4 "
            "WHERE h.iph_ParentItemUnitID = ? ORDER BY h.iph_ID",
            itu_id,
        ).fetchall()
    ]

    return {
        "general": general,
        "extra": extra,
        "pack_type": pack_type,
        "hierarchy": hierarchy,
    }


def create_product_unit(conn, prd_id: int, data) -> int | None:
    """Создаёт единицу товара одной транзакцией, возвращает новый itu_ID.

    data — app.schemas.products.ProductUnitSaveRequest. None — товара нет.
    Первая единица товара автоматически становится минимальной; установка
    признака снимает его с остальных единиц в той же транзакции.
    """
    cur = conn.cursor()
    try:
        product = cur.execute(
            "SELECT prd_DomainID FROM dbo.LV_Product WITH (UPDLOCK, ROWLOCK) "
            "WHERE prd_ID = ?",
            prd_id,
        ).fetchone()
        if product is None:
            conn.rollback()
            return None
        domain_id = product[0]
        _check_unit_dictionaries(cur, prd_id, None, data)

        count = cur.execute(
            "SELECT COUNT(*) FROM dbo.LV_ItemUnit WHERE itu_ProductID = ?", prd_id
        ).fetchone()[0]
        if count == 0 and not data.is_minimum:
            data = data.model_copy(update={"is_minimum": True})
        if not data.is_minimum:
            has_minimum = cur.execute(
                "SELECT TOP 1 1 FROM dbo.LV_ItemUnit "
                "WHERE itu_ProductID = ? AND itu_ConsumerUnitLED = 1",
                prd_id,
            ).fetchone()
            if has_minimum is None:
                raise ProductSaveConflict("У товара должна быть минимальная единица")
        if data.is_minimum:
            cur.execute(
                "UPDATE dbo.LV_ItemUnit SET itu_ConsumerUnitLED = 0 "
                "WHERE itu_ProductID = ? AND itu_ConsumerUnitLED = 1",
                prd_id,
            )

        new_id = _next_id(cur, "LV_ItemUnit", "itu_ID")
        _check_unit_hierarchy(cur, prd_id, new_id, data.hierarchy)
        cur.execute(
            "INSERT INTO dbo.LV_ItemUnit (itu_ID, itu_ProductID, "
            + ", ".join(_UNIT_EDIT_COLUMNS)
            + ", itu_DomainID) VALUES (?, ?, "
            + ", ".join("?" for _ in _UNIT_EDIT_COLUMNS)
            + ", ?)",
            new_id,
            prd_id,
            *_unit_edit_values(data),
            domain_id,
        )
        _write_unit_pack_type(cur, new_id, data.pack_type, domain_id)
        _replace_unit_hierarchy(cur, new_id, data.hierarchy, domain_id)
        conn.commit()
        return new_id
    except Exception:
        conn.rollback()
        raise


def save_product_unit(conn, prd_id: int, itu_id: int, data) -> bool:
    """Сохраняет единицу товара одной транзакцией (UPDATE + тип упаковки +
    иерархия). False — единицы нет. Проверки — ProductSaveConflict."""
    cur = conn.cursor()
    try:
        row = cur.execute(
            "SELECT itu_DomainID FROM dbo.LV_ItemUnit WITH (UPDLOCK, ROWLOCK) "
            "WHERE itu_ID = ? AND itu_ProductID = ?",
            itu_id,
            prd_id,
        ).fetchone()
        if row is None:
            conn.rollback()
            return False
        domain_id = row[0]
        _check_unit_dictionaries(cur, prd_id, itu_id, data)

        if not data.is_minimum:
            others = cur.execute(
                "SELECT COUNT(*) FROM dbo.LV_ItemUnit "
                "WHERE itu_ProductID = ? AND itu_ID <> ?",
                prd_id,
                itu_id,
            ).fetchone()[0]
            if others == 0:
                data = data.model_copy(update={"is_minimum": True})
            else:
                other_minimum = cur.execute(
                    "SELECT TOP 1 1 FROM dbo.LV_ItemUnit "
                    "WHERE itu_ProductID = ? AND itu_ID <> ? AND itu_ConsumerUnitLED = 1",
                    prd_id,
                    itu_id,
                ).fetchone()
                if other_minimum is None:
                    raise ProductSaveConflict(
                        "У товара должна быть минимальная единица: "
                        "сначала назначьте минимальной другую единицу"
                    )
        if data.is_minimum:
            cur.execute(
                "UPDATE dbo.LV_ItemUnit SET itu_ConsumerUnitLED = 0 "
                "WHERE itu_ProductID = ? AND itu_ID <> ? AND itu_ConsumerUnitLED = 1",
                prd_id,
                itu_id,
            )

        _check_unit_hierarchy(cur, prd_id, itu_id, data.hierarchy)
        cur.execute(
            "UPDATE dbo.LV_ItemUnit SET "
            + ", ".join(column + " = ?" for column in _UNIT_EDIT_COLUMNS)
            + " WHERE itu_ID = ? AND itu_ProductID = ?",
            *_unit_edit_values(data),
            itu_id,
            prd_id,
        )
        _write_unit_pack_type(cur, itu_id, data.pack_type, domain_id)
        _replace_unit_hierarchy(cur, itu_id, data.hierarchy, domain_id)
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


def delete_product_unit(conn, prd_id: int, itu_id: int) -> bool:
    """Удаляет единицу товара одной транзакцией вместе с типом упаковки,
    строками иерархии и преобразованиями единиц товара. False — единицы нет;
    ссылки или минимальная единица при других единицах — ProductSaveConflict."""
    cur = conn.cursor()
    try:
        row = cur.execute(
            "SELECT itu_ConsumerUnitLED, itu_UnitID FROM dbo.LV_ItemUnit WITH (UPDLOCK, ROWLOCK) "
            "WHERE itu_ID = ? AND itu_ProductID = ?",
            itu_id,
            prd_id,
        ).fetchone()
        if row is None:
            conn.rollback()
            return False
        for table, column in _UNIT_DELETE_REF_CHECKS:
            used = cur.execute(
                "SELECT TOP 1 1 FROM dbo." + table + " WHERE " + column + " = ?",
                itu_id,
            ).fetchone()
            if used is not None:
                raise ProductSaveConflict(_UNIT_DELETE_IN_USE)
        if _flag(row[0]):
            others = cur.execute(
                "SELECT COUNT(*) FROM dbo.LV_ItemUnit "
                "WHERE itu_ProductID = ? AND itu_ID <> ?",
                prd_id,
                itu_id,
            ).fetchone()[0]
            if others > 0:
                raise ProductSaveConflict(
                    "Нельзя удалить минимальную единицу: "
                    "сначала назначьте минимальной другую единицу"
                )

        cur.execute(
            "DELETE FROM dbo.LV_ItemPackTypeHierarchy "
            "WHERE iph_ParentItemUnitID = ? OR iph_ChildItemUnitID = ?",
            itu_id,
            itu_id,
        )
        cur.execute("DELETE FROM dbo.LV_ItemPackType WHERE ipt_ItemUnitID = ?", itu_id)
        cur.execute("DELETE FROM dbo.LV_ItemUnitPacking WHERE iup_ItemUnitID = ?", itu_id)
        cur.execute(
            "DELETE FROM dbo.LV_ItemUnitConversion "
            "WHERE iuc_ProductID = ? AND (iuc_ConvertedUnitID = ? OR iuc_ReferenceUnitID = ?)",
            prd_id,
            row[1],
            row[1],
        )
        cur.execute(
            "DELETE FROM dbo.LV_ItemUnit WHERE itu_ID = ? AND itu_ProductID = ?",
            itu_id,
            prd_id,
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
