"""The addresses of deleted accounts, which whoever approves frees."""

from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.dependencies import ActingManagerDep, ClientDep, ManagerDep, SessionDep
from app.schemas.held_addresses import HeldSearch, HeldView
from app.services import accounts

router = APIRouter(prefix="/held-addresses", tags=["heldAddresses"])


@router.get("")
async def get(
    session: SessionDep, principal: ManagerDep, search: Annotated[HeldSearch, Query()]
) -> HeldView:
    """Say when the account of an email or a phone was deleted.

    An address that is not held is a 404.
    """
    return HeldView.model_validate(await accounts.find_held(session, principal, search))


@router.delete("/{address_id}", status_code=HTTPStatus.NO_CONTENT)
async def free(
    address_id: UUID, session: SessionDep, principal: ActingManagerDep, caller: ClientDep
) -> None:
    """Free an address: it registers again, in a new account."""
    await accounts.free_held(session, principal, address_id, caller)
