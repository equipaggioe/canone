"""The status of each message sent, and the webhook of Equipaggio."""

import base64
import json
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app import errors, store
from app.config import settings
from app.enums import MessageStatus, Role
from app.models.account.account import Account
from app.schemas.messages import ReceivedEmail
from app.services import codes, deliveries, notices, received_mail, transport

EXPIRES = datetime(2030, 1, 1, tzinfo=UTC)


@pytest.fixture
def signer(monkeypatch: pytest.MonkeyPatch) -> Ed25519PrivateKey:
    """Give Settings the public key of a new pair, as Equipaggio."""
    key = Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    monkeypatch.setattr(
        settings, "equipaggio_webhook_key", "whpk_" + base64.b64encode(public).decode()
    )
    return key


def signed(
    key: Ed25519PrivateKey, body: str, webhook_id: str = "", at: datetime | None = None
) -> dict[str, str]:
    """Write the headers of a webhook, signed as Equipaggio does."""
    webhook_id = webhook_id or str(uuid4())
    timestamp = str(int((at or datetime.now(UTC)).timestamp()))
    signature = key.sign(f"{webhook_id}.{timestamp}.{body}".encode())
    return {
        "content-type": "application/json",
        "webhook-id": webhook_id,
        "webhook-timestamp": timestamp,
        "webhook-signature": "v1a," + base64.b64encode(signature).decode(),
    }


def event(message_id: UUID, status: str, error: str | None = None, kind: str = "sms") -> str:
    """Write the body of a webhook of an SMS, or of an email."""
    data = {"id": str(message_id), "status": status, "error": error}
    payload = {
        "type": f"{kind}.{status}",
        "timestamp": "2026-12-04T20:26:10.344522Z",
        "data": data,
    }
    return json.dumps(payload, separators=(",", ":"))


async def tell(
    client: AsyncClient,
    key: Ed25519PrivateKey,
    body: str,
    webhook_id: str = "",
    at: datetime | None = None,
) -> httpx.Response:
    """Post a webhook to the server."""
    headers = signed(key, body, webhook_id, at)
    return await client.post("/api/webhooks/equipaggio", content=body.encode(), headers=headers)


async def status(client: AsyncClient, message_id: UUID) -> dict[str, object]:
    """Read how a message is."""
    response = await client.get(f"/api/messages/{message_id}")
    assert response.status_code == 200
    found: dict[str, object] = response.json()
    return found


@pytest.mark.usefixtures("database")
async def test_a_sent_sms_is_queued_with_the_id_equipaggio_gets(
    client: AsyncClient, sent: list[httpx.Request]
) -> None:
    """The id of the message is the one of the PUT to Equipaggio."""
    message_id = await deliveries.sms("+56221234567", "Hola", EXPIRES)
    assert sent[-1].url.path == f"/api/sms/{message_id}"
    assert await status(client, message_id) == {
        "id": str(message_id),
        "status": "queued",
        "error": None,
    }


