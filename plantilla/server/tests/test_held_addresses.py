"""The address of a deleted account, held until someone frees it."""

from collections.abc import AsyncIterator
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from app import errors, methods
from app.config import settings
from app.enums import Permission, Role
from app.main import api_router
from app.models.account.account import Account
from app.models.account.held_address import HeldAddress
from app.models.account.phone import Phone
from app.models.account.role_permission import RolePermission
from app.models.account.tenant import Tenant
from app.services import account as account_service
from app.services import cleanup, scope, sessions
from app.services.sessions import Client
from tests.conftest import PLATFORM

EMAIL = "ana@example.com"
PHONE = "+56221234567"
CLIENT = Client("127.0.0.1", "test")


@pytest.fixture(autouse=True)
async def holding(session: AsyncSession, monkeypatch: pytest.MonkeyPatch) -> None:
    """Hold the addresses, and let the role user approve.

    The role stands for one of the product that approves.
    """
    monkeypatch.setattr(methods, "HOLD_ADDRESSES", True)
    monkeypatch.setattr(methods, "USER_METHODS", methods.METHODS)
    session.add(RolePermission(role=Role.USER, permission=Permission.APPROVE))
    await session.flush()


@pytest.fixture
async def holder(database: AsyncConnection) -> AsyncIterator[AsyncClient]:
    """Call the API of a product that holds the addresses."""

    async def back(_: Response) -> None:
        """Put back the scope of the test, which the request changed."""
        await database.execute(PLATFORM)

    probe = FastAPI()
    errors.install(probe)
    probe.include_router(
        api_router(
            methods.METHODS,
            frozenset(),
            open_registration=False,
            open_roles=frozenset(),
            hold_addresses=True,
            founder_role=None,
        )
    )
    async with AsyncClient(
        transport=ASGITransport(app=probe),
        base_url="http://test",
        event_hooks={"response": [back]},
    ) as client:
        yield client


async def member(session: AsyncSession, shop: Tenant, **address: str) -> Account:
    """Create an account of a tenant, approved."""
    row = Account(tenant_id=shop.id, role=Role.USER, language="es", **address)
    session.add(row)
    await session.flush()
    if row.phone is not None:
        session.add(Phone(account_id=row.id))
        await session.flush()
    return row


async def tenant(session: AsyncSession, name: str) -> Tenant:
    """Create a tenant."""
    row = Tenant(name=name)
    session.add(row)
    await session.flush()
    return row


async def opened(session: AsyncSession, account: Account) -> dict[str, str]:
    """Open an app session; the test goes on across the tenants."""
    issued = await sessions.open_app(session, account, CLIENT, "es")
    await session.flush()
    await scope.platform(session)
    return {"Authorization": f"Bearer {issued.access_token}"}


async def deleted(session: AsyncSession, account: Account) -> None:
    """Delete an account, as its holder does."""
    await account_service.erase(session, account, CLIENT, account)
    await session.flush()


async def asks(client: AsyncClient, shop: Tenant, **address: str) -> Response:
    """Ask for the code to join a tenant."""
    body = {**address, "tenantId": str(shop.id)}
    return await client.post("/api/auth/join/code", json=body, headers={"Host": settings.domain})


@pytest.mark.usefixtures("sent")
async def test_a_deleted_address_waits_until_whoever_approves_frees_it(
    holder: AsyncClient, session: AsyncSession
) -> None:
    """It keeps the hash only, in its tenant, and holds it again."""
    shop, other = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    await deleted(session, await member(session, shop, phone=PHONE))
    row = (await session.scalars(sa.select(HeldAddress))).one()
    assert (row.tenant_id, len(row.digest)) == (shop.id, 32)
    refused = await asks(holder, shop, phone=PHONE)
    assert refused.status_code == 409
    assert refused.json()["type"].endswith("/address-held")
    assert (await asks(holder, other, phone=PHONE)).status_code == 202
    approver = await opened(session, await member(session, shop, email="jefa@example.com"))
    path = "/api/held-addresses"
    missing = await holder.get(path, params={"email": EMAIL}, headers=approver)
    assert missing.status_code == 404
    found = await holder.get(path, params={"phone": PHONE}, headers=approver)
    assert found.json().keys() == {"id", "deletedAt"}
    freed = await holder.delete(f"{path}/{found.json()['id']}", headers=approver)
    assert freed.status_code == 204
    again = await member(session, shop, phone=PHONE)
    await deleted(session, again)
    assert (await asks(holder, shop, phone=PHONE)).json()["type"].endswith("/address-held")


