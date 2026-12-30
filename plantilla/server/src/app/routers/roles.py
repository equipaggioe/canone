"""The roles an account gives, and the permissions of each one.

autenticacion.md, «Roles y permisos».
"""

from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app import methods
from app.dependencies import ActingSuperadminDep, ClientDep, ManagerDep, SessionDep
from app.enums import Permission, Role
from app.schemas.page import Page, PageParams, decode_token, encode_token
from app.schemas.roles import RoleView
from app.services import roles

router = APIRouter(prefix="/roles", tags=["roles"])


@router.get("")
async def page(
    session: SessionDep, principal: ManagerDep, params: Annotated[PageParams, Query()]
) -> Page[RoleView]:
    """Page the roles the caller gives: all, for a superadmin."""
    given = await roles.given(session, principal.account)
    start = decode_token(params.page_token, {}, int) if params.page_token else 0
    end = start + params.page_size
    granted = await roles.load(session)
    items = [
        RoleView(
            role=role,
            division=role in methods.DIVISION_ROLES,
            permissions=sorted(roles.held(granted, role)),
            assignable=sorted(roles.assignable(role)),
        )
        for role in given[start:end]
    ]
    return Page(items=items, next_page_token=encode_token(end, {}) if end < len(given) else "")


@router.put("/{role}/permissions/{permission}", status_code=HTTPStatus.NO_CONTENT)
async def give(
    role: Role,
    permission: Permission,
    session: SessionDep,
    principal: ActingSuperadminDep,
    caller: ClientDep,
) -> None:
    """Give a permission to a role, in every tenant."""
    if permission not in roles.assignable(role):
        raise HTTPException(HTTPStatus.CONFLICT, "The role does not take the permission")
    await roles.change(session, principal, (role, permission), caller, granted=True)


@router.delete("/{role}/permissions/{permission}", status_code=HTTPStatus.NO_CONTENT)
async def take(
    role: Role,
    permission: Permission,
    session: SessionDep,
    principal: ActingSuperadminDep,
    caller: ClientDep,
) -> None:
    """Take a permission from a role, in every tenant."""
    if not await roles.change(session, principal, (role, permission), caller, granted=False):
        raise HTTPException(HTTPStatus.NOT_FOUND)
