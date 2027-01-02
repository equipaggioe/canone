"""The tenants: an account of each, the tenant to choose, the link."""

import json
import re
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
import sqlalchemy as sa
from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import errors, methods
from app.config import settings
from app.enums import Method, Permission, Role
from app.errors import TENANT_DISABLED, AppError
from app.main import api_router
from app.methods import METHODS
from app.models.account.account import Account
from app.models.account.account_session import AccountSession
from app.models.account.password import Password
from app.models.account.phone import Phone
from app.models.account.push_fid import PushFid
from app.models.account.role_permission import RolePermission
from app.models.account.tenant import Tenant
from app.services import account as account_service
from app.services import accounts, passwords, recovery, scope, sessions
from app.services.sessions import Client
from tests.conftest import FOUND_DATA, JOIN_DATA, OPEN_JOIN_DATA

EMAIL = "ana@example.com"
PHONE = "+56221234567"
PASSWORD = "Correct horse battery"
OTHER_PASSWORD = "Another horse battery"
HOST = settings.domain
CLIENT = Client("127.0.0.1", "test")
needs_password = pytest.mark.skipif(
    Method.PASSWORD not in METHODS, reason="the product offers no password"
)
needs_sms = pytest.mark.skipif(Method.SMS not in METHODS, reason="the product offers no SMS code")
needs_passkey = pytest.mark.skipif(
    Method.PASSKEY not in METHODS, reason="the product offers no passkey"
)


