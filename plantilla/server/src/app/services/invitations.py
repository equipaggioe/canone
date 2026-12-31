"""Invite a person: the link, and what becomes of it until accepted.

autenticacion.md, «Invitaciones». Whoever invites approves in advance,
and the link proves the address: accepting it is registration.accept.
"""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from html import escape
from http import HTTPStatus
from uuid import UUID

import sqlalchemy as sa
from fastapi import HTTPException
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app import methods
from app.config import settings
from app.enums import EventLevel, Permission, Role
from app.errors import INVITATION_MISMATCH, AppError, KeptError
from app.models.account.account import Account
from app.models.account.invitation import Invitation
from app.models.account.tenant import Tenant
from app.schemas.invitations import Invite
from app.services import (
    account,
    accounts,
    codes,
    divisions,
    events,
    held_addresses,
    limits,
    roles,
    scope,
    sending,
    tenants,
)
from app.services.sessions import Client, Principal
from app.translations import catalog

LIFETIME = timedelta(days=7)


def digest(token: str) -> bytes:
    """Hash the token of a link: whoever reads the base opens none."""
    return hashlib.sha256(token.encode()).digest()


async def check_approves(session: AsyncSession, principal: Principal) -> None:
    """Require the permission of approving: to invite is to approve."""
    if Permission.APPROVE not in await roles.of(session, principal.account):
        raise HTTPException(HTTPStatus.FORBIDDEN, f"The role has no {Permission.APPROVE}")


async def check_role(
    session: AsyncSession,
    principal: Principal,
    role: Role,
    within: tuple[UUID | None, UUID | None],
) -> None:
    """Require a role the caller gives, of that tenant and division.

    Only a superadmin invites without a tenant, and any role.
    """
    tenant_id, division_id = within
    if tenant_id is not None:
        if role == Role.SUPERADMIN:
            raise HTTPException(HTTPStatus.CONFLICT, "The superadmin has no tenant")
        if not await roles.grants(session, principal.account, role):
            raise HTTPException(HTTPStatus.FORBIDDEN, "The caller does not give the role")
        await tenants.joinable(session, tenant_id)
        if division_id is not None:
            await divisions.joinable(session, tenant_id, division_id)
    elif division_id is not None:
        raise HTTPException(HTTPStatus.CONFLICT, "A division is of a tenant")
    if not roles.fits(role, division_id):
        raise HTTPException(HTTPStatus.CONFLICT, "The role is not of the division")


async def check_free(
    session: AsyncSession, tenant_id: UUID | None, email: str | None, phone: str | None
) -> None:
    """Answer 409 if an account of the tenant has it, or it is held."""
    column = Account.email == email if email is not None else Account.phone == phone
    await account.check_free(session, tenant_id, column)
    address = email or phone
    assert address is not None
    await held_addresses.check(session, tenant_id, address)


async def deliver(session: AsyncSession, row: Invitation, token: str, language: str) -> None:
    """Send the link to the address, with who invites and no more.

    It may reach whoever has not to do with it: it names no person. The
    token goes in the fragment, which no server receives.
    """
    t = catalog(language).gettext
    link = f"https://{settings.domain}{methods.INVITATION_PAGE}#{token}"
    name = await tenants.name_of(session, row.tenant_id)
    if row.tenant_id is not None and row.division_id is not None:
        name = (await divisions.joinable(session, row.tenant_id, row.division_id)).name
    text = t("{name} invites you. Accept within 7 days: {link}").format(
        name=name or settings.domain, link=link
    )
    if row.phone is not None:
        await sending.sms(row.phone, text, row.expires_at)
        return
    assert row.email is not None
    await sending.email(row.email, t("You have an invitation"), text, f"<p>{escape(text)}</p>")


async def take_turn(client: Client, email: str | None, phone: str | None) -> None:
    """Count the message in the limits of the codes to its address."""
    if email is not None:
        await limits.take(client, *codes.email_rules(email))
        return
    assert phone is not None
    await limits.take(client, *codes.sms_rules(phone))


