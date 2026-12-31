"""The permissions of each role, and the roles an account gives."""

from enum import StrEnum
from http import HTTPStatus
from typing import Annotated, cast
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from fastapi import Depends, FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app import methods
from app.dependencies import permitted
from app.enums import Permission, Role
from app.models.account.account import Account
from app.models.account.account_session import AccountSession
from app.models.account.role_permission import RolePermission
from app.models.account.tenant import Tenant
from app.models.event.event_log import EventLog
from app.seeders.role_permissions import seed_role_permissions
from app.services import accounts, roles, scope, sessions
from app.services.sessions import Client, Principal

CLIENT = Client("127.0.0.1", "test")
APPROVE, RECOVER = Permission.APPROVE, Permission.RECOVER


class Staff(StrEnum):
    """Roles of a product, to weigh the permissions of each."""

    ADMIN = "admin"
    CLERK = "clerk"
    HR = "hr"
    MANAGER = "manager"


# A product declares them in Role; these stand for them.
ADMIN, CLERK, HR, MANAGER = (
    cast(Role, role) for role in (Staff.ADMIN, Staff.CLERK, Staff.HR, Staff.MANAGER)
)
GRANTED: roles.Granted = {
    ADMIN: frozenset({APPROVE, RECOVER}),
    HR: frozenset({APPROVE}),
    MANAGER: frozenset({RECOVER}),
}


