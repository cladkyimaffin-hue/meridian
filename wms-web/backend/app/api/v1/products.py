"""API экрана «Товар - Поиск»: список товаров, справочники, поставщики.

Чтение — LV_MERIDIAN (constructor_ro); сохранение карточки «Товар - Управление»
пишет в LV_MERIDIAN отдельной учётной записью, одной транзакцией (решение
2026-12-23, docs/DECISIONS.md). Все эндпоинты требуют сессию
(get_current_usr_id) и право на чтение формы «Товар» (has_form_right,
frm_SecurityCode = 'Product', действие select): без сессии — 401, без права —
403. Фильтры соответствуют вкладкам «Общие сведения», «Дополнительно»,
«Атрибуты» и «Атрибуты хранения» (docs/modules/00-shell-login.md).
"""
from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pydantic import BaseModel, ValidationError

from app.core.db import connect, connect_write
from app.core.server_state import current_settings
from app.deps import get_current_usr_id
from app.repositories.products_repo import (
    AttributeFilter as AttributeRow,
    DepositorSaveConflict,
    ProductFilters,
    ProductSaveConflict,
    StockAttributeFilter as StockAttributeRow,
    count_depositors,
    count_products,
    count_suppliers,
    count_units,
    create_depositor,
    get_depositor_detail,
    create_product as create_product_row,
    create_product_unit as create_product_unit_row,
    delete_depositor,
    delete_product as delete_product_row,
    delete_product_unit as delete_product_unit_row,
    get_product_detail,
    get_product_unit,
    list_depositors,
    list_dictionaries,
    list_products,
    list_supplier_attribute_codes,
    list_supplier_attribute_options,
    list_supplier_attributes,
    list_suppliers,
    list_units,
    save_depositor,
    save_product as save_product_row,
    save_product_unit as save_product_unit_row,
)
from app.schemas.products import (
    AttributeFilter,
    DepositorCreateRequest,
    DepositorDetail,
    DepositorListResponse,
    DepositorSaveRequest,
    ProductCreateRequest,
    ProductDetailResponse,
    ProductDictionaries,
    ProductListResponse,
    ProductSaveRequest,
    ProductUnitDetailResponse,
    ProductUnitSaveRequest,
    StockAttributeFilter,
    SupplierAttributeCodeOut,
    SupplierAttributeOptionOut,
    SupplierAttributeOut,
    SupplierListResponse,
    UnitListResponse,
)
from app.services.rights_service import has_form_right

router = APIRouter(tags=["products"])

logger = logging.getLogger(__name__)

_MAX_FILTER_ROWS = 50


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    return text or None


def parse_filter_rows(
    raw: str | None, schema: type[BaseModel], *, max_rows: int = _MAX_FILTER_ROWS
) -> list[BaseModel]:
    """Разбирает JSON-массив строк фильтра (вкладки «Атрибуты»)."""
    if raw is None or not raw.strip():
        return []
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        raise HTTPException(status_code=422, detail="Некорректный JSON в параметре фильтра")
    if not isinstance(parsed, list):
        raise HTTPException(status_code=422, detail="Параметр фильтра должен быть JSON-массивом")
    if len(parsed) > max_rows:
        raise HTTPException(
            status_code=422, detail=f"Слишком много строк фильтра (не более {max_rows})"
        )
    rows: list[BaseModel] = []
    for item in parsed:
        try:
            rows.append(schema.model_validate(item))
        except ValidationError:
            raise HTTPException(status_code=422, detail="Некорректная строка фильтра")
    return rows


def get_product_conn(usr_id: int = Depends(get_current_usr_id)) -> Iterator[object]:
    """Соединение с LV_MERIDIAN после проверки права чтения формы «Товар»."""
    try:
        conn = connect(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "select"):
            raise HTTPException(status_code=403, detail="нет прав на чтение товаров")
    except BaseException:
        conn.close()
        raise
    try:
        yield conn
    finally:
        conn.close()


