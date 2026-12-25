"""GET /api/auth/rights, GET /api/auth/forms — права текущего пользователя.

usr_id теперь берётся из сессии (app.deps.get_current_usr_id), не из
параметра запроса: дыра из временной версии (любой мог спросить про
любой usr_id) закрыта.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.db import connect
from app.core.server_state import current_settings
from app.deps import get_current_usr_id
from app.services.rights_service import RIGHT_BITS, has_form_right, readable_forms

router = APIRouter(tags=["auth"])


@router.get("/auth/rights")
def check_right(
    security_code: str = Query(..., max_length=50),
    action: str = Query(...),
    usr_id: int = Depends(get_current_usr_id),
) -> dict:
    if action not in RIGHT_BITS:
        raise HTTPException(status_code=400, detail=f"action должен быть одним из {sorted(RIGHT_BITS)}")
    try:
        conn = connect(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        allowed = has_form_right(conn, usr_id, security_code, action)
    finally:
        conn.close()
    return {"usr_id": usr_id, "security_code": security_code, "action": action, "allowed": allowed}


@router.get("/auth/forms")
def readable_form_codes(usr_id: int = Depends(get_current_usr_id)) -> dict:
    """Коды форм с правом чтения — по ним главное окно убирает пункты меню."""
    try:
        conn = connect(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        forms = readable_forms(conn, usr_id)
    finally:
        conn.close()
    return {"forms": forms}
