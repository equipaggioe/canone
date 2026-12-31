"""The invitations of whoever approves, until someone accepts them."""

from datetime import datetime
from http import HTTPStatus
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response

from app.dependencies import ActingManagerDep, ClientDep, ManagerDep, SessionDep
from app.schemas.invitations import InvitationFilter, InvitationSummary, Invite
from app.schemas.page import Page, decode_token, encode_token
from app.services import accounts, invitations
from app.translations import language

router = APIRouter(prefix="/invitations", tags=["invitations"])

# transversal.md: a PUT that creates answers 201, and one repeated, 200.
FOUND: dict[int | str, dict[str, Any]] = {
    HTTPStatus.OK.value: {
        "model": InvitationSummary,
        "description": "The invitation, already created",
    }
}


def accepted(request: Request) -> str:
    """Choose the language of the message, that of whoever invites."""
    return language(request.headers.get("accept-language", ""))


@router.get("")
async def page(
    session: SessionDep, principal: ManagerDep, params: Annotated[InvitationFilter, Query()]
) -> Page[InvitationSummary]:
    """Page the invitations nobody accepted yet, oldest first.

    The account of a tenant pages only those of its tenant, and that of
    a division, only those of its division.
    """
    await invitations.check_approves(session, principal)
    tenant_id = accounts.tenant_of(principal, params.tenant_id)
    division_id = accounts.division_of(principal, params.division_id)
    filters = {
        "tenant": str(tenant_id) if tenant_id else None,
        "division": str(division_id) if division_id else None,
    }
    after = (
        decode_token(params.page_token, filters, tuple[datetime, UUID])
        if params.page_token
        else None
    )
    rows = await invitations.listing(session, params.page_size, (tenant_id, division_id), after)
    full = len(rows) == params.page_size
    next_token = encode_token((rows[-1].created_at, rows[-1].id), filters) if full else ""
    return Page(
        items=[InvitationSummary.model_validate(row) for row in rows], next_page_token=next_token
    )


@router.put("/{invitation_id}", status_code=HTTPStatus.CREATED, responses=FOUND)
async def create(
    invitation_id: UUID,
    request: Request,
    response: Response,
    session: SessionDep,
    principal: ActingManagerDep,
    body: Invite,
    caller: ClientDep,
) -> InvitationSummary:
    """Invite a person, by the ID the client made, and send the link."""
    context = (caller, accepted(request))
    row, new = await invitations.create(session, principal, invitation_id, body, context)
    if not new:
        response.status_code = HTTPStatus.OK
    return InvitationSummary.model_validate(row)


@router.post("/{invitation_id}/send", status_code=HTTPStatus.NO_CONTENT)
async def send(
    invitation_id: UUID,
    request: Request,
    session: SessionDep,
    principal: ActingManagerDep,
    caller: ClientDep,
) -> None:
    """Send an invitation again, with a new link for seven days."""
    row = await invitations.managed(session, principal, invitation_id)
    await invitations.send(session, principal, row, caller, accepted(request))


@router.delete("/{invitation_id}", status_code=HTTPStatus.NO_CONTENT)
async def delete(
    invitation_id: UUID, session: SessionDep, principal: ActingManagerDep, caller: ClientDep
) -> None:
    """Cancel an invitation: its link opens nothing."""
    row = await invitations.managed(session, principal, invitation_id)
    await invitations.cancel(session, principal, row, caller)
