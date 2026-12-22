"""Pydantic-схемы экрана «Товар - Поиск»: список товаров, фильтры, справочники."""
from __future__ import annotations

from pydantic import BaseModel, Field


class ProductOut(BaseModel):
    prd_id: int
    primary_code: str | None
    secondary_code: str | None
    description: str | None
    short_description: str | None
    inactive: bool
    template_flag: bool
    product_template: str | None
    item_template: str | None


class ProductListResponse(BaseModel):
    items: list[ProductOut]
    limit: int
    offset: int
    total: int


class AttributeFilter(BaseModel):
    """Строка вкладки «Атрибуты»: атрибут, значение и критерий включения."""

    attribute_id: int = Field(ge=1)
    value: str = Field(default="", max_length=256)
    include: bool = True


class StockAttributeFilter(BaseModel):
    """Строка вкладки «Атрибуты хранения»: атрибут и критерий включения."""

    attribute_id: int = Field(ge=1)
    include: bool = True


class DictionaryOption(BaseModel):
    id: int
    label: str


class AttributeListOption(BaseModel):
    value: str
    label: str


class ProductAttributeDictionary(BaseModel):
    id: int
    label: str
    options: list[AttributeListOption]


class ProductDictionaries(BaseModel):
    depositors: list[DictionaryOption]
    logistic_sites: list[DictionaryOption]
    units: list[DictionaryOption]
    templates: list[DictionaryOption]
    item_types: list[DictionaryOption]
    product_attributes: list[ProductAttributeDictionary]
    stock_attributes: list[DictionaryOption]


class SupplierOut(BaseModel):
    id: int
    code: str | None
    name: str | None


class SupplierListResponse(BaseModel):
    items: list[SupplierOut]
    total: int
