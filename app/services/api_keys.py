from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.security import generate_api_key, hash_api_key
from app.models.api_key import ApiKey
from app.models.enums import ApiKeyStatus
from app.models.service import Scope, Service
from app.models.user import User


def _api_key_query():
    return select(ApiKey).options(
        selectinload(ApiKey.scopes),
        selectinload(ApiKey.service),
        selectinload(ApiKey.owner),
    )


def get_api_key(db: Session, api_key_id: str) -> ApiKey:
    api_key = db.scalar(_api_key_query().where(ApiKey.id == api_key_id))
    if not api_key:
        raise NotFoundError("API key not found.")
    return api_key


def list_api_keys(db: Session, owner_id: str | None = None) -> list[ApiKey]:
    stmt = _api_key_query().order_by(ApiKey.created_at.desc())
    if owner_id:
        stmt = stmt.where(ApiKey.owner_id == owner_id)
    return list(db.scalars(stmt))


def create_api_key(
    db: Session,
    owner_id: str,
    service_id: str,
    name: str,
    scope_ids: list[str],
    expires_at: datetime | None,
    rate_limit_per_minute: int,
) -> tuple[ApiKey, str]:
    owner = db.get(User, owner_id)
    if not owner or not owner.is_active:
        raise NotFoundError("Owner user not found or inactive.")

    service = db.get(Service, service_id)
    if not service or not service.is_active:
        raise NotFoundError("Service not found or inactive.")

    scopes = list(db.scalars(select(Scope).where(Scope.id.in_(scope_ids), Scope.service_id == service_id)))
    if len(scopes) != len(set(scope_ids)):
        raise NotFoundError("One or more scopes were not found for this service.")
    if any(not scope.is_active for scope in scopes):
        raise ForbiddenError("One or more requested scopes are inactive.")

    prefix, plain_key = generate_api_key()
    api_key = ApiKey(
        owner_id=owner_id,
        service_id=service_id,
        name=name.strip(),
        key_prefix=prefix,
        hashed_key=hash_api_key(plain_key),
        expires_at=expires_at,
        rate_limit_per_minute=rate_limit_per_minute,
        scopes=scopes,
    )
    db.add(api_key)
    db.flush()
    db.refresh(api_key)
    return api_key, plain_key


def revoke_api_key(db: Session, api_key_id: str, actor_user_id: str, actor_is_admin: bool) -> ApiKey:
    api_key = get_api_key(db, api_key_id)
    if not actor_is_admin and api_key.owner_id != actor_user_id:
        raise ForbiddenError("You can revoke only your own API keys.")

    api_key.status = ApiKeyStatus.REVOKED
    api_key.revoked_at = datetime.now(timezone.utc)
    db.flush()
    return api_key


def rotate_api_key(db: Session, api_key_id: str, actor_user_id: str, actor_is_admin: bool) -> tuple[ApiKey, ApiKey, str]:
    old_key = get_api_key(db, api_key_id)
    if not actor_is_admin and old_key.owner_id != actor_user_id:
        raise ForbiddenError("You can rotate only your own API keys.")

    old_key.status = ApiKeyStatus.REVOKED
    old_key.revoked_at = datetime.now(timezone.utc)
    db.flush()

    new_key, plain_key = create_api_key(
        db=db,
        owner_id=old_key.owner_id,
        service_id=old_key.service_id,
        name=f"{old_key.name} rotated",
        scope_ids=[scope.id for scope in old_key.scopes],
        expires_at=old_key.expires_at,
        rate_limit_per_minute=old_key.rate_limit_per_minute,
    )
    return old_key, new_key, plain_key

