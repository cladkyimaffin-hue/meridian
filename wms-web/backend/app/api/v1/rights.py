"""GET /api/auth/rights — временная проверка has_form_right() без сессии.

Принимает usr_id явным параметром запроса. Это не окончательная форма
эндпоинта: как только будет решена схема сессии (docs/DECISIONS.md),
usr_id нужно брать из неё, а не из параметра, иначе любой может спросить
о правах любого usr_id. Сделано так временно, чтобы проверить логику
rights_service.has_form_right() на реальных данных до того, как решена схема
сессии."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.core.config import load_settings
from app.core.db import connect
from app.services.rights_service import RIGHT_BITS, has_form_right

router = APIRouter(tags=["auth"])


@router.get("/auth/rights")
def check_right(
    usr_id: int = Query(...),
    security_code: str = Query(..., max_length=50),
    action: str = Query(...),
) -> dict:
    if action not in RIGHT_BITS:
        raise HTTPException(status_code=400, detail=f"action должен быть одним из {sorted(RIGHT_BITS)}")
    try:
        conn = connect(load_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        allowed = has_form_right(conn, usr_id, security_code, action)
    finally:
        conn.close()
    return {"usr_id": usr_id, "security_code": security_code, "action": action, "allowed": allowed}
