"""The images of the users: what is refused, and their limits."""

from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from fastapi import HTTPException, UploadFile
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import EventLevel, Role
from app.errors import IMAGE_REJECTED, AppError
from app.models.account.account import Account
from app.models.account.account_session import AccountSession
from app.models.event.event_log import EventLog
from app.models.stored import Stored
from app.services import uploads
from app.services.sessions import Client, Principal
from app.services.uploads import Accepted, Caller

JPEG = Accepted(frozenset({"JPEG"}), 4096)


def image(kind: str = "JPEG") -> bytes:
    """Make a small image of a format."""
    output = BytesIO()
    Image.new("RGB", (4, 3)).save(output, format=kind)
    return output.getvalue()


def sent(data: bytes, name: str = "photo.jpg") -> UploadFile:
    """Send bytes as a client does."""
    return UploadFile(BytesIO(data), filename=name)


@pytest.fixture
def caller() -> Caller:
    """Say who sends, without writing it."""
    account = Account(id=uuid4(), role=Role.USER, language="es")
    return Caller(
        Principal(account=account, session=AccountSession(id=uuid4())), Client("127.0.0.1", "test")
    )


async def actions(session: AsyncSession) -> list[tuple[str, EventLevel]]:
    """List the events, in order."""
    rows = await session.execute(sa.select(EventLog.action, EventLog.level).order_by(EventLog.id))
    return [(row.action, row.level) for row in rows]


async def test_an_image_is_drawn_again_and_keeps_its_name(
    session: AsyncSession, caller: Caller
) -> None:
    """Its type is of its content, and its name fits its column."""
    data, media_type, name = await uploads.receive(sent(image(), "a" * 300), JPEG, caller)
    assert (media_type, name) == ("image/jpeg", "a" * 255)
    with Image.open(BytesIO(data)) as drawn:
        assert drawn.size == (4, 3)
    assert await actions(session) == [
        ("upload_complete", EventLevel.INFO),
        ("upload_validation", EventLevel.INFO),
    ]


@pytest.mark.parametrize("data", [b"no image", image("PNG"), image()[:-40]])
async def test_what_is_no_image_of_the_resource_is_refused(
    session: AsyncSession, caller: Caller, data: bytes
) -> None:
    """Not an image, another format, or one cut short: a 422."""
    with pytest.raises(AppError) as refused:
        await uploads.receive(sent(data), JPEG, caller)
    assert refused.value.problem == IMAGE_REJECTED
    assert (await actions(session))[-1] == ("upload_validation", EventLevel.CRITICAL)


@pytest.mark.usefixtures("database")
async def test_an_image_past_the_limit_is_a_413(caller: Caller) -> None:
    """The limit is of each resource."""
    with pytest.raises(HTTPException) as refused:
        await uploads.receive(sent(b"x" * 4097), JPEG, caller)
    assert refused.value.status_code == 413


@pytest.mark.usefixtures("database")
async def test_an_account_sends_and_downloads_so_many_images(
    caller: Caller, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Past either limit it answers 429."""
    monkeypatch.setenv("STATE_DIRECTORY", str(tmp_path))
    monkeypatch.setattr(uploads, "UPLOADS", (1, uploads.UPLOADS[1]))
    monkeypatch.setattr(uploads, "DOWNLOADS", (1, uploads.DOWNLOADS[1]))
    row = Stored()
    row.id, row.media_type, row.size_b, row.name = uuid4(), "image/jpeg", 1, "photo.jpg"
    await uploads.receive(sent(image()), JPEG, caller)
    response = await uploads.give(caller, row)
    assert response.headers["content-disposition"] == 'attachment; filename="photo.jpg"'
    with pytest.raises(HTTPException) as refused:
        await uploads.receive(sent(image()), JPEG, caller)
    assert refused.value.status_code == 429
    with pytest.raises(HTTPException) as refused:
        await uploads.give(caller, row)
    assert refused.value.status_code == 429
