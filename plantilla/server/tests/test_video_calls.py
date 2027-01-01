"""The video calls: who waits, who attends, and how each one ends."""

import base64
import json
import re
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from io import BytesIO
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
import sqlalchemy as sa
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import HTTPException, UploadFile
from httpx import AsyncClient, Response
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app import store
from app.enums import CallReason, Permission, Role
from app.models.account.account import Account
from app.models.account.division import Division
from app.models.account.tenant import Tenant
from app.models.call.video_call import VideoCall
from app.services import calling, push, scope, sessions, transport, video_calls, webhooks
from app.services.call_reason import Photos, Reason
from app.services.sessions import Client
from app.services.uploads import Caller

type Open = Callable[..., Awaitable[tuple[Account, dict[str, str]]]]
# A session, by its header.
type Headers = dict[str, str]

# Any reason of the product, with the rules of the tests.
REASON = next(iter(CallReason))
URL = "/api/video-calls"
KEY = Ed25519PrivateKey.generate()


class Equipaggio:
    """A fake Equipaggio: the rooms it opened, and the keys it gave."""

    def __init__(self) -> None:
        """Start with no room, and answering."""
        self.calls: list[tuple[str, str]] = []
        self.status = 200

    def __call__(self, request: httpx.Request) -> httpx.Response:
        """Answer as Equipaggio does."""
        path = request.url.path.removeprefix("/api/video-rooms/")
        self.calls.append((request.method, re.sub(r"^[0-9a-f-]{36}", "ID", path)))
        side = json.loads(request.content).get("side", "") if request.content else ""
        return httpx.Response(self.status, json={"key": f"{side}-{len(self.calls)}"})


@pytest.fixture(autouse=True)
def rooms(monkeypatch: pytest.MonkeyPatch) -> Equipaggio:
    """Answer each call to Equipaggio with the fake one."""
    fake = Equipaggio()
    client = httpx.AsyncClient(base_url=transport.API, transport=httpx.MockTransport(fake))
    monkeypatch.setattr(transport, "client", client)
    public = base64.b64encode(KEY.public_key().public_bytes_raw()).decode()
    monkeypatch.setattr(webhooks.settings, "equipaggio_webhook_key", f"whpk_{public}")
    return fake


