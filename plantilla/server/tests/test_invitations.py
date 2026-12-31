"""The invitations: who invites, the link, and the account it makes."""

import json
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
import sqlalchemy as sa
from fastapi import HTTPException
from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app import errors, methods
from app.config import settings
from app.enums import Method, Permission, Role
from app.methods import METHODS
from app.models.account.account import Account
from app.models.account.account_session import AccountSession
from app.models.account.division import Division
from app.models.account.invitation import FAILURES, Invitation
from app.models.account.role_permission import RolePermission
from app.models.account.tenant import Tenant
from app.models.event.event_log import EventLog
from app.services import invitations, limits, scope, sessions
from app.services.sessions import Client
from tests.authenticator import UP, Authenticator
from tests.conftest import ACCEPT_DATA, INVITE_DATA

CLIENT = Client("127.0.0.1", "test")
PHONE = "+56221234567"
EMAIL = "luis@example.com"
needs_sms = pytest.mark.skipif(Method.SMS not in METHODS, reason="the product offers no SMS code")
needs_passkey = pytest.mark.skipif(
    Method.PASSKEY not in METHODS, reason="the product offers no passkey"
)


@pytest.fixture(autouse=True)
def every_method(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give a user every method of the product, as the template does."""
    monkeypatch.setattr(methods, "USER_METHODS", methods.METHODS)


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Move the clock of the limits by hand."""
    moment = [limits.now()]
    monkeypatch.setattr(limits, "now", lambda: moment[0])
    return moment


@pytest.fixture
async def shop(session: AsyncSession) -> Tenant:
    """Create a tenant, whose role user approves."""
    row = Tenant(name="Tacos Juan")
    session.add(row)
    session.add(RolePermission(role=Role.USER, permission=Permission.APPROVE))
    await session.flush()
    return row


async def division(session: AsyncSession, of: Tenant, name: str) -> Division:
    """Create a division of a tenant."""
    row = Division(tenant_id=of.id, name=name)
    session.add(row)
    await session.flush()
    return row


async def opened(
    session: AsyncSession, of: Tenant | None, within: Division | None = None
) -> dict[str, str]:
    """Open the session of a new account; a superadmin if of none."""
    row = Account(
        tenant_id=of.id if of else None,
        division_id=within.id if within else None,
        email=f"{uuid4()}@example.com",
        role=Role.USER if of else Role.SUPERADMIN,
        language="es",
    )
    session.add(row)
    await session.flush()
    issued = await sessions.open_app(session, row, CLIENT, "es")
    await session.flush()
    await scope.platform(session)
    return {"Authorization": f"Bearer {issued.access_token}", "Accept-Language": "es"}


async def invite(
    client: AsyncClient, headers: dict[str, str], invitation_id: UUID | None = None, **body: object
) -> Response:
    """Invite the phone, with the role user, unless body says so."""
    wanted = {"phone": PHONE, "role": "user", "data": INVITE_DATA, **body}
    path = f"/api/invitations/{invitation_id or uuid4()}"
    return await client.put(path, json=wanted, headers=headers)


def text_of(request: httpx.Request) -> str:
    """Read the text of a message sent."""
    found: dict[str, Any] = json.loads(request.content)
    return str(found.get("text") or found["body"])


def token_in(request: httpx.Request) -> str:
    """Read the token of the link of a message."""
    link = f"https://{settings.domain}{methods.INVITATION_PAGE}#"
    return text_of(request).partition(link)[2]


async def show(client: AsyncClient, token: str) -> Response:
    """Open the link."""
    return await client.post("/api/auth/invitation", json={"token": token})


async def accept(
    client: AsyncClient, token: str, kind: str = "token", **authenticator: object
) -> Response:
    """Accept the invitation."""
    body = {"token": token, "data": ACCEPT_DATA, **authenticator}
    return await client.post(f"/api/auth/invitation/{kind}", json=body)


async def invited(session: AsyncSession, phone: str = PHONE) -> Account | None:
    """Return the account of the invited one, if there is one."""
    await scope.platform(session)
    return await session.scalar(sa.select(Account).where(Account.phone == phone))


def never(_: methods.InviteData, __: methods.AcceptData) -> bool:
    """Take no answer."""
    return False


def always(_: methods.InviteData, __: methods.AcceptData) -> bool:
    """Take any answer."""
    return True


@needs_sms
@pytest.mark.parametrize("kind", ["cookie", "token"])
async def test_whoever_accepts_gets_an_approved_account_and_a_session(
    client: AsyncClient,
    session: AsyncSession,
    shop: Tenant,
    sent: list[httpx.Request],
    kind: str,
) -> None:
    """There is no account before, and the link works once."""
    north = await division(session, shop, "Norte")
    headers = await opened(session, shop)
    created = await invite(client, headers, divisionId=str(north.id))
    assert created.status_code == HTTPStatus.CREATED
    assert (created.json()["phone"], created.json()["blocked"]) == (PHONE, False)
    assert await invited(session) is None
    token = token_in(sent[-1])
    assert (await show(client, token)).json() == {
        "tenant": "Tacos Juan",
        "division": "Norte",
        "email": None,
        "phone": PHONE,
        "role": "user",
    }
    accepted = await accept(client, token, kind)
    assert accepted.status_code == (HTTPStatus.OK if kind == "token" else HTTPStatus.NO_CONTENT)
    assert ("access_token" in accepted.text) == (kind == "token")
    assert (sessions.COOKIE in accepted.cookies) == (kind == "cookie")
    new = await invited(session)
    assert new is not None
    assert (new.tenant_id, new.division_id, new.role) == (shop.id, north.id, Role.USER)
    assert new.approved_at is not None
    row = sa.select(AccountSession.tenant_id).where(AccountSession.account_id == new.id)
    assert await session.scalar(row) == shop.id
    assert (await client.get("/api/invitations", headers=headers)).json()["items"] == []
    assert (await show(client, token)).status_code == HTTPStatus.NOT_FOUND
    assert (await accept(client, token, kind)).status_code == HTTPStatus.NOT_FOUND


async def test_the_message_names_who_invites_and_no_person(
    client: AsyncClient, session: AsyncSession, shop: Tenant, sent: list[httpx.Request]
) -> None:
    """The base keeps only the digest of its token."""
    await invite(client, await opened(session, shop))
    token = token_in(sent[-1])
    link = f"https://{settings.domain}{methods.INVITATION_PAGE}#{token}"
    assert text_of(sent[-1]) == (f"Tacos Juan te invita. Acepta en los próximos 7 días: {link}")
    row = await session.scalar(sa.select(Invitation))
    assert row is not None
    assert row.digest == invitations.digest(token)


async def test_an_invitation_repeated_is_the_same(
    client: AsyncClient,
    session: AsyncSession,
    shop: Tenant,
    sent: list[httpx.Request],
    clock: list[int],
) -> None:
    """It sends nothing; another with the ID or the address is a 409."""
    headers = await opened(session, shop)
    one = uuid4()
    first = await invite(client, headers, one)
    again = await invite(client, headers, one)
    assert (again.status_code, again.json()) == (HTTPStatus.OK, first.json())
    assert (await invite(client, headers, one, phone="+522221234567")).status_code == 409
    assert (await invite(client, headers)).status_code == HTTPStatus.CONFLICT
    assert len(sent) == 1
    # Another tenant does not see it, and its ID is taken as well.
    other = Tenant(name="Farmacia Sol")
    session.add(other)
    await session.flush()
    theirs = await opened(session, other)
    assert (await invite(client, theirs, one)).status_code == HTTPStatus.CONFLICT
    clock[0] += 61_000
    assert (await invite(client, theirs)).status_code == HTTPStatus.CREATED


async def test_whoever_has_an_account_is_not_invited(
    client: AsyncClient, session: AsyncSession, shop: Tenant
) -> None:
    """An address of the tenant is a 409."""
    session.add(Account(tenant_id=shop.id, phone=PHONE, role=Role.USER, language="es"))
    refused = await invite(client, await opened(session, shop))
    assert refused.status_code == HTTPStatus.CONFLICT


@needs_sms
async def test_the_fifth_wrong_answer_blocks_the_link(
    client: AsyncClient,
    session: AsyncSession,
    shop: Tenant,
    sent: list[httpx.Request],
    monkeypatch: pytest.MonkeyPatch,
    clock: list[int],
) -> None:
    """Sent again, it has a new link, and the one before is dead."""
    headers = await opened(session, shop)
    path = f"/api/invitations/{(await invite(client, headers)).json()['id']}"
    token = token_in(sent[-1])
    monkeypatch.setattr(methods, "matches", never)
    for _ in range(FAILURES):
        wrong = await accept(client, token)
        assert wrong.status_code == HTTPStatus.BAD_REQUEST
        assert wrong.json()["type"] == errors.INVITATION_MISMATCH.uri
    monkeypatch.setattr(methods, "matches", always)
    assert (await accept(client, token)).status_code == HTTPStatus.NOT_FOUND
    listed = (await client.get("/api/invitations", headers=headers)).json()["items"]
    assert [row["blocked"] for row in listed] == [True]
    # The message counts in the limits of its number.
    early = await client.post(f"{path}/send", headers=headers)
    assert early.status_code == HTTPStatus.TOO_MANY_REQUESTS
    clock[0] += 61_000
    again = await client.post(f"{path}/send", headers=headers)
    assert again.status_code == HTTPStatus.NO_CONTENT
    assert (await show(client, token)).status_code == HTTPStatus.NOT_FOUND
    assert (await accept(client, token_in(sent[-1]))).status_code == HTTPStatus.OK


@pytest.mark.parametrize("end", ["expired", "cancelled", "tenant", "division"])
async def test_a_link_that_ended_opens_nothing(
    client: AsyncClient,
    session: AsyncSession,
    shop: Tenant,
    sent: list[httpx.Request],
    end: str,
) -> None:
    """Seven days later, cancelled, or with who invites disabled."""
    north = await division(session, shop, "Norte")
    headers = await opened(session, shop)
    created = (await invite(client, headers, divisionId=str(north.id))).json()
    token = token_in(sent[-1])
    assert (await show(client, token)).status_code == HTTPStatus.OK
    await scope.platform(session)
    row = await session.get_one(Invitation, UUID(created["id"]), populate_existing=True)
    if end == "expired":
        left = row.expires_at - datetime.now(UTC)
        assert timedelta(days=6, hours=23) < left <= timedelta(days=7)
        row.expires_at = datetime.now(UTC)
    elif end == "cancelled":
        gone = await client.delete(f"/api/invitations/{row.id}", headers=headers)
        assert gone.status_code == HTTPStatus.NO_CONTENT
    elif end == "tenant":
        shop.disabled_at = datetime.now(UTC)
    else:
        north.disabled_at = datetime.now(UTC)
    await session.flush()
    assert (await show(client, token)).status_code == HTTPStatus.NOT_FOUND
    assert (await accept(client, token)).status_code == HTTPStatus.NOT_FOUND


async def test_whoever_is_of_a_division_invites_only_to_it(
    client: AsyncClient, session: AsyncSession, shop: Tenant
) -> None:
    """Without saying which; and it sees and cancels only its own."""
    north, south = [await division(session, shop, name) for name in ("Norte", "Sur")]
    boss, clerk = await opened(session, shop), await opened(session, shop, north)
    theirs = (await invite(client, boss, email=EMAIL, phone=None, divisionId=str(south.id))).json()
    refused = await invite(client, clerk, divisionId=str(south.id))
    assert refused.status_code == HTTPStatus.FORBIDDEN
    mine = (await invite(client, clerk)).json()
    assert (mine["tenantId"], mine["divisionId"]) == (str(shop.id), str(north.id))
    seen = (await client.get("/api/invitations", headers=clerk)).json()["items"]
    assert [row["id"] for row in seen] == [mine["id"]]
    # Both rows take the now() of the one transaction of the test.
    old = datetime.now(UTC) - timedelta(days=1)
    await session.execute(
        sa.update(Invitation).where(Invitation.id == UUID(theirs["id"])).values(created_at=old)
    )
    all_of_them = (await client.get("/api/invitations", headers=boss)).json()["items"]
    assert [row["id"] for row in all_of_them] == [theirs["id"], mine["id"]]
    hidden = await client.delete(f"/api/invitations/{theirs['id']}", headers=clerk)
    assert hidden.status_code == HTTPStatus.NOT_FOUND


async def test_only_whoever_approves_invites(
    client: AsyncClient, session: AsyncSession, shop: Tenant
) -> None:
    """Freshly authenticated, to its tenant, with a role it gives."""
    headers = await opened(session, shop)
    other = Tenant(name="Farmacia Sol")
    session.add(other)
    await session.flush()
    assert (await invite(client, headers, tenantId=str(other.id))).status_code == 403
    assert (await invite(client, headers, role="superadmin")).status_code == 409
    moment = datetime.now(UTC) - timedelta(minutes=6)
    await session.execute(sa.update(AccountSession).values(authenticated_at=moment))
    old = await invite(client, headers)
    assert old.json()["type"] == errors.REAUTHENTICATION_REQUIRED.uri
    await session.execute(sa.delete(RolePermission))
    session.add(RolePermission(role=Role.USER, permission=Permission.RECOVER))
    await session.flush()
    fresh = await opened(session, shop)
    assert (await invite(client, fresh)).status_code == HTTPStatus.FORBIDDEN
    assert (await client.get("/api/invitations", headers=fresh)).status_code == 403


@needs_passkey
async def test_a_superadmin_invites_another(
    client: AsyncClient, session: AsyncSession, sent: list[httpx.Request]
) -> None:
    """Without a tenant, and with a passkey that verified its user."""
    created = await invite(client, await opened(session, None), role="superadmin")
    assert created.status_code == HTTPStatus.CREATED
    assert created.json()["tenantId"] is None
    token = token_in(sent[-1])
    bare = await accept(client, token)
    assert bare.status_code in {HTTPStatus.FORBIDDEN, HTTPStatus.UNPROCESSABLE_ENTITY}
    for flags, status in ((UP, HTTPStatus.FORBIDDEN), (None, HTTPStatus.OK)):
        asked = await client.post("/api/auth/register/options", json={"phone": PHONE})
        authenticator = Authenticator(flags=flags) if flags else Authenticator()
        credential = authenticator.create(asked.json()["challenge"])
        answer = await accept(client, token, passkeyName="Phone", credential=credential)
        assert answer.status_code == status
    new = await invited(session)
    assert new is not None
    assert (new.tenant_id, new.role) == (None, Role.SUPERADMIN)


@needs_sms
async def test_the_product_keeps_what_whoever_invited_wrote(
    client: AsyncClient,
    session: AsyncSession,
    shop: Tenant,
    sent: list[httpx.Request],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """methods.accepted gets it, with the account in its tenant."""
    kept: list[tuple[UUID, UUID | None, methods.InviteData]] = []

    async def accepted(_: AsyncSession, account: Account, data: methods.InviteData) -> None:
        kept.append((account.id, account.tenant_id, data))

    monkeypatch.setattr(methods, "accepted", accepted)
    await invite(client, await opened(session, shop))
    assert (await accept(client, token_in(sent[-1]))).status_code == HTTPStatus.OK
    new = await invited(session)
    assert new is not None
    assert kept == [(new.id, shop.id, methods.InviteData.model_validate(INVITE_DATA))]


async def test_the_product_refuses_what_whoever_invites_wrote(
    client: AsyncClient,
    session: AsyncSession,
    shop: Tenant,
    sent: list[httpx.Request],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """What methods.inviting refuses leaves no invitation."""
    asked: list[tuple[tuple[UUID | None, UUID | None], Role]] = []

    async def inviting(
        _: AsyncSession,
        within: tuple[UUID | None, UUID | None],
        role: Role,
        __: methods.InviteData,
    ) -> None:
        asked.append((within, role))
        raise HTTPException(HTTPStatus.CONFLICT)

    monkeypatch.setattr(methods, "inviting", inviting)
    refused = await invite(client, await opened(session, shop))
    assert refused.status_code == HTTPStatus.CONFLICT
    assert asked == [((shop.id, None), Role.USER)]
    assert not sent
    assert await session.scalar(sa.select(Invitation.id)) is None


@needs_sms
async def test_each_step_of_an_invitation_leaves_its_event(
    client: AsyncClient, session: AsyncSession, shop: Tenant, sent: list[httpx.Request]
) -> None:
    """Who invited, and the account that came of it."""
    created = (await invite(client, await opened(session, shop))).json()
    await accept(client, token_in(sent[-1]))
    new = await invited(session)
    assert new is not None
    query = sa.select(EventLog).where(EventLog.action.in_(["authz_admin", "user_created"]))
    rows = {row.action: row for row in await session.scalars(query)}
    assert rows["authz_admin"].details == {"event": "user_invited"}
    assert rows["authz_admin"].target_id == created["id"]
    assert rows["user_created"].target_id == str(new.id)
    details = rows["user_created"].details
    assert details is not None
    assert details["invitation"] == created["id"]
