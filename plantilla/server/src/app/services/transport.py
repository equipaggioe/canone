"""How the email and the SMS leave, and email comes: by Equipaggio.

fastapi.md, «Correo y SMS»: each repository declares here how they go
out; deliveries.py sends them and keeps their status by their id. An
address of Equipaggio the server registers receives email, and the
webhook passes each one to received_mail.py.
"""

from datetime import datetime
from uuid import UUID

import httpx

from app.config import settings

# README.md, «Instrumentos»: the API of Equipaggio is the same for every
# deployment; the key of each one is in Settings.
API = "https://equipaggio.net/api"

client = httpx.AsyncClient(
    base_url=API, headers={"Authorization": f"Bearer {settings.equipaggio_key}"}
)


async def email(
    message_id: UUID,
    to: str,
    subject: str,
    text: str,
    html: str,
    reply_to: str | None = None,
    in_reply_to: str | None = None,
) -> None:
    """Queue an email in Equipaggio, with its text and its HTML.

    It has no deadline: the Postfix of Equipaggio decides how long it
    tries it. An answer of the contact goes with the address of the
    replies and the Message-ID it answers (fastapi.md, «Contacto»).
    """
    body: dict[str, object] = {
        "to": to,
        "subject": subject,
        "text": text,
        "html": html,
        "attachments": [],
    }
    if reply_to is not None:
        body["replyTo"] = reply_to
    if in_reply_to is not None:
        body["inReplyTo"] = in_reply_to
    response = await client.put(f"/email/{message_id}", json=body)
    response.raise_for_status()


async def sms(message_id: UUID, to: str, text: str, expires: datetime) -> None:
    """Queue an SMS in Equipaggio."""
    body = {"to": to, "body": text, "expiresAt": expires.isoformat()}
    response = await client.put(f"/sms/{message_id}", json=body)
    response.raise_for_status()


async def register_address(address: str, expires: datetime | None) -> None:
    """Receive email at an address of Equipaggio.

    Until 'expires', or until release_address if it is None. Another
    product's address is refused (409).
    """
    body = {"expiresAt": None if expires is None else expires.isoformat()}
    response = await client.put(f"/email-addresses/{address}", json=body)
    response.raise_for_status()


async def release_address(address: str) -> None:
    """Stop receiving email at an address."""
    response = await client.delete(f"/email-addresses/{address}")
    response.raise_for_status()


async def received_email(email_id: UUID) -> bytes:
    """Fetch the whole message of an email.received webhook.

    Equipaggio keeps it 48 h.
    """
    response = await client.get(f"/email-received/{email_id}")
    response.raise_for_status()
    return response.content
