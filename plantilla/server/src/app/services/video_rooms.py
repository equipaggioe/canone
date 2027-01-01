"""The rooms of Equipaggio, where the two sides of a call meet.

fastapi.md, «Videollamada». Equipaggio joins them and passes their
signals; it does not know what a call is for, and sees no video.
"""

import logging
from datetime import datetime
from enum import StrEnum
from http import HTTPStatus
from uuid import UUID

import httpx
from fastapi import HTTPException

from app.services import transport

logger = logging.getLogger(__name__)

# README.md, «Instrumentos»: the same for every deployment.
WEBSOCKET = "wss://equipaggio.net/api/video-rooms/websocket"


class Side(StrEnum):
    """Who a key lets in."""

    GUEST = "guest"
    HOST = "host"


async def call(method: str, path: str, body: dict[str, str] | None = None) -> httpx.Response:
    """Ask Equipaggio; answer 503 if it fails, 409 if the room ended."""
    try:
        response = await transport.client.request(method, f"/video-rooms/{path}", json=body)
        if response.status_code == HTTPStatus.CONFLICT:
            raise HTTPException(HTTPStatus.CONFLICT, "The call ended")
        response.raise_for_status()
    except httpx.HTTPError as error:
        logger.exception("Equipaggio did not answer for a room")
        raise HTTPException(
            HTTPStatus.SERVICE_UNAVAILABLE, "The calls do not work now: try again"
        ) from error
    return response


async def put(room_id: UUID, expires: datetime) -> None:
    """Open a room until it expires; repeated, the same."""
    await call("PUT", str(room_id), {"expiresAt": expires.isoformat()})


async def key(room_id: UUID, side: Side) -> str:
    """Return a new key for a side; its previous one stops working."""
    response = await call("POST", f"{room_id}/keys", {"side": side.value})
    return str(response.json()["key"])


async def end(room_id: UUID) -> None:
    """End a room and close its two connections; repeated, the same."""
    try:
        await call("POST", f"{room_id}/end")
    except HTTPException as error:
        # One that already ended, or that Equipaggio no longer keeps.
        cause = error.__cause__
        gone = (
            isinstance(cause, httpx.HTTPStatusError)
            and cause.response.status_code == HTTPStatus.NOT_FOUND
        )
        if error.status_code != HTTPStatus.CONFLICT and not gone:
            raise
