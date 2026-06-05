from collections.abc import Callable, Generator
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.enums import UserRole
from app.models.user import User
from app.services.access import ApiKeyPrincipal, verify_api_key_access
from app.services.auth import get_user_by_id


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    db: Session = Depends(get_db),
) -> User:
    if not authorization:
        raise UnauthorizedError()

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise UnauthorizedError("Expected Authorization: Bearer <token>.")

    payload = decode_access_token(token)
    subject = payload.get("sub")
    if not isinstance(subject, str):
        raise UnauthorizedError("Invalid token subject.")

    user = get_user_by_id(db, subject)
    if not user.is_active:
        raise UnauthorizedError("User is inactive.")
    return user


def require_roles(*roles: UserRole) -> Callable:
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise ForbiddenError("Insufficient role.")
        return current_user

    return dependency


def extract_api_key_value(x_api_key: str | None, authorization: str | None) -> str:
    if x_api_key:
        return x_api_key.strip()

    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "apikey" and token:
            return token.strip()

    raise UnauthorizedError("Expected X-API-Key header or Authorization: ApiKey <key>.")


def api_key_guard(service_slug: str, required_scopes: list[str] | None = None) -> Callable:
    def dependency(
        request: Request,
        x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
        authorization: Annotated[str | None, Header(alias="Authorization")] = None,
        db: Session = Depends(get_db),
    ) -> ApiKeyPrincipal:
        plain_key = extract_api_key_value(x_api_key, authorization)
        client_ip = request.client.host if request.client else None
        return verify_api_key_access(
            db=db,
            plain_api_key=plain_key,
            service_slug=service_slug,
            required_scopes=required_scopes or [],
            ip_address=client_ip,
        )

    return dependency

