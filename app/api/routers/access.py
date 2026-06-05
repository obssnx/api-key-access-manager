from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from app.api.dependencies import api_key_guard, extract_api_key_value, get_db
from app.schemas.api_key import AccessCheckRequest, AccessCheckResponse
from app.services.access import ApiKeyPrincipal, verify_api_key_access

router = APIRouter(tags=["access"])


@router.post("/access/check", response_model=AccessCheckResponse)
def check_access(
    payload: AccessCheckRequest,
    request: Request,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    db: Session = Depends(get_db),
):
    plain_key = extract_api_key_value(x_api_key, authorization)
    principal = verify_api_key_access(
        db=db,
        plain_api_key=plain_key,
        service_slug=payload.service_slug,
        required_scopes=payload.required_scopes,
        ip_address=request.client.host if request.client else None,
    )
    return AccessCheckResponse(allowed=True, **principal.__dict__)


@router.get("/demo/billing-reports")
def demo_billing_reports(
    principal: ApiKeyPrincipal = Depends(api_key_guard("billing", ["read:billing"])),
):
    return {
        "service": "billing",
        "message": "Protected billing report data.",
        "api_key_id": principal.api_key_id,
        "owner_id": principal.owner_id,
    }

