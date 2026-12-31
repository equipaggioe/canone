"""The images of the users: received, drawn again, kept and given.

fastapi.md, «Archivos». The rows live in each <resource>_file table,
whose model takes Stored, and name the files on disk; the sweep of
files.py deletes the files left without a row.
"""

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from io import BytesIO
from typing import Any
from uuid import UUID, uuid4

from fastapi import UploadFile
from fastapi.responses import FileResponse
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import EventLevel
from app.errors import IMAGE_REJECTED, AppError
from app.models.event.event_log import EventLog
from app.models.stored import Stored
from app.services import events, files, limits
from app.services.sessions import Client, Principal

# What Pillow raises for what is no image of the list, is broken or is
# too large.
UNREADABLE = (
    OSError,
    SyntaxError,
    ValueError,
    Image.DecompressionBombError,
    Image.DecompressionBombWarning,
)
# fastapi.md, «Archivos»: the images one account sends and downloads.
UPLOADS = (60, timedelta(hours=1))
DOWNLOADS = (300, timedelta(minutes=1))


@dataclass(frozen=True)
class Accepted:
    """The images a resource takes: their formats, and their bytes."""

    formats: frozenset[str]
    limit: int


@dataclass(frozen=True)
class Caller:
    """Who sends or asks for an image, and from where."""

    principal: Principal
    client: Client


def event(
    action: str,
    level: EventLevel,
    caller: Caller,
    file_id: UUID | None = None,
    details: Mapping[str, Any] | None = None,
) -> EventLog:
    """Build an event of a file, with the names of the vocabulary."""
    return events.event(
        action,
        level,
        actor_id=caller.principal.account.id,
        target_type="file",
        target_id=str(file_id) if file_id is not None else None,
        ip_address=caller.client.ip_address,
        user_agent=caller.client.user_agent,
        details=details,
    )


async def count(caller: Caller, what: str, most: tuple[int, timedelta], detail: str) -> None:
    """Count an image of the account in its limit, or answer 429."""
    limit, window = most
    rule = limits.Rule(f"{what}:{caller.principal.account.id}", limit, window, detail)
    await limits.take(caller.client, rule)


def draw(data: bytes, formats: frozenset[str]) -> tuple[bytes, str]:
    """Draw an image again, and tell its media type.

    It blocks: run it in a thread.
    """
    drawn = files.reencode(data, formats)
    with Image.open(BytesIO(drawn)) as image:
        return drawn, Image.MIME[image.format or ""]


async def receive(
    upload: UploadFile, accepted: Accepted, caller: Caller
) -> tuple[bytes, str, str]:
    """Read an image up to its limit, and draw it again.

    Past the limit it answers 413. What Pillow cannot open is refused:
    the type and the extension the client sends decide nothing. It
    returns the image, its media type and its original name.
    """
    await count(caller, "upload", UPLOADS, "Too many images from this account")
    data = await files.read(upload, accepted.limit)
    name = (upload.filename or "")[:255]
    told = {"filename": name, "bytes": len(data)}
    await events.record(event("upload_complete", EventLevel.INFO, caller, details=told))
    try:
        drawn, media_type = await asyncio.to_thread(draw, data, accepted.formats)
    except UNREADABLE as error:
        failed = {**told, "pillow": "FAILED"}
        await events.record(
            event("upload_validation", EventLevel.CRITICAL, caller, details=failed)
        )
        raise AppError(IMAGE_REJECTED) from error
    passed = {**told, "pillow": "passed"}
    await events.record(event("upload_validation", EventLevel.INFO, caller, details=passed))
    return drawn, media_type, name


async def keep(
    session: AsyncSession,
    caller: Caller,
    upload: UploadFile,
    accepted: Accepted,
    row: Stored,
) -> None:
    """Keep an image on disk, with its row.

    The row comes without what the file tells. If the request rolls
    back, the file has no row, and the sweep deletes it.
    """
    data, row.media_type, row.name = await receive(upload, accepted, caller)
    row.id = uuid4()
    row.size_b = len(data)
    await asyncio.to_thread((files.folder() / str(row.id)).write_bytes, data)
    session.add(row)
    session.add(event("upload_stored", EventLevel.INFO, caller, row.id))
    await session.flush()


async def give(caller: Caller, row: Stored) -> FileResponse:
    """Give an image as an attachment."""
    await count(caller, "download", DOWNLOADS, "Too many downloads from this account")
    return files.download(files.folder() / str(row.id), row.media_type, row.name)
