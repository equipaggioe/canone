"""The divisions of a tenant: their link, their people, their limits."""

import json
import re
from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
import sqlalchemy as sa
from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import errors, methods
from app.config import settings
from app.enums import Method, Permission, Role
from app.errors import DIVISION_DISABLED, AppError
from app.main import api_router
from app.methods import METHODS
from app.models.account.account import Account
from app.models.account.account_session import AccountSession
from app.models.account.division import Division
from app.models.account.role_permission import RolePermission
from app.models.account.tenant import Tenant
from app.schemas.held_addresses import HeldSearch
from app.services import accounts, divisions, roles, scope, sessions
from app.services.sessions import Client, Principal
from tests.conftest import JOIN_DATA, OPEN_JOIN_DATA

CLIENT = Client("127.0.0.1", "test")
EMAIL = "luis@example.com"
PHONE = "+56221234567"
PASSWORD = "Correct horse battery"
HOST = settings.domain
needs_password = pytest.mark.skipif(
    Method.PASSWORD not in METHODS, reason="the product offers no password"
)
needs_sms = pytest.mark.skipif(Method.SMS not in METHODS, reason="the product offers no SMS code")


@pytest.fixture(autouse=True)
def every_method(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give a user every method of the product, as the template does."""
    monkeypatch.setattr(methods, "USER_METHODS", methods.METHODS)


@pytest.fixture
async def managers(session: AsyncSession) -> None:
    """Give the role user both permissions, as one that manages."""
    for permission in (Permission.APPROVE, Permission.RECOVER):
        session.add(RolePermission(role=Role.USER, permission=permission))
    await session.flush()


async def tenant(session: AsyncSession, name: str = "Tacos Juan") -> Tenant:
    """Create a tenant."""
    row = Tenant(name=name)
    session.add(row)
    await session.flush()
    return row


async def division(session: AsyncSession, of: Tenant, name: str) -> Division:
    """Create a division of a tenant."""
    row = Division(tenant_id=of.id, name=name)
    session.add(row)
    await session.flush()
    return row


async def member(
    session: AsyncSession, of: Tenant, within: Division | None, email: str
) -> Account:
    """Create an account of a tenant, or of one of its divisions."""
    row = Account(
        tenant_id=of.id,
        division_id=within.id if within else None,
        email=email,
        role=Role.USER,
        language="es",
    )
    session.add(row)
    await session.flush()
    return row


async def opened(session: AsyncSession, account: Account) -> dict[str, str]:
    """Open an app session; the test goes on across the tenants."""
    issued = await sessions.open_app(session, account, CLIENT, "es")
    await session.flush()
    await scope.platform(session)
    return {"Authorization": f"Bearer {issued.access_token}"}


def principal(account: Account) -> Principal:
    """Build who calls, through a session of its own."""
    return Principal(account=account, session=AccountSession(id=uuid4()))


def only_within(_: Role, division_id: UUID | None) -> bool:
    """Take every role for one of a division."""
    return division_id is not None


def code_in(request: httpx.Request) -> str:
    """Read the code of an email or an SMS."""
    sent: dict[str, Any] = json.loads(request.content)
    found = re.search(r"\d{6}", sent.get("text") or sent["body"])
    assert found is not None
    return found[0]


async def test_a_division_is_of_the_tenant_of_its_accounts(session: AsyncSession) -> None:
    """Neither one of another tenant, nor one without a tenant."""
    shop, other = await tenant(session), await tenant(session, "Farmacia Sol")
    north = await division(session, shop, "Norte")
    await member(session, shop, north, EMAIL)
    for tenant_id in (other.id, None):
        row = sa.insert(Account).values(
            tenant_id=tenant_id,
            division_id=north.id,
            email="eva@example.com",
            role=Role.USER,
            language="es",
        )
        with pytest.raises(IntegrityError):
            async with session.begin_nested():
                await session.execute(row)


@needs_password
async def test_the_link_of_a_division_leaves_the_account_in_it(
    client: AsyncClient, session: AsyncSession, sent: list[httpx.Request], managers: None
) -> None:
    """The link names it, and whoever approves in it sees who waits."""
    shop = await tenant(session)
    north, south = [await division(session, shop, name) for name in ("Norte", "Sur")]
    named = await client.get(f"/api/auth/join/{shop.id}?divisionId={north.id}")
    assert named.json() == {"name": "Tacos Juan", "division": "Norte", "openRoles": []}
    joining = {"email": EMAIL, "tenantId": str(shop.id), "divisionId": str(north.id)}
    asked = await client.post("/api/auth/join/code", json=joining, headers={"Host": HOST})
    assert asked.status_code == HTTPStatus.ACCEPTED
    body = {**joining, "code": code_in(sent[-1]), "password": PASSWORD, "data": JOIN_DATA}
    # The code is of its link: with another, it creates nothing.
    moved = await client.post("/api/auth/join", json={**body, "divisionId": str(south.id)})
    assert moved.status_code == HTTPStatus.BAD_REQUEST
    assert (await client.post("/api/auth/join", json=body)).status_code == HTTPStatus.ACCEPTED
    new = await session.scalar(sa.select(Account).where(Account.email == EMAIL))
    assert new is not None
    assert (new.tenant_id, new.division_id, new.approved_at) == (shop.id, north.id, None)
    for within, sees in ((north, True), (south, False), (None, True)):
        name = within.name if within else "todo"
        headers = await opened(
            session, await member(session, shop, within, f"{name.lower()}@example.com")
        )
        waiting = (await client.get("/api/accounts?pending=true", headers=headers)).json()
        assert [row["email"] for row in waiting["items"]] == [EMAIL] * sees


async def test_a_link_takes_no_division_of_another_tenant_nor_a_disabled_one(
    client: AsyncClient, session: AsyncSession
) -> None:
    """Each is a 404, as one that does not exist."""
    shop, other = await tenant(session), await tenant(session, "Farmacia Sol")
    theirs = await division(session, other, "Sur")
    closed = await division(session, shop, "Norte")
    closed.disabled_at = datetime.now(UTC)
    await session.flush()
    for division_id in (theirs.id, closed.id, uuid4()):
        named = await client.get(f"/api/auth/join/{shop.id}?divisionId={division_id}")
        assert named.status_code == HTTPStatus.NOT_FOUND
        joining = {"email": EMAIL, "tenantId": str(shop.id), "divisionId": str(division_id)}
        asked = await client.post("/api/auth/join/code", json=joining, headers={"Host": HOST})
        assert asked.status_code == HTTPStatus.NOT_FOUND


async def test_whoever_is_of_a_division_manages_only_its_people(
    client: AsyncClient, session: AsyncSession, managers: None
) -> None:
    """Another division, and the whole tenant, are a 404 or a 403."""
    shop = await tenant(session)
    north, south = [await division(session, shop, name) for name in ("Norte", "Sur")]
    mine = await member(session, shop, north, "luis@example.com")
    theirs = await member(session, shop, south, "eva@example.com")
    whole = await member(session, shop, None, "jefa@example.com")
    headers = await opened(session, await member(session, shop, north, "ana@example.com"))
    listed = (await client.get("/api/accounts", headers=headers)).json()
    assert {row["email"] for row in listed["items"]} == {"luis@example.com", "ana@example.com"}
    asked = await client.get(f"/api/accounts?divisionId={south.id}", headers=headers)
    assert asked.status_code == HTTPStatus.FORBIDDEN
    for target in (theirs, whole):
        path = f"/api/accounts/{target.id}"
        for method, route, body in (
            ("POST", "/approve", {"role": "user"}),
            ("POST", "/disable", None),
            ("PUT", "/email", {"email": "otra@example.com"}),
            ("PUT", "/role", {"role": "user"}),
            ("DELETE", "", None),
        ):
            hidden = await client.request(method, path + route, json=body, headers=headers)
            assert hidden.status_code == HTTPStatus.NOT_FOUND, (method, route)
    done = await client.post(f"/api/accounts/{mine.id}/disable", headers=headers)
    assert done.status_code == HTTPStatus.NO_CONTENT


async def test_whoever_is_of_the_whole_tenant_manages_its_divisions(
    client: AsyncClient, session: AsyncSession, managers: None
) -> None:
    """It lists them all, or one, and approves in any."""
    shop = await tenant(session)
    north, south = [await division(session, shop, name) for name in ("Norte", "Sur")]
    first = await member(session, shop, north, "luis@example.com")
    first.approved_at = None
    await member(session, shop, south, "eva@example.com")
    headers = await opened(session, await member(session, shop, None, "jefa@example.com"))
    assert len((await client.get("/api/accounts", headers=headers)).json()["items"]) == 3
    listed = await client.get(f"/api/accounts?divisionId={north.id}", headers=headers)
    assert [row["divisionId"] for row in listed.json()["items"]] == [str(north.id)]
    approved = await client.post(
        f"/api/accounts/{first.id}/approve", json={"role": "user"}, headers=headers
    )
    assert approved.status_code == HTTPStatus.NO_CONTENT


async def test_a_role_goes_only_with_its_own_kind_of_account(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One of a division needs one, and one of the tenant, none."""
    shop = await tenant(session)
    north = await division(session, shop, "Norte")
    owner = principal(Account(id=uuid4(), role=Role.SUPERADMIN))
    monkeypatch.setattr(roles, "fits", only_within)
    inside = await member(session, shop, north, "luis@example.com")
    outside = await member(session, shop, None, "eva@example.com")
    inside.approved_at = outside.approved_at = None
    with pytest.raises(HTTPException) as refused:
        await accounts.approve(session, owner, outside, Role.USER, CLIENT)
    assert refused.value.status_code == HTTPStatus.CONFLICT
    await accounts.approve(session, owner, inside, Role.USER, CLIENT)
    assert inside.approved_at is not None


async def test_the_role_of_a_division_never_reaches_the_whole_tenant(
    session: AsyncSession, managers: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without a division it has no permission, and in one, only its.

    Not even if a row of role_permission says so.
    """
    shop = await tenant(session)
    north = await division(session, shop, "Norte")
    monkeypatch.setattr(methods, "DIVISION_ROLES", frozenset({Role.USER}))
    monkeypatch.setattr(methods, "DIVISION_PERMISSIONS", frozenset({Permission.APPROVE}))
    inside = await member(session, shop, north, "luis@example.com")
    outside = await member(session, shop, None, "eva@example.com")
    assert await roles.of(session, inside) == {Permission.APPROVE}
    assert await roles.of(session, outside) == set()


@pytest.mark.parametrize(
    ("division_role", "within", "expected"),
    [(True, True, True), (True, False, False), (False, True, False), (False, False, True)],
)
def test_a_role_fits_by_its_division(
    monkeypatch: pytest.MonkeyPatch, division_role: bool, within: bool, expected: bool
) -> None:
    """The role of who waits fits any account."""
    role = Role.SUPERADMIN
    monkeypatch.setattr(
        methods, "DIVISION_ROLES", frozenset({role}) if division_role else frozenset()
    )
    division_id = uuid4() if within else None
    assert roles.fits(role, division_id) == expected
    assert roles.fits(Role.USER, division_id)


@needs_sms
async def test_an_open_role_joins_only_by_a_link_of_its_kind(
    session: AsyncSession, sent: list[httpx.Request], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Another link is a 422 on the role, and leaves the code."""
    open_roles = frozenset({Role.USER})
    monkeypatch.setattr(methods, "OPEN_ROLES", open_roles)
    monkeypatch.setattr(roles, "fits", only_within)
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
    shop = await tenant(session)
    joining = {"phone": PHONE, "tenantId": str(shop.id)}
    async with AsyncClient(transport=ASGITransport(app=probe), base_url="http://test") as client:
        await client.post("/api/auth/join/code", json=joining, headers={"Host": HOST})
        body = {**joining, "code": code_in(sent[-1]), "data": OPEN_JOIN_DATA, "role": "user"}
        for _ in range(4):
            refused = await client.post("/api/auth/join/token", json=body)
            assert refused.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
            assert [error["pointer"] for error in refused.json()["errors"]] == ["/role"]


@needs_sms
async def test_a_division_opens_its_link_to_the_open_roles(
    session: AsyncSession, sent: list[httpx.Request], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Closed it is a 403 that leaves the code; open, they come in."""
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
    shop = await tenant(session)
    north = await division(session, shop, "Norte")
    caller = principal(await member(session, shop, None, "jefa@example.com"))
    joining = {"phone": PHONE, "tenantId": str(shop.id), "divisionId": str(north.id)}
    link = f"/api/auth/join/{shop.id}?divisionId={north.id}"
    async with AsyncClient(transport=ASGITransport(app=probe), base_url="http://test") as client:
        assert (await client.get(link)).json()["openRoles"] == []
        await scope.platform(session)
        await client.post("/api/auth/join/code", json=joining, headers={"Host": HOST})
        body = {**joining, "code": code_in(sent[-1]), "data": OPEN_JOIN_DATA, "role": "user"}
        for _ in range(4):
            refused = await client.post("/api/auth/join/token", json=body)
            assert refused.status_code == HTTPStatus.FORBIDDEN
        await scope.platform(session)
        divisions.open_link(session, caller, north, CLIENT, opened=True)
        await session.flush()
        assert (await client.get(link)).json()["openRoles"] == ["user"]
        joined = await client.post("/api/auth/join/token", json=body)
    assert joined.status_code == HTTPStatus.OK
    await scope.platform(session)
    new = await session.scalar(sa.select(Account).where(Account.phone == PHONE))
    assert new is not None
    assert new.division_id == north.id
    assert new.approved_at is not None


async def test_disabling_a_division_closes_its_sessions(
    client: AsyncClient, session: AsyncSession
) -> None:
    """Its accounts stay out until it is enabled; the others go on."""
    shop = await tenant(session)
    north, south = [await division(session, shop, name) for name in ("Norte", "Sur")]
    mine = await member(session, shop, north, "luis@example.com")
    inside = await opened(session, mine)
    outside = await opened(session, await member(session, shop, south, "eva@example.com"))
    caller = principal(await member(session, shop, None, "jefa@example.com"))
    await divisions.disable(session, caller, north, CLIENT)
    await session.flush()
    assert (await client.get("/api/account", headers=inside)).status_code == 401
    assert (await client.get("/api/account", headers=outside)).status_code == 200
    with pytest.raises(AppError) as refused:
        await sessions.open_app(session, mine, CLIENT, "es")
    assert refused.value.problem == DIVISION_DISABLED
    await scope.platform(session)
    await divisions.enable(session, caller, north, CLIENT)
    await session.flush()
    shown = await client.get("/api/account", headers=await opened(session, mine))
    assert shown.json()["division"] == {"id": str(north.id), "name": "Norte"}


async def test_a_session_of_a_disabled_division_is_worth_nothing(
    client: AsyncClient, session: AsyncSession
) -> None:
    """One that raced with the disabling neither calls nor refreshes."""
    shop = await tenant(session)
    north = await division(session, shop, "Norte")
    mine = await member(session, shop, north, "luis@example.com")
    issued = await sessions.open_app(session, mine, CLIENT, "es")
    await scope.platform(session)
    north.disabled_at = datetime.now(UTC)
    await session.flush()
    headers = {"Authorization": f"Bearer {issued.access_token}"}
    assert (await client.get("/api/account", headers=headers)).status_code == 401
    form = {"grant_type": "refresh_token", "refresh_token": issued.refresh_token}
    refused = await client.post("/api/auth/token", data=form)
    assert refused.json() == {"error": "invalid_grant"}


async def test_whoever_is_of_a_division_frees_no_held_address(
    session: AsyncSession, managers: None
) -> None:
    """The address held is of the whole tenant: it says no division."""
    shop = await tenant(session)
    north = await division(session, shop, "Norte")
    caller = principal(await member(session, shop, north, "luis@example.com"))
    with pytest.raises(HTTPException) as refused:
        await accounts.find_held(session, caller, HeldSearch(email="eva@example.com"))
    assert refused.value.status_code == HTTPStatus.FORBIDDEN