@router.get("/products", response_model=ProductListResponse)
def get_products(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    search: str | None = Query(None, max_length=100),
    active: bool | None = Query(
        None, description="true — только активные, false — только неактивные"
    ),
    depositor_id: int | None = Query(None, ge=1),
    supplier_id: int | None = Query(None, ge=1),
    description: str | None = Query(None, max_length=200),
    code: str | None = Query(None, max_length=100),
    short_description: str | None = Query(None, max_length=200),
    secondary_code: str | None = Query(None, max_length=100),
    barcode: str | None = Query(None, max_length=100),
    unit_id: int | None = Query(None, ge=1),
    template_id: int | None = Query(None, ge=1),
    logistic_site_id: int | None = Query(None, ge=1),
    ship_price: float | None = Query(None),
    retention_percent: float | None = Query(None),
    safety_stock_from: float | None = Query(None),
    safety_stock_to: float | None = Query(None),
    track_serial: bool = Query(False),
    item_type_id: int | None = Query(None, ge=1),
    item_inactive: bool = Query(False),
    bond: bool = Query(False),
    keep_kit_inv: bool = Query(False),
    lot_controlled: bool = Query(False),
    not_in_stock: bool = Query(False),
    attributes: str | None = Query(
        None, description='JSON-массив [{"attribute_id":1,"value":"x","include":true}]'
    ),
    stock_attributes: str | None = Query(
        None, description='JSON-массив [{"attribute_id":1,"include":true}]'
    ),
    sort: Literal[
        "primary_code",
        "description",
        "short_description",
        "product_template",
        "item_template",
        "prd_id",
    ]
    | None = Query(None, description="Колонка сортировки таблицы результатов"),
    direction: Literal["asc", "desc"] = Query("asc", description="Направление сортировки"),
    conn=Depends(get_product_conn),
) -> ProductListResponse:
    attr_rows = parse_filter_rows(attributes, AttributeFilter)
    stock_rows = parse_filter_rows(stock_attributes, StockAttributeFilter)
    filters = ProductFilters(
        search=_clean(search),
        active=active,
        depositor_id=depositor_id,
        supplier_id=supplier_id,
        description=_clean(description),
        code=_clean(code),
        short_description=_clean(short_description),
        secondary_code=_clean(secondary_code),
        barcode=_clean(barcode),
        unit_id=unit_id,
        template_id=template_id,
        logistic_site_id=logistic_site_id,
        ship_price=ship_price,
        retention_percent=retention_percent,
        safety_stock_from=safety_stock_from,
        safety_stock_to=safety_stock_to,
        track_serial=track_serial,
        item_type_id=item_type_id,
        item_inactive=item_inactive,
        bond=bond,
        keep_kit_inv=keep_kit_inv,
        lot_controlled=lot_controlled,
        not_in_stock=not_in_stock,
        attributes=tuple(
            AttributeRow(
                attribute_id=row.attribute_id,
                value=row.value.strip(),
                include=row.include,
            )
            for row in attr_rows
        ),
        stock_attributes=tuple(
            StockAttributeRow(attribute_id=row.attribute_id, include=row.include)
            for row in stock_rows
        ),
    )
    total = count_products(conn, filters)
    items = list_products(conn, limit, offset, filters, sort=sort, direction=direction)
    return ProductListResponse(items=items, limit=limit, offset=offset, total=total)


@router.get("/products/dictionaries", response_model=ProductDictionaries)
def get_product_dictionaries(conn=Depends(get_product_conn)) -> ProductDictionaries:
    return ProductDictionaries(**list_dictionaries(conn))


@router.get("/products/suppliers", response_model=SupplierListResponse)
def get_product_suppliers(
    q: str | None = Query(None, max_length=100),
    depositor_id: int | None = Query(None, ge=1),
    code: str | None = Query(None, max_length=50),
    description: str | None = Query(None, max_length=100),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    conn=Depends(get_product_conn),
) -> SupplierListResponse:
    query = _clean(q)
    code_query = _clean(code)
    description_query = _clean(description)
    total = count_suppliers(conn, query, depositor_id, code_query, description_query)
    items = list_suppliers(
        conn,
        limit=limit,
        q=query,
        depositor_id=depositor_id,
        offset=offset,
        code=code_query,
        description=description_query,
    )
    return SupplierListResponse(items=items, limit=limit, offset=offset, total=total)


@router.get(
    "/products/suppliers/{supplier_id}/attributes",
    response_model=list[SupplierAttributeOut],
)
def get_product_supplier_attributes(
    supplier_id: int = Path(ge=1),
    conn=Depends(get_product_conn),
) -> list[SupplierAttributeOut]:
    """Вкладка «Атрибуты» окна «Поставщики - Поиск» (только чтение):
    строки значений атрибутов выбранного поставщика."""
    return list_supplier_attributes(conn, supplier_id)