@pytest.fixture
def staff(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give the roles of a product their permissions."""

    async def load(_: AsyncSession) -> roles.Granted:
        return GRANTED

    monkeypatch.setattr(roles, "load", load)


def one(role: Role, tenant_id: UUID | None = None, division_id: UUID | None = None) -> Account:
    """Build an account, without writing it."""
    return Account(id=uuid4(), tenant_id=tenant_id, division_id=division_id, role=role)


async def opened(session: AsyncSession, role: Role, email: str) -> dict[str, str]:
    """Create an account and open its session; return its header.

    A user is of a tenant. The test goes on across the tenants.
    """
    shop = Tenant(name="Tacos Juan") if role != Role.SUPERADMIN else None
    if shop is not None:
        session.add(shop)
        await session.flush()
    row = Account(tenant_id=shop.id if shop else None, email=email, role=role, language="es")
    session.add(row)
    await session.flush()
    issued = await sessions.open_app(session, row, CLIENT, "es")
    await session.flush()
    await scope.platform(session)
    return {"Authorization": f"Bearer {issued.access_token}"}


@pytest.mark.usefixtures("staff")
async def test_a_role_gives_and_reaches_only_roles_whose_permissions_it_has(
    session: AsyncSession,
) -> None:
    """Nobody gives the superadmin, who gives any other."""
    shop = uuid4()
    owner, admin, hr = one(Role.SUPERADMIN), one(ADMIN, shop), one(HR, shop)
    for giver, role, expected in (
        (hr, CLERK, True),
        (hr, HR, True),
        (hr, ADMIN, False),
        (admin, HR, True),
        (admin, ADMIN, True),
        (owner, ADMIN, True),
        (owner, Role.SUPERADMIN, False),
    ):
        assert await roles.grants(session, giver, role) == expected, (giver.role, role)
    assert await roles.reaches(session, hr, one(CLERK, shop))
    assert not await roles.reaches(session, hr, one(ADMIN, shop))
    assert not await roles.reaches(session, hr, one(CLERK, uuid4()))
    assert not await roles.reaches(session, hr, hr)
    assert await roles.reaches(session, owner, one(ADMIN, shop))
    assert await roles.of(session, hr) == {APPROVE}
    assert await roles.of(session, owner) == set(Permission)


@pytest.mark.usefixtures("staff")
async def test_two_roles_with_different_permissions_do_not_give_each_other(
    session: AsyncSession,
) -> None:
    """As many permissions, but others: only whoever has all of both."""
    shop = uuid4()
    hr, manager, admin = one(HR, shop), one(MANAGER, shop), one(ADMIN, shop)
    for actor, target in ((hr, manager), (manager, hr)):
        assert not await roles.grants(session, actor, target.role)
        assert not await roles.reaches(session, actor, target)
    for target in (hr, manager):
        assert await roles.grants(session, admin, target.role)
        assert await roles.reaches(session, admin, target)


@pytest.mark.usefixtures("staff")
async def test_whoever_approves_gives_only_a_role_it_gives(session: AsyncSession) -> None:
    """A role with a permission the caller has not is a 403."""
    shop = uuid4()
    principal = Principal(account=one(HR, shop), session=AccountSession(id=uuid4()))
    for role in (ADMIN, MANAGER):
        with pytest.raises(HTTPException) as refused:
            await accounts.set_role(session, principal, one(CLERK, shop), role, CLIENT)
        assert refused.value.status_code == HTTPStatus.FORBIDDEN


async def test_the_first_permissions_are_written_only_once(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A deployment leaves what the superadmin changed since."""
    monkeypatch.setattr(methods, "PERMISSIONS", {Role.USER: frozenset({APPROVE, RECOVER})})
    await session.execute(sa.delete(RolePermission))
    await seed_role_permissions(session)
    assert await roles.load(session) == {Role.USER: {APPROVE, RECOVER}}
    await session.execute(sa.delete(RolePermission).where(RolePermission.permission == RECOVER))
    await seed_role_permissions(session)
    assert await roles.load(session) == {Role.USER: {APPROVE}}


async def test_a_superadmin_changes_the_permissions_of_a_role(
    client: AsyncClient, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It rules from the next request, and each change is an event."""

    def anything(_: Role) -> frozenset[Permission]:
        """Let the only role of the template take them all."""
        return frozenset(Permission)

    monkeypatch.setattr(roles, "assignable", anything)
    await session.execute(sa.delete(RolePermission))
    owner = await opened(session, Role.SUPERADMIN, "dueno@example.com")
    clerk = await opened(session, Role.USER, "ana@example.com")
    path = "/api/roles/user/permissions/approve"
    assert (await client.get("/api/accounts", headers=clerk)).status_code == HTTPStatus.FORBIDDEN
    for _ in range(2):
        assert (await client.put(path, headers=owner)).status_code == HTTPStatus.NO_CONTENT
    assert (await client.get("/api/accounts", headers=clerk)).status_code == HTTPStatus.OK
    mine = (await client.get("/api/account", headers=clerk)).json()
    assert (mine["permissions"], mine["tenant"]["name"]) == (["approve"], "Tacos Juan")
    assert mine["division"] is None
    assert (await client.delete(path, headers=owner)).status_code == HTTPStatus.NO_CONTENT
    assert (await client.delete(path, headers=owner)).status_code == HTTPStatus.NOT_FOUND
    assert (await client.get("/api/accounts", headers=clerk)).status_code == HTTPStatus.FORBIDDEN
    logged = await session.scalars(
        sa.select(EventLog.details)
        .where(EventLog.action == "privilege_permissions_changed")
        .order_by(EventLog.id)
    )
    assert [row["granted"] for row in logged] == [True, False]


async def test_only_a_superadmin_changes_the_permissions(
    client: AsyncClient, session: AsyncSession
) -> None:
    """Whoever approves sees the roles it gives, and changes none."""
    await session.execute(sa.delete(RolePermission))
    session.add(RolePermission(role=Role.USER, permission=APPROVE))
    clerk = await opened(session, Role.USER, "ana@example.com")
    path = "/api/roles/user/permissions/recover"
    assert (await client.put(path, headers=clerk)).status_code == HTTPStatus.FORBIDDEN
    assert (await client.delete(path, headers=clerk)).status_code == HTTPStatus.FORBIDDEN
    listed = (await client.get("/api/roles", headers=clerk)).json()
    assert "user" in [row["role"] for row in listed["items"]]
    assert "superadmin" not in [row["role"] for row in listed["items"]]


async def test_a_role_takes_only_the_permissions_it_may_have(
    client: AsyncClient, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """None to the superadmin nor to who waits.

    An open role never manages accounts, even if a row says so.
    """
    owner = await opened(session, Role.SUPERADMIN, "dueno@example.com")
    for role in ("superadmin", "user"):
        given = await client.put(f"/api/roles/{role}/permissions/approve", headers=owner)
        assert given.status_code == HTTPStatus.CONFLICT
    assert roles.assignable(CLERK) == set(Permission)
    monkeypatch.setattr(methods, "OPEN_ROLES", frozenset({CLERK}))
    managing = {APPROVE, RECOVER}
    assert roles.assignable(CLERK) == set(Permission) - managing
    assert roles.held({CLERK: frozenset(Permission)}, CLERK) == set(Permission) - managing


async def test_the_roles_are_paged(client: AsyncClient, session: AsyncSession) -> None:
    """A page of one goes on with the next role, until the last."""
    owner = await opened(session, Role.SUPERADMIN, "dueno@example.com")
    found: list[str] = []
    token = ""
    while True:
        params = {"pageSize": 1, "pageToken": token}
        page = (await client.get("/api/roles", params=params, headers=owner)).json()
        found += [row["role"] for row in page["items"]]
        token = page["nextPageToken"]
        if not token:
            break
    assert found == [role for role in Role if role != Role.SUPERADMIN]


async def test_a_route_asks_for_a_permission(session: AsyncSession) -> None:
    """Without it a 403; the superadmin has them all."""
    probe = FastAPI()

    @probe.get("/probe")
    async def answer(_: Annotated[Principal, Depends(permitted(RECOVER))]) -> None:
        """Answer whoever has the permission."""

    await session.execute(sa.delete(RolePermission))
    owner = await opened(session, Role.SUPERADMIN, "dueno@example.com")
    clerk = await opened(session, Role.USER, "ana@example.com")
    async with AsyncClient(transport=ASGITransport(app=probe), base_url="http://test") as client:
        assert (await client.get("/probe", headers=owner)).status_code == HTTPStatus.OK
        assert (await client.get("/probe", headers=clerk)).status_code == HTTPStatus.FORBIDDEN
        await scope.platform(session)
        session.add(RolePermission(role=Role.USER, permission=RECOVER))
        await session.flush()
        assert (await client.get("/probe", headers=clerk)).status_code == HTTPStatus.OK
