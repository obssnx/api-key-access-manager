from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, require_roles
from app.models.enums import AuditAction, UserRole
from app.models.user import User
from app.schemas.auth import UserCreate, UserRead
from app.services import auth as auth_service
from app.services.audit import record_audit

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    user = auth_service.create_user(
        db=db,
        email=str(payload.email),
        full_name=payload.full_name,
        password=payload.password,
        role=payload.role,
    )
    record_audit(
        db,
        action=AuditAction.USER_CREATED,
        actor_user_id=current_user.id,
        target_type="user",
        target_id=user.id,
        details={"role": user.role.value},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return user


@router.get("", response_model=list[UserRead])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.AUDITOR)),
):
    return list(db.scalars(select(User).order_by(User.email)))