@router.get(
    "/products/supplier-attribute-options",
    response_model=list[SupplierAttributeOptionOut],
)
def get_product_supplier_attribute_options(
    conn=Depends(get_product_conn),
) -> list[SupplierAttributeOptionOut]:
    """Словарь атрибутов поставщика для списка «Название атрибута»
    вкладки «Атрибуты» окна «Поставщики - Поиск»."""
    return list_supplier_attribute_options(conn)


@router.get(
    "/products/supplier-attribute-codes",
    response_model=list[SupplierAttributeCodeOut],
)
def get_product_supplier_attribute_codes(
    attribute_id: int = Query(ge=1),
    conn=Depends(get_product_conn),
) -> list[SupplierAttributeCodeOut]:
    """Список «Код» выбранного атрибута поставщика для колонки «Код»
    вкладки «Атрибуты» окна «Поставщики - Поиск» (только чтение)."""
    return list_supplier_attribute_codes(conn, attribute_id)


@router.get("/products/depositors", response_model=DepositorListResponse)
def get_product_depositors(
    q: str | None = Query(None, max_length=100),
    code: str | None = Query(None, max_length=20),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    conn=Depends(get_product_conn),
) -> DepositorListResponse:
    """Справочник владельцев товара (окно «Владельцы товара - Поиск»)."""
    query = _clean(q)
    code_query = _clean(code)
    total = count_depositors(conn, query, code_query)
    items = list_depositors(conn, limit=limit, offset=offset, q=query, code=code_query)
    return DepositorListResponse(items=items, limit=limit, offset=offset, total=total)


@router.get("/products/depositors/{depositor_id}", response_model=DepositorDetail)
def get_depositor_card(
    depositor_id: int = Path(ge=0),
    conn=Depends(get_product_conn),
) -> DepositorDetail:
    """Карточка «Владельцы товара - Управление» (только чтение)."""
    data = get_depositor_detail(conn, depositor_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Владелец товара не найден")
    return DepositorDetail(**data)


# Сохранение карточки «Владельцы товара - Управление»: LV_Depositor и строки
# размещения LV_DepositorParameterLS, одна транзакция, MSSQL_WRITE_USER.


@router.post("/products/depositors", status_code=201, response_model=DepositorDetail)
def create_depositor_card(
    payload: DepositorCreateRequest,
    usr_id: int = Depends(get_current_usr_id),
) -> DepositorDetail:
    """Создание владельца товара одной транзакцией."""
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "insert"):
            raise HTTPException(status_code=403, detail="нет права на создание владельца товара")
        try:
            new_id = create_depositor(conn, payload)
        except DepositorSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception("Не удалось создать владельца товара")
            raise HTTPException(status_code=500, detail="Не удалось создать владельца товара")
        data = get_depositor_detail(conn, new_id)
    finally:
        conn.close()
    if data is None:
        raise HTTPException(status_code=500, detail="Не удалось прочитать созданную запись")
    return DepositorDetail(**data)


@router.put("/products/depositors/{depositor_id}", response_model=DepositorDetail)
def save_depositor_card(
    payload: DepositorSaveRequest,
    depositor_id: int = Path(ge=1),
    usr_id: int = Depends(get_current_usr_id),
) -> DepositorDetail:
    """Сохранение карточки «Владельцы товара - Управление» одной транзакцией."""
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "update"):
            raise HTTPException(status_code=403, detail="нет права на изменение владельца товара")
        try:
            saved = save_depositor(conn, depositor_id, payload)
        except DepositorSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception(
                "Не удалось сохранить владельца товара dep_ID=%s", depositor_id
            )
            raise HTTPException(status_code=500, detail="Не удалось сохранить владельца товара")
        if not saved:
            raise HTTPException(status_code=404, detail="Владелец товара не найден")
        data = get_depositor_detail(conn, depositor_id)
    finally:
        conn.close()
    if data is None:
        raise HTTPException(status_code=404, detail="Владелец товара не найден")
    return DepositorDetail(**data)


