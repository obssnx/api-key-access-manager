from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db, require_roles
from app.models.enums import AuditAction, UserRole
from app.models.user import User
from app.schemas.service import ScopeCreate, ScopeRead, ServiceCreate, ServiceRead
from app.services.audit import record_audit
from app.services.catalog import create_scope, create_service, list_services

router = APIRouter(prefix="/services", tags=["services"])


@router.get("", response_model=list[ServiceRead])
def get_services(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return list_services(db)


@router.post("", response_model=ServiceRead, status_code=status.HTTP_201_CREATED)
def post_service(
    payload: ServiceCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    service = create_service(db, payload)
    record_audit(
        db,
        action=AuditAction.SERVICE_CREATED,
        actor_user_id=current_user.id,
        target_type="service",
        target_id=service.id,
        details={"slug": service.slug},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(service)
    return service


@router.post("/{service_id}/scopes", response_model=ScopeRead, status_code=status.HTTP_201_CREATED)
def post_scope(
    service_id: str,
    payload: ScopeCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    scope = create_scope(db, service_id, payload)
    record_audit(
        db,
        action=AuditAction.SCOPE_CREATED,
        actor_user_id=current_user.id,
        target_type="scope",
        target_id=scope.id,
        details={"service_id": service_id, "code": scope.code},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(scope)
    return scope

