"""The contact: the form, answers, addresses and notices."""

import json
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
import sqlalchemy as sa
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import Role
from app.models.account.account import Account
from app.models.contact.contact_message import ContactMessage
from app.models.contact.contact_notice import ContactNotice
from app.models.contact.contact_request import ContactRequest
from app.schemas.messages import ReceivedEmail
from app.services import contact, sessions
from app.services.sessions import Client

ADDRESS = "contacto@equipaggio.net"
FORM = {
    "name": "Ana Pérez",
    "email": "Ana@Example.com",
    "message": "Quiero una demostración.",
    "privacyAccepted": True,
}


@pytest.fixture
async def superadmin(session: AsyncSession) -> Account:
    """Create the superadmin that answers."""
    row = Account(email="dueno@example.com", role=Role.SUPERADMIN, language="es")
    session.add(row)
    await session.flush()
    return row


async def opened(session: AsyncSession, account: Account) -> dict[str, str]:
    """Open an app session as a login would; return its header."""
    issued = await sessions.open_app(session, account, Client("127.0.0.1", "test"), "es")
    await session.flush()
    return {"Authorization": f"Bearer {issued.access_token}"}


@pytest.fixture
async def headers(session: AsyncSession, superadmin: Account) -> dict[str, str]:
    """Present the session of the superadmin."""
    return await opened(session, superadmin)


def bodies(
    sent: list[httpx.Request], method: str, prefix: str
) -> list[tuple[str, dict[str, Any]]]:
    """Give the path and JSON of each call to Equipaggio of a kind."""
    calls = [(request.method, request.url.path.removeprefix("/api"), request) for request in sent]
    return [
        (path, json.loads(request.content) if request.content else {})
        for verb, path, request in calls
        if verb == method and path.startswith(prefix)
    ]


def mail(to: str, in_reply_to: str | None = None) -> bytes:
    """Write an email as Equipaggio passes it."""
    message = EmailMessage()
    message["From"] = "Ana Pérez <ana@example.com>"
    message["To"] = to
    message["Subject"] = "Hola"
    message["Message-ID"] = f"<{uuid4()}@mail.gmail.com>"
    if in_reply_to is not None:
        message["In-Reply-To"] = in_reply_to
    message.set_content("¿Tienen precio por volumen?")
    return message.as_bytes()


def received(to: str) -> ReceivedEmail:
    """Write the data of an email.received."""
    return ReceivedEmail.model_validate(
        {
            "id": str(uuid4()),
            "to": to,
            "from": "ana@example.com",
            "subject": "Hola",
            "receivedAt": datetime.now(UTC).isoformat(),
        }
    )


async def requests_of(session: AsyncSession) -> list[ContactRequest]:
    """List the requests, fresh."""
    query = sa.select(ContactRequest).execution_options(populate_existing=True)
    return list(await session.scalars(query))


async def test_the_form_opens_a_request_and_the_superadmin_lists_it(
    client: AsyncClient, headers: dict[str, str]
) -> None:
    """The email is lowered; the request waits for an answer."""
    response = await client.post("/api/contact-requests", json=FORM)
    assert response.status_code == 204
    page = (await client.get("/api/contact-requests", headers=headers)).json()
    [item] = page["items"]
    assert (item["name"], item["email"], item["waiting"]) == ("Ana Pérez", "ana@example.com", True)
    detail = (await client.get(f"/api/contact-requests/{item['id']}", headers=headers)).json()
    assert [(m["incoming"], m["body"]) for m in detail["messages"]] == [
        (True, "Quiero una demostración.")
    ]


async def test_a_bot_privacy_unaccepted_and_too_many_requests(
    client: AsyncClient, session: AsyncSession
) -> None:
    """A bot gets 204 and nothing; privacy is required; 5 an hour."""
    assert (
        await client.post("/api/contact-requests", json={**FORM, "website": "x"})
    ).status_code == 204
    assert await requests_of(session) == []
    unaccepted = await client.post(
        "/api/contact-requests", json={**FORM, "privacyAccepted": False}
    )
    assert unaccepted.status_code == 422
    for _ in range(4):
        assert (await client.post("/api/contact-requests", json=FORM)).status_code == 204
    over = await client.post("/api/contact-requests", json=FORM)
    assert (over.status_code, int(over.headers["Retry-After"]) > 0) == (429, True)


async def test_only_a_superadmin_reads_the_contact(
    client: AsyncClient, session: AsyncSession
) -> None:
    """Another account gets 403, and no session 401."""
    user = Account(email="ana@example.com", role=Role.USER, language="es")
    session.add(user)
    await session.flush()
    theirs = await opened(session, user)
    for path in ("/api/contact-requests", "/api/contact-addresses", "/api/contact-notice"):
        assert (await client.get(path, headers=theirs)).status_code == 403
        assert (await client.get(path)).status_code == 401


async def test_an_answer_goes_from_the_address_of_the_replies(
    client: AsyncClient,
    session: AsyncSession,
    headers: dict[str, str],
    sent: list[httpx.Request],
) -> None:
    """Without one, 409; with one, the email carries replyTo."""
    await client.post("/api/contact-requests", json=FORM)
    [request] = await requests_of(session)
    url = f"/api/contact-requests/{request.id}/replies"
    assert (await client.post(url, headers=headers, json={"body": "Claro."})).status_code == 409
    put = await client.put(
        f"/api/contact-addresses/{ADDRESS}", headers=headers, json={"reply": True}
    )
    assert put.json() == {"address": ADDRESS, "reply": True, "createdAt": put.json()["createdAt"]}
    assert bodies(sent, "PUT", "/email-addresses/") == [
        (f"/email-addresses/{ADDRESS}", {"expiresAt": None})
    ]
    answer = await client.post(url, headers=headers, json={"body": "Claro.\nTe escribo."})
    assert answer.status_code == 201
    [(path, email)] = bodies(sent, "PUT", "/email/")
    assert path == f"/email/{answer.json()['id']}"
    assert (email["to"], email["replyTo"]) == ("ana@example.com", ADDRESS)
    assert email["subject"].startswith("Tu mensaje a ")
    assert "inReplyTo" not in email
    assert email["html"] == "<p>Claro.</p><p>Te escribo.</p>"
    page = (await client.get("/api/contact-requests", headers=headers)).json()
    assert page["items"][0]["waiting"] is False


