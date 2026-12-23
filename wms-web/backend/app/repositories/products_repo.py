"""Репозиторий экрана «Товар - Поиск»: фильтры, список товаров и справочники.

Только чтение LV_MERIDIAN (constructor_ro). Запросы параметризованные, без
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
    for site_id, code, description in cur.execute(
        "SELECT los_ID, los_Code, los_Description "
        "FROM dbo.COM_LogisticSite ORDER BY los_ID"
    ).fetchall():
        logistic_sites.append(
            {"id": site_id, "label": format_label(code, description) or f"#{site_id}"}
        )

    units = []
    for unit_id, code, description in cur.execute(
        "SELECT u.unt_ID, u.unt_Code, ul.untl_Description "
        "FROM dbo.LV_Unit u "
        "LEFT JOIN dbo.LV_UnitLang ul ON ul.untl_UnitID = u.unt_ID AND ul.untl_LanguageID = 4 "
        "ORDER BY u.unt_ID"
    ).fetchall():
        label = (description or "").strip() or (code or "").strip() or f"#{unit_id}"
        units.append({"id": unit_id, "label": label})

    templates = []
    for tpl_id, description in cur.execute(
        "SELECT ptn_ID, ptn_Description FROM dbo.LV_ProductTemplate ORDER BY ptn_ID"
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

    for attr_id, code, value in cur.execute(
        "SELECT pal.pal_AttributeID, pal.pal_Code, alv.all_Value "
        "FROM dbo.LV_ProductAttributeList pal "
        "LEFT JOIN dbo.LV_AttributeListValue alv "
        "ON alv.all_PrdAttrListID = pal.pal_ID AND alv.all_LanguageID = 4 "
        "ORDER BY pal.pal_AttributeID, pal.pal_ID"
    ).fetchall():
        entry = by_id.get(attr_id)
        if entry is None:
            continue
        code_text = (code or "").strip()
        if not code_text:
            continue
        entry["options"].append(
            {"value": code_text, "label": format_label(code_text, value) or code_text}
        )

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

    return {
        "depositors": depositors,
        "logistic_sites": logistic_sites,
        "units": units,
        "templates": templates,
        "item_types": item_types,
        "product_attributes": product_attributes,
        "stock_attributes": stock_attributes,
        "barcode_types": barcode_types,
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


def _supplier_where(q: str | None, depositor_id: int | None = None) -> tuple[str, list]:
    conditions: list[str] = []
    params: list = []
    if q:
        like = f"%{q}%"
        conditions.append("(s.spl_Code LIKE ? OR c.cmp_ShortName LIKE ? OR c.cmp_FullName LIKE ?)")
        params.extend([like, like, like])
    if depositor_id is not None:
        conditions.append(_SUPPLIER_DEPOSITOR)
        params.extend([depositor_id, depositor_id])
    if not conditions:
        return "", []
    return "WHERE " + " AND ".join(conditions) + " ", params


def count_suppliers(conn, q: str | None = None, depositor_id: int | None = None) -> int:
    where, params = _supplier_where(q, depositor_id)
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
) -> list[dict]:
    where, params = _supplier_where(q, depositor_id)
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


def _unit_where(q: str | None = None, code: str | None = None) -> tuple[str, list]:
    conditions: list[str] = []
    params: list = []
    if q:
        like = f"%{q}%"
        conditions.append("(u.unt_Code LIKE ? OR ul.untl_Description LIKE ?)")
        params.extend([like, like])
    if code:
        conditions.append("u.unt_Code LIKE ?")
        params.append(f"{code}%")
    if not conditions:
        return "", []
    return "WHERE " + " AND ".join(conditions) + " ", params


def count_units(conn, q: str | None = None, code: str | None = None) -> int:
    where, params = _unit_where(q, code)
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
) -> list[dict]:
    where, params = _unit_where(q, code)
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
        "p.prd_Validation, p.prd_UseLocalValidationLED "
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
        }
        for r in cur.execute(
            "SELECT pls.pls_ID, pls.pls_LogisticSiteID, lo.los_Code, lo.los_Description, "
            "pls.pls_SNLED, pls.pls_TopQtySNLED, pls.pls_SNPerSSCCLED, pls.pls_SafetyStock, "
            "pls.pls_RetentionPercentage, pls.pls_SUValue, pls.pls_ReorderReviewPeriod, "
            "pls.pls_POLeadTime, pls.pls_MinReplQty, u.unt_Code, ul.untl_Description, "
            "pls.pls_ReplItemUnitID "
            "FROM dbo.LV_ProductLS pls "
            "LEFT JOIN dbo.COM_LogisticSite lo ON lo.los_ID = pls.pls_LogisticSiteID "
            "LEFT JOIN dbo.LV_ItemUnit rui ON rui.itu_ID = pls.pls_ReplItemUnitID "
            "LEFT JOIN dbo.LV_Unit u ON u.unt_ID = rui.itu_UnitID "
            + _UNIT_LABEL
            + "WHERE pls.pls_ProductID = ? ORDER BY pls.pls_ID",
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
        }
        for r in cur.execute(
            "SELECT itu.itu_ID, u.unt_Code, ul.untl_Description, ul.untl_ShortDescription, "
            "iuu.iuu_Message_Code, m.msg_Greek, itu.itu_ConsumerUnitLED "
            "FROM dbo.LV_ItemUnit itu "
            "LEFT JOIN dbo.LV_Unit u ON u.unt_ID = itu.itu_UnitID "
            + _UNIT_LABEL
            + "LEFT JOIN dbo.LV_ItemUnitUseLevel iuu ON iuu.iuu_ID = itu.itu_UseLevelID "
            "OUTER APPLY (SELECT TOP 1 msg.msg_Greek FROM dbo.LV_Messages msg "
            "WHERE msg.msg_code = iuu.iuu_Message_Code AND msg.msg_languageID = 4 "
            "ORDER BY msg.msg_ID) m "
            "WHERE itu.itu_ProductID = ? ORDER BY itu.itu_ID",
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
        "units": units,
        "attributes": attributes,
        "stock_attributes": stock_attributes,
        "barcodes": barcodes,
        "suppliers": suppliers,
        "bonds": bonds,
        "substitutes": substitutes,
    }
