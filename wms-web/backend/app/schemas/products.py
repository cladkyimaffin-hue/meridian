"""Pydantic-схемы экрана «Товар - Поиск»: список товаров, фильтры, справочники."""
from __future__ import annotations

from typing import Annotated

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
    # Родитель значения: атрибут и код значения-родителя. У «Размера»
    # родитель — значение «Типа размера» (LV_ProductAttributeList.pal_ParentListID).
    parent_attribute_id: int | None = None
    parent_value: str | None = None


class ProductAttributeDictionary(BaseModel):
    id: int
    label: str
    options: list[AttributeListOption]


class LogisticSiteOption(DictionaryOption):
    default_lu_id: int | None = None


class LogisticUnitOption(DictionaryOption):
    site_id: int | None = None


class ProductDictionaries(BaseModel):
    depositors: list[DictionaryOption]
    logistic_sites: list[LogisticSiteOption]
    units: list[DictionaryOption]
    templates: list[DictionaryOption]
    item_types: list[DictionaryOption]
    product_attributes: list[ProductAttributeDictionary]
    stock_attributes: list[DictionaryOption]
    reserve_reasons: list[DictionaryOption]
    storage_systems: list[DictionaryOption]
    logistic_units: list[LogisticUnitOption]
    barcode_types: list[DictionaryOption]
    unit_types: list[DictionaryOption]
    dimensions: list[DictionaryOption]
    unit_use_levels: list[DictionaryOption]
    geometries: list[DictionaryOption]
    length_units: list[DictionaryOption]
    volume_units: list[DictionaryOption]
    weight_units: list[DictionaryOption]
    transaction_types: list[DictionaryOption]


class SupplierOut(BaseModel):
    id: int
    code: str | None
    name: str | None
    address: str | None = None
    area: str | None = None
    city: str | None = None


class SupplierListResponse(BaseModel):
    items: list[SupplierOut]
    limit: int
    offset: int
    total: int


class SupplierAttributeOut(BaseModel):
    """Строка значений на вкладке «Атрибуты» окна «Поставщики - Поиск»
    (LV_SupplierAttributesValues)."""

    id: int
    attribute_id: int
    code: str | None
    name: str | None
    value: str | None = None


class SupplierAttributeOptionOut(BaseModel):
    """Элемент списка «Название атрибута» (словарь LV_SupplierAttributes)."""

    id: int
    code: str | None
    name: str | None


class SupplierAttributeCodeOut(BaseModel):
    """Элемент списка «Код» атрибута поставщика
    (LV_SupplierAttributeList + LV_AttributeListValue, язык 4)."""

    id: int
    code: str | None
    value: str | None


class DepositorOut(BaseModel):
    """Строка окна «Владельцы товара - Поиск»."""

    id: int
    code: str | None
    name: str | None
    address: str | None = None
    area: str | None = None
    city: str | None = None


class DepositorListResponse(BaseModel):
    items: list[DepositorOut]
    limit: int
    offset: int
    total: int


class DepositorLocationRow(BaseModel):
    """Строка таблицы размещения карточки владельца (LV_DepositorParameterLS)."""

    id: int
    logistic_site_id: int | None
    logistic_site: str | None
    receipt_location_id: int | None
    receipt_location: str | None
    return_location_id: int | None
    return_location: str | None
    picking_location_id: int | None
    picking_location: str | None
    putaway_scenario_id: int | None
    putaway_scenario: str | None
    leave_picking_priority: bool


class DepositorStockAttributeRow(BaseModel):
    """Строка вкладки «Атрибуты хранения» (LV_DepositorStockAttribute)."""

    id: int
    attribute_id: int | None
    label: str | None


class DepositorOrderAttributeRow(BaseModel):
    """Строка вкладки «Атрибуты расходного заказа»
    (LV_DepositorOrderAttribute)."""

    id: int
    attribute_id: int | None
    label: str | None
    required: bool
    use_default_value: bool


class DepositorDetail(BaseModel):
    """Карточка «Владельцы товара - Управление»."""

    id: int
    code: str | None
    company_id: int | None
    company: str | None
    order_type_id: int | None
    order_type: str | None
    memo: str | None
    validation: str | None
    flags: dict[str, bool]
    companies: list[DictionaryOption]
    order_types: list[DictionaryOption]
    location_rows: list[DepositorLocationRow]
    stock_attribute_rows: list[DepositorStockAttributeRow]
    stock_attributes: list[DictionaryOption]
    order_attribute_rows: list[DepositorOrderAttributeRow]
    logistic_sites: list[DictionaryOption]
    receipt_locations: list[DictionaryOption]
    return_locations: list[DictionaryOption]
    picking_locations: list[DictionaryOption]
    putaway_scenarios: list[DictionaryOption]


