from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.models.enums import AuditAction


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor_user_id: str | None
    action: AuditAction
    target_type: str | None
    target_id: str | None
    ip_address: str | None
    details: dict[str, Any] | None
    created_at: datetime

