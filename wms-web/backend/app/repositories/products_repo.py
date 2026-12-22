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
        conditions.append(
            "EXISTS (SELECT 1 FROM dbo.LV_ProductSupplier prs "
            "WHERE prs.prs_ProductID = p.prd_ID AND prs.prs_SupplierID = ?)"
        )
        params.append(f.supplier_id)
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
        conditions.append("p.prd_TemplateID = ?")
        params.append(f.template_id)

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


def list_products(
    conn, limit: int, offset: int, filters: ProductFilters | None = None
) -> list[dict]:
    where, params = _build_where(filters)
    sql = (
        "SELECT p.prd_ID, p.prd_PrimaryCode, p.prd_SecondaryCode, pl.prdl_Description, "
        "pl.prdl_ShortDescription, p.prd_InactiveLED, p.prd_TemplateLED, "
        "pt.ptn_Description, rt.ptn_Description "
        + _FROM
        + _TEMPLATE_APPLY
        + where
        + "ORDER BY p.prd_ID OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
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

    return {
        "depositors": depositors,
        "logistic_sites": logistic_sites,
        "units": units,
        "templates": templates,
        "item_types": item_types,
        "product_attributes": product_attributes,
        "stock_attributes": stock_attributes,
    }


_SUPPLIER_FROM = (
    "FROM dbo.LV_Supplier s "
    "LEFT JOIN dbo.LV_Company c ON c.cmp_ID = s.spl_CompanyID "
)

_SUPPLIER_NAME = (
    "COALESCE(NULLIF(LTRIM(RTRIM(c.cmp_ShortName)), N''), c.cmp_FullName)"
)


def _supplier_where(q: str | None) -> tuple[str, list]:
    if not q:
        return "", []
    like = f"%{q}%"
    return (
        "WHERE (s.spl_Code LIKE ? OR c.cmp_ShortName LIKE ? OR c.cmp_FullName LIKE ?) ",
        [like, like, like],
    )


def count_suppliers(conn, q: str | None = None) -> int:
    where, params = _supplier_where(q)
    row = conn.cursor().execute(
        "SELECT COUNT_BIG(*) " + _SUPPLIER_FROM + where, *params
    ).fetchone()
    return int(row[0]) if row else 0


def list_suppliers(conn, limit: int = 50, q: str | None = None) -> list[dict]:
    where, params = _supplier_where(q)
    sql = (
        "SELECT s.spl_ID, s.spl_Code, "
        + _SUPPLIER_NAME
        + " "
        + _SUPPLIER_FROM
        + where
        + "ORDER BY s.spl_ID OFFSET 0 ROWS FETCH NEXT ? ROWS ONLY"
    )
    rows = conn.cursor().execute(sql, *params, limit).fetchall()
    return [{"id": r[0], "code": r[1], "name": r[2]} for r in rows]