class DepositorSaveLocationRow(BaseModel):
    """Строка таблицы размещения при сохранении (LV_DepositorParameterLS).

    id <= 0 или None — новая строка.
    """

    id: int | None = None
    logistic_site_id: int | None = Field(default=None, ge=1)
    receipt_location_id: int | None = Field(default=None, ge=1)
    return_location_id: int | None = Field(default=None, ge=1)
    picking_location_id: int | None = Field(default=None, ge=1)
    putaway_scenario_id: int | None = Field(default=None, ge=1)
    leave_picking_priority: bool = False


class DepositorSaveStockAttributeRow(BaseModel):
    """Строка вкладки «Атрибуты хранения» при сохранении; id <= 0 — новая."""

    id: int | None = None
    attribute_id: int | None = Field(default=None, ge=1)


class DepositorSaveOrderAttributeRow(BaseModel):
    """Строка вкладки «Атрибуты расходного заказа» при сохранении."""

    id: int | None = None
    attribute_id: int | None = Field(default=None, ge=1)
    required: bool = False
    use_default_value: bool = False


class DepositorSaveRequest(BaseModel):
    """Тело сохранения карточки владельца товара.

    Пишутся LV_Depositor, строки LV_DepositorParameterLS,
    LV_DepositorStockAttribute и LV_DepositorOrderAttribute одной транзакцией.
    """

    code: str | None = Field(default=None, max_length=10)
    company_id: int | None = Field(default=None, ge=1)
    order_type_id: int | None = Field(default=None, ge=1)
    memo: str | None = Field(default=None, max_length=255)
    validation: str | None = Field(default=None, max_length=4000)
    flags: dict[str, bool] = Field(default_factory=dict)
    location_rows: list[DepositorSaveLocationRow] = Field(default_factory=list)
    stock_attribute_rows: list[DepositorSaveStockAttributeRow] = Field(
        default_factory=list
    )
    order_attribute_rows: list[DepositorSaveOrderAttributeRow] = Field(
        default_factory=list
    )


class DepositorCreateRequest(DepositorSaveRequest):
    """Создание владельца товара: код обязателен."""

    code: str = Field(min_length=1, max_length=10)


class UnitOut(BaseModel):
    """Строка окна «Единица - Поиск»."""

    id: int
    code: str | None
    description: str | None
    short_description: str | None
    type: str | None
    dimension: str | None
    conversion: float | None
    conv_exponent: int | None
    type_code: int | None
    dimension_code: int | None


class UnitListResponse(BaseModel):
    items: list[UnitOut]
    limit: int
    offset: int
    total: int


# --- Карточка «Товар - Управление» ---


class ProductGeneral(BaseModel):
    prd_id: int
    primary_code: str | None
    secondary_code: str | None
    description: str | None
    short_description: str | None
    inactive: bool
    template_flag: bool
    template_id: int | None
    product_template: str | None
    item_template: str | None
    item_type_id: int | None
    item_type: str | None
    packing_material: bool
    bond: bool
    allow_free_stock_attr: bool
    lot_controlled: bool
    variant_controlled: bool
    var_code_generate: bool
    variant_seq: int | None
    use_whole_unit: bool
    use_ext_inv: bool
    allocate_qc_stock: bool
    keep_kit_inv: bool
    no_account_stock: bool


class ProductExtra(BaseModel):
    keep_pick_tasks_in_su: bool
    put_by_fifo: bool
    try_put_in_picking_sector: bool
    merge_dif_alt_qty: bool
    receipt_reserve_reason_id: int | None
    qty_per_order_label: float | None


class ProductFormula(BaseModel):
    lot_formula: str | None
    lot_seq: int | None
    lot_last_seq_ref_val: str | None


class ProductValidation(BaseModel):
    script: str | None
    use_local: bool


class ProductOwnerRow(BaseModel):
    id: int
    depositor_id: int
    label: str


class ProductLSRow(BaseModel):
    id: int
    logistic_site_id: int | None
    logistic_site: str
    track_serial: bool
    sn_top_pack: bool
    sn_per_sscc: bool
    safety_stock: float | None
    retention_percent: float | None
    ship_price: float | None
    reorder_review_period: int | None
    po_lead_time: int | None
    replenishment_qty: float | None
    replenishment_unit: str | None
    replenishment_unit_id: int | None
    default_lu_id: int | None
    default_lu: str | None


