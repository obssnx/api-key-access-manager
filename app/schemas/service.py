from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ScopeCreate(BaseModel):
    code: str = Field(min_length=1, max_length=120, pattern=r"^[a-z0-9:*._-]+$")
    description: str | None = None

    @field_validator("code", mode="before")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.lower().strip()


class ScopeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    service_id: str
    code: str
    description: str | None
    is_active: bool
    created_at: datetime


class ServiceCreate(BaseModel):
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9-]+$")
    name: str = Field(min_length=2, max_length=160)
    description: str | None = None
    scopes: list[ScopeCreate] = Field(default_factory=list)

    @field_validator("slug", mode="before")
    @classmethod
    def normalize_slug(cls, value: str) -> str:
        return value.lower().strip()


class ServiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    description: str | None
    is_active: bool
    created_at: datetime
    scopes: list[ScopeRead] = []

