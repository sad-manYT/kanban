"""Схемы (Pydantic): проверка входных данных и формат ответов API."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserCreate(BaseModel):
    login: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def password_bytes(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:  # ограничение алгоритма bcrypt
            raise ValueError("Пароль слишком длинный (максимум 72 байта)")
        return v


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    login: str


class LoginIn(BaseModel):
    login: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class BoardCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=2000)


class BoardOut(BaseModel):
    id: int
    title: str
    description: str
    owner_login: str
    role: Literal["owner", "write", "read"]


class BoardList(BaseModel):
    owned: list[BoardOut]
    shared: list[BoardOut]


class CardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    column_id: int
    title: str
    description: str
    position: int


class ColumnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    board_id: int
    title: str
    position: int
    cards: list[CardOut] = []


class BoardDetail(BoardOut):
    columns: list[ColumnOut]


class ColumnCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)


class CardCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)


class CardUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)


class CardMove(BaseModel):
    column_id: int
    position: int = Field(ge=0)


class PermissionCreate(BaseModel):
    login: str
    access_level: Literal["read", "write"]


class PermissionOut(BaseModel):
    user_id: int
    login: str
    access_level: Literal["read", "write"]


class AuditOut(BaseModel):
    id: int
    login: str | None
    board_id: int | None
    action: str
    details: str
    created_at: datetime