class ProductStoreSysRow(BaseModel):
    """«Приоритет типов ячеек»: LV_ProductStoreSys, приоритет = порядок строк."""

    id: int
    storage_system_id: int | None
    storage_system: str | None
    priority: int | None


class ProductRetainRow(BaseModel):
    """«Значения атрибутов для блокировки товарного запаса»: LV_ProdStockAttrValRetain."""

    id: int
    attribute_id: int | None
    attribute: str | None
    code: str | None
    value: str | None


class ProductUnitRow(BaseModel):
    id: int
    unit_id: int | None = None
    code: str | None
    label: str | None
    use_level: str | None
    is_minimum: bool
    parent_id: int | None = None
    parent_quantity: float | None = None


class ProductAttributeRow(BaseModel):
    id: int
    attribute_id: int | None
    code: str | None
    label: str | None
    value: str | None
    value_label: str | None
    order: int | None
    required_for_storage: bool
    not_for_putting: bool


class ProductStockAttributeRow(BaseModel):
    id: int
    attribute_id: int | None
    code: str | None
    label: str | None
    multiple_values: bool
    unique_per_cu: bool
    use_in_variant: bool
    use_in_lot: bool
    use_in_inv: bool
    use_in_extra_inv: bool
    order_preference: bool
    policy_priority: int | None


class ProductBarcodeRow(BaseModel):
    id: int
    barcode: str | None
    barcode_type_id: int | None
    unit_id: int | None
    unit: str | None
    barcode_type: str | None
    multiplier: int | None
    memo: str | None
    use_in_cont_label: bool


class ProductSupplierRow(BaseModel):
    id: int
    supplier: str
    product_code: str | None
    product_description: str | None


class ProductBondRow(BaseModel):
    id: int
    product_id: int | None
    product: str
    quantity: float | None
    bond_quantity: float | None
    unit: str | None


class ProductSubstituteRow(BaseModel):
    id: int
    product_id: int | None
    product: str
    replaced_qty: float | None
    substitute_qty: float | None
    priority: int | None
    use_attributes: bool


class ProductSaveLSRow(BaseModel):
    """Строка вкладки «Дополнительно» (складской комплекс) при сохранении.

    id=None допустим только при создании: строки комплексов задаёт сервер,
    при создании значения берутся из тела по logistic_site_id.
    """

    id: int | None = Field(default=None, ge=1)
    logistic_site_id: int | None = Field(default=None, ge=1)
    track_serial: bool = False
    sn_top_pack: bool = False
    sn_per_sscc: bool = False
    safety_stock: float | None = None
    retention_percent: float | None = Field(default=None, ge=-999.999, le=999.999)
    ship_price: float | None = None
    reorder_review_period: int | None = None
    po_lead_time: int | None = None
    replenishment_qty: float | None = None
    replenishment_unit_id: int | None = Field(default=None, ge=1)
    default_lu_id: int | None = Field(default=None, ge=1)


class ProductSaveStoreSysRow(BaseModel):
    """Строка «Приоритет типов ячеек»; id <= 0 — новая; priority — колонка «Приоритеты»."""

    id: int | None = None
    storage_system_id: int | None = Field(default=None, ge=1)
    priority: int | None = Field(default=None, ge=0, le=2147483647)


class ProductSaveRetainRow(BaseModel):
    """Строка «Значения атрибутов для блокировки ТЗ»; id <= 0 — новая."""

    id: int | None = None
    attribute_id: int | None = Field(default=None, ge=1)
    code: str | None = Field(default=None, max_length=10)
    value: str | None = Field(default=None, max_length=64)


class ProductSaveAttributeRow(BaseModel):
    """Строка вкладки «Атрибуты» при сохранении; id <= 0 — новая строка."""

    id: int | None = None
    attribute_id: int | None = Field(default=None, ge=1)
    value: str | None = Field(default=None, max_length=256)
    order: int | None = None
    required_for_storage: bool = False
    not_for_putting: bool = False


class ProductSaveStockAttributeRow(BaseModel):
    """Строка вкладки «Атрибуты хранения» при сохранении; id <= 0 — новая."""

    id: int | None = None
    attribute_id: int | None = Field(default=None, ge=1)
    multiple_values: bool = False
    unique_per_cu: bool = False
    use_in_variant: bool = False
    use_in_lot: bool = False
    use_in_inv: bool = False
    use_in_extra_inv: bool = False
    order_preference: bool = False
    policy_priority: int | None = None


class ProductSaveBarcodeRow(BaseModel):
    """Строка вкладки «Штрихкоды» при сохранении; id <= 0 — новая."""

    id: int | None = None
    barcode: str | None = Field(default=None, max_length=40)
    barcode_type_id: int | None = Field(default=None, ge=1)
    unit_id: int | None = Field(default=None, ge=1)
    multiplier: int | None = None
    memo: str | None = Field(default=None, max_length=256)
    use_in_cont_label: bool = False


