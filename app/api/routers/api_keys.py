from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.exceptions import ForbiddenError
from app.models.enums import AuditAction, UserRole
from app.models.user import User
from app.schemas.api_key import ApiKeyCreate, ApiKeyCreated, ApiKeyRead, ApiKeyRotateResponse
from app.services import api_keys as api_key_service
from app.services.audit import record_audit

router = APIRouter(prefix="/api-keys", tags=["api-keys"])


def _is_admin(user: User) -> bool:
    return user.role == UserRole.ADMIN


@router.post("", response_model=ApiKeyCreated, status_code=status.HTTP_201_CREATED)
def create_api_key(
    payload: ApiKeyCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in {UserRole.ADMIN, UserRole.DEVELOPER}:
        raise ForbiddenError("Only admins and developers can create API keys.")

    owner_id = payload.owner_id or current_user.id
    if owner_id != current_user.id and not _is_admin(current_user):
        raise ForbiddenError("Only admins can create keys for other users.")

    api_key, plain_key = api_key_service.create_api_key(
        db=db,
        owner_id=owner_id,
        service_id=payload.service_id,
        name=payload.name,
        scope_ids=payload.scope_ids,
        expires_at=payload.expires_at,
        rate_limit_per_minute=payload.rate_limit_per_minute,
    )
    record_audit(
        db,
        action=AuditAction.API_KEY_CREATED,
        actor_user_id=current_user.id,
        target_type="api_key",
        target_id=api_key.id,
        details={"key_prefix": api_key.key_prefix, "service_id": api_key.service_id, "owner_id": api_key.owner_id},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(api_key)
    return ApiKeyCreated(api_key=api_key, plain_key=plain_key)


@router.get("", response_model=list[ApiKeyRead])
def list_api_keys(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role in {UserRole.ADMIN, UserRole.AUDITOR}:
        return api_key_service.list_api_keys(db)
    return api_key_service.list_api_keys(db, owner_id=current_user.id)


@router.post("/{api_key_id}/revoke", response_model=ApiKeyRead)
def revoke_api_key(
    api_key_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    api_key = api_key_service.revoke_api_key(
        db=db,
        api_key_id=api_key_id,
        actor_user_id=current_user.id,
        actor_is_admin=_is_admin(current_user),
    )
    record_audit(
        db,
        action=AuditAction.API_KEY_REVOKED,
        actor_user_id=current_user.id,
        target_type="api_key",
        target_id=api_key.id,
        details={"key_prefix": api_key.key_prefix},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(api_key)
    return api_key


@router.post("/{api_key_id}/rotate", response_model=ApiKeyRotateResponse)
def rotate_api_key(
    api_key_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    old_key, new_key, plain_key = api_key_service.rotate_api_key(
        db=db,
        api_key_id=api_key_id,
        actor_user_id=current_user.id,
        actor_is_admin=_is_admin(current_user),
    )
    record_audit(
        db,
        action=AuditAction.API_KEY_ROTATED,
        actor_user_id=current_user.id,
        target_type="api_key",
        target_id=old_key.id,
        details={"old_prefix": old_key.key_prefix, "new_prefix": new_key.key_prefix},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(new_key)
    return ApiKeyRotateResponse(old_key_id=old_key.id, new_api_key=new_key, plain_key=plain_key)

