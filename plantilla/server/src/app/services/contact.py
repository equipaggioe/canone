"""The contact of the product: messages, answers and notices.

fastapi.md, «Contacto»: the form of the landing opens a request; an
email to an address of the product opens another, or joins the request
of the answer it replies to, by its In-Reply-To. A superadmin answers by
email, from the address of the replies, and each superadmin hears of new
messages at most once an hour, by email, SMS or not at all.
"""

import re
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from email import message_from_bytes
from email.message import EmailMessage
from email.policy import default
from email.utils import parseaddr
from functools import partial
from html import escape
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

import httpx
import sqlalchemy as sa
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.config import settings
from app.enums import Role
from app.errors import AppError
from app.models.account.account import Account
from app.models.contact.contact_address import ContactAddress
from app.models.contact.contact_message import ContactMessage
from app.models.contact.contact_notice import ContactNotice, NoticeChannel
from app.models.contact.contact_request import ContactRequest
from app.schemas.page import decode_token, encode_token
from app.services import deliveries, transport
from app.translations import BASE, catalog

if TYPE_CHECKING:
    from app.schemas.messages import ReceivedEmail

# fastapi.md, «Contacto»: a request goes 365 days after its last
# message.
KEPT = timedelta(days=365)
# At most one notice an hour to each superadmin.
NOTICE_EVERY = timedelta(hours=1)
# The longest message kept of an email that came; the rest is cut.
LONGEST = 20000
# Where the panel is, for the notice.
PANEL = f"https://{settings.domain}/panel/"
# An id in a Message-ID, as Equipaggio writes it: <id@domain>.
MESSAGE_ID = re.compile(r"<([0-9a-fA-F-]{36})@[^<>\s]+>")
# The texts of the server, in English, that the catalog translates.
SUBJECT = "Your message to {domain}"
NOTICE = "{count} new messages to the contact of {domain}. Read them in the panel: {panel}"


async def open_request(
    session: AsyncSession, name: str, email: str, body: str, language: str, message_id: str | None
) -> ContactRequest:
    """Open a request with its first message."""
    now = datetime.now(UTC)
    request = ContactRequest(
        name=name, email=email, language=language, created_at=now, last_message_at=now
    )
    session.add(request)
    await session.flush()
    session.add(
        ContactMessage(
            request_id=request.id,
            incoming=True,
            body=body,
            message_id=message_id,
            created_at=request.last_message_at,
        )
    )
    await session.flush()
    return request


def text_of(message: EmailMessage) -> str:
    """Give the text of an email, plain if it has it, cut at LONGEST."""
    part = message.get_body(preferencelist=("plain", "html"))
    content = part.get_content() if part is not None else ""
    return str(content).strip()[:LONGEST]


async def answered(session: AsyncSession, message: EmailMessage) -> ContactRequest | None:
    """Find the request of the answer an email replies to.

    By In-Reply-To or References.
    """
    found = MESSAGE_ID.findall(f"{message.get('In-Reply-To', '')} {message.get('References', '')}")
    ids = []
    for value in found:
        try:
            ids.append(UUID(value))
        except ValueError:
            continue
    if not ids:
        return None
    row = await session.scalar(
        sa.select(ContactMessage)
        .where(ContactMessage.id.in_(ids), ContactMessage.incoming.is_(False))
        .limit(1)
    )
    return None if row is None else await session.get(ContactRequest, row.request_id)


async def received(session: AsyncSession, email: "ReceivedEmail", content: bytes) -> bool:
    """Take an email to an address of the contact, if it was one.

    A reply to an answer joins its request; any other opens one.
    """
    known = sa.select(ContactAddress.id).where(ContactAddress.address == email.to.lower())
    if await session.scalar(known) is None:
        return False
    message = message_from_bytes(content, policy=default)
    assert isinstance(message, EmailMessage)
    body = text_of(message)
    message_id = str(message.get("Message-ID", "")).strip() or None
    request = await answered(session, message)
    if request is None:
        name, address = parseaddr(str(message.get("From", "")))
        await open_request(session, name or address, email.sender.lower(), body, BASE, message_id)
        return True
    now = datetime.now(UTC)
    session.add(
        ContactMessage(
            request_id=request.id, incoming=True, body=body, message_id=message_id, created_at=now
        )
    )
    request.last_message_at = now
    return True


