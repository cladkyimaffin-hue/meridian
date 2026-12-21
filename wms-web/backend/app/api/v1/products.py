"""GET /api/products — список товаров (read-only), постранично.

Право на чтение проверяется через has_form_right(usr_id, "Product", "select")
(docs/modules/00-auth.md): без него — 403, без сессии вообще — 401
(app.deps.get_current_usr_id). Фильтры: search (код/название) и active
(true — только активные, false — только неактивные); ответ содержит total —
общее число строк под фильтр для постраничной навигации."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.config import load_settings
from app.core.db import connect
from app.deps import get_current_usr_id
from app.repositories.products_repo import count_products, list_products
from app.schemas.products import ProductListResponse
from app.services.rights_service import has_form_right

router = APIRouter(tags=["products"])


@router.get("/products", response_model=ProductListResponse)
def get_products(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    search: str | None = Query(None, max_length=100),
    active: bool | None = Query(None, description="true — только активные, false — только неактивные"),
    usr_id: int = Depends(get_current_usr_id),
) -> ProductListResponse:
    try:
        conn = connect(load_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "select"):
            raise HTTPException(status_code=403, detail="нет прав на чтение товаров")
        total = count_products(conn, search, active)
        items = list_products(conn, limit, offset, search, active)
    finally:
        conn.close()
    return ProductListResponse(items=items, limit=limit, offset=offset, total=total)
