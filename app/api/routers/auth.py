from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.config import settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token
from app.models.enums import AuditAction, UserRole
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserRead
from app.services import auth as auth_service
from app.services.audit import record_audit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/bootstrap-admin", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def bootstrap_admin(payload: UserCreate, request: Request, db: Session = Depends(get_db)):
    if auth_service.count_users(db) > 0:
        raise ConflictError("Bootstrap is allowed only when no users exist.")

    user = auth_service.create_user(
        db=db,
        email=str(payload.email),
        full_name=payload.full_name,
        password=payload.password,
        role=UserRole.ADMIN,
    )
    record_audit(
        db,
        action=AuditAction.USER_CREATED,
        actor_user_id=user.id,
        target_type="user",
        target_id=user.id,
        details={"bootstrap": True},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = auth_service.authenticate_user(db, str(payload.email), payload.password)
    if not user:
        raise UnauthorizedError("Invalid email or password.")

    token = create_access_token(subject=user.id, claims={"role": user.role.value})
    record_audit(
        db,
        action=AuditAction.USER_LOGIN,
        actor_user_id=user.id,
        target_type="user",
        target_id=user.id,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return TokenResponse(access_token=token, expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)):
    return current_user