async def last_messages(
    session: AsyncSession, requests: Sequence[ContactRequest]
) -> dict[UUID, ContactMessage]:
    """Give the last message of each request."""
    if not requests:
        return {}
    order = (ContactMessage.created_at.desc(), ContactMessage.id.desc())
    ranked = (
        sa.select(
            ContactMessage,
            sa.func.row_number()
            .over(partition_by=ContactMessage.request_id, order_by=order)
            .label("rank"),
        )
        .where(ContactMessage.request_id.in_([request.id for request in requests]))
        .subquery()
    )
    last = aliased(ContactMessage, ranked)
    rows = await session.scalars(sa.select(last).where(ranked.c.rank == 1))
    return {row.request_id: row for row in rows}


async def page(
    session: AsyncSession, size: int, token: str
) -> tuple[Sequence[ContactRequest], dict[UUID, ContactMessage], str]:
    """Page the requests, the one with the newest message first."""
    query = sa.select(ContactRequest)
    filters: dict[str, object] = {}
    if token:
        position = decode_token(token, filters, tuple[datetime, UUID])
        query = query.where(
            sa.tuple_(ContactRequest.last_message_at, ContactRequest.id) < position
        )
    rows = list(
        await session.scalars(
            query.order_by(ContactRequest.last_message_at.desc(), ContactRequest.id.desc()).limit(
                size
            )
        )
    )
    last = await last_messages(session, rows)
    if len(rows) < size:
        return rows, last, ""
    return rows, last, encode_token((rows[-1].last_message_at, rows[-1].id), filters)


async def get(
    session: AsyncSession, request_id: UUID
) -> tuple[ContactRequest, list[ContactMessage]]:
    """Find a request with its messages, or answer 404."""
    request = await session.get(ContactRequest, request_id)
    if request is None:
        raise HTTPException(404, "No such request")
    messages = await session.scalars(
        sa.select(ContactMessage)
        .where(ContactMessage.request_id == request.id)
        .order_by(ContactMessage.created_at, ContactMessage.id)
    )
    return request, list(messages)


async def reply(session: AsyncSession, request_id: UUID, body: str) -> ContactMessage:
    """Answer a request by email, within the request.

    It goes out with the address of the replies and, if the person wrote
    by email, in the thread of its last message. Without an address of
    the replies it answers 409.
    """
    request, messages = await get(session, request_id)
    address = await session.scalar(sa.select(ContactAddress).where(ContactAddress.reply.is_(True)))
    if address is None:
        raise HTTPException(409, "No address takes the replies: mark one first")
    thread = next(
        (
            message.message_id
            for message in reversed(messages)
            if message.incoming and message.message_id
        ),
        None,
    )
    t = catalog(request.language).gettext
    subject = t(SUBJECT).format(domain=settings.domain)
    html = "".join(f"<p>{escape(line)}</p>" for line in body.splitlines() if line.strip())
    email_id = uuid4()
    send = partial(
        transport.email,
        email_id,
        request.email,
        subject,
        body,
        html,
        reply_to=address.address,
        in_reply_to=thread,
    )
    await deliveries.queue(email_id, send)
    now = datetime.now(UTC)
    row = ContactMessage(
        id=email_id, request_id=request.id, incoming=False, body=body, created_at=now
    )
    session.add(row)
    request.last_message_at = now
    await session.flush()
    return row


async def addresses(session: AsyncSession) -> Sequence[ContactAddress]:
    """List the addresses of the contact."""
    return (
        await session.scalars(sa.select(ContactAddress).order_by(ContactAddress.address))
    ).all()