@pytest.fixture
def refused(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Make the transport of the repository fail, as when refused.

    It replaces email and sms, which each repository declares in
    transport.py (fastapi.md, «Correo y SMS»), and keeps their kinds.
    """
    kinds: list[str] = []

    def refuse(kind: str) -> Callable[..., Awaitable[None]]:
        """Fail every message of a kind."""

        async def send(*_: object) -> None:
            kinds.append(kind)
            raise httpx.HTTPError(f"Equipaggio refused the {kind}")

        return send

    monkeypatch.setattr(transport, "email", refuse("email"))
    monkeypatch.setattr(transport, "sms", refuse("sms"))
    return kinds


@pytest.mark.usefixtures("database", "refused")
async def test_a_message_equipaggio_refuses_is_a_503_and_keeps_nothing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The log says why, and no status stays behind."""
    with pytest.raises(errors.AppError) as raised:
        await deliveries.sms("+56221234567", "Hola", EXPIRES)
    assert raised.value.problem == errors.MESSAGE_NOT_SENT
    assert "A message did not reach Equipaggio" in caplog.text
    assert await store.client.keys("message:*") == []


async def test_a_notice_that_does_not_go_out_fails_its_request(
    session: AsyncSession, refused: list[str]
) -> None:
    """The change it tells is undone with the request."""
    account = Account(email="bea@example.com", role=Role.USER, language="es")
    session.add(account)
    await session.flush()
    with pytest.raises(errors.AppError) as raised:
        await notices.notify(session, account, notices.Notice.PASSWORD_CHANGED)
    assert raised.value.problem == errors.MESSAGE_NOT_SENT
    assert refused == ["email"]


@pytest.mark.usefixtures("database")
async def test_webhook_keeps_how_the_message_ended(
    client: AsyncClient, signer: Ed25519PrivateKey
) -> None:
    """A sent, a failed with its error, and a late sent ignored."""
    message_id = await deliveries.sms("+56221234567", "Hola", EXPIRES)
    assert (await tell(client, signer, event(message_id, "sent"))).status_code == 204
    assert (await status(client, message_id))["status"] == "sent"
    failed = event(message_id, "failed", "RESULT_ERROR_NO_SERVICE")
    assert (await tell(client, signer, failed)).status_code == 204
    assert await status(client, message_id) == {
        "id": str(message_id),
        "status": "failed",
        "error": "RESULT_ERROR_NO_SERVICE",
    }
    assert (await tell(client, signer, event(message_id, "sent"))).status_code == 204
    assert (await status(client, message_id))["status"] == "failed"


@pytest.mark.usefixtures("database")
async def test_repeated_webhook_does_not_repeat_its_effect(
    client: AsyncClient, signer: Ed25519PrivateKey
) -> None:
    """The same webhook-id answers 204 and changes nothing."""
    message_id = await deliveries.sms("+56221234567", "Hola", EXPIRES)
    webhook_id = str(uuid4())
    delivered = event(message_id, "delivered")
    assert (await tell(client, signer, delivered, webhook_id=webhook_id)).status_code == 204
    await deliveries.keep(message_id, deliveries.Delivery(MessageStatus.SENT, None))
    assert (await tell(client, signer, delivered, webhook_id=webhook_id)).status_code == 204
    assert (await status(client, message_id))["status"] == "sent"


@pytest.mark.usefixtures("database")
async def test_webhook_without_a_right_signature_or_in_time_is_a_401(
    client: AsyncClient, signer: Ed25519PrivateKey
) -> None:
    """Another key, a body changed or a timestamp 6 minutes away."""
    message_id = await deliveries.sms("+56221234567", "Hola", EXPIRES)
    body = event(message_id, "delivered")
    other = Ed25519PrivateKey.generate()
    assert (await tell(client, other, body)).status_code == 401
    headers = signed(signer, body)
    changed = event(message_id, "failed")
    response = await client.post("/api/webhooks/equipaggio", content=changed, headers=headers)
    assert response.status_code == 401
    late = datetime.now(UTC) - timedelta(minutes=6)
    assert (await tell(client, signer, body, at=late)).status_code == 401
    assert (await status(client, message_id))["status"] == "queued"


@pytest.mark.usefixtures("database")
async def test_webhook_of_a_message_gone_is_logged(
    client: AsyncClient, signer: Ed25519PrivateKey, caplog: pytest.LogCaptureFixture
) -> None:
    """A message the server no longer has answers 204 and warns."""
    gone = uuid4()
    assert (await tell(client, signer, event(gone, "delivered"))).status_code == 204
    assert str(gone) in caplog.text
    assert (await client.get(f"/api/messages/{gone}")).status_code == 404


@pytest.mark.usefixtures("database")
async def test_a_bounced_email_marks_its_address_until_one_is_delivered(
    client: AsyncClient, signer: Ed25519PrivateKey
) -> None:
    """The mark names no address, and another address has none."""
    message_id = await deliveries.email("bea@example.com", "Hola", "Hola", "<p>Hola</p>")
    bounced = event(message_id, "bounced", "550 5.1.1 no such user", kind="email")
    assert (await tell(client, signer, bounced)).status_code == 204
    assert await deliveries.invalid("bea@example.com")
    assert not await deliveries.invalid("ana@example.com")
    assert not [name for name in await store.client.keys("*") if b"bea" in name]
    again = await deliveries.email("bea@example.com", "Hola", "Hola", "<p>Hola</p>")
    delivered = event(again, "delivered", kind="email")
    assert (await tell(client, signer, delivered)).status_code == 204
    assert not await deliveries.invalid("bea@example.com")


async def test_a_notice_skips_an_address_that_bounced(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Equipaggio answers 409: the change goes on, and the mark stays.

    A code to the same address does fail.
    """

    async def refuse(*_: object) -> None:
        """Answer as Equipaggio to an address that bounced."""
        request = httpx.Request("PUT", f"{transport.API}/email/{uuid4()}")
        httpx.Response(409, request=request).raise_for_status()

    monkeypatch.setattr(transport, "email", refuse)
    account = Account(email="bea@example.com", role=Role.USER, language="es")
    session.add(account)
    await session.flush()
    await notices.notify(session, account, notices.Notice.EMAIL_CHANGED)
    assert await deliveries.invalid("bea@example.com")
    with pytest.raises(errors.AppError) as raised:
        await codes.send_email("bea@example.com", "123456", "es")
    assert raised.value.problem == errors.MESSAGE_NOT_SENT


def received_event(email_id: UUID) -> str:
    """Write the body of a webhook of an email that came."""
    data = {
        "id": str(email_id),
        "to": "ana.1@equipaggio.net",
        "from": "citas@sat.gob.mx",
        "subject": "Token",
        "receivedAt": "2026-12-21T10:00:00Z",
    }
    payload = {"type": "email.received", "timestamp": "2026-12-21T10:00:00Z", "data": data}
    return json.dumps(payload, separators=(",", ":"))


@pytest.mark.usefixtures("database")
async def test_an_email_that_came_is_taken_with_its_message(
    client: AsyncClient,
    signer: Ed25519PrivateKey,
    sent: list[httpx.Request],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The webhook fetches the message once; a repeat does nothing."""
    taken: list[tuple[ReceivedEmail, bytes]] = []

    async def take(email: ReceivedEmail, message: bytes) -> None:
        """Keep what received_mail.py gets."""
        taken.append((email, message))

    monkeypatch.setattr(received_mail, "received", take)
    email_id = uuid4()
    webhook_id = str(uuid4())
    body = received_event(email_id)
    assert (await tell(client, signer, body, webhook_id=webhook_id)).status_code == 204
    assert (await tell(client, signer, body, webhook_id=webhook_id)).status_code == 204
    (request,) = sent
    assert request.url.path == f"/api/email-received/{email_id}"
    ((email, message),) = taken
    assert (email.id, email.to, email.sender, email.subject) == (
        email_id,
        "ana.1@equipaggio.net",
        "citas@sat.gob.mx",
        "Token",
    )
    assert message == b"{}"
