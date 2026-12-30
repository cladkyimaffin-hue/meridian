"""Схемы справочника единиц измерения (020/021, docs/modules/02-unit.md)."""
from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.products import (
    _PACK_19_6,
    _QTY_18_6,
    DictionaryOption,
    ProductAttributeDictionary,
)


class UnitSearchRow(BaseModel):
    """Строка окна «Единица - Поиск» (020)."""

    id: int
    code: str | None
    description: str | None
    short_description: str | None
    type_id: int | None
    type: str | None
    dimension_id: int | None
    dimension: str | None
    conversion: float | None
    conv_exponent: int | None
    rounding: int | None
    is_base: bool


class UnitSearchResponse(BaseModel):
    items: list[UnitSearchRow]
    limit: int
    offset: int
    total: int


class UnitMeasureOption(BaseModel):
    """Единица для списков габаритов: коэффициент к базовой нужен фронтенду
    для пересчёта вычисляемого объёма."""

    id: int
    label: str
    conversion: float | None
    conv_exponent: int | None
    is_base: bool


class UnitDictionaries(BaseModel):
    unit_types: list[DictionaryOption]
    dimensions: list[DictionaryOption]
    base_pack_types: list[DictionaryOption]
    geometries: list[DictionaryOption]
    length_units: list[UnitMeasureOption]
    volume_units: list[UnitMeasureOption]
    weight_units: list[UnitMeasureOption]
    units: list[UnitMeasureOption]
    product_attributes: list[ProductAttributeDictionary]
    bond_products: list[DictionaryOption]


class UnitGeneral(BaseModel):
    """Вкладка «Общие сведения» карточки «Единица - Управление» (021)."""

    unt_id: int
    code: str | None
    description: str | None
    short_description: str | None
    type_id: int | None
    dimension_id: int | None
    conversion: float | None
    conv_exponent: int | None
    rounding: int | None
    is_base: bool
    variable_dead_weight: bool
    is_dimension_base: bool = False
    dimension_base_unit: str | None = None


class UnitConversionRow(BaseModel):
    """Строка таблицы «Преобразование единиц» (LV_UnitConversion):
    1 текущая единица = conversion × 10^conv_exponent базовой единицы."""

    id: int
    reference_unit_id: int | None
    conversion: float | None
    conv_exponent: int | None


class UnitConversionSaveRow(BaseModel):
    reference_unit_id: int = Field(ge=1)
    conversion: float = Field(gt=0, le=_QTY_18_6)
    conv_exponent: int = 0


class UnitPackType(BaseModel):
    """Вкладка «Параметры типа упаковки» (LV_StandardPackType, строка на
    единицу; есть не у всех единиц)."""

    base_pack_type_id: int | None = Field(default=None, ge=1)
    geometry_id: int | None = Field(default=None, ge=1)
    length: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    width: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    height: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    length_unit_id: int | None = Field(default=None, ge=1)
    volume: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    volume_unit_id: int | None = Field(default=None, ge=1)
    dead_weight: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    weight_unit_id: int | None = Field(default=None, ge=1)
    max_weight: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    packing_volume: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    packing_height: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    packing_height_margin: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    weight_deviation: float | None = Field(default=None, ge=0, le=_QTY_18_6)
    wdev_percent: bool = False
    bond_item_id: int | None = Field(default=None, ge=1)
    keep_empty_bond_in_loc: bool = False
    single_attr_per_item: str | None = Field(default=None, max_length=512)
    sscc_code: int | None = None
    empty_dimensions: bool = False
    container: bool = False
    single_content: bool = False
    retain_empty: bool = False
    mixed: bool = False
    packing_pack_type: bool = False
    multiple_billing_packs: bool = False
    transport_container: bool = False
    single_item: bool = False


class UnitAttributeRow(BaseModel):
    """Строка вкладки «Атрибуты» (LV_PackProdAttrValue)."""

    id: int
    attribute_id: int | None
    attribute: str | None
    value: str | None


class UnitAttributeSaveRow(BaseModel):
    attribute_id: int = Field(ge=1)
    value: str = Field(min_length=1, max_length=256)


class UnitDetailResponse(BaseModel):
    general: UnitGeneral
    pack_type: UnitPackType
    attributes: list[UnitAttributeRow]
    conversions: list[UnitConversionRow] = Field(default_factory=list)


class UnitSaveRequest(BaseModel):
    """Создание/сохранение единицы одной транзакцией: LV_Unit + LV_UnitLang
    (язык 4) + опционально LV_StandardPackType + LV_PackProdAttrValue +
    LV_UnitConversion."""

    code: str = Field(min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=64)
    short_description: str | None = Field(default=None, max_length=8)
    type_id: int = Field(ge=1)
    dimension_id: int = Field(ge=1)
    conversion: float | None = Field(default=None, gt=0, le=_QTY_18_6)
    conv_exponent: int | None = None
    rounding: int = Field(default=0, ge=0, le=18)
    is_base: bool = False
    variable_dead_weight: bool = False
    pack_type: UnitPackType = Field(default_factory=UnitPackType)
    attributes: list[UnitAttributeSaveRow] = Field(default_factory=list)
    conversions: list[UnitConversionSaveRow] = Field(default_factory=list)