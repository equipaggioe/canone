"""Who a person is: the photos, the decision and what stays."""

import os
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from httpx import AsyncClient, Response
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import IdentityDocument, IdentityPhoto, Permission, Role
from app.models.account.account import Account
from app.models.account.division import Division
from app.models.account.role_permission import RolePermission
from app.models.account.tenant import Tenant
from app.models.event.event_log import EventLog
from app.models.verification.verification import Verification
from app.models.verification.verification_file import VerificationFile
from app.services import files, scope, sessions, verifications, verified
from app.services.sessions import Client

BODY = {"country": "MX", "document": "national_id", "notice": "2026-12", "consent": True}
PHOTOS = ("id_front", "id_back", "face")
APPROVAL = {"outcome": "approved", "method": "photos"}

type Open = Callable[..., Awaitable[tuple[Account, dict[str, str]]]]


@pytest.fixture(autouse=True)
def product(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Ask for the photos of the tests, whatever the product asks."""
    monkeypatch.setenv("STATE_DIRECTORY", str(tmp_path))
    front, back, face = IdentityPhoto.ID_FRONT, IdentityPhoto.ID_BACK, IdentityPhoto.FACE
    documents = {
        "MX": {
            IdentityDocument.NATIONAL_ID: (front, back, face),
            IdentityDocument.PASSPORT: (IdentityPhoto.PASSPORT, face),
        }
    }
    monkeypatch.setattr(verified, "DOCUMENTS", documents)
    monkeypatch.setattr(verified, "VALID", timedelta(days=365))
    monkeypatch.setattr(verified, "KEPT", timedelta(days=90))

    async def nothing(_: AsyncSession, __: Verification) -> None:
        """Do nothing with the decision."""

    monkeypatch.setattr(verified, "decided", nothing)


@pytest.fixture
def open_account(session: AsyncSession) -> Open:
    """Create accounts, each with its session."""

    async def create(
        role: Role = Role.USER, tenant_id: UUID | None = None, division_id: UUID | None = None
    ) -> tuple[Account, dict[str, str]]:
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
async def ana(open_account: Open) -> dict[str, str]:
    """Open the session of the person."""
    return (await open_account())[1]


@pytest.fixture
async def boss(open_account: Open) -> dict[str, str]:
    """Open the session of a superadmin, who has every permission."""
    return (await open_account(Role.SUPERADMIN))[1]


def image() -> bytes:
    """Make a small photo."""
    output = BytesIO()
    Image.new("L", (4, 3)).save(output, format="PNG")
    return output.getvalue()


async def send(client: AsyncClient, headers: dict[str, str], url: str, photo: str) -> Response:
    """Send a photo of a verification."""
    upload = {"file": ("photo.png", image(), "image/png")}
    return await client.put(f"{url}/photos/{photo}", headers=headers, files=upload)


async def start(client: AsyncClient, headers: dict[str, str]) -> str:
    """Start a verification with every photo; return its URL."""
    url = f"/api/verifications/{uuid4()}"
    assert (await client.put(url, headers=headers, json=BODY)).status_code == 201
    for photo in PHOTOS:
        assert (await send(client, headers, url, photo)).status_code == 204
    return url


async def submit(client: AsyncClient, headers: dict[str, str]) -> str:
    """Send a whole verification to whoever decides."""
    url = await start(client, headers)
    assert (await client.put(f"{url}/submission", headers=headers)).status_code == 204
    return url


async def decide(
    client: AsyncClient, headers: dict[str, str], url: str, body: dict[str, Any]
) -> Response:
    """Decide on a verification as it is now."""
    read = (await client.get(url, headers=headers)).json()
    body = {"submittedAt": read["submittedAt"], **body}
    return await client.put(f"{url}/decision", headers=headers, json=body)


async def current(client: AsyncClient, headers: dict[str, str]) -> dict[str, Any]:
    """Read what the person sees."""
    return dict((await client.get("/api/verifications/current", headers=headers)).json())


async def test_a_person_sends_its_photos_and_is_approved(
    client: AsyncClient, ana: dict[str, str], boss: dict[str, str]
) -> None:
    """The approval holds a year, and says how it was checked."""
    listed = (await client.get("/api/verification-documents", headers=ana)).json()
    assert listed[0]["documents"][0] == {"document": "national_id", "photos": list(PHOTOS)}
    assert await current(client, ana) == {"latest": None, "approved": None}
    url = await submit(client, ana)
    waiting = (await current(client, ana))["latest"]
    assert (waiting["status"], waiting["missing"]) == ("submitted", [])
    [item] = (await client.get("/api/verifications?status=submitted", headers=boss)).json()[
        "items"
    ]
    assert url.endswith(item["id"])
    assert (await decide(client, boss, url, APPROVAL)).status_code == 204
    seen = await current(client, ana)
    assert seen["approved"] == seen["latest"]
    held = datetime.fromisoformat(seen["approved"]["expiresAt"]) - datetime.now(UTC)
    assert timedelta(days=364) < held <= timedelta(days=365)
    detail = (await client.get(url, headers=boss)).json()
    assert (detail["method"], detail["notice"]) == ("photos", "2026-12")
    assert {photo["photo"] for photo in detail["photos"]} == set(PHOTOS)


async def test_nothing_is_submitted_without_every_photo(
    client: AsyncClient, ana: dict[str, str]
) -> None:
    """What is missing is listed, and a photo not asked is a 404."""
    url = f"/api/verifications/{uuid4()}"
    created = await client.put(url, headers=ana, json=BODY)
    assert created.json()["missing"] == list(PHOTOS)
    await send(client, ana, url, "face")
    assert (await send(client, ana, url, "passport")).status_code == 404
    assert (await client.put(f"{url}/submission", headers=ana)).status_code == 409
    assert (await current(client, ana))["latest"]["missing"] == ["id_front", "id_back"]


@pytest.mark.parametrize(
    "change", [{"country": "XX"}, {"country": "mx"}, {"consent": False}, {"notice": " "}]
)
async def test_a_document_not_taken_or_no_consent_is_refused(
    client: AsyncClient, ana: dict[str, str], change: dict[str, object]
) -> None:
    """Nothing starts without a document of the product and consent."""
    response = await client.put(
        f"/api/verifications/{uuid4()}", headers=ana, json={**BODY, **change}
    )
    assert response.status_code == 422


async def test_a_repeated_put_is_the_same_and_another_document_drops_photos(
    client: AsyncClient, session: AsyncSession, ana: dict[str, str]
) -> None:
    """The face stays, as the passport asks for it too."""
    url = await start(client, ana)
    assert (await client.put(url, headers=ana, json=BODY)).status_code == 200
    assert (await current(client, ana))["latest"]["missing"] == []
    changed = await client.put(url, headers=ana, json={**BODY, "document": "passport"})
    assert (changed.status_code, changed.json()["missing"]) == (200, ["passport"])
    left = await session.scalars(sa.select(VerificationFile.photo))
    assert left.all() == [IdentityPhoto.FACE]


async def test_an_account_has_one_open_and_no_id_of_another(
    client: AsyncClient, ana: dict[str, str], open_account: Open
) -> None:
    """A second open one is a 409, and the ID of another's a 404."""
    url = await start(client, ana)
    second = await client.put(f"/api/verifications/{uuid4()}", headers=ana, json=BODY)
    assert second.status_code == 409
    _, other = await open_account()
    assert (await client.put(url, headers=other, json=BODY)).status_code == 404
    assert (await send(client, other, url, "face")).status_code == 404
    assert (await client.put(f"{url}/submission", headers=other)).status_code == 404


async def test_what_was_submitted_does_not_change(
    client: AsyncClient, ana: dict[str, str]
) -> None:
    """Not its photos nor its document; sending it again is the same."""
    url = await submit(client, ana)
    assert (await client.put(f"{url}/submission", headers=ana)).status_code == 204
    assert (await send(client, ana, url, "face")).status_code == 409
    changed = await client.put(url, headers=ana, json={**BODY, "document": "passport"})
    assert changed.status_code == 409


async def test_a_photo_returned_is_sent_again(
    client: AsyncClient, ana: dict[str, str], boss: dict[str, str]
) -> None:
    """Only that one is missing, with why, and then it waits again."""
    url = await submit(client, ana)
    back = {"outcome": "returned", "reason": "Sale borrosa.", "photos": ["id_back"]}
    unknown = await decide(client, boss, url, {**back, "photos": ["passport"]})
    assert unknown.status_code == 422
    assert (await decide(client, boss, url, back)).status_code == 204
    seen = (await current(client, ana))["latest"]
    assert (seen["status"], seen["reason"]) == ("returned", "Sale borrosa.")
    assert seen["missing"] == ["id_back"]
    assert (await client.put(f"{url}/submission", headers=ana)).status_code == 409
    assert (await send(client, ana, url, "id_back")).status_code == 204
    assert (await client.put(f"{url}/submission", headers=ana)).status_code == 204
    assert (await current(client, ana))["latest"]["reason"] is None
    assert (await decide(client, boss, url, APPROVAL)).status_code == 204


async def test_a_decision_is_taken_once_on_what_was_read(
    client: AsyncClient, ana: dict[str, str], boss: dict[str, str], open_account: Open
) -> None:
    """Another one, or on photos sent before, is a 409."""
    url = await submit(client, ana)
    stale = {**APPROVAL, "submittedAt": "2026-01-01T00:00:00Z"}
    assert (await decide(client, boss, url, stale)).status_code == 409
    for _ in range(2):
        assert (await decide(client, boss, url, APPROVAL)).status_code == 204
    _, other = await open_account(Role.SUPERADMIN)
    rejection = {"outcome": "rejected", "reason": "No es la misma persona."}
    assert (await decide(client, other, url, rejection)).status_code == 409
    assert (await decide(client, other, url, APPROVAL)).status_code == 409


@pytest.mark.parametrize(
    "body",
    [
        {"outcome": "approved"},
        {"outcome": "approved", "method": "photos", "reason": "Bien."},
        {"outcome": "rejected"},
        {"outcome": "rejected", "reason": "No.", "photos": ["face"]},
        {"outcome": "returned", "reason": "Borrosa."},
        {"outcome": "returned", "photos": ["face"]},
    ],
)
async def test_each_outcome_says_what_it_needs(
    client: AsyncClient, ana: dict[str, str], boss: dict[str, str], body: dict[str, Any]
) -> None:
    """An approval, how; a rejection, why; a return, which photos."""
    url = await submit(client, ana)
    assert (await decide(client, boss, url, body)).status_code == 422


async def test_the_approved_one_holds_while_another_waits(
    client: AsyncClient, session: AsyncSession, ana: dict[str, str], boss: dict[str, str]
) -> None:
    """A rejection does not take it back; its expiry does."""
    first = await submit(client, ana)
    await decide(client, boss, first, APPROVAL)
    # Both rows take the now() of the one transaction of the test.
    old = datetime.now(UTC) - timedelta(days=1)
    await session.execute(sa.update(Verification).values(created_at=old))
    second = await submit(client, ana)
    await decide(client, boss, second, {"outcome": "rejected", "reason": "Vencida."})
    seen = await current(client, ana)
    assert first.endswith(seen["approved"]["id"])
    assert (seen["latest"]["status"], seen["latest"]["reason"]) == ("rejected", "Vencida.")
    past = datetime.now(UTC) - timedelta(seconds=1)
    await session.execute(sa.update(Verification).values(expires_at=past))
    await session.commit()
    assert (await current(client, ana))["approved"] is None


async def test_the_decision_and_what_it_means_go_together(
    client: AsyncClient,
    ana: dict[str, str],
    boss: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If the product fails, nothing was decided."""
    url = await submit(client, ana)
    told: list[str] = []

    async def decided(_: AsyncSession, row: Verification) -> None:
        """Hear the decision, and fail the first time."""
        told.append(row.status)
        if len(told) == 1:
            raise RuntimeError("the product fails")

    monkeypatch.setattr(verified, "decided", decided)
    with pytest.raises(RuntimeError):
        await decide(client, boss, url, APPROVAL)
    assert (await current(client, ana))["latest"]["status"] == "submitted"
    assert (await decide(client, boss, url, APPROVAL)).status_code == 204
    assert told == ["approved", "approved"]


async def test_only_whoever_verifies_decides_and_never_on_itself(
    client: AsyncClient, session: AsyncSession, open_account: Open
) -> None:
    """Without the permission it is a 403, also to read a photo."""
    _, person = await open_account()
    _, clerk = await open_account()
    url = await submit(client, person)
    for path in ("/api/verifications", url, f"{url}/files/{uuid4()}"):
        assert (await client.get(path, headers=clerk)).status_code == 403
        assert (await client.get(path)).status_code == 401
    session.add(RolePermission(role=Role.USER, permission=Permission.VERIFY))
    await session.commit()
    assert (await decide(client, person, url, APPROVAL)).status_code == 403
    assert (await decide(client, clerk, url, APPROVAL)).status_code == 204


async def test_nobody_decides_on_what_was_not_submitted(
    client: AsyncClient, ana: dict[str, str], boss: dict[str, str]
) -> None:
    """A draft is only of its person."""
    url = await start(client, ana)
    assert (await client.get("/api/verifications", headers=boss)).json()["items"] == []
    assert (await client.get(url, headers=boss)).status_code == 404


async def test_a_photo_is_given_to_whoever_decides_and_logged(
    client: AsyncClient, session: AsyncSession, ana: dict[str, str], boss: dict[str, str]
) -> None:
    """The photo of another verification is a 404."""
    url = await submit(client, ana)
    [first, *_] = (await client.get(url, headers=boss)).json()["photos"]
    given = await client.get(f"{url}/files/{first['id']}", headers=boss)
    assert (given.status_code, given.headers["content-type"]) == (200, "image/png")
    assert given.headers["content-disposition"].startswith("attachment")
    read = sa.select(EventLog.target_id).where(EventLog.action == "sensitive_read")
    assert (await session.scalars(read)).all() == [first["id"]]
    assert (await client.get(f"{url}/files/{uuid4()}", headers=boss)).status_code == 404


async def test_a_tenant_and_a_division_decide_only_on_their_people(
    client: AsyncClient, session: AsyncSession, open_account: Open
) -> None:
    """The policy hides another tenant, and the query a division."""
    session.add(RolePermission(role=Role.USER, permission=Permission.VERIFY))
    shop, other = Tenant(name="Tacos Juan"), Tenant(name="Tacos Ana")
    session.add_all([shop, other])
    await session.flush()
    north = Division(tenant_id=shop.id, name="Norte")
    south = Division(tenant_id=shop.id, name="Sur")
    session.add_all([north, south])
    await session.flush()
    ids = shop.id, other.id, north.id, south.id
    _, person = await open_account(Role.USER, ids[0], ids[2])
    url = await submit(client, person)
    reach = {
        "tenant": (await open_account(Role.USER, ids[0]), 200),
        "division": (await open_account(Role.USER, ids[0], ids[2]), 200),
        "another division": (await open_account(Role.USER, ids[0], ids[3]), 404),
        "another tenant": (await open_account(Role.USER, ids[1]), 404),
    }
    for name, ((_, headers), expected) in reach.items():
        assert (await client.get(url, headers=headers)).status_code == expected, name
        items = (await client.get("/api/verifications", headers=headers)).json()["items"]
        assert len(items) == (expected == 200), name


async def test_the_list_is_paged_by_who_waits_longest(
    client: AsyncClient, boss: dict[str, str], open_account: Open
) -> None:
    """Each page goes on where the other ended."""
    urls = []
    for _ in range(3):
        account, headers = await open_account()
        urls.append(await submit(client, headers))
    found: list[str] = []
    token = ""
    while True:
        query = {"pageSize": 2, "pageToken": token}
        page = (await client.get("/api/verifications", headers=boss, params=query)).json()
        found += [item["id"] for item in page["items"]]
        token = page["nextPageToken"]
        if not token:
            break
    assert found == [url.rpartition("/")[2] for url in urls]
    of_one = {"accountId": str(account.id)}
    page = (await client.get("/api/verifications", headers=boss, params=of_one)).json()
    assert [item["id"] for item in page["items"]] == found[-1:]


async def test_the_photos_go_past_their_time_and_the_decision_stays(
    client: AsyncClient,
    session: AsyncSession,
    boss: dict[str, str],
    open_account: Open,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A draft goes whole; one that waits keeps its photos."""
    decided = await submit(client, (await open_account())[1])
    await decide(client, boss, decided, {"outcome": "rejected", "reason": "No."})
    waiting = await submit(client, (await open_account())[1])
    await start(client, (await open_account())[1])
    past = datetime.now(UTC) - timedelta(days=91)
    await session.execute(sa.update(Verification).values(updated_at=past))
    await session.commit()
    monkeypatch.setattr(verified, "KEPT", None)
    await verifications.purge(session)
    count = sa.select(sa.func.count()).select_from(VerificationFile)
    assert await session.scalar(count) == 9
    monkeypatch.setattr(verified, "KEPT", timedelta(days=90))
    await verifications.purge(session)
    kept = await session.scalars(sa.select(Verification.id).order_by(Verification.submitted_at))
    assert [str(row) for row in kept] == [url.rpartition("/")[2] for url in (decided, waiting)]
    owners = await session.scalars(sa.select(VerificationFile.verification_id).distinct())
    assert [str(row) for row in owners] == [waiting.rpartition("/")[2]]


def names(folder: Path) -> set[str]:
    """List what is on disk."""
    return {path.name for path in folder.iterdir()}


def age(folder: Path) -> None:
    """Make every file older than the margin of the sweep."""
    past = time.time() - files.MARGIN_SECONDS - 60
    for path in folder.iterdir():
        os.utime(path, (past, past))


async def test_the_sweep_keeps_the_photos_of_every_tenant(
    client: AsyncClient, session: AsyncSession, open_account: Open, tmp_path: Path
) -> None:
    """It runs as the server, without a tenant of its own."""
    shop = Tenant(name="Tacos Juan")
    session.add(shop)
    await session.flush()
    _, person = await open_account(Role.USER, shop.id)
    url = await start(client, person)
    assert (await send(client, person, url, "face")).status_code == 204
    age(tmp_path)
    assert len(names(tmp_path)) == 4
    await scope.clear(session)
    await files.sweep()
    await scope.platform(session)
    kept = await session.scalars(sa.select(VerificationFile.id))
    assert names(tmp_path) == {str(row) for row in kept}


async def test_a_deleted_account_takes_its_verifications(
    client: AsyncClient, session: AsyncSession, open_account: Open
) -> None:
    """The sweep then finds its photos without a row."""
    account, person = await open_account()
    await submit(client, person)
    await session.execute(sa.delete(Account).where(Account.id == account.id))
    assert await session.scalar(sa.select(sa.func.count()).select_from(VerificationFile)) == 0
