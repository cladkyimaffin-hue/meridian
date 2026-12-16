"""Список товаров: LV_Product + название из LV_ProductLang (русский, LanguageID=4).

Только нужные колонки (не SELECT *), параметризованный поиск, постраничная
выдача через OFFSET/FETCH с ORDER BY по первичному ключу prd_ID."""
from __future__ import annotations


def list_products(conn, limit: int, offset: int, search: str | None) -> list[dict]:
    sql = (
        "SELECT p.prd_ID, p.prd_PrimaryCode, p.prd_SecondaryCode, p.prd_InactiveLED, "
        "pl.prdl_Description "
        "FROM dbo.LV_Product p "
        "LEFT JOIN dbo.LV_ProductLang pl ON pl.prdl_ProductID = p.prd_ID AND pl.prdl_LanguageID = 4 "
    )
    params: list = []
    if search:
        sql += "WHERE p.prd_PrimaryCode LIKE ? OR pl.prdl_Description LIKE ? "
        like = f"%{search}%"
        params.extend([like, like])
    sql += "ORDER BY p.prd_ID OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
    params.extend([offset, limit])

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
