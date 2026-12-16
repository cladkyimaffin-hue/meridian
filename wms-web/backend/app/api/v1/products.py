"""GET /api/products — первый настоящий экран, read-only.

Право на чтение проверяется через has_form_right(usr_id, "Product", "select")
(docs/modules/00-auth.md): без него — 403, без сессии вообще — 401
(app.deps.get_current_usr_id)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.config import load_settings
from app.core.db import connect
from app.deps import get_current_usr_id
from app.repositories.products_repo import list_products
from app.schemas.products import ProductListResponse
from app.services.rights_service import has_form_right

router = APIRouter(tags=["products"])


@router.get("/products", response_model=ProductListResponse)
def get_products(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    search: str | None = Query(None, max_length=100),
    usr_id: int = Depends(get_current_usr_id),
) -> ProductListResponse:
    try:
        conn = connect(load_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "select"):
            raise HTTPException(status_code=403, detail="нет прав на чтение товаров")
        items = list_products(conn, limit, offset, search)
    finally:
        conn.close()
    return ProductListResponse(items=items, limit=limit, offset=offset)
