from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ApiKeyStatus
from app.schemas.service import ScopeRead


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    service_id: str
    scope_ids: list[str] = Field(min_length=1)
    owner_id: str | None = None
    expires_at: datetime | None = None
    rate_limit_per_minute: int = Field(default=60, ge=1, le=100_000)


class ApiKeyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_id: str
    service_id: str
    name: str
    key_prefix: str
    status: ApiKeyStatus
    rate_limit_per_minute: int
    usage_count: int
    created_at: datetime
    expires_at: datetime | None
    revoked_at: datetime | None
    last_used_at: datetime | None
    scopes: list[ScopeRead] = []


class ApiKeyCreated(BaseModel):
    api_key: ApiKeyRead
    plain_key: str = Field(description="Shown once. Store it securely; it cannot be recovered.")


class ApiKeyRotateResponse(BaseModel):
    old_key_id: str
    new_api_key: ApiKeyRead
    plain_key: str


class AccessCheckRequest(BaseModel):
    service_slug: str = Field(min_length=2, max_length=80)
    required_scopes: list[str] = Field(default_factory=list)


class AccessCheckResponse(BaseModel):
    allowed: bool
    api_key_id: str
    owner_id: str
    service_slug: str
    granted_scopes: list[str]

