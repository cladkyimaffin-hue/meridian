"""Список товаров: LV_Product + название из LV_ProductLang (русский, LanguageID=4).

Только нужные колонки (не SELECT *), параметризованные поиск и фильтр по
признаку неактивности, постраничная выдача через OFFSET/FETCH с ORDER BY по
первичному ключу prd_ID. count_products считает общее число строк под те же
условия — для постраничной навигации на экране."""
from __future__ import annotations

_FROM = (
    "FROM dbo.LV_Product p "
    "LEFT JOIN dbo.LV_ProductLang pl ON pl.prdl_ProductID = p.prd_ID AND pl.prdl_LanguageID = 4 "
)


def _build_where(search: str | None, active: bool | None) -> tuple[str, list]:
    """WHERE по необязательным фильтрам: поиск по коду/названию и признак активности.

    active=True — только активные (prd_InactiveLED = 0 или NULL),
    active=False — только неактивные (prd_InactiveLED <> 0),
    active=None — без фильтра.
    """
    conditions: list[str] = []
    params: list = []
    if search:
        conditions.append("(p.prd_PrimaryCode LIKE ? OR pl.prdl_Description LIKE ?)")
        like = f"%{search}%"
        params.extend([like, like])
    if active is True:
        conditions.append("(p.prd_InactiveLED = 0 OR p.prd_InactiveLED IS NULL)")
    elif active is False:
        conditions.append("p.prd_InactiveLED <> 0")
    if not conditions:
        return "", []
    return "WHERE " + " AND ".join(conditions) + " ", params


def count_products(conn, search: str | None = None, active: bool | None = None) -> int:
    where, params = _build_where(search, active)
    row = conn.cursor().execute("SELECT COUNT_BIG(*) " + _FROM + where, *params).fetchone()
    return int(row[0]) if row else 0


def list_products(
    conn, limit: int, offset: int, search: str | None, active: bool | None = None
) -> list[dict]:
    where, params = _build_where(search, active)
    sql = (
        "SELECT p.prd_ID, p.prd_PrimaryCode, p.prd_SecondaryCode, p.prd_InactiveLED, "
        "pl.prdl_Description "
        + _FROM
        + where
        + "ORDER BY p.prd_ID OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
    )
    params = [*params, offset, limit]

    rows = conn.cursor().execute(sql, *params).fetchall()
    return [
        {
            "prd_id": r[0],
            "primary_code": r[1],
            "secondary_code": r[2],
            "inactive": bool(r[3]) if r[3] is not None else False,
            "description": r[4],
        }
        for r in rows
    ]
