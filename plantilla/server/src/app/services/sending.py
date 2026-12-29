"""Each email and SMS sent within a request, and its status in Valkey.

fastapi.md, «Correo y SMS»: a message goes out before the request
answers, and one that does not reach Equipaggio fails it. Equipaggio
tells later, by its webhook, how each one ended.
"""

import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
from uuid import UUID, uuid4

import httpx

from app import store
from app.enums import MessageStatus
from app.errors import MESSAGE_NOT_SENT, AppError
from app.services import transport

logger = logging.getLogger(__name__)

# The status outlives the code it carries, which lasts 10 minutes.
LIFETIME = timedelta(days=1)


@dataclass(frozen=True)
class Delivery:
    """How a message is: its status, and the error of a failed one."""

    status: MessageStatus
    error: str | None


def key(message_id: UUID) -> str:
    """Name the status of a message."""
    return f"message:{message_id}"


async def keep(message_id: UUID, delivery: Delivery) -> None:
    """Keep the status of a message for a day."""
    value = json.dumps({"status": delivery.status, "error": delivery.error})
    await store.client.set(key(message_id), value, ex=LIFETIME)


async def find(message_id: UUID) -> Delivery | None:
    """Read the status of a message, or None once it is gone."""
    value = await store.client.get(key(message_id))
    if value is None:
        return None
    found = json.loads(value)
    return Delivery(MessageStatus(found["status"]), found["error"])


async def queue(message_id: UUID, send: Callable[[], Awaitable[None]]) -> UUID:
    """Hand a message to Equipaggio, or answer 503 message-not-sent.

    The status is kept first: the webhook of a fast delivery finds it.
    The log keeps why a message did not go out.
    """
    await keep(message_id, Delivery(MessageStatus.QUEUED, None))
    try:
        await send()
    except httpx.HTTPError as error:
        await store.client.delete(key(message_id))
        logger.exception("A message did not reach Equipaggio")
        raise AppError(MESSAGE_NOT_SENT) from error
    return message_id


async def sms(to: str, text: str, expires: datetime) -> UUID:
    """Send an SMS within the request, and return its id."""
    message_id = uuid4()
    return await queue(message_id, partial(transport.sms, message_id, to, text, expires))


async def email(to: str, subject: str, text: str, html: str) -> UUID:
    """Send an email within the request, and return its id."""
    message_id = uuid4()
    return await queue(message_id, partial(transport.email, message_id, to, subject, text, html))


async def review() -> UUID:
    """Keep the message that a review phone does not get."""
    message_id = uuid4()
    await keep(message_id, Delivery(MessageStatus.REVIEW, None))
    return message_id


async def record(message_id: UUID, status: MessageStatus, error: str | None) -> None:
    """Keep what Equipaggio tells of a message.

    A sent that comes after the end does not undo it, and a message that
    is gone, or is not of this server, is only logged.
    """
    found = await find(message_id)
    if found is None:
        logger.warning("Equipaggio told of a message the server no longer has: %s", message_id)
        return
    if status == MessageStatus.SENT and found.status != MessageStatus.QUEUED:
        return
    await keep(message_id, Delivery(status, error))
