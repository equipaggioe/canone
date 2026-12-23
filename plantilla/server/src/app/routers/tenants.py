"""The tenants that a superadmin manages: create, rename, disable.

autenticacion.md, «Tenants».
"""

from datetime import datetime
from http import HTTPStatus
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.dependencies import ActingSuperadminDep, ClientDep, SessionDep, SuperadminDep
from app.schemas.page import Page, PageParams, decode_token, encode_token
from app.schemas.tenants import TenantPut, TenantView
from app.services import tenants

router = APIRouter(prefix="/tenants", tags=["tenants"])

# transversal.md: a PUT that creates answers 201, and one repeated, 200.
FOUND: dict[int | str, dict[str, Any]] = {
    HTTPStatus.OK.value: {"model": TenantView, "description": "The tenant, already created"}
}


@router.get("")
async def page(
    session: SessionDep, _: SuperadminDep, params: Annotated[PageParams, Query()]
) -> Page[TenantView]:
    """Page the tenants, oldest first."""
    after = (
        decode_token(params.page_token, {}, tuple[datetime, UUID]) if params.page_token else None
    )
    rows = await tenants.listing(session, params.page_size, after)
    full = len(rows) == params.page_size
    next_token = encode_token((rows[-1].created_at, rows[-1].id), {}) if full else ""
    return Page(items=[TenantView.model_validate(row) for row in rows], next_page_token=next_token)


@router.put("/{tenant_id}", status_code=HTTPStatus.CREATED, responses=FOUND)
async def put(
    tenant_id: UUID,
    response: Response,
    session: SessionDep,
    principal: ActingSuperadminDep,
    body: TenantPut,
    caller: ClientDep,
) -> TenantView:
    """Create a tenant by the ID the client made, or rename it."""
    row, new = await tenants.put(session, principal, tenant_id, body.name, caller)
    if not new:
        response.status_code = HTTPStatus.OK
    return TenantView.model_validate(row)


@router.post("/{tenant_id}/disable", status_code=HTTPStatus.NO_CONTENT)
async def disable(
    tenant_id: UUID, session: SessionDep, principal: ActingSuperadminDep, caller: ClientDep
) -> None:
    """Disable a tenant: its accounts lose sessions and stay out."""
    await tenants.disable(session, principal, await tenants.find(session, tenant_id), caller)


@router.post("/{tenant_id}/enable", status_code=HTTPStatus.NO_CONTENT)
async def enable(
    tenant_id: UUID, session: SessionDep, principal: ActingSuperadminDep, caller: ClientDep
) -> None:
    """Enable a disabled tenant again: its accounts sign in again."""
    await tenants.enable(session, principal, await tenants.find(session, tenant_id), caller)