# iuc_Conversion / iuc_InvConversion — numeric(18,6) (columns.csv, VERIFIED 2026-12-28).
_CONV_18_6 = 999999999999.999999


class ProductUnitConversionRow(BaseModel):
    """Строка «Преобразование единиц» вкладки «Единицы измерения» (012):
    пересчёты LV_ItemUnitConversion единиц товара."""

    id: int
    converted_unit_id: int | None
    converted_unit: str | None
    reference_unit_id: int | None
    reference_unit: str | None
    conversion: float | None
    conv_exponent: int | None


class ProductSaveUnitConversionRow(BaseModel):
    """Строка «Преобразование единиц» при сохранении карточки; id <= 0 — новая."""

    id: int | None = None
    converted_unit_id: int = Field(ge=1)
    reference_unit_id: int = Field(ge=1)
    conversion: float = Field(gt=0, le=_CONV_18_6)
    conv_exponent: int | None = None


class ProductSaveRequest(BaseModel):
    """Тело сохранения карточки товара: только поля со статусом edit из спецификации.

    Сохранение идёт одной транзакцией: LV_Product, LV_ProductLang (язык 4),
    владельцы, складские комплексы, атрибуты, атрибуты хранения, штрихкоды.
    """

    primary_code: str | None = Field(default=None, max_length=40)
    secondary_code: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, max_length=256)
    short_description: str | None = Field(default=None, max_length=50)
    item_type_id: int | None = Field(default=None, ge=1)
    template_flag: bool = False
    inactive: bool = False
    lot_controlled: bool = False
    variant_controlled: bool = False
    var_code_generate: bool = False
    allow_free_stock_attr: bool = False
    no_account_stock: bool = False
    packing_material: bool = False
    keep_kit_inv: bool = False
    allocate_qc_stock: bool = False
    use_ext_inv: bool = False
    use_whole_unit: bool = False
    bond: bool = False
    keep_pick_tasks_in_su: bool = False
    put_by_fifo: bool = False
    try_put_in_picking_sector: bool = False
    merge_dif_alt_qty: bool = False
    receipt_reserve_reason_id: int | None = Field(default=None, ge=1)
    qty_per_order_label: float | None = Field(default=None, ge=0, le=999999999999999.999)
    lot_formula: str | None = Field(default=None, max_length=128)
    lot_last_seq_ref_val: str | None = Field(default=None, max_length=64)
    validation: str | None = Field(default=None, max_length=4000)
    use_local_validation: bool = False
    owners: list[Annotated[int, Field(ge=1)]] = Field(default_factory=list)
    ls_rows: list[ProductSaveLSRow] = Field(default_factory=list)
    store_sys_rows: list[ProductSaveStoreSysRow] = Field(default_factory=list)
    retain_rows: list[ProductSaveRetainRow] = Field(default_factory=list)
    attributes: list[ProductSaveAttributeRow] = Field(default_factory=list)
    stock_attributes: list[ProductSaveStockAttributeRow] = Field(default_factory=list)
    barcodes: list[ProductSaveBarcodeRow] = Field(default_factory=list)
    unit_conversion_rows: list[ProductSaveUnitConversionRow] = Field(default_factory=list)


class ProductCreateRequest(ProductSaveRequest):
    """Создание товара: к полям сохранения добавляется обязательный код товара.

    Строки складских комплексов создаются по одной на каждый COM_LogisticSite;
    значения строк из `ls_rows` (включая подразделение) применяются по
    logistic_site_id, остальные комплексы получают нулевые значения.
    Единицы измерения создаются отдельными запросами /products/{id}/units (013).
    """

    primary_code: str = Field(min_length=1, max_length=40)
    # create-only (011): шаблон задаётся только при создании, в UPDATE не пишется.
    template_id: int | None = Field(default=None, ge=1)
    # Как в оригинальном клиенте и во всех строках базы (VERIFIED 2026-12-25):
    # «Не резервировать на контроль качества» по умолчанию отмечен.
    allocate_qc_stock: bool = True


class ProductDetailResponse(BaseModel):
    general: ProductGeneral
    extra: ProductExtra
    formula: ProductFormula
    validation: ProductValidation
    owners: list[ProductOwnerRow]
    ls_rows: list[ProductLSRow]
    store_sys_rows: list[ProductStoreSysRow]
    retain_rows: list[ProductRetainRow]
    units: list[ProductUnitRow]
    attributes: list[ProductAttributeRow]
    stock_attributes: list[ProductStockAttributeRow]
    barcodes: list[ProductBarcodeRow]
    suppliers: list[ProductSupplierRow]
    bonds: list[ProductBondRow]
    substitutes: list[ProductSubstituteRow]
    unit_conversions: list[ProductUnitConversionRow]


