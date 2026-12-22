"""The contact of the product (fastapi.md, «Contacto»).

Anyone sends the form of the landing; a superadmin reads the requests,
answers them, manages the addresses that receive email and chooses how
it hears of new messages.
"""

from datetime import timedelta
from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query

from app.dependencies import ClientDep, SessionDep, SuperadminDep, public
from app.schemas.contact import (
    ContactAddressOut,
    ContactAddressPut,
    ContactMessageOut,
    ContactNoticeOut,
    ContactNoticePut,
    ContactReplyIn,
    ContactRequestDetail,
    ContactRequestIn,
    ContactRequestOut,
)
from app.schemas.page import Page, PageParams
from app.services import contact, limits
from app.translations import language

router = APIRouter(tags=["contact"])

# fastapi.md, «Contacto»: requests of the form from one address.
FORM = (5, timedelta(hours=1))


@router.post(
    "/contact-requests", status_code=HTTPStatus.NO_CONTENT, dependencies=[Depends(public)]
)
async def send_request(
    session: SessionDep,
    caller: ClientDep,
    body: ContactRequestIn,
    accept_language: Annotated[str, Header()] = "",
) -> None:
    """Open a request from the form.

    One with the hidden field is dropped.
    The bot gets the same 204, so it does not learn it was caught.
    """
    limit, window = FORM
    rule = limits.Rule(
        f"contact:{caller.ip_address}", limit, window, "Too many requests from this address"
    )
    await limits.take(caller, rule)
    if body.website:
        return
    await contact.open_request(
        session, body.name, body.email, body.message, language(accept_language), None
    )


@router.get("/contact-requests")
async def list_requests(
    session: SessionDep, _: SuperadminDep, params: Annotated[PageParams, Query()]
) -> Page[ContactRequestOut]:
    """Page the requests, the one with the newest message first."""
    rows, last, token = await contact.page(session, params.page_size, params.page_token)
    return Page(
        items=[
            ContactRequestOut(
                id=row.id,
                name=row.name,
                email=row.email,
                created_at=row.created_at,
                last_message_at=row.last_message_at,
                waiting=row.id in last and last[row.id].incoming,
            )
            for row in rows
        ],
        next_page_token=token,
    )


@router.get("/contact-requests/{request_id}")
async def get_request(
    session: SessionDep, _: SuperadminDep, request_id: UUID
) -> ContactRequestDetail:
    """Give a request with its messages, the oldest first."""
    row, messages = await contact.get(session, request_id)
    return ContactRequestDetail(
        id=row.id,
        name=row.name,
        email=row.email,
        created_at=row.created_at,
        last_message_at=row.last_message_at,
        waiting=bool(messages) and messages[-1].incoming,
        messages=[ContactMessageOut.model_validate(message) for message in messages],
    )


@router.post("/contact-requests/{request_id}/replies", status_code=HTTPStatus.CREATED)
async def reply(
    session: SessionDep, _: SuperadminDep, request_id: UUID, body: ContactReplyIn
) -> ContactMessageOut:
    """Answer a request by email, from the address of the replies."""
    row = await contact.reply(session, request_id, body.body)
    return ContactMessageOut.model_validate(row)


@router.get("/contact-addresses")
async def list_addresses(session: SessionDep, _: SuperadminDep) -> list[ContactAddressOut]:
    """List the addresses where the product receives email."""
    return [ContactAddressOut.model_validate(row) for row in await contact.addresses(session)]


@router.put("/contact-addresses/{address}")
async def put_address(
    session: SessionDep, _: SuperadminDep, address: str, body: ContactAddressPut
) -> ContactAddressOut:
    """Receive at an address, and say whether it takes the replies."""
    row = await contact.put_address(session, address, body.reply)
    return ContactAddressOut.model_validate(row)


@router.delete("/contact-addresses/{address}", status_code=HTTPStatus.NO_CONTENT)
async def delete_address(session: SessionDep, _: SuperadminDep, address: str) -> None:
    """Stop receiving at an address."""
    await contact.delete_address(session, address)


@router.get("/contact-notice")
async def get_notice(session: SessionDep, principal: SuperadminDep) -> ContactNoticeOut:
    """Tell how the superadmin hears of new messages."""
    return ContactNoticeOut(channel=await contact.channel(session, principal.account))


@router.put("/contact-notice")
async def put_notice(
    session: SessionDep, principal: SuperadminDep, body: ContactNoticePut
) -> ContactNoticeOut:
    """Choose how the superadmin hears of new messages."""
    await contact.choose(session, principal.account, body.channel)
    return ContactNoticeOut(channel=body.channel)