@router.delete("/products/depositors/{depositor_id}", status_code=204)
def delete_depositor_card(
    depositor_id: int = Path(ge=1),
    usr_id: int = Depends(get_current_usr_id),
) -> None:
    """Удаление владельца товара; запись в использовании — 409."""
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "delete"):
            raise HTTPException(status_code=403, detail="нет права на удаление владельца товара")
        try:
            deleted = delete_depositor(conn, depositor_id)
        except DepositorSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception(
                "Не удалось удалить владельца товара dep_ID=%s", depositor_id
            )
            raise HTTPException(status_code=500, detail="Не удалось удалить владельца товара")
        if not deleted:
            raise HTTPException(status_code=404, detail="Владелец товара не найден")
    finally:
        conn.close()


@router.get("/products/units", response_model=UnitListResponse)
def get_product_units(
    q: str | None = Query(None, max_length=100),
    code: str | None = Query(None, max_length=50),
    description: str | None = Query(None, max_length=100),
    type_id: int | None = Query(None, ge=1),
    dimension_id: int | None = Query(None, ge=1),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    conn=Depends(get_product_conn),
) -> UnitListResponse:
    """Справочник единиц измерения (окно «Единица - Поиск»)."""
    query = _clean(q)
    code_query = _clean(code)
    description_query = _clean(description)
    total = count_units(conn, query, code_query, description_query, type_id, dimension_id)
    items = list_units(
        conn,
        limit=limit,
        offset=offset,
        q=query,
        code=code_query,
        description=description_query,
        type_id=type_id,
        dimension_id=dimension_id,
    )
    return UnitListResponse(items=items, limit=limit, offset=offset, total=total)


@router.get("/products/{product_id}", response_model=ProductDetailResponse)
def get_product(product_id: int, conn=Depends(get_product_conn)) -> ProductDetailResponse:
    """Карточка «Товар - Управление» (только чтение)."""
    if product_id < 1:
        raise HTTPException(status_code=422, detail="Некорректный идентификатор товара")
    data = get_product_detail(conn, product_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Товар не найден")
    return ProductDetailResponse(**data)


# --- Запись карточки ---
#
# 2026-12-23 администратор разрешил прямую запись в тестовую LV_MERIDIAN.
# Карточка сохраняется одной транзакцией учётной записью MSSQL_WRITE_USER.
# 2026-12-24 администратор выбрал расширение прав на таблицы единиц измерения
# (LV_ItemUnit, LV_ItemUnitConversion, LV_ItemPackType, LV_ItemPackTypeHierarchy,
# LV_ItemUnitPacking) и реализацию создания/удаления товара (docs/DECISIONS.md).


@router.post("/products", status_code=201, response_model=ProductDetailResponse)
def create_product(
    payload: ProductCreateRequest,
    usr_id: int = Depends(get_current_usr_id),
) -> ProductDetailResponse:
    """Создание товара одной транзакцией; ответ — карточка нового товара."""
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "insert"):
            raise HTTPException(status_code=403, detail="нет права на создание товара")
        try:
            new_id = create_product_row(conn, payload)
        except ProductSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception("Не удалось создать товар")
            raise HTTPException(status_code=500, detail="Не удалось создать товар")
        data = get_product_detail(conn, new_id)
    finally:
        conn.close()
    return ProductDetailResponse(**data)


@router.put("/products/{product_id}", response_model=ProductDetailResponse)
def save_product(
    product_id: int,
    payload: ProductSaveRequest,
    usr_id: int = Depends(get_current_usr_id),
) -> ProductDetailResponse:
    """Сохранение карточки «Товар - Управление» одной транзакцией."""
    if product_id < 1:
        raise HTTPException(status_code=422, detail="Некорректный идентификатор товара")
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "update"):
            raise HTTPException(status_code=403, detail="нет права на изменение товара")
        try:
            saved = save_product_row(conn, product_id, payload)
        except ProductSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except HTTPException:
            raise
        except Exception:
            logger.exception("Не удалось сохранить товар prd_ID=%s", product_id)
            raise HTTPException(status_code=500, detail="Не удалось сохранить карточку товара")
        if not saved:
            raise HTTPException(status_code=404, detail="Товар не найден")
        data = get_product_detail(conn, product_id)
    finally:
        conn.close()
    return ProductDetailResponse(**data)


