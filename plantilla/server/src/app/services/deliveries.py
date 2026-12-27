"""Each email and SMS sent within a request, and its status in Valkey.

fastapi.md, «Correo y SMS»: a message goes out before the request
answers, and one that does not reach Equipaggio fails it. Equipaggio
tells later, by its webhook, how each one ended, and an email address
that bounced is marked as invalid until an email reaches it.
"""

import hashlib
import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from functools import partial
from http import HTTPStatus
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
    """How a message is: its status, and the error of a failed one.

    An email keeps the mark of its address, to write it if it bounces.
    """

    status: MessageStatus
    error: str | None
    mark: str | None = None


class InvalidAddressError(AppError):
    """Equipaggio takes no email for an address that bounced."""


def key(message_id: UUID) -> str:
    """Name the status of a message."""
    return f"message:{message_id}"


def mark_of(email: str) -> str:
    """Name the mark of an invalid address, without the address."""
    return f"invalid-email:{hashlib.sha256(email.encode()).hexdigest()}"


async def invalid(email: str) -> bool:
    """Tell whether the last email to an address bounced."""
    return bool(await store.client.exists(mark_of(email)))


async def keep(message_id: UUID, delivery: Delivery) -> None:
    """Keep the status of a message for a day."""
    value = json.dumps(asdict(delivery))
    await store.client.set(key(message_id), value, ex=LIFETIME)


async def find(message_id: UUID) -> Delivery | None:
    """Read the status of a message, or None once it is gone."""
    value = await store.client.get(key(message_id))
    if value is None:
        return None
    found = json.loads(value)
    return Delivery(MessageStatus(found["status"]), found["error"], found["mark"])


def suppressed(error: httpx.HTTPError) -> bool:
    """Tell whether Equipaggio refused an address that bounced.

    It answers 409 only to that: the id of the message is always new.
    """
    return (
        isinstance(error, httpx.HTTPStatusError)
        and error.response.status_code == HTTPStatus.CONFLICT
    )


async def queue(
    message_id: UUID, send: Callable[[], Awaitable[None]], mark: str | None = None
) -> UUID:
    """Hand a message to Equipaggio, or answer 503 message-not-sent.

    The status is kept first: the webhook of a fast delivery finds it.
    The log keeps why a message did not go out. The refusal of an
    address that bounced marks it: its webhook may have come late.
    """
    await keep(message_id, Delivery(MessageStatus.QUEUED, None, mark))
    try:
        await send()
    except httpx.HTTPError as error:
        await store.client.delete(key(message_id))
        logger.exception("A message did not reach Equipaggio")
        if mark is not None and suppressed(error):
            await store.client.set(mark, 1)
            raise InvalidAddressError(MESSAGE_NOT_SENT) from error
        raise AppError(MESSAGE_NOT_SENT) from error
    return message_id


async def sms(to: str, text: str, expires: datetime) -> UUID:
    """Send an SMS within the request, and return its id."""
    message_id = uuid4()
    return await queue(message_id, partial(transport.sms, message_id, to, text, expires))


async def email(to: str, subject: str, text: str, html: str) -> UUID:
    """Send an email within the request, and return its id."""
    message_id = uuid4()
    send = partial(transport.email, message_id, to, subject, text, html)
    return await queue(message_id, send, mark_of(to))


async def review() -> UUID:
    """Keep the message that a review phone does not get."""
    message_id = uuid4()
    await keep(message_id, Delivery(MessageStatus.REVIEW, None))
    return message_id


async def record(message_id: UUID, status: MessageStatus, error: str | None) -> None:
    """Keep what Equipaggio tells of a message.

    A sent that comes after the end does not undo it, and a message that
    is gone, or is not of this server, is only logged. An email that
    bounced marks its address, and one delivered takes the mark off.
    """
    found = await find(message_id)
    if found is None:
        logger.warning("Equipaggio told of a message the server no longer has: %s", message_id)
        return
    if status == MessageStatus.SENT and found.status != MessageStatus.QUEUED:
        return
    await keep(message_id, Delivery(status, error, found.mark))
    if found.mark is not None and status == MessageStatus.BOUNCED:
        await store.client.set(found.mark, 1)
    elif found.mark is not None and status == MessageStatus.DELIVERED:
        await store.client.delete(found.mark)
