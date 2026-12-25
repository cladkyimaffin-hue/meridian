"""Pydantic-схемы для входа. Без пароля в ответе ни в каком виде."""
from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    login: str = Field(min_length=1, max_length=20)
    password: str = Field(min_length=1)
    # Выбраны в форме входа; None — сервер берёт значения из LV_Users.
    language_id: int | None = None
    logistic_site_id: int | None = None


class LoginResponse(BaseModel):
    usr_id: int
    usr_login: str
    language_id: int | None = None
    logistic_site_id: int | None = None


class LoginOption(BaseModel):
    id: int
    name: str
    code: str | None = None


class LoginOptionsResponse(BaseModel):
    """Что показать в списках «Язык» и «Складской комплекс» до входа."""

    languages: list[LoginOption]
    sites: list[LoginOption]
    language_id: int | None = None
    logistic_site_id: int | None = None
