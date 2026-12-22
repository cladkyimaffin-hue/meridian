"""Проверки живости. /health не трогает базу; /health/db проверяет подключение."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.core.db import connect
from app.core.server_state import current_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/health/db")
def health_db() -> dict:
    try:
        conn = connect(current_settings())
        try:
            row = conn.cursor().execute("SELECT DB_NAME()").fetchone()
        finally:
            conn.close()
    except Exception:
        # детали (адрес сервера, текст ошибки драйвера) пользователю не отдаём
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ok", "database": row[0]}
