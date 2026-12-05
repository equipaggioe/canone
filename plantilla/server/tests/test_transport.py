"""The email and the SMS go to the API of Equipaggio, with the key."""

import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx

from app.config import settings
from app.services import transport

EXPIRES = datetime(2030, 1, 1, tzinfo=UTC)


def to_equipaggio(request: httpx.Request, path: str) -> dict[str, object]:
    """Check a PUT of the message to the API with the key; read it."""
    assert request.method == "PUT"
    assert request.url.path == path
    assert request.url.host == "equipaggio.net"
    assert request.headers["authorization"] == f"Bearer {settings.equipaggio_key}"
    found: dict[str, object] = json.loads(request.content)
    return found


async def test_email_goes_to_the_api_of_equipaggio(sent: list[httpx.Request]) -> None:
    """With its text and its HTML, and no deadline."""
    message_id = uuid4()
    await transport.email(message_id, "bea@example.com", "Asunto", "Texto", "<p>Texto</p>")
    (request,) = sent
    assert to_equipaggio(request, f"/api/email/{message_id}") == {
        "to": "bea@example.com",
        "subject": "Asunto",
        "text": "Texto",
        "html": "<p>Texto</p>",
        "attachments": [],
    }


async def test_sms_goes_to_the_api_of_equipaggio(sent: list[httpx.Request]) -> None:
    """With its text and when it expires."""
    message_id = uuid4()
    await transport.sms(message_id, "+56221234567", "Hola", EXPIRES + timedelta(minutes=1))
    (request,) = sent
    assert to_equipaggio(request, f"/api/sms/{message_id}") == {
        "to": "+56221234567",
        "body": "Hola",
        "expiresAt": (EXPIRES + timedelta(minutes=1)).isoformat(),
    }