@pytest.mark.usefixtures("sent")
async def test_an_address_freed_registers_again(
    holder: AsyncClient, session: AsyncSession
) -> None:
    """Once freed, it asks for its code as a new one."""
    shop = await tenant(session, "Tacos Juan")
    await deleted(session, await member(session, shop, email=EMAIL))
    approver = await opened(session, await member(session, shop, email="jefa@example.com"))
    row = (await session.scalars(sa.select(HeldAddress))).one()
    assert (await asks(holder, shop, email=EMAIL)).status_code == 409
    await holder.delete(f"/api/held-addresses/{row.id}", headers=approver)
    assert (await asks(holder, shop, email=EMAIL)).status_code == 202


@pytest.mark.usefixtures("sent")
async def test_only_whoever_approves_in_the_tenant_frees(
    holder: AsyncClient, session: AsyncSession
) -> None:
    """One of another tenant is a 404; without approve, a 403."""
    shop, other = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    await deleted(session, await member(session, shop, phone=PHONE))
    row = (await session.scalars(sa.select(HeldAddress))).one()
    stranger = await opened(session, await member(session, other, email="eva@example.com"))
    path = f"/api/held-addresses/{row.id}"
    search = {"phone": PHONE}
    assert (await holder.delete(path, headers=stranger)).status_code == 404
    assert (
        await holder.get("/api/held-addresses", params=search, headers=stranger)
    ).status_code == 404
    await session.execute(sa.delete(RolePermission))
    session.add(RolePermission(role=Role.USER, permission=Permission.RECOVER))
    await session.flush()
    assert (await holder.delete(path, headers=stranger)).status_code == 403
    assert (
        await holder.get("/api/held-addresses", params=search, headers=stranger)
    ).status_code == 403


@pytest.mark.usefixtures("sent")
async def test_a_rejected_or_unheld_address_stays_free(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Neither one that waited, nor any where the product holds none."""
    shop = await tenant(session, "Tacos Juan")
    waiting = await member(session, shop, email=EMAIL)
    waiting.approved_at = None
    await deleted(session, waiting)
    monkeypatch.setattr(methods, "HOLD_ADDRESSES", False)
    await deleted(session, await member(session, shop, phone=PHONE))
    assert (await session.scalars(sa.select(HeldAddress))).all() == []


@pytest.mark.usefixtures("sent")
async def test_an_account_does_not_change_to_a_held_phone(
    holder: AsyncClient, session: AsyncSession
) -> None:
    """Changing the phone is no way around it."""
    shop = await tenant(session, "Tacos Juan")
    await deleted(session, await member(session, shop, phone=PHONE))
    headers = await opened(session, await member(session, shop, email=EMAIL))
    response = await holder.post(
        "/api/account/phone/code",
        json={"phone": PHONE},
        headers={**headers, "Host": settings.domain},
    )
    assert response.json()["type"].endswith("/address-held")


@pytest.mark.usefixtures("sent")
async def test_an_account_the_history_names_stays_empty(
    holder: AsyncClient, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its row stays without its data, and nobody manages it."""
    kept: list[UUID] = []

    async def erasing(_: AsyncSession, account: Account) -> bool:
        """Keep the row, as a product whose history names it."""
        kept.append(account.id)
        return True

    monkeypatch.setattr(cleanup, "erasing", erasing)
    shop = await tenant(session, "Tacos Juan")
    row = await member(session, shop, phone=PHONE, email=EMAIL)
    await opened(session, row)
    await deleted(session, row)
    await session.refresh(row)
    assert (kept, row.email, row.phone) == ([row.id], None, None)
    assert row.erased_at is not None
    assert await session.get(Phone, row.id) is None
    held = await session.scalar(sa.select(sa.func.count()).select_from(HeldAddress))
    assert held == 2
    boss = await member(session, shop, email="jefa@example.com")
    approver = await opened(session, boss)
    listed = await holder.get("/api/accounts", headers=approver)
    assert [item["id"] for item in listed.json()["items"]] == [str(boss.id)]
    for account_id in (row.id, uuid4()):
        path = f"/api/accounts/{account_id}/enable"
        assert (await holder.post(path, headers=approver)).status_code == 404
