"""Точка входа: uvicorn app.main:create_app --factory."""
from __future__ import annotations

from fastapi import FastAPI

from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.products import router as products_router
from app.api.v1.rights import router as rights_router
from app.api.v1.server import router as server_router
from app.api.v1.units import router as units_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="wms-web",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.include_router(health_router, prefix="/api")
    app.include_router(auth_router, prefix="/api")
    app.include_router(rights_router, prefix="/api")
    app.include_router(products_router, prefix="/api")
    app.include_router(units_router, prefix="/api")
    app.include_router(server_router, prefix="/api")
    return app