async def create(
    session: AsyncSession,
    principal: Principal,
    invitation_id: UUID,
    body: Invite,
    context: tuple[Client, str],
) -> tuple[Invitation, bool]:
    """Invite an address to an account, and say if it is new.

    Repeated, it finds the same invitation and sends nothing; another
    one with the ID, or to the address, is a 409.
    """
    client, language = context
    await check_approves(session, principal)
    tenant_id = accounts.tenant_of(principal, body.tenant_id)
    division_id = accounts.division_of(principal, body.division_id)
    data = body.data.model_dump(mode="json")
    wanted = (tenant_id, division_id, body.email, body.phone, body.role, data)
    found = await session.get(Invitation, invitation_id)
    if found is not None:
        same = (
            found.tenant_id,
            found.division_id,
            found.email,
            found.phone,
            found.role,
            found.data,
        )
        if same != wanted:
            raise HTTPException(HTTPStatus.CONFLICT, "Another invitation has the ID")
        return found, False
    await check_role(session, principal, body.role, (tenant_id, division_id))
    await check_free(session, tenant_id, body.email, body.phone)
    await methods.inviting(session, (tenant_id, division_id), body.role, body.data)
    token = secrets.token_urlsafe(32)
    # The ID, or the address, may be of one the caller does not see.
    query = (
        insert(Invitation)
        .values(
            id=invitation_id,
            tenant_id=tenant_id,
            division_id=division_id,
            email=body.email,
            phone=body.phone,
            role=body.role,
            data=data,
            digest=digest(token),
            expires_at=datetime.now(UTC) + LIFETIME,
        )
        .on_conflict_do_nothing()
        .returning(Invitation)
    )
    row = await session.scalar(query)
    if row is None:
        raise HTTPException(HTTPStatus.CONFLICT, "Another invitation has the ID or the address")
    await take_turn(client, row.email, row.phone)
    target = ("invitation", str(row.id))
    accounts.admin_event(session, principal, client, "user_invited", target)
    await deliver(session, row, token, language)
    return row, True


async def listing(
    session: AsyncSession,
    size: int,
    within: tuple[UUID | None, UUID | None],
    after: tuple[datetime, UUID] | None,
) -> list[Invitation]:
    """Return a page of the invitations, oldest first."""
    tenant_id, division_id = within
    query = sa.select(Invitation)
    if tenant_id is not None:
        query = query.where(Invitation.tenant_id == tenant_id)
    if division_id is not None:
        query = query.where(Invitation.division_id == division_id)
    if after is not None:
        query = query.where(sa.tuple_(Invitation.created_at, Invitation.id) > sa.tuple_(*after))
    query = query.order_by(Invitation.created_at, Invitation.id).limit(size)
    return list(await session.scalars(query))


async def managed(session: AsyncSession, principal: Principal, invitation_id: UUID) -> Invitation:
    """Return an invitation the caller acts on, locked.

    One of another tenant, or of another division for whoever is of one,
    is a 404; one to a role the caller does not give, a 403.
    """
    await check_approves(session, principal)
    actor = principal.account
    found = await session.get(Invitation, invitation_id, with_for_update=True)
    if found is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    if actor.role == Role.SUPERADMIN:
        return found
    if found.tenant_id != actor.tenant_id or actor.division_id not in {None, found.division_id}:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    if not await roles.grants(session, actor, found.role):
        raise HTTPException(HTTPStatus.FORBIDDEN, "The caller does not give the role")
    return found


async def send(
    session: AsyncSession, principal: Principal, row: Invitation, client: Client, language: str
) -> None:
    """Send an invitation again, with a new link; the one before dies.

    It starts over: seven days, and no failures.
    """
    await take_turn(client, row.email, row.phone)
    token = secrets.token_urlsafe(32)
    row.digest = digest(token)
    row.expires_at = datetime.now(UTC) + LIFETIME
    row.failures = 0
    target = ("invitation", str(row.id))
    accounts.admin_event(session, principal, client, "invitation_sent", target)
    await deliver(session, row, token, language)


async def cancel(
    session: AsyncSession, principal: Principal, row: Invitation, client: Client
) -> None:
    """Delete an invitation: its link opens nothing."""
    target = ("invitation", str(row.id))
    accounts.admin_event(session, principal, client, "invitation_deleted", target)
    await session.delete(row)


async def opened(session: AsyncSession, token: str) -> tuple[Invitation, str | None, str | None]:
    """Return the invitation of a link, with its tenant and division.

    A link that expired, was replaced or is blocked is a 404, as one
    that never was; and so is that of a disabled tenant or division.
    """
    query = sa.select(Invitation).where(Invitation.digest == digest(token)).with_for_update()
    async with scope.crossing(session):
        found = await session.scalar(query)
    if found is None or not found.live:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    if found.tenant_id is None:
        return found, None, None
    tenant: Tenant = await tenants.joinable(session, found.tenant_id)
    if found.division_id is None:
        return found, tenant.name, None
    division = await divisions.joinable(session, found.tenant_id, found.division_id)
    return found, tenant.name, division.name


async def fail(session: AsyncSession, row: Invitation, client: Client) -> KeptError:
    """Count an answer that does not match; the fifth one blocks."""
    await scope.tenant(session, row.tenant_id)
    row.failures += 1
    session.add(
        events.event(
            "authn_login_fail",
            EventLevel.WARN,
            target_type="invitation",
            target_id=str(row.id),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
            details={"reason": "mismatch", "blocked": row.blocked},
        )
    )
    return KeptError(AppError(INVITATION_MISMATCH))
