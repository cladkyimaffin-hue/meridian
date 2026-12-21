"""Pydantic-схемы ответа списка товаров."""
from __future__ import annotations

from pydantic import BaseModel


class ProductOut(BaseModel):
    prd_id: int
    primary_code: str | None
    secondary_code: str | None
    description: str | None
    inactive: bool


class ProductListResponse(BaseModel):
    items: list[ProductOut]
    limit: int
    offset: int
    total: int
