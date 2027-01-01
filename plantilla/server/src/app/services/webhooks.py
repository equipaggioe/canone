"""The webhooks of Equipaggio, signed as Standard Webhooks v1a.

fastapi.md, «Correo y SMS»: the public key comes from Settings, a
timestamp more than 5 minutes away is refused, and a repeated id does
not repeat its effect.
"""

import base64
import binascii
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime, timedelta
from http import HTTPStatus

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import HTTPException

from app import store
from app.config import settings

TOLERANCE = timedelta(minutes=5)
# Equipaggio gives up a webhook 75 hours after its first attempt.
MEMORY = timedelta(days=4)
PREFIX = "whpk_"
VERSION = "v1a"
# What takes the webhooks that are not of a message, by the first part
# of their type: main.py of a server with video calls adds video_room.
# It reads its own body, and a body it cannot read is a 422.
HANDLERS: dict[str, Callable[[bytes], Awaitable[None]]] = {}


def public_key() -> Ed25519PublicKey:
    """Read the public key of the webhooks from Settings."""
    raw = base64.b64decode(settings.equipaggio_webhook_key.removeprefix(PREFIX))
    return Ed25519PublicKey.from_public_bytes(raw)


def verify(headers: Mapping[str, str], body: bytes, now: datetime) -> str:
    """Return the id of a signed webhook, or answer 401 without why."""
    webhook_id = headers.get("webhook-id", "")
    timestamp = headers.get("webhook-timestamp", "")
    refused = HTTPException(HTTPStatus.UNAUTHORIZED)
    if not webhook_id or not timestamp.isdigit():
        raise refused
    if abs(now.timestamp() - int(timestamp)) > TOLERANCE.total_seconds():
        raise refused
    signed = f"{webhook_id}.{timestamp}.".encode() + body
    key = public_key()
    for signature in headers.get("webhook-signature", "").split():
        version, _, value = signature.partition(",")
        if version != VERSION:
            continue
        try:
            key.verify(base64.b64decode(value, validate=True), signed)
        except (InvalidSignature, binascii.Error):
            continue
        return webhook_id
    raise refused


def key(webhook_id: str) -> str:
    """Name a webhook already processed."""
    return f"webhook:{webhook_id}"


async def seen(webhook_id: str) -> bool:
    """Tell whether the webhook was already processed."""
    return bool(await store.client.exists(key(webhook_id)))


async def remember(webhook_id: str) -> None:
    """Keep a processed webhook id while Equipaggio may repeat it."""
    await store.client.set(key(webhook_id), 1, ex=MEMORY)