@pytest.fixture(autouse=True)
def every_method(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give a user every method of the product, as the template does."""
    monkeypatch.setattr(methods, "USER_METHODS", methods.METHODS)


@pytest.fixture
async def managers(session: AsyncSession) -> None:
    """Give the role user both permissions of a tenant.

    The template declares no role of its own: the role user stands for
    one that approves and recovers.
    """
    for permission in (Permission.APPROVE, Permission.RECOVER):
        session.add(RolePermission(role=Role.USER, permission=permission))
    await session.flush()


async def tenant(session: AsyncSession, name: str) -> Tenant:
    """Create a tenant."""
    row = Tenant(name=name)
    session.add(row)
    await session.flush()
    return row


async def member(
    session: AsyncSession,
    of: Tenant | None,
    password: str = PASSWORD,
    **address: str,
) -> Account:
    """Create an account of a tenant, with a password and its phone."""
    row = Account(
        tenant_id=of.id if of else None,
        role=Role.USER,
        language="es",
        **(address or {"email": EMAIL}),
    )
    session.add(row)
    await session.flush()
    session.add(Password(account_id=row.id, hash=passwords.hash_password(password)))
    if row.phone is not None:
        session.add(Phone(account_id=row.id))
    await session.flush()
    return row


async def superadmin(session: AsyncSession) -> Account:
    """Create a superadmin."""
    row = Account(email="dueno@example.com", role=Role.SUPERADMIN, language="es")
    session.add(row)
    await session.flush()
    return row


async def opened(session: AsyncSession, account: Account) -> dict[str, str]:
    """Open an app session as a login would; return its header.

    The test goes on across the tenants.
    """
    issued = await sessions.open_app(session, account, CLIENT, "es")
    await session.flush()
    await scope.platform(session)
    return {"Authorization": f"Bearer {issued.access_token}"}


def code_in(request: httpx.Request) -> str:
    """Read the code of an email or an SMS."""
    sent: dict[str, Any] = json.loads(request.content)
    found = re.search(r"\d{6}", sent.get("text") or sent["body"])
    assert found is not None
    return found[0]


def chosen(response: httpx.Response) -> list[str]:
    """Return the names of the tenants a 409 asks to choose from."""
    assert response.status_code == HTTPStatus.CONFLICT
    problem = response.json()
    assert problem["type"].endswith("/tenant-required")
    return [row["name"] for row in problem["tenants"]]


async def test_an_address_repeats_only_in_another_tenant(session: AsyncSession) -> None:
    """One account of each tenant has an address; those without, one."""
    first, second = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    await member(session, first)
    await member(session, second)
    await member(session, None, email="otra@example.com")
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await member(session, first)
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await member(session, None, email="otra@example.com")


async def test_an_account_without_a_tenant_shares_no_address_with_one_of_a_tenant(
    session: AsyncSession,
) -> None:
    """The platform and a tenant share no address: nothing to choose."""
    shop = await tenant(session, "Tacos Juan")
    await member(session, shop)
    for tenant_id in (None, shop.id):
        with pytest.raises(HTTPException) as refused:
            await account_service.check_free(session, tenant_id, Account.email == EMAIL)
        assert refused.value.status_code == HTTPStatus.CONFLICT
    await member(session, None, email="otra@example.com")
    with pytest.raises(HTTPException):
        await account_service.check_free(session, shop.id, Account.email == "otra@example.com")
    other = await tenant(session, "Farmacia Sol")
    await account_service.check_free(session, other.id, Account.email == EMAIL)


async def test_superadmin_creates_renames_disables_and_enables_a_tenant(
    client: AsyncClient, session: AsyncSession
) -> None:
    """A disabled tenant closes its sessions and lets nobody in."""
    headers = await opened(session, await superadmin(session))
    tenant_id = uuid4()
    path = f"/api/tenants/{tenant_id}"
    created = await client.put(path, json={"name": "Tacos Juan"}, headers=headers)
    assert created.status_code == HTTPStatus.CREATED
    assert (
        await client.put(path, json={"name": "Tacos Juan"}, headers=headers)
    ).status_code == 200
    renamed = await client.put(path, json={"name": "Tacos Doña Juana"}, headers=headers)
    assert renamed.json()["name"] == "Tacos Doña Juana"
    listed = (await client.get("/api/tenants", headers=headers)).json()
    assert [row["id"] for row in listed["items"]] == [str(tenant_id)]
    row = await session.get_one(Tenant, tenant_id)
    holder = await member(session, row)
    theirs = await opened(session, holder)
    assert (await client.post(f"{path}/disable", headers=headers)).status_code == 204
    assert (await client.get("/api/account", headers=theirs)).status_code == 401
    left = sa.select(sa.func.count()).where(AccountSession.account_id == holder.id)
    assert await session.scalar(left) == 0
    await session.refresh(row)
    with pytest.raises(AppError) as refused:
        await sessions.open_app(session, holder, CLIENT, "es")
    assert refused.value.problem == TENANT_DISABLED
    assert (await client.post(f"{path}/enable", headers=headers)).status_code == 204
    await session.refresh(row)
    await opened(session, holder)


async def test_only_a_superadmin_manages_the_tenants(
    client: AsyncClient, session: AsyncSession
) -> None:
    """The account of a tenant gets 403 on the routes of the tenants."""
    shop = await tenant(session, "Tacos Juan")
    headers = await opened(session, await member(session, shop))
    path = f"/api/tenants/{shop.id}"
    assert (await client.get("/api/tenants", headers=headers)).status_code == 403
    assert (await client.put(path, json={"name": "X"}, headers=headers)).status_code == 403
    assert (await client.post(f"{path}/disable", headers=headers)).status_code == 403


async def test_a_session_keeps_the_tenant_of_its_account(session: AsyncSession) -> None:
    """The session of a tenant carries its tenant, for its policy."""
    shop = await tenant(session, "Tacos Juan")
    holder = await member(session, shop)
    await opened(session, holder)
    row = await session.scalar(
        sa.select(AccountSession).where(AccountSession.account_id == holder.id)
    )
    assert row is not None
    assert row.tenant_id == shop.id


@needs_password
async def test_a_password_of_several_tenants_asks_for_the_tenant(
    client: AsyncClient, session: AsyncSession
) -> None:
    """The 409 names where the password matched, and opens nothing."""
    first, second = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    third = await tenant(session, "Ferretería")
    await member(session, first)
    await member(session, second)
    await member(session, third, OTHER_PASSWORD)
    login = {"email": EMAIL, "password": PASSWORD}
    asked = await client.post("/api/auth/password/token", json=login)
    assert chosen(asked) == ["Farmacia Sol", "Tacos Juan"]
    assert await session.scalar(sa.select(sa.func.count()).select_from(AccountSession)) == 0
    signed = await client.post(
        "/api/auth/password/token", json={**login, "tenantId": str(first.id)}
    )
    assert signed.status_code == HTTPStatus.OK
    row = await session.scalar(sa.select(AccountSession))
    assert row is not None
    assert row.tenant_id == first.id


@needs_password
async def test_the_password_settles_the_tenant_it_matches(
    client: AsyncClient, session: AsyncSession
) -> None:
    """The password of one signs it in; of none, fails on each."""
    first, second = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    one = await member(session, first)
    two = await member(session, second, OTHER_PASSWORD)
    signed = await client.post(
        "/api/auth/password/token", json={"email": EMAIL, "password": OTHER_PASSWORD}
    )
    assert signed.status_code == HTTPStatus.OK
    row = await session.scalar(sa.select(AccountSession))
    assert row is not None
    assert row.account_id == two.id
    wrong = await client.post(
        "/api/auth/password/token", json={"email": EMAIL, "password": "Wrong horse battery"}
    )
    assert wrong.status_code == HTTPStatus.UNAUTHORIZED
    for holder in (one, two):
        password = await session.get_one(Password, holder.id, populate_existing=True)
        assert password.failures == 1


@needs_sms
async def test_the_code_of_a_phone_of_several_tenants_asks_for_the_tenant(
    client: AsyncClient, session: AsyncSession, sent: list[httpx.Request]
) -> None:
    """The right code names the tenants; the tenant spends it."""
    first, second = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    await member(session, first, phone=PHONE)
    await member(session, second, phone=PHONE)
    asked = await client.post("/api/auth/sms/code", json={"phone": PHONE}, headers={"Host": HOST})
    assert asked.status_code == HTTPStatus.ACCEPTED
    code = code_in(sent[-1])
    login = {"phone": PHONE, "code": code}
    assert chosen(await client.post("/api/auth/sms/token", json=login)) == [
        "Farmacia Sol",
        "Tacos Juan",
    ]
    signed = await client.post("/api/auth/sms/token", json={**login, "tenantId": str(second.id)})
    assert signed.status_code == HTTPStatus.OK
    again = await client.post("/api/auth/sms/token", json={**login, "tenantId": str(second.id)})
    assert again.status_code == HTTPStatus.BAD_REQUEST


@needs_password
async def test_the_recovery_of_an_address_of_several_tenants_asks_for_the_tenant(
    client: AsyncClient, session: AsyncSession, sent: list[httpx.Request]
) -> None:
    """The code proves the address; the tenant names the account."""
    first, second = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    await member(session, first)
    two = await member(session, second)
    asked = await client.post(
        "/api/auth/recovery/code", json={"email": EMAIL}, headers={"Host": HOST}
    )
    assert asked.status_code == HTTPStatus.ACCEPTED
    body = {"email": EMAIL, "code": code_in(sent[-1]), "password": "A brand new battery"}
    assert chosen(await client.post("/api/auth/recovery/password", json=body)) == [
        "Farmacia Sol",
        "Tacos Juan",
    ]
    done = await client.post(
        "/api/auth/recovery/password", json={**body, "tenantId": str(second.id)}
    )
    assert done.status_code == HTTPStatus.NO_CONTENT
    password = await session.get_one(Password, two.id, populate_existing=True)
    assert passwords.hasher.verify("A brand new battery", password.hash)


async def test_reset_passkeys_of_several_tenants_needs_the_tenant(session: AsyncSession) -> None:
    """The task names the account by its tenant, if it repeats."""
    first, second = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    await member(session, first)
    await member(session, second)
    with pytest.raises(LookupError):
        await recovery.reset_passkeys(EMAIL)
    assert await recovery.reset_passkeys(EMAIL, second.id)


@needs_passkey
async def test_the_passkey_names_the_tenant_of_its_account(
    client: AsyncClient, session: AsyncSession
) -> None:
    """An account in two tenants tells its passkeys apart."""
    shop = await tenant(session, "Tacos Juan")
    holder = await member(session, shop)
    headers = await opened(session, holder)
    linked = await client.post("/api/account/passkeys/options", headers=headers)
    assert linked.json()["user"]["name"] == f"{EMAIL} · Tacos Juan"
    joining = await client.post(
        "/api/auth/register/options", json={"email": "luis@example.com", "tenantId": str(shop.id)}
    )
    assert joining.json()["user"]["name"] == "luis@example.com · Tacos Juan"


@needs_password
async def test_one_who_joins_by_the_link_waits_for_the_approval(
    client: AsyncClient, session: AsyncSession, sent: list[httpx.Request], managers: None
) -> None:
    """The account waits, and the approval gives it its role."""
    shop = await tenant(session, "Tacos Juan")
    named = await client.get(f"/api/auth/join/{shop.id}")
    assert named.json() == {"name": "Tacos Juan", "division": None, "openRoles": []}
    joining = {"email": "luis@example.com", "tenantId": str(shop.id)}
    asked = await client.post("/api/auth/join/code", json=joining, headers={"Host": HOST})
    assert asked.status_code == HTTPStatus.ACCEPTED
    body = {**joining, "code": code_in(sent[-1]), "password": PASSWORD, "data": JOIN_DATA}
    joined = await client.post("/api/auth/join", json=body)
    assert joined.status_code == HTTPStatus.ACCEPTED
    assert joined.content == b""
    new = await session.scalar(sa.select(Account).where(Account.email == "luis@example.com"))
    assert new is not None
    assert (new.tenant_id, new.role, new.approved_at) == (shop.id, Role.USER, None)
    login = {"email": "luis@example.com", "password": PASSWORD}
    waiting = await client.post("/api/auth/password/token", json=login)
    assert waiting.json()["type"].endswith("/approval-pending")
    approver = await opened(session, await member(session, shop, email="jefa@example.com"))
    pending = await client.get("/api/accounts?pending=true", headers=approver)
    assert [row["email"] for row in pending.json()["items"]] == ["luis@example.com"]
    approved = await client.post(
        f"/api/accounts/{new.id}/approve", json={"role": "user"}, headers=approver
    )
    assert approved.status_code == HTTPStatus.NO_CONTENT
    again = await client.post(
        f"/api/accounts/{new.id}/approve", json={"role": "user"}, headers=approver
    )
    assert again.status_code == HTTPStatus.CONFLICT
    assert (await client.post("/api/auth/password/token", json=login)).status_code == 200


@needs_sms
@pytest.mark.parametrize("kind", ["cookie", "token"])
async def test_an_open_role_joins_without_an_approval(
    session: AsyncSession,
    sent: list[httpx.Request],
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
) -> None:
    """One code creates the account, with its role, and signs it in."""
    open_roles = frozenset({Role.USER})
    monkeypatch.setattr(methods, "OPEN_ROLES", open_roles)
    probe = FastAPI()
    errors.install(probe)
    probe.include_router(
        api_router(
            METHODS,
            frozenset(),
            open_registration=False,
            open_roles=open_roles,
            hold_addresses=False,
            founder_role=None,
        )
    )
    shop = await tenant(session, "Tacos Juan")
    joining = {"phone": PHONE, "tenantId": str(shop.id)}
    path = f"/api/auth/join/{kind}"
    async with AsyncClient(transport=ASGITransport(app=probe), base_url="http://test") as client:
        await client.post("/api/auth/join/code", json=joining, headers={"Host": HOST})
        body = {**joining, "code": code_in(sent[-1]), "data": OPEN_JOIN_DATA}
        # Another role does not join by itself, and leaves the code.
        for other in (body, {**body, "role": "superadmin"}):
            refused = await client.post(path, json=other)
            assert refused.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
            assert [error["pointer"] for error in refused.json()["errors"]] == ["/role"]
        joined = await client.post(path, json={**body, "role": "user"})
    assert joined.status_code == (HTTPStatus.OK if kind == "token" else HTTPStatus.NO_CONTENT)
    assert ("access_token" in joined.text) == (kind == "token")
    assert (sessions.COOKIE in joined.cookies) == (kind == "cookie")
    await scope.platform(session)
    new = await session.scalar(sa.select(Account).where(Account.phone == PHONE))
    assert new is not None
    assert (new.tenant_id, new.role) == (shop.id, Role.USER)
    assert new.approved_at is not None
    row = sa.select(AccountSession.tenant_id).where(AccountSession.account_id == new.id)
    assert await session.scalar(row) == shop.id


async def test_a_disabled_tenant_takes_no_one(client: AsyncClient, session: AsyncSession) -> None:
    """The link of a disabled tenant, or of none, is a 404."""
    shop = await tenant(session, "Tacos Juan")
    shop.disabled_at = datetime.now(UTC)
    await session.flush()
    for tenant_id in (shop.id, uuid4()):
        assert (await client.get(f"/api/auth/join/{tenant_id}")).status_code == 404
        joining = {"email": "luis@example.com", "tenantId": str(tenant_id)}
        asked = await client.post("/api/auth/join/code", json=joining, headers={"Host": HOST})
        assert asked.status_code == HTTPStatus.NOT_FOUND


async def test_whoever_approves_gives_no_role_it_does_not_give(
    client: AsyncClient, session: AsyncSession, managers: None
) -> None:
    """A role the caller does not give is a 403: the superadmin."""
    shop = await tenant(session, "Tacos Juan")
    waiting = await member(session, shop, email="luis@example.com")
    waiting.approved_at = None
    approver = await opened(session, await member(session, shop, email="jefa@example.com"))
    refused = await client.post(
        f"/api/accounts/{waiting.id}/approve", json={"role": "superadmin"}, headers=approver
    )
    assert refused.status_code == HTTPStatus.FORBIDDEN


async def test_whoever_approves_manages_the_accounts_it_reaches(
    client: AsyncClient, session: AsyncSession, managers: None
) -> None:
    """It changes the role, disables, enables and deletes them."""
    shop = await tenant(session, "Tacos Juan")
    clerk = await member(session, shop, email="luis@example.com")
    headers = await opened(session, await member(session, shop, email="jefa@example.com"))
    path = f"/api/accounts/{clerk.id}"
    given = await client.put(f"{path}/role", json={"role": "user"}, headers=headers)
    assert given.status_code == HTTPStatus.NO_CONTENT
    assert (await client.post(f"{path}/disable", headers=headers)).status_code == 204
    assert (await client.post(f"{path}/enable", headers=headers)).status_code == 204
    assert (await client.delete(path, headers=headers)).status_code == 204
    assert await session.get(Account, clerk.id, populate_existing=True) is None


async def test_approving_and_rejecting_tell_the_holder(
    client: AsyncClient, session: AsyncSession, sent: list[httpx.Request], managers: None
) -> None:
    """Each one hears it at its address, with the name of the tenant."""
    shop = await tenant(session, "Tacos Juan")
    taken = await member(session, shop, email="luis@example.com")
    left = await member(session, shop, email="eva@example.com")
    taken.approved_at = left.approved_at = None
    approver = await opened(session, await member(session, shop, email="jefa@example.com"))
    approved = await client.post(
        f"/api/accounts/{taken.id}/approve", json={"role": "user"}, headers=approver
    )
    assert approved.status_code == HTTPStatus.NO_CONTENT
    told: dict[str, Any] = json.loads(sent[-1].content)
    assert "luis@example.com" in str(told)
    assert "Tu cuenta en Tacos Juan fue aprobada" in str(told)
    gone = await client.delete(f"/api/accounts/{left.id}", headers=approver)
    assert gone.status_code == HTTPStatus.NO_CONTENT
    told = json.loads(sent[-1].content)
    assert "eva@example.com" in str(told)
    assert "Tu solicitud para unirte a Tacos Juan no fue aprobada" in str(told)


@needs_password
async def test_the_product_keeps_what_one_who_joins_writes(
    client: AsyncClient,
    session: AsyncSession,
    sent: list[httpx.Request],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """methods.joined gets the data, with the account in its tenant."""
    kept: list[tuple[UUID, UUID | None, methods.JoinData]] = []

    async def joined(_: AsyncSession, account: Account, data: methods.JoinData) -> None:
        kept.append((account.id, account.tenant_id, data))

    monkeypatch.setattr(methods, "joined", joined)
    shop = await tenant(session, "Tacos Juan")
    joining = {"email": "luis@example.com", "tenantId": str(shop.id)}
    await client.post("/api/auth/join/code", json=joining, headers={"Host": HOST})
    body = {**joining, "code": code_in(sent[-1]), "password": PASSWORD}
    missing = await client.post("/api/auth/join", json=body)
    assert missing.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    joined_now = await client.post("/api/auth/join", json={**body, "data": JOIN_DATA})
    assert joined_now.status_code == HTTPStatus.ACCEPTED
    new = await session.scalar(sa.select(Account).where(Account.email == "luis@example.com"))
    assert new is not None
    assert kept == [(new.id, shop.id, methods.JoinData.model_validate(JOIN_DATA))]


def founding(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    """Return the app of a product whose founder has the role user."""
    monkeypatch.setattr(methods, "FOUNDER_ROLE", Role.USER)
    probe = FastAPI()
    errors.install(probe)
    probe.include_router(
        api_router(
            METHODS,
            frozenset(),
            open_registration=False,
            open_roles=frozenset(),
            hold_addresses=False,
            founder_role=Role.USER,
        )
    )
    return probe


@needs_sms
@pytest.mark.parametrize("kind", ["cookie", "token"])
async def test_whoever_founds_a_tenant_signs_in_with_it(
    session: AsyncSession,
    sent: list[httpx.Request],
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
) -> None:
    """One code creates the tenant and its account, approved, in it.

    A wrong code creates nothing, and methods.founded gets the data.
    """
    kept: list[tuple[UUID | None, methods.FoundData]] = []

    async def founded(_: AsyncSession, account: Account, data: methods.FoundData) -> None:
        kept.append((account.tenant_id, data))

    monkeypatch.setattr(methods, "founded", founded)
    path = f"/api/auth/found/{kind}"
    transport = ASGITransport(app=founding(monkeypatch))
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        asked = await client.post(
            "/api/auth/found/code", json={"phone": PHONE}, headers={"Host": HOST}
        )
        assert asked.status_code == HTTPStatus.ACCEPTED
        body = {
            "phone": PHONE,
            "code": code_in(sent[-1]),
            "name": "Tacos Juan",
            "data": FOUND_DATA,
        }
        wrong = await client.post(path, json={**body, "code": "000000"})
        assert wrong.status_code == HTTPStatus.BAD_REQUEST
        founded_now = await client.post(path, json=body)
    assert founded_now.status_code == (HTTPStatus.OK if kind == "token" else HTTPStatus.NO_CONTENT)
    assert ("access_token" in founded_now.text) == (kind == "token")
    assert (sessions.COOKIE in founded_now.cookies) == (kind == "cookie")
    await scope.platform(session)
    shop = await session.scalar(sa.select(Tenant).where(Tenant.name == "Tacos Juan"))
    assert shop is not None
    assert await session.scalar(sa.select(sa.func.count()).select_from(Tenant)) == 1
    new = await session.scalar(sa.select(Account).where(Account.phone == PHONE))
    assert new is not None
    assert (new.tenant_id, new.role) == (shop.id, Role.USER)
    assert new.approved_at is not None
    row = sa.select(AccountSession.tenant_id).where(AccountSession.account_id == new.id)
    assert await session.scalar(row) == shop.id
    assert kept == [(shop.id, methods.FoundData.model_validate(FOUND_DATA))]


@needs_sms
async def test_whoever_has_an_account_in_a_tenant_founds_another(
    session: AsyncSession, sent: list[httpx.Request], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The founder of a second tenant has a second account.

    The address of an account without a tenant founds none.
    """
    first = await tenant(session, "Tacos Juan")
    await member(session, first, phone=PHONE)
    await member(session, None, phone="+56221234568")
    transport = ASGITransport(app=founding(monkeypatch))
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        platform = {"phone": "+56221234568"}
        refused = await client.post("/api/auth/found/code", json=platform, headers={"Host": HOST})
        assert refused.status_code == HTTPStatus.CONFLICT
        await client.post("/api/auth/found/code", json={"phone": PHONE}, headers={"Host": HOST})
        body = {
            "phone": PHONE,
            "code": code_in(sent[-1]),
            "name": "Farmacia Sol",
            "data": FOUND_DATA,
        }
        assert (await client.post("/api/auth/found/token", json=body)).status_code == HTTPStatus.OK
    await scope.platform(session)
    found = await session.scalars(sa.select(Account.tenant_id).where(Account.phone == PHONE))
    second = await session.scalar(sa.select(Tenant.id).where(Tenant.name == "Farmacia Sol"))
    assert set(found) == {first.id, second}


async def test_whoever_recovers_gives_an_address_only_in_its_tenant(
    client: AsyncClient, session: AsyncSession, managers: None
) -> None:
    """One of another tenant is a 404, as one that does not exist."""
    shop, other = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    mine = await member(session, shop, email="luis@example.com")
    theirs = await member(session, other, email="eva@example.com")
    headers = await opened(session, await member(session, shop, email="jefa@example.com"))
    given = await client.put(
        f"/api/accounts/{mine.id}/email", json={"email": "luis2@example.com"}, headers=headers
    )
    assert given.status_code == HTTPStatus.NO_CONTENT
    assert (await session.get_one(Account, mine.id, populate_existing=True)).email == (
        "luis2@example.com"
    )
    hidden = await client.put(
        f"/api/accounts/{theirs.id}/email", json={"email": "eva2@example.com"}, headers=headers
    )
    assert hidden.status_code == HTTPStatus.NOT_FOUND


async def test_the_account_of_a_tenant_lists_only_its_tenant(
    client: AsyncClient, session: AsyncSession, managers: None
) -> None:
    """Asking for another tenant is a 403."""
    shop, other = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    await member(session, other, email="eva@example.com")
    headers = await opened(session, await member(session, shop, email="jefa@example.com"))
    listed = (await client.get("/api/accounts", headers=headers)).json()
    assert [row["email"] for row in listed["items"]] == ["jefa@example.com"]
    asked = await client.get(f"/api/accounts?tenantId={other.id}", headers=headers)
    assert asked.status_code == HTTPStatus.FORBIDDEN


async def test_an_account_without_permissions_manages_no_account(
    client: AsyncClient, session: AsyncSession
) -> None:
    """A role of a tenant without approve or recover gets 403."""
    shop = await tenant(session, "Tacos Juan")
    headers = await opened(session, await member(session, shop))
    assert (await client.get("/api/accounts", headers=headers)).status_code == 403


async def test_the_superadmin_is_no_role_of_a_tenant(
    client: AsyncClient, session: AsyncSession
) -> None:
    """An account of a tenant is no superadmin: a 409."""
    headers = await opened(session, await superadmin(session))
    shop = await tenant(session, "Tacos Juan")
    holder = await member(session, shop)
    given = await client.put(
        f"/api/accounts/{holder.id}/role", json={"role": "superadmin"}, headers=headers
    )
    assert given.status_code == HTTPStatus.CONFLICT


async def test_the_superadmin_approves_in_any_tenant(
    client: AsyncClient, session: AsyncSession
) -> None:
    """The first administrator of a tenant waits for the superadmin."""
    headers = await opened(session, await superadmin(session))
    shop = await tenant(session, "Tacos Juan")
    first = await member(session, shop)
    first.approved_at = None
    await session.flush()
    approved = await client.post(
        f"/api/accounts/{first.id}/approve", json={"role": "user"}, headers=headers
    )
    assert approved.status_code == HTTPStatus.NO_CONTENT
    row = await session.get_one(Account, first.id, populate_existing=True)
    assert row.approved_at is not None
    assert datetime.now(UTC) - row.approved_at < timedelta(minutes=1)


async def test_a_row_of_an_account_carries_its_tenant(session: AsyncSession) -> None:
    """The authenticator and the push take the tenant, and no other."""
    shop, other = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    holder = await member(session, shop)
    assert (await session.get_one(Password, holder.id)).tenant_id == shop.id
    issued = await sessions.open_app(session, holder, CLIENT, "es")
    session.add(PushFid(session_id=issued.session_id, fid="f" * 22, language="es"))
    await session.flush()
    assert (await session.get_one(PushFid, issued.session_id)).tenant_id == shop.id
    await scope.platform(session)
    moved = sa.update(Password).where(Password.account_id == holder.id).values(tenant_id=other.id)
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(moved)
    await scope.tenant(session, other.id)
    assert await session.get(Password, holder.id, populate_existing=True) is None


async def test_a_tenant_reads_and_writes_only_its_rows(session: AsyncSession) -> None:
    """No tenant sees the rows without one; no scope, an error."""
    shop, other = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    mine = await member(session, shop)
    theirs = await member(session, other)
    platform = await member(session, None, email="otra@example.com")
    emails = sa.select(Account.id).execution_options(populate_existing=True)
    await scope.tenant(session, shop.id)
    assert set(await session.scalars(emails)) == {mine.id}
    moved = await session.scalars(
        sa.update(Account)
        .where(Account.id == theirs.id)
        .values(language="en")
        .returning(Account.id)
    )
    assert list(moved) == []
    intruder = sa.insert(Account).values(
        tenant_id=other.id, email="eva@example.com", role=Role.USER, language="es"
    )
    with pytest.raises(DBAPIError):
        async with session.begin_nested():
            await session.execute(intruder)
    await scope.tenant(session, None)
    assert set(await session.scalars(emails)) == {platform.id}
    await scope.clear(session)
    with pytest.raises(DBAPIError):
        async with session.begin_nested():
            await session.execute(emails)
    await scope.platform(session)
    assert set(await session.scalars(emails)) == {mine.id, theirs.id, platform.id}


async def test_crossing_the_tenants_lasts_only_the_search(session: AsyncSession) -> None:
    """The scope before comes back after the search."""
    shop, other = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    mine = await member(session, shop)
    await member(session, other)
    emails = sa.select(Account.id).execution_options(populate_existing=True)
    await scope.tenant(session, shop.id)
    async with scope.crossing(session):
        assert len(list(await session.scalars(emails))) == 2
    assert set(await session.scalars(emails)) == {mine.id}


async def test_the_policy_holds_without_the_filter_of_the_code(
    client: AsyncClient,
    session: AsyncSession,
    managers: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A route that forgets the tenant still lists only its own."""
    shop, other = await tenant(session, "Tacos Juan"), await tenant(session, "Farmacia Sol")
    await member(session, other, email="eva@example.com")
    await member(session, None, email="otra@example.com")
    headers = await opened(session, await member(session, shop, email="jefa@example.com"))

    def forgotten(*_: object) -> None:
        """Name no tenant, as a route that forgot it."""

    monkeypatch.setattr(accounts, "tenant_of", forgotten)
    listed = (await client.get("/api/accounts", headers=headers)).json()
    assert [row["email"] for row in listed["items"]] == ["jefa@example.com"]