@router.delete("/products/{product_id}", status_code=204)
def delete_product(
    product_id: int,
    usr_id: int = Depends(get_current_usr_id),
) -> None:
    """Удаление товара одной транзакцией; товар в использовании — 409."""
    if product_id < 1:
        raise HTTPException(status_code=422, detail="Некорректный идентификатор товара")
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "delete"):
            raise HTTPException(status_code=403, detail="нет права на удаление товара")
        try:
            deleted = delete_product_row(conn, product_id)
        except ProductSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception("Не удалось удалить товар prd_ID=%s", product_id)
            raise HTTPException(status_code=500, detail="Не удалось удалить товар")
        if not deleted:
            raise HTTPException(status_code=404, detail="Товар не найден")
    finally:
        conn.close()


# --- «Единицы измерения - Управление» (013): единицы товара ---


@router.get(
    "/products/{product_id}/units/{unit_id}", response_model=ProductUnitDetailResponse
)
def get_product_unit_card(
    product_id: int,
    unit_id: int,
    conn=Depends(get_product_conn),
) -> ProductUnitDetailResponse:
    """Карточка единицы товара (три вкладки формы 013)."""
    if product_id < 1 or unit_id < 1:
        raise HTTPException(status_code=422, detail="Некорректный идентификатор")
    data = get_product_unit(conn, product_id, unit_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Единица товара не найдена")
    return ProductUnitDetailResponse(**data)


@router.post(
    "/products/{product_id}/units",
    status_code=201,
    response_model=ProductUnitDetailResponse,
)
def create_product_unit(
    product_id: int,
    payload: ProductUnitSaveRequest,
    usr_id: int = Depends(get_current_usr_id),
) -> ProductUnitDetailResponse:
    """Создание единицы товара одной транзакцией (LV_ItemUnit + тип упаковки
    + иерархия)."""
    if product_id < 1:
        raise HTTPException(status_code=422, detail="Некорректный идентификатор товара")
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "insert"):
            raise HTTPException(status_code=403, detail="нет права на создание единицы товара")
        try:
            new_id = create_product_unit_row(conn, product_id, payload)
        except ProductSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception("Не удалось создать единицу товара prd_ID=%s", product_id)
            raise HTTPException(status_code=500, detail="Не удалось создать единицу товара")
        if new_id is None:
            raise HTTPException(status_code=404, detail="Товар не найден")
        data = get_product_unit(conn, product_id, new_id)
    finally:
        conn.close()
    return ProductUnitDetailResponse(**data)


@router.put(
    "/products/{product_id}/units/{unit_id}", response_model=ProductUnitDetailResponse
)
def save_product_unit(
    product_id: int,
    unit_id: int,
    payload: ProductUnitSaveRequest,
    usr_id: int = Depends(get_current_usr_id),
) -> ProductUnitDetailResponse:
    """Сохранение единицы товара одной транзакцией."""
    if product_id < 1 or unit_id < 1:
        raise HTTPException(status_code=422, detail="Некорректный идентификатор")
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "update"):
            raise HTTPException(
                status_code=403, detail="нет права на изменение единицы товара"
            )
        try:
            saved = save_product_unit_row(conn, product_id, unit_id, payload)
        except ProductSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception(
                "Не удалось сохранить единицу товара itu_ID=%s", unit_id
            )
            raise HTTPException(status_code=500, detail="Не удалось сохранить единицу товара")
        if not saved:
            raise HTTPException(status_code=404, detail="Единица товара не найдена")
        data = get_product_unit(conn, product_id, unit_id)
    finally:
        conn.close()
    return ProductUnitDetailResponse(**data)


@router.delete("/products/{product_id}/units/{unit_id}", status_code=204)
def delete_product_unit(
    product_id: int,
    unit_id: int,
    usr_id: int = Depends(get_current_usr_id),
) -> None:
    """Удаление единицы товара; единица в использовании — 409."""
    if product_id < 1 or unit_id < 1:
        raise HTTPException(status_code=422, detail="Некорректный идентификатор")
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Product", "delete"):
            raise HTTPException(
                status_code=403, detail="нет права на удаление единицы товара"
            )
        try:
            deleted = delete_product_unit_row(conn, product_id, unit_id)
        except ProductSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception("Не удалось удалить единицу товара itu_ID=%s", unit_id)
            raise HTTPException(status_code=500, detail="Не удалось удалить единицу товара")
        if not deleted:
            raise HTTPException(status_code=404, detail="Единица товара не найдена")
    finally:
        conn.close()
