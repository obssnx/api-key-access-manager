from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.service import Scope, Service
from app.schemas.service import ScopeCreate, ServiceCreate


def get_service(db: Session, service_id: str) -> Service:
    service = db.get(Service, service_id)
    if not service:
        raise NotFoundError("Service not found.")
    return service


def get_service_by_slug(db: Session, slug: str) -> Service:
    service = db.scalar(
        select(Service)
        .options(selectinload(Service.scopes))
        .where(Service.slug == slug.lower().strip())
    )
    if not service:
        raise NotFoundError("Service not found.")
    return service


def list_services(db: Session) -> list[Service]:
    return list(db.scalars(select(Service).options(selectinload(Service.scopes)).order_by(Service.slug)))


def create_service(db: Session, payload: ServiceCreate) -> Service:
    exists = db.scalar(select(Service).where(Service.slug == payload.slug))
    if exists:
        raise ConflictError("Service slug already exists.")

    service = Service(slug=payload.slug, name=payload.name, description=payload.description)
    db.add(service)
    db.flush()

    seen_codes: set[str] = set()
    for scope_payload in payload.scopes:
        if scope_payload.code in seen_codes:
            raise ConflictError(f"Duplicate scope in request: {scope_payload.code}")
        seen_codes.add(scope_payload.code)
        db.add(
            Scope(
                service_id=service.id,
                code=scope_payload.code,
                description=scope_payload.description,
            )
        )

    db.flush()
    db.refresh(service)
    return service


def create_scope(db: Session, service_id: str, payload: ScopeCreate) -> Scope:
    service = get_service(db, service_id)
    exists = db.scalar(select(Scope).where(Scope.service_id == service.id, Scope.code == payload.code))
    if exists:
        raise ConflictError("Scope already exists for this service.")

    scope = Scope(service_id=service.id, code=payload.code, description=payload.description)
    db.add(scope)
    db.flush()
    return scope

