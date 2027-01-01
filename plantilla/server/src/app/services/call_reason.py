"""What a reason to call says of its calls (calling.py declares them).

fastapi.md, «Videollamada»: the call knows nothing of its reason but
this.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import Permission
from app.models.call.video_call import VideoCall
from app.services.uploads import Caller

type Step = Callable[[AsyncSession, VideoCall], Awaitable[None]]
type Ask = Callable[[AsyncSession, VideoCall, str], Awaitable[None]]
type Keep = Callable[[AsyncSession, Caller, VideoCall, str, UploadFile], Awaitable[None]]


async def nothing(session: AsyncSession, call: VideoCall) -> None:
    """Do nothing with a call."""
    del session, call


@dataclass(frozen=True)
class Photos:
    """The photos an operator asks for during a call."""

    # Refuses one that the reason does not take.
    ask: Ask
    # Keeps the one that came; the same one may come twice.
    keep: Keep


@dataclass(frozen=True)
class Reason:
    """The rules of the calls of a reason, which are of the product."""

    # Who attends them, within its tenant or its division.
    permission: Permission
    # Refuses a call the person may not start, before it exists.
    opening: Step = nothing
    # None, if the operator asks for no photo.
    photos: Photos | None = None
    # Runs in the transaction that ends the call.
    ended: Step = nothing