# --- «Единицы измерения - Управление» (013): карточка единицы товара ---

# Границы числовых колонок: itu_Var*Limit / itu_ExceedOrderLimit — numeric(18,3),
# ipt_Length/Width/Height/Volume/DeadWeight/NetWeight — numeric(19,6),
# iph_Quantity — numeric(18,6) (columns.csv, VERIFIED 2026-12-24).
_LIMIT_18_3 = 999999999999999.999
_PACK_19_6 = 9999999999999.999999
_QTY_18_6 = 999999999999.999999


class ProductUnitGeneral(BaseModel):
    itu_id: int
    unit_id: int | None
    unit: str | None
    use_level_id: int | None
    use_level: str | None
    alternate_stock: bool
    is_minimum: bool
    is_ship: bool
    is_order_default: bool
    is_receiving_default: bool
    is_balance: bool
    is_porder_default: bool
    is_min_receiving: bool
    is_input: bool
    record_per_unit: bool
    record_in_trans_type_id: int | None
    record_in_trans_type: str | None


class ProductUnitExtra(BaseModel):
    pick_whole: bool
    pick_from_stock: bool
    qty_not_defaulted: bool
    stock_control: bool
    var_upper_limit: float | None
    var_lower_limit: float | None
    var_percent: bool
    use_as_net_weight: bool
    variable_dead_weight: bool
    exceed_order_limit: float | None


class ProductUnitPackType(BaseModel):
    """Вкладка «Параметры типа упаковки» + поля упаковки вкладки «Общие
    сведения» (LV_ItemPackType, одна строка на единицу товара)."""

    container: bool = False
    sscc_code: int | None = None
    stowage_factor: int | None = None
    length: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    width: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    height: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    length_unit_id: int | None = Field(default=None, ge=1)
    volume: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    volume_unit_id: int | None = Field(default=None, ge=1)
    geometry_id: int | None = Field(default=None, ge=1)
    empty_dimensions: bool = False
    dead_weight: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    net_weight: float | None = Field(default=None, ge=0, le=_PACK_19_6)
    weight_unit_id: int | None = Field(default=None, ge=1)


class ProductUnitHierarchyRow(BaseModel):
    id: int
    child_item_unit_id: int | None
    child: str | None
    quantity: float | None
    layers: int | None


class ProductUnitHierarchySaveRow(BaseModel):
    """Строка «Иерархия типов упаковки»: 1 коробка = quantity единиц товара."""

    child_item_unit_id: int = Field(ge=1)
    quantity: float = Field(gt=0, le=_QTY_18_6)
    layers: int | None = Field(default=None, ge=1)


class ProductUnitDetailResponse(BaseModel):
    general: ProductUnitGeneral
    extra: ProductUnitExtra
    pack_type: ProductUnitPackType
    hierarchy: list[ProductUnitHierarchyRow]


class ProductUnitSaveRequest(BaseModel):
    """Создание/сохранение единицы товара одной транзакцией:
    LV_ItemUnit + LV_ItemPackType + LV_ItemPackTypeHierarchy (013)."""

    unit_id: int = Field(ge=1)
    use_level_id: int = Field(ge=1)
    alternate_stock: bool = False
    is_minimum: bool = False
    is_ship: bool = False
    is_order_default: bool = False
    is_receiving_default: bool = False
    is_balance: bool = False
    is_porder_default: bool = False
    is_min_receiving: bool = False
    is_input: bool = False
    record_per_unit: bool = False
    record_in_trans_type_id: int | None = Field(default=None, ge=1)
    pick_whole: bool = False
    pick_from_stock: bool = False
    qty_not_defaulted: bool = False
    stock_control: bool = False
    var_upper_limit: float | None = Field(default=None, ge=-_LIMIT_18_3, le=_LIMIT_18_3)
    var_lower_limit: float | None = Field(default=None, ge=-_LIMIT_18_3, le=_LIMIT_18_3)
    var_percent: bool = False
    use_as_net_weight: bool = False
    variable_dead_weight: bool = False
    exceed_order_limit: float | None = Field(default=None, ge=-_LIMIT_18_3, le=_LIMIT_18_3)
    pack_type: ProductUnitPackType = Field(default_factory=ProductUnitPackType)
    hierarchy: list[ProductUnitHierarchySaveRow] = Field(default_factory=list)
