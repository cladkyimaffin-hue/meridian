"""Проверка права пользователя на действие по коду формы LV (frm_SecurityCode).

Правило (подтверждено текстом чата, не придумано): отсутствие записи прав —
отказ. Если у пользователя несколько категорий, право даётся, только если
КАЖДАЯ категория пользователя имеет разрешающую запись для этой формы и
этого действия — наличие хотя бы одной категории без разрешения запрещает
действие целиком. Пользователь без единой категории — отказ.
"""
from __future__ import annotations

from app.repositories.rights_repo import (
    RIGHT_BITS,
    get_categories_with_form_right,
    get_readable_forms,
    get_user_category_ids,
)


def has_form_right(conn, usr_id: int, security_code: str, action: str) -> bool:
    bit = RIGHT_BITS[action]
    user_categories = get_user_category_ids(conn, usr_id)
    if not user_categories:
        return False
    allowed_categories = get_categories_with_form_right(conn, user_categories, security_code, bit)
    return user_categories == allowed_categories


def readable_forms(conn, usr_id: int) -> list[str]:
    """Все коды форм, доступные пользователю на чтение (для меню)."""
    return get_readable_forms(conn, usr_id)