@pytest.fixture(autouse=True)
def product(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Take calls about nothing, with one photo, whatever the product.

    It knows nothing of a verification: a call does not either.
    """
    kept: dict[str, Any] = {"photos": [], "ended": 0}

    async def ask(_: AsyncSession, __: VideoCall, photo: str) -> None:
        """Take only the photo of a box."""
        if photo != "box":
            raise HTTPException(422)

    async def keep(
        _: AsyncSession, __: Caller, ___: VideoCall, photo: str, upload: UploadFile
    ) -> None:
        """Keep the size of what came."""
        kept["photos"].append((photo, len(await upload.read())))

    async def ended(_: AsyncSession, __: VideoCall) -> None:
        """Count the calls that ended."""
        kept["ended"] += 1

    reason = Reason(Permission.VERIFY, photos=Photos(ask=ask, keep=keep), ended=ended)
    monkeypatch.setattr(calling, "REASONS", {REASON: reason})
    monkeypatch.setattr(calling, "KEPT", timedelta(days=90))
    return kept


@pytest.fixture
def open_account(session: AsyncSession) -> Open:
    """Create accounts, each with its session."""

    async def create(
        role: Role = Role.USER, tenant_id: UUID | None = None, division_id: UUID | None = None
    ) -> tuple[Account, Headers]:
        """Create one, and return it with its header."""
        row = Account(
            email=f"{uuid4()}@example.com",
            role=role,
            language="es",
            tenant_id=tenant_id,
            division_id=division_id,
        )
        session.add(row)
        await session.flush()
        issued = await sessions.open_app(session, row, Client("127.0.0.1", "test"), "es")
        await session.commit()
        await scope.platform(session)
        return row, {"Authorization": f"Bearer {issued.access_token}"}

    return create


@pytest.fixture
async def ana(open_account: Open) -> Headers:
    """Open the session of the person."""
    return (await open_account())[1]


@pytest.fixture
async def boss(client: AsyncClient, open_account: Open) -> Headers:
    """Open the session of a superadmin, who attends."""
    headers = (await open_account(Role.SUPERADMIN))[1]
    await attend(client, headers)
    return headers


async def attend(client: AsyncClient, headers: Headers) -> None:
    """Say that an operator attends."""
    assert (await client.put(f"{URL}/attendance", headers=headers)).status_code == 204


async def call(client: AsyncClient, headers: Headers, url: str | None = None) -> Response:
    """Start a call."""
    body = {"reason": REASON}
    return await client.put(url or f"{URL}/{uuid4()}", headers=headers, json=body)


async def started(client: AsyncClient, headers: Headers) -> str:
    """Start a call, and return its URL."""
    response = await call(client, headers)
    assert response.status_code == 201
    return f"{URL}/{response.json()['id']}"


async def tell(client: AsyncClient, url: str, status: str, after: float = 1) -> Response:
    """Send the webhook of Equipaggio about a room, seconds from now."""
    at = datetime.now(UTC) + timedelta(seconds=after)
    data = {"id": url.rpartition("/")[2], "status": status}
    body = json.dumps({"type": f"video_room.{status}", "timestamp": at.isoformat(), "data": data})
    webhook_id, stamp = str(uuid4()), str(int(datetime.now(UTC).timestamp()))
    signature = KEY.sign(f"{webhook_id}.{stamp}.{body}".encode())
    headers = {
        "webhook-id": webhook_id,
        "webhook-timestamp": stamp,
        "webhook-signature": f"v1a,{base64.b64encode(signature).decode()}",
    }
    return await client.post("/api/webhooks/equipaggio", content=body, headers=headers)


async def available(client: AsyncClient, headers: Headers) -> bool:
    """Read whether a person may call."""
    response = await client.get(f"{URL}/availability?reason={REASON}", headers=headers)
    return bool(response.json()["available"])


async def waiting(client: AsyncClient, headers: Headers) -> list[str]:
    """List the calls an operator sees."""
    listed = await client.get(URL, headers=headers)
    assert listed.status_code == 200
    return [f"{URL}/{item['id']}" for item in listed.json()]


async def send(client: AsyncClient, headers: Headers, url: str, photo: str) -> int:
    """Send a photo of a call; return the status of the answer."""
    output = BytesIO()
    Image.new("L", (4, 3)).save(output, format="PNG")
    upload = {"file": ("photo.png", output.getvalue(), "image/png")}
    return (await client.put(f"{url}/photos/{photo}", headers=headers, files=upload)).status_code


async def test_a_person_calls_waits_and_is_attended(
    client: AsyncClient,
    session: AsyncSession,
    rooms: Equipaggio,
    product: dict[str, Any],
    ana: Headers,
    boss: Headers,
) -> None:
    """Each side enters with its own key, and the times are kept."""
    url = await started(client, ana)
    guest = (await client.post(f"{url}/key", headers=ana)).json()
    assert guest == {"url": "wss://equipaggio.net/api/video-rooms/websocket", "key": "guest-2"}
    assert await waiting(client, boss) == []
    assert (await tell(client, url, "waiting")).status_code == 204
    assert await waiting(client, boss) == [url]
    host = await client.post(f"{url}/attendance", headers=boss)
    assert host.json()["key"] == "host-3"
    await tell(client, url, "active", 2)
    seen = (await client.get(url, headers=boss)).json()
    assert (seen["status"], seen["startedAt"] is not None) == ("active", True)
    for headers in (boss, ana):
        assert (await client.post(f"{url}/end", headers=headers)).status_code == 204
    assert [path for _, path in rooms.calls] == ["ID", "ID/keys", "ID/keys", "ID/end"]
    assert product["ended"] == 1
    assert (await client.get(f"{URL}/current", headers=ana)).json() == {"videoCall": None}
    row = (await session.scalars(sa.select(VideoCall))).one()
    assert row.ended_at is not None
    assert row.attended_by is not None


async def test_nobody_calls_while_nobody_attends(
    client: AsyncClient, rooms: Equipaggio, ana: Headers, boss: Headers
) -> None:
    """Attending ends when the operator says so, or stops saying it."""
    assert await available(client, ana)
    assert (await client.delete(f"{URL}/attendance", headers=boss)).status_code == 204
    assert not await available(client, ana)
    refused = await call(client, ana)
    assert refused.status_code == 409
    assert refused.json()["type"].endswith("/nobody-attends")
    assert rooms.calls == []
    await attend(client, boss)
    [key] = await store.client.keys("attending:*")
    assert 0 < await store.client.ttl(key) <= video_calls.PRESENCE.total_seconds()
    for member in await store.client.zrange(key, 0, -1):
        await store.client.zadd(key, {member: 1})
    assert not await available(client, ana)


async def test_only_whoever_has_the_permission_attends(
    client: AsyncClient, ana: Headers, boss: Headers, open_account: Open
) -> None:
    """Anybody else gets a 403, and nobody attends its own call."""
    url = await started(client, ana)
    other = (await open_account())[1]
    assert (await client.get(URL, headers=other)).status_code == 403
    assert (await client.put(f"{URL}/attendance", headers=other)).status_code == 403
    assert (await client.post(f"{url}/attendance", headers=other)).status_code == 403
    assert (await client.post(f"{url}/key", headers=other)).status_code == 404
    assert (await client.post(f"{url}/end", headers=other)).status_code == 404
    assert (await client.get(URL)).status_code == 401
    # Whoever attends may call too, if another one attends.
    assert not await available(client, boss)
    await attend(client, (await open_account(Role.SUPERADMIN))[1])
    mine = await started(client, boss)
    assert (await client.post(f"{mine}/attendance", headers=boss)).status_code == 403


async def test_the_first_operator_attends_until_it_leaves(
    client: AsyncClient, ana: Headers, boss: Headers, open_account: Open
) -> None:
    """A second one gets a 409, unless the first left the person."""
    url = await started(client, ana)
    await tell(client, url, "waiting", -1)
    for _ in range(2):
        assert (await client.post(f"{url}/attendance", headers=boss)).status_code == 200
    second = (await open_account(Role.SUPERADMIN))[1]
    assert (await client.post(f"{url}/attendance", headers=second)).status_code == 409
    await tell(client, url, "active", 1)
    assert (await client.post(f"{url}/attendance", headers=second)).status_code == 409
    await tell(client, url, "waiting", 2)
    assert (await client.post(f"{url}/attendance", headers=second)).status_code == 200


async def test_a_person_has_one_call_and_comes_back_to_it(
    client: AsyncClient, session: AsyncSession, ana: Headers, boss: Headers, open_account: Open
) -> None:
    """Repeated it is the same; one that outlived its room is over."""
    del boss
    url = await started(client, ana)
    assert (await call(client, ana, url)).status_code == 200
    about = {"reason": REASON, "subjectId": str(uuid4())}
    assert (await client.put(url, headers=ana, json=about)).status_code == 409
    assert (await call(client, ana)).status_code == 409
    current = (await client.get(f"{URL}/current", headers=ana)).json()["videoCall"]
    assert url.endswith(current["id"])
    assert (await call(client, (await open_account())[1], url)).status_code == 404
    old = datetime.now(UTC) - video_calls.LONGEST
    await session.execute(sa.update(VideoCall).values(created_at=old))
    await session.commit()
    assert (await client.get(f"{URL}/current", headers=ana)).json() == {"videoCall": None}
    assert (await client.post(f"{url}/key", headers=ana)).status_code == 409
    assert (await call(client, ana)).status_code == 201


async def test_the_operator_asks_for_a_photo(
    client: AsyncClient, product: dict[str, Any], ana: Headers, boss: Headers, open_account: Open
) -> None:
    """Only the one it asked for comes, and may come twice."""
    url = await started(client, ana)
    asked = f"{url}/asked"
    assert await send(client, ana, url, "box") == 409
    assert (await client.put(asked, headers=boss, json={"photo": "box"})).status_code == 409
    await client.post(f"{url}/attendance", headers=boss)
    other = (await open_account(Role.SUPERADMIN))[1]
    assert (await client.put(asked, headers=other, json={"photo": "box"})).status_code == 409
    assert (await client.put(asked, headers=boss, json={"photo": "cat"})).status_code == 422
    assert (await client.put(asked, headers=boss, json={"photo": "../x"})).status_code == 422
    assert (await client.put(asked, headers=boss, json={"photo": "box"})).status_code == 204
    current = (await client.get(f"{URL}/current", headers=ana)).json()["videoCall"]
    assert current["asked"] == "box"
    assert await send(client, ana, url, "cat") == 409
    for _ in range(2):
        assert await send(client, ana, url, "box") == 204
    assert [photo for photo, size in product["photos"] if size] == ["box", "box"]
    assert (await client.get(f"{URL}/current", headers=ana)).json()["videoCall"]["asked"] is None
    assert (await client.get(url, headers=boss)).json()["answeredAt"] is not None


async def test_a_reason_without_photos_asks_for_none(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch, ana: Headers, boss: Headers
) -> None:
    """It is a 404, and nothing that comes is kept."""
    monkeypatch.setattr(calling, "REASONS", {REASON: Reason(Permission.VERIFY)})
    url = await started(client, ana)
    await client.post(f"{url}/attendance", headers=boss)
    asked = await client.put(f"{url}/asked", headers=boss, json={"photo": "box"})
    assert asked.status_code == 404
    assert await send(client, ana, url, "box") == 409


async def test_a_late_webhook_changes_nothing(
    client: AsyncClient, product: dict[str, Any], ana: Headers, boss: Headers
) -> None:
    """Nor one of a room that ended, nor of one that is not here."""
    url = await started(client, ana)
    await tell(client, url, "active", 5)
    await tell(client, url, "waiting", 3)
    assert (await client.get(url, headers=boss)).json()["status"] == "active"
    await tell(client, url, "ended", 6)
    await tell(client, url, "waiting", 7)
    assert (await client.get(url, headers=boss)).json()["status"] == "ended"
    assert product["ended"] == 1
    assert (await tell(client, f"{URL}/{uuid4()}", "waiting")).status_code == 204
    assert (await tell(client, url, "unknown")).status_code == 422


async def test_a_call_needs_equipaggio(
    client: AsyncClient, session: AsyncSession, rooms: Equipaggio, ana: Headers, boss: Headers
) -> None:
    """Without its room no call; one that ended there is over."""
    del boss
    rooms.status = 500
    assert (await call(client, ana)).status_code == 503
    assert (await session.scalars(sa.select(VideoCall))).all() == []
    rooms.status = 200
    url = await started(client, ana)
    rooms.status = 409
    assert (await client.post(f"{url}/key", headers=ana)).status_code == 409
    rooms.status = 503
    assert (await client.post(f"{url}/end", headers=ana)).status_code == 503
    rooms.status = 404
    assert (await client.post(f"{url}/end", headers=ana)).status_code == 204


async def test_whoever_waits_is_told_to_those_who_attend(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    ana: Headers,
    boss: Headers,
    open_account: Open,
) -> None:
    """One push to each operator that attends, and to nobody else."""
    told: list[tuple[UUID, str, str]] = []

    async def later(
        _: AsyncSession, account_id: UUID, render: push.Render, pieces: frozenset[str]
    ) -> None:
        """Keep the push."""
        assert pieces == calling.PIECES
        told.append((account_id, render("es").title, render("es").navigate))

    monkeypatch.setattr(push, "later", later)
    account, second = await open_account(Role.SUPERADMIN)
    await open_account(Role.SUPERADMIN)
    await attend(client, second)
    await client.delete(f"{URL}/attendance", headers=boss)
    url = await started(client, ana)
    await tell(client, url, "waiting")
    assert told == [(account.id, "Alguien espera una videollamada", calling.PAGE)]


async def test_an_operator_attends_its_tenant_and_its_division(
    client: AsyncClient, session: AsyncSession, open_account: Open, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Neither the call nor the availability crosses to another."""
    monkeypatch.setattr(video_calls.roles, "of", granted)
    shop, rival = Tenant(name="Shop"), Tenant(name="Rival")
    session.add_all([shop, rival])
    await session.flush()
    north, south = (
        Division(name="North", tenant_id=shop.id),
        Division(name="South", tenant_id=shop.id),
    )
    session.add_all([north, south])
    await session.commit()
    await scope.platform(session)
    person = (await open_account(tenant_id=shop.id, division_id=north.id))[1]
    elsewhere = [
        (await open_account(tenant_id=rival.id))[1],
        (await open_account(tenant_id=shop.id, division_id=south.id))[1],
    ]
    for headers in elsewhere:
        await attend(client, headers)
    assert not await available(client, person)
    near = [
        (await open_account(tenant_id=shop.id))[1],
        (await open_account(tenant_id=shop.id, division_id=north.id))[1],
    ]
    for headers in near:
        await attend(client, headers)
        assert await available(client, person)
        await client.delete(f"{URL}/attendance", headers=headers)
    await attend(client, near[0])
    url = await started(client, person)
    await tell(client, url, "waiting")
    for headers in near:
        assert await waiting(client, headers) == [url]
    for headers in elsewhere:
        assert await waiting(client, headers) == []
        assert (await client.post(f"{url}/attendance", headers=headers)).status_code == 404


async def granted(_: AsyncSession, __: Account) -> frozenset[Permission]:
    """Give every role the permission of the calls."""
    return frozenset({Permission.VERIFY})


async def test_old_calls_are_purged(
    client: AsyncClient,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    ana: Headers,
    boss: Headers,
) -> None:
    """Past the time of the product, or never if it says none."""
    del boss
    await started(client, ana)
    old = datetime.now(UTC) - timedelta(days=91)
    await session.execute(sa.update(VideoCall).values(created_at=old))
    await session.commit()
    await scope.platform(session)
    monkeypatch.setattr(calling, "KEPT", None)
    await video_calls.purge(session)
    assert await session.scalar(sa.select(sa.func.count()).select_from(VideoCall)) == 1
    monkeypatch.setattr(calling, "KEPT", timedelta(days=90))
    await video_calls.purge(session)
    await scope.platform(session)
    assert await session.scalar(sa.select(sa.func.count()).select_from(VideoCall)) == 0