async def test_an_email_opens_a_request_and_its_reply_joins_it(
    client: AsyncClient,
    session: AsyncSession,
    headers: dict[str, str],
    sent: list[httpx.Request],
) -> None:
    """The answer goes in its thread, and the reply comes back."""
    await client.put(f"/api/contact-addresses/{ADDRESS}", headers=headers, json={"reply": True})
    first = mail(ADDRESS)
    assert await contact.received(session, received(ADDRESS), first)
    assert not await contact.received(session, received("otra@equipaggio.net"), mail("otra"))
    await session.commit()
    [request] = await requests_of(session)
    assert (request.name, request.email) == ("Ana Pérez", "ana@example.com")
    answer = await client.post(
        f"/api/contact-requests/{request.id}/replies", headers=headers, json={"body": "Sí."}
    )
    [(_, email)] = bodies(sent, "PUT", "/email/")
    thread = first.split(b"Message-ID: ")[1].split(b"\n")[0].decode().strip()
    assert email["inReplyTo"] == thread
    reply = mail(ADDRESS, in_reply_to=f"<{answer.json()['id']}@equipaggio.net>")
    assert await contact.received(session, received(ADDRESS), reply)
    await session.commit()
    assert len(await requests_of(session)) == 1
    detail = (await client.get(f"/api/contact-requests/{request.id}", headers=headers)).json()
    assert [m["incoming"] for m in detail["messages"]] == [True, False, True]
    assert detail["waiting"] is True


async def test_one_address_takes_the_replies_and_another_is_released(
    client: AsyncClient, headers: dict[str, str], sent: list[httpx.Request]
) -> None:
    """Marking another unmarks the first; DELETE releases it."""
    other = "ventas@equipaggio.net"
    await client.put(f"/api/contact-addresses/{ADDRESS}", headers=headers, json={"reply": True})
    await client.put(f"/api/contact-addresses/{other}", headers=headers, json={"reply": True})
    listed = (await client.get("/api/contact-addresses", headers=headers)).json()
    assert [(item["address"], item["reply"]) for item in listed] == [
        (ADDRESS, False),
        (other, True),
    ]
    gone = await client.delete(f"/api/contact-addresses/{ADDRESS}", headers=headers)
    assert gone.status_code == 204
    assert [path for path, _ in bodies(sent, "DELETE", "/email-addresses/")] == [
        f"/email-addresses/{ADDRESS}"
    ]
    listed = (await client.get("/api/contact-addresses", headers=headers)).json()
    assert [item["address"] for item in listed] == [other]


async def test_each_superadmin_hears_at_most_once_an_hour(
    client: AsyncClient,
    session: AsyncSession,
    superadmin: Account,
    headers: dict[str, str],
    sent: list[httpx.Request],
) -> None:
    """Email by default; SMS needs a phone; none sends nothing."""
    assert (await client.get("/api/contact-notice", headers=headers)).json() == {
        "channel": "email"
    }
    sms = await client.put("/api/contact-notice", headers=headers, json={"channel": "sms"})
    assert sms.status_code == 422
    await client.post("/api/contact-requests", json=FORM)
    await client.post("/api/contact-requests", json=FORM)
    await contact.hourly(session)
    [(_, email)] = bodies(sent, "PUT", "/email/")
    assert email["to"] == "dueno@example.com"
    assert email["text"].startswith("2 mensajes nuevos en el contacto de ")
    assert "Ana" not in email["text"]
    await client.post("/api/contact-requests", json=FORM)
    await contact.hourly(session)
    assert len(bodies(sent, "PUT", "/email/")) == 1
    row = await session.get_one(ContactNotice, superadmin.id, populate_existing=True)
    row.notified_at = datetime.now(UTC) - timedelta(hours=2)
    await session.commit()
    await client.put("/api/contact-notice", headers=headers, json={"channel": "none"})
    await contact.hourly(session)
    assert len(bodies(sent, "PUT", "/email/")) == 1


async def test_a_request_goes_365_days_after_its_last_message(
    client: AsyncClient, session: AsyncSession
) -> None:
    """Its messages go with it."""
    await client.post("/api/contact-requests", json=FORM)
    old = datetime.now(UTC) - contact.KEPT - timedelta(seconds=1)
    await session.execute(sa.update(ContactRequest).values(last_message_at=old))
    await session.commit()
    await contact.hourly(session)
    assert await requests_of(session) == []
    assert await session.scalar(sa.select(sa.func.count()).select_from(ContactMessage)) == 0


def test_a_message_id_of_equipaggio_names_the_answer() -> None:
    """The id is the left part of <id@domain>."""
    answer = uuid4()
    assert contact.MESSAGE_ID.findall(f"<x@y> <{answer}@equipaggio.net>") == [str(answer)]
    assert UUID(contact.MESSAGE_ID.findall(f"<{answer}@a.b>")[0]) == answer
