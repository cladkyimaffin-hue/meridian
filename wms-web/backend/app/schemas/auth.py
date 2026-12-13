"""Pydantic-схемы для входа. Без пароля в ответе ни в каком виде."""
from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    login: str = Field(min_length=1, max_length=20)
    password: str = Field(min_length=1)


class LoginResponse(BaseModel):
    usr_id: int
    usr_login: str
