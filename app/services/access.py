import hmac
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import hash_api_key
from app.models.api_key import ApiKey
from app.models.enums import ApiKeyStatus, AuditAction
from app.services.audit import record_audit
from app.services.rate_limiter import check_rate_limit


@dataclass(frozen=True)
class ApiKeyPrincipal:
    api_key_id: str
    owner_id: str
    service_slug: str
    service_id: str
    granted_scopes: list[str]


def verify_api_key_access(
    db: Session,
    plain_api_key: str,
    service_slug: str,
    required_scopes: list[str] | None = None,
    ip_address: str | None = None,
) -> ApiKeyPrincipal:
    hashed_key = hash_api_key(plain_api_key)
    api_key = db.scalar(
        select(ApiKey)
        .options(selectinload(ApiKey.scopes), selectinload(ApiKey.service))
        .where(ApiKey.hashed_key == hashed_key)
    )

    if not api_key or not hmac.compare_digest(api_key.hashed_key, hashed_key):
        record_audit(
            db,
            action=AuditAction.ACCESS_DENIED,
            target_type="api_key",
            details={"reason": "invalid_api_key", "service_slug": service_slug},
            ip_address=ip_address,
        )
        db.commit()
        raise UnauthorizedError("Invalid API key.")

    now = datetime.now(timezone.utc)
    if api_key.status != ApiKeyStatus.ACTIVE:
        record_audit(
            db,
            action=AuditAction.ACCESS_DENIED,
            actor_user_id=api_key.owner_id,
            target_type="api_key",
            target_id=api_key.id,
            details={"reason": f"key_{api_key.status}", "service_slug": service_slug},
            ip_address=ip_address,
        )
        db.commit()
        raise UnauthorizedError("API key is not active.")

    if api_key.expires_at and api_key.expires_at <= now:
        api_key.status = ApiKeyStatus.EXPIRED
        record_audit(
            db,
            action=AuditAction.ACCESS_DENIED,
            actor_user_id=api_key.owner_id,
            target_type="api_key",
            target_id=api_key.id,
            details={"reason": "expired", "service_slug": service_slug},
            ip_address=ip_address,
        )
        db.commit()
        raise UnauthorizedError("API key expired.")

    if not api_key.service or not api_key.service.is_active or api_key.service.slug != service_slug:
        record_audit(
            db,
            action=AuditAction.ACCESS_DENIED,
            actor_user_id=api_key.owner_id,
            target_type="api_key",
            target_id=api_key.id,
            details={"reason": "service_mismatch", "service_slug": service_slug},
            ip_address=ip_address,
        )
        db.commit()
        raise ForbiddenError("API key is not allowed for this service.")

    granted_scopes = {scope.code for scope in api_key.scopes if scope.is_active}
    required = set(required_scopes or [])
    if "*" not in granted_scopes and not required.issubset(granted_scopes):
        missing = sorted(required - granted_scopes)
        record_audit(
            db,
            action=AuditAction.ACCESS_DENIED,
            actor_user_id=api_key.owner_id,
            target_type="api_key",
            target_id=api_key.id,
            details={"reason": "missing_scopes", "missing_scopes": missing, "service_slug": service_slug},
            ip_address=ip_address,
        )
        db.commit()
        raise ForbiddenError("API key is missing required scopes.")

    check_rate_limit(db, api_key, now=now)
    api_key.last_used_at = now
    api_key.usage_count += 1
    record_audit(
        db,
        action=AuditAction.API_KEY_USED,
        actor_user_id=api_key.owner_id,
        target_type="api_key",
        target_id=api_key.id,
        details={"service_slug": service_slug, "required_scopes": sorted(required)},
        ip_address=ip_address,
    )
    db.commit()

    return ApiKeyPrincipal(
        api_key_id=api_key.id,
        owner_id=api_key.owner_id,
        service_id=api_key.service_id,
        service_slug=api_key.service.slug,
        granted_scopes=sorted(granted_scopes),
    )

