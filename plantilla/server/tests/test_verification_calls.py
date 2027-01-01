"""The video call of a verification of who a person is.

Only in a server with both: the rules of calling.py and verified.py that
join them.
"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
import sqlalchemy as sa
from httpx import AsyncClient, Response
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import CallReason, IdentityDocument, IdentityPhoto, Permission, Role
from app.models.account.account import Account
from app.models.call.video_call import VideoCall, VideoCallStatus
from app.models.verification.verification_file import VerificationFile
from app.services import calling, scope, sessions, transport, verification_calls, verified
from app.services.call_reason import Photos, Reason
from app.services.sessions import Client

BODY = {"country": "MX", "document": "national_id", "notice": "2026-12", "consent": True}
CALLS = "/api/video-calls"
# A session, by its header.
type Headers = dict[str, str]
type Open = Callable[[Role], Awaitable[Headers]]


@pytest.fixture(autouse=True)
def product(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Verify with one photo, and demand a call to approve."""
    monkeypatch.setenv("STATE_DIRECTORY", str(tmp_path))
    photos = {IdentityDocument.NATIONAL_ID: (IdentityPhoto.ID_FRONT,)}
    monkeypatch.setattr(verified, "DOCUMENTS", {"MX": photos})
    monkeypatch.setattr(verified, "decided", verification_calls.require)
    reason = Reason(
        Permission.VERIFY,
        opening=verification_calls.submitted,
        photos=Photos(ask=verification_calls.ask, keep=verification_calls.keep),
    )
    monkeypatch.setattr(calling, "REASONS", {CallReason.VERIFICATION: reason})

    def answer(_: httpx.Request) -> httpx.Response:
        """Give a key, as Equipaggio does."""
        return httpx.Response(200, json={"key": "key"})

    client = httpx.AsyncClient(base_url=transport.API, transport=httpx.MockTransport(answer))
    monkeypatch.setattr(transport, "client", client)


@pytest.fixture
def opened(session: AsyncSession) -> Open:
    """Create accounts, and return the header of each session."""

    async def create(role: Role) -> Headers:
        """Create an account and its session."""
        row = Account(email=f"{uuid4()}@example.com", role=role, language="es")
        session.add(row)
        await session.flush()
        issued = await sessions.open_app(session, row, Client("127.0.0.1", "test"), "es")
        await session.commit()
        await scope.platform(session)
        return {"Authorization": f"Bearer {issued.access_token}"}

    return create


@pytest.fixture
async def ana(opened: Open) -> Headers:
    """Open the session of the person."""
    return await opened(Role.USER)


@pytest.fixture
async def boss(client: AsyncClient, opened: Open) -> Headers:
    """Open the session of an operator that attends."""
    headers = await opened(Role.SUPERADMIN)
    await client.put(f"{CALLS}/attendance", headers=headers)
    return headers


async def photo(client: AsyncClient, headers: Headers, url: str) -> int:
    """Send the front of the document; return the status."""
    output = BytesIO()
    Image.new("L", (4, 3)).save(output, format="PNG")
    upload = {"file": ("photo.png", output.getvalue(), "image/png")}
    sent = await client.put(f"{url}/photos/id_front", headers=headers, files=upload)
    return sent.status_code


async def sent(client: AsyncClient, headers: Headers) -> str:
    """Send a whole verification, and return its URL."""
    url = f"/api/verifications/{uuid4()}"
    assert (await client.put(url, headers=headers, json=BODY)).status_code == 201
    assert await photo(client, headers, url) == 204
    assert (await client.put(f"{url}/submission", headers=headers)).status_code == 204
    return url


async def call(client: AsyncClient, headers: Headers, verification: str) -> Response:
    """Call about a verification."""
    body = {"reason": "verification", "subjectId": verification.rpartition("/")[2]}
    return await client.put(f"{CALLS}/{uuid4()}", headers=headers, json=body)


async def approve(client: AsyncClient, headers: Headers, url: str, at: str, method: str) -> int:
    """Approve a verification as it was read; return the status."""
    body = {"outcome": "approved", "method": method, "submittedAt": at}
    return (await client.put(f"{url}/decision", headers=headers, json=body)).status_code


async def read(client: AsyncClient, headers: Headers, url: str) -> str:
    """Read when a verification was sent."""
    return str((await client.get(url, headers=headers)).json()["submittedAt"])


async def test_a_person_calls_about_what_it_sent(
    client: AsyncClient, ana: Headers, boss: Headers, opened: Open
) -> None:
    """Not before, nor about the verification of another, or none."""
    del boss
    draft = f"/api/verifications/{uuid4()}"
    await client.put(draft, headers=ana, json=BODY)
    assert (await call(client, ana, draft)).status_code == 409
    other = await opened(Role.USER)
    assert (await call(client, other, draft)).status_code == 404
    nothing = await client.put(
        f"{CALLS}/{uuid4()}", headers=other, json={"reason": "verification"}
    )
    assert nothing.status_code == 404
    url = await sent(client, other)
    assert (await call(client, other, url)).status_code == 201


async def test_the_photo_of_the_call_takes_the_place_of_the_sent_one(
    client: AsyncClient, session: AsyncSession, ana: Headers, boss: Headers
) -> None:
    """And what was read before it is not decided."""
    url = await sent(client, ana)
    before = await read(client, boss, url)
    [old] = (await session.scalars(sa.select(VerificationFile.id))).all()
    room = f"{CALLS}/{(await call(client, ana, url)).json()['id']}"
    await client.post(f"{room}/attendance", headers=boss)
    face = await client.put(f"{room}/asked", headers=boss, json={"photo": "face"})
    assert face.status_code == 422
    asked = await client.put(f"{room}/asked", headers=boss, json={"photo": "id_front"})
    assert asked.status_code == 204
    # Outside the call, what was sent still does not change.
    assert await photo(client, ana, url) == 409
    assert await photo(client, ana, room) == 204
    [new] = (await session.scalars(sa.select(VerificationFile.id))).all()
    assert new != old
    assert await approve(client, boss, url, before, "video_call") == 409
    assert await read(client, boss, url) > before


async def test_an_approval_needs_the_call_its_decider_attended(
    client: AsyncClient, session: AsyncSession, ana: Headers, boss: Headers, opened: Open
) -> None:
    """Only if the product demands it; a rejection never does."""
    url = await sent(client, ana)
    at = await read(client, boss, url)
    assert await approve(client, boss, url, at, "video_call") == 409
    room = f"{CALLS}/{(await call(client, ana, url)).json()['id']}"
    await client.post(f"{room}/attendance", headers=boss)
    assert await approve(client, boss, url, at, "video_call") == 409
    talked = datetime.now(UTC)
    await session.execute(
        sa.update(VideoCall).values(started_at=talked, status=VideoCallStatus.ACTIVE)
    )
    await session.commit()
    assert await approve(client, boss, url, at, "photos") == 409
    second = await opened(Role.SUPERADMIN)
    assert await approve(client, second, url, at, "video_call") == 409
    assert await approve(client, boss, url, at, "video_call") == 204


async def test_a_rejection_needs_no_call(client: AsyncClient, ana: Headers, boss: Headers) -> None:
    """The photos may be enough to refuse."""
    url = await sent(client, ana)
    body = {
        "outcome": "rejected",
        "reason": "Vencida.",
        "submittedAt": await read(client, boss, url),
    }
    decided = await client.put(f"{url}/decision", headers=boss, json=body)
    assert decided.status_code == 204