async def put_address(session: AsyncSession, address: str, reply: bool) -> ContactAddress:
    """Receive at an address of Equipaggio.

    Again, it changes whether it takes the replies.
    Equipaggio registers it without an end; another product's answers
    409, which the server passes on. The address of the replies is only
    one: marking another unmarks it.
    """
    address = address.strip().lower()
    row = await session.scalar(sa.select(ContactAddress).where(ContactAddress.address == address))
    if row is None:
        try:
            await transport.register_address(address, None)
        except httpx.HTTPStatusError as error:
            status = error.response.status_code
            if status in (409, 422):
                raise HTTPException(status, "Equipaggio does not give this address") from error
            raise
        row = ContactAddress(address=address, reply=False)
        session.add(row)
    if reply and not row.reply:
        await session.execute(
            sa.update(ContactAddress).where(ContactAddress.reply.is_(True)).values(reply=False)
        )
        await session.flush()
    row.reply = reply
    await session.flush()
    await session.refresh(row)
    return row


async def delete_address(session: AsyncSession, address: str) -> None:
    """Stop receiving at an address; another changes nothing."""
    row = await session.scalar(
        sa.select(ContactAddress).where(ContactAddress.address == address.strip().lower())
    )
    if row is None:
        return
    await transport.release_address(row.address)
    await session.delete(row)


async def channel(session: AsyncSession, account: Account) -> NoticeChannel:
    """Tell how a superadmin hears of new messages; email by default."""
    row = await session.get(ContactNotice, account.id)
    return NoticeChannel.EMAIL if row is None else row.channel


async def choose(session: AsyncSession, account: Account, chosen: NoticeChannel) -> None:
    """Keep the channel of a superadmin.

    SMS needs a phone, and email an email: 422.
    """
    if (chosen == NoticeChannel.SMS and account.phone is None) or (
        chosen == NoticeChannel.EMAIL and account.email is None
    ):
        raise HTTPException(422, "The account has no address for that channel")
    row = await session.get(ContactNotice, account.id)
    if row is None:
        session.add(ContactNotice(account_id=account.id, channel=chosen))
    else:
        row.channel = chosen


async def notify(session: AsyncSession, account: Account, now: datetime) -> bool:
    """Tell a superadmin how many messages came; True if it went.

    It counts since its last notice.
    The first notice counts the last hour.
    """
    row = await session.get(ContactNotice, account.id, populate_existing=True)
    chosen = NoticeChannel.EMAIL if row is None else row.channel
    since = now - NOTICE_EVERY if row is None or row.notified_at is None else row.notified_at
    if chosen == NoticeChannel.NONE or now - since < NOTICE_EVERY:
        return False
    count = await session.scalar(
        sa.select(sa.func.count())
        .select_from(ContactMessage)
        .where(ContactMessage.incoming.is_(True), ContactMessage.created_at > since)
    )
    if not count:
        return False
    t = catalog(account.language).gettext
    text = t(NOTICE).format(count=count, domain=settings.domain, panel=PANEL)
    if chosen == NoticeChannel.SMS and account.phone is not None:
        await deliveries.sms(account.phone, text, now + NOTICE_EVERY)
    elif chosen == NoticeChannel.EMAIL and account.email is not None:
        subject = t(SUBJECT).format(domain=settings.domain)
        await deliveries.email(account.email, subject, text, f"<p>{escape(text)}</p>")
    else:
        return False
    if row is None:
        session.add(ContactNotice(account_id=account.id, channel=chosen, notified_at=now))
    else:
        row.notified_at = now
    return True


async def hourly(session: AsyncSession) -> None:
    """Notify each superadmin, and delete the requests past KEPT.

    A notice that does not go out stays for the next hour, and the
    others still go.
    """
    now = datetime.now(UTC)
    superadmins = await session.scalars(
        sa.select(Account).where(Account.role == Role.SUPERADMIN, Account.disabled_at.is_(None))
    )
    for account in superadmins.all():
        try:
            async with session.begin_nested():
                await notify(session, account, now)
        except AppError:
            continue
    await session.execute(
        sa.delete(ContactRequest).where(ContactRequest.last_message_at <= now - KEPT)
    )
    await session.commit()
