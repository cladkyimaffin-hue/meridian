"""API справочника единиц измерения (020/021, docs/modules/02-unit.md).

Все эндпоинты требуют сессию и право на форму «Units»
(frm_SecurityCode = 'Units'): select — чтение, insert/update/delete — запись.
Запись — MSSQL_WRITE_USER одной транзакцией (решения 2026-12-23/2026-12-24).
"""
from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.db import connect, connect_write
from app.core.server_state import current_settings
from app.deps import get_current_usr_id
from app.repositories.products_repo import ProductSaveConflict
from app.repositories.units_repo import (
    count_unit_search,
    create_unit as create_unit_row,
    delete_unit as delete_unit_row,
    get_unit,
    get_user_domain,
    list_unit_dictionaries,
    list_unit_search,
    save_unit as save_unit_row,
)
from app.schemas.units import (
    UnitDetailResponse,
    UnitDictionaries,
    UnitSaveRequest,
    UnitSearchResponse,
)
from app.services.rights_service import has_form_right

router = APIRouter(tags=["units"])

logger = logging.getLogger(__name__)


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    return text or None


def get_unit_conn(usr_id: int = Depends(get_current_usr_id)) -> Iterator[object]:
    """Соединение с LV_MERIDIAN после проверки права чтения формы «Units»."""
    try:
        conn = connect(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Units", "select"):
            raise HTTPException(
                status_code=403, detail="нет прав на чтение единиц измерения"
            )
    except BaseException:
        conn.close()
        raise
    try:
        yield conn
    finally:
        conn.close()


@router.get("/units", response_model=UnitSearchResponse)
def get_units(
    q: str | None = Query(None, max_length=100),
    code: str | None = Query(None, max_length=50),
    description: str | None = Query(None, max_length=100),
    type_id: int | None = Query(None, ge=1),
    dimension_id: int | None = Query(None, ge=1),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    sort: Literal[
        "code",
        "description",
        "short_description",
        "type",
        "dimension",
        "conversion",
        "conv_exponent",
        "rounding",
        "is_base",
        "unt_id",
    ]
    | None = Query(None, description="Колонка сортировки таблицы результатов"),
    direction: Literal["asc", "desc"] = Query("asc"),
    conn=Depends(get_unit_conn),
) -> UnitSearchResponse:
    """Окно «Единица - Поиск» (020)."""
    query = _clean(q)
    code_query = _clean(code)
    description_query = _clean(description)
    total = count_unit_search(
        conn, query, code_query, description_query, type_id, dimension_id
    )
    items = list_unit_search(
        conn,
        limit=limit,
        offset=offset,
        q=query,
        code=code_query,
        description=description_query,
        type_id=type_id,
        dimension_id=dimension_id,
        sort=sort,
        direction=direction,
    )
    return UnitSearchResponse(items=items, limit=limit, offset=offset, total=total)


@router.get("/units/dictionaries", response_model=UnitDictionaries)
def get_unit_dictionaries(conn=Depends(get_unit_conn)) -> UnitDictionaries:
    return UnitDictionaries(**list_unit_dictionaries(conn))


@router.get("/units/{unit_id}", response_model=UnitDetailResponse)
def get_unit_card(unit_id: int, conn=Depends(get_unit_conn)) -> UnitDetailResponse:
    """Карточка «Единица - Управление» (021)."""
    if unit_id < 1:
        raise HTTPException(status_code=422, detail="Некорректный идентификатор единицы")
    data = get_unit(conn, unit_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Единица не найдена")
    return UnitDetailResponse(**data)


@router.post("/units", status_code=201, response_model=UnitDetailResponse)
def create_unit(
    payload: UnitSaveRequest,
    usr_id: int = Depends(get_current_usr_id),
) -> UnitDetailResponse:
    """Создание единицы одной транзакцией; ответ — карточка новой единицы."""
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Units", "insert"):
            raise HTTPException(
                status_code=403, detail="нет права на создание единицы измерения"
            )
        try:
            domain_id = get_user_domain(conn, usr_id)
            new_id = create_unit_row(conn, payload, domain_id)
        except ProductSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception("Не удалось создать единицу измерения")
            raise HTTPException(
                status_code=500, detail="Не удалось создать единицу измерения"
            )
        data = get_unit(conn, new_id)
    finally:
        conn.close()
    return UnitDetailResponse(**data)


@router.put("/units/{unit_id}", response_model=UnitDetailResponse)
def save_unit(
    unit_id: int,
    payload: UnitSaveRequest,
    usr_id: int = Depends(get_current_usr_id),
) -> UnitDetailResponse:
    """Сохранение карточки «Единица - Управление» одной транзакцией."""
    if unit_id < 1:
        raise HTTPException(status_code=422, detail="Некорректный идентификатор единицы")
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Units", "update"):
            raise HTTPException(
                status_code=403, detail="нет права на изменение единицы измерения"
            )
        try:
            saved = save_unit_row(conn, unit_id, payload)
        except ProductSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception("Не удалось сохранить единицу unt_ID=%s", unit_id)
            raise HTTPException(
                status_code=500, detail="Не удалось сохранить единицу измерения"
            )
        if not saved:
            raise HTTPException(status_code=404, detail="Единица не найдена")
        data = get_unit(conn, unit_id)
    finally:
        conn.close()
    return UnitDetailResponse(**data)


@router.delete("/units/{unit_id}", status_code=204)
def delete_unit(
    unit_id: int,
    usr_id: int = Depends(get_current_usr_id),
) -> None:
    """Удаление единицы; единица в использовании — 409."""
    if unit_id < 1:
        raise HTTPException(status_code=422, detail="Некорректный идентификатор единицы")
    try:
        conn = connect_write(current_settings())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")
    try:
        if not has_form_right(conn, usr_id, "Units", "delete"):
            raise HTTPException(
                status_code=403, detail="нет права на удаление единицы измерения"
            )
        try:
            deleted = delete_unit_row(conn, unit_id)
        except ProductSaveConflict as err:
            raise HTTPException(status_code=409, detail=str(err))
        except Exception:
            logger.exception("Не удалось удалить единицу unt_ID=%s", unit_id)
            raise HTTPException(
                status_code=500, detail="Не удалось удалить единицу измерения"
            )
        if not deleted:
            raise HTTPException(status_code=404, detail="Единица не найдена")
    finally:
        conn.close()