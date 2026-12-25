"""Чтение прав: LV_UserRoles -> LV_UserCategoryFormRights -> LV_Form.

Логика деления на права (представление V_UserRights, строка AccessRight):
бит 1 — чтение, 2 — добавление, 4 — изменение, 8 — удаление, 16 — печать,
32 — экспорт. Используем T-SQL `&` (битовое И), без деления на магические
числа.
"""
from __future__ import annotations

RIGHT_BITS = {
    "select": 1,
    "insert": 2,
    "update": 4,
    "delete": 8,
    "print": 16,
    "export": 32,
}


def get_user_category_ids(conn, usr_id: int) -> set[int]:
    rows = conn.cursor().execute(
        "SELECT DISTINCT uro_CategoryID FROM dbo.LV_UserRoles WHERE uro_UserID = ?",
        usr_id,
    ).fetchall()
    return {r[0] for r in rows}


def get_categories_with_form_right(
    conn, category_ids: set[int], security_code: str, bit: int
) -> set[int]:
    """Из переданных category_ids — те, у кого есть разрешающая
    запись для формы security_code с установленным битом bit. Пустой набор
    на входе — пустой набор на выходе (без похода в базу)."""
    if not category_ids:
        return set()
    placeholders = ",".join("?" for _ in category_ids)
    sql = (
        "SELECT DISTINCT ucr.ucr_CategoryID "
        "FROM dbo.LV_UserCategoryFormRights ucr "
        "JOIN dbo.LV_Form f ON f.frm_ID = ucr.ucr_FormID "
        f"WHERE f.frm_SecurityCode = ? AND ucr.ucr_CategoryID IN ({placeholders}) "
        "AND (ucr.ucr_AccessRight & ?) = ?"
    )
    params = [security_code, *category_ids, bit, bit]
    rows = conn.cursor().execute(sql, *params).fetchall()
    return {r[0] for r in rows}


def get_readable_forms(conn, usr_id: int) -> list[str]:
    """Коды форм (frm_SecurityCode), на которые пользователь имеет чтение.

    Один запрос вместо запроса на каждую форму. Правило то же, что в
    `has_form_right`: право есть, только если его дают все категории
    пользователя. Пользователь без категорий — пустой список.
    """
    category_ids = get_user_category_ids(conn, usr_id)
    if not category_ids:
        return []
    placeholders = ",".join("?" for _ in category_ids)
    bit = RIGHT_BITS["select"]
    sql = (
        "SELECT ucr.ucr_CategoryID, f.frm_SecurityCode "
        "FROM dbo.LV_UserCategoryFormRights ucr "
        "JOIN dbo.LV_Form f ON f.frm_ID = ucr.ucr_FormID "
        f"WHERE ucr.ucr_CategoryID IN ({placeholders}) "
        "AND (ucr.ucr_AccessRight & ?) = ?"
    )
    rows = conn.cursor().execute(sql, *category_ids, bit, bit).fetchall()
    allowed_by_code: dict[str, set[int]] = {}
    for category_id, code in rows:
        if not code:
            continue
        allowed_by_code.setdefault(code, set()).add(category_id)
    return sorted(code for code, cats in allowed_by_code.items() if cats >= category_ids)
