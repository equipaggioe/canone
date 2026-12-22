"""The contact: the form, requests, addresses and notices."""

from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, Field, StringConstraints

from app.models.contact.contact_notice import NoticeChannel
from app.schemas.base import InputSchema, Schema, Timestamp

# fastapi.md, «Contacto»: an address as a person writes it, in
# lowercase.
ContactEmail = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
    AfterValidator(str.lower),
]


def accepted(value: bool) -> bool:
    """Let through only the notice of privacy accepted."""
    if not value:
        raise ValueError("The notice of privacy must be accepted.")
    return value


class ContactRequestIn(InputSchema):
    """What the form of the landing sends."""

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    email: ContactEmail
    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
    ]
    privacy_accepted: Annotated[bool, AfterValidator(accepted)]
    # fastapi.md, «Contacto»: the field the form hides; only a bot fills
    # it.
    website: str = Field("", max_length=200)


class ContactRequestOut(Schema):
    """A request in the list: who, when, and who wrote last."""

    id: UUID
    name: str
    email: str
    created_at: Timestamp
    last_message_at: Timestamp
    # True when the last message is of the person: it waits for an
    # answer.
    waiting: bool


class ContactMessageOut(Schema):
    """A message of a request."""

    id: UUID
    incoming: bool
    body: str
    created_at: Timestamp


class ContactRequestDetail(ContactRequestOut):
    """A request with its messages, the oldest first."""

    messages: list[ContactMessageOut]


class ContactReplyIn(InputSchema):
    """The answer of a superadmin."""

    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)]


class ContactAddressPut(InputSchema):
    """Whether the answers go out with this address."""

    reply: bool


class ContactAddressOut(Schema):
    """An address where the product receives email."""

    address: str
    reply: bool
    created_at: Timestamp


class ContactNoticePut(InputSchema):
    """How the superadmin hears of new messages."""

    channel: NoticeChannel


class ContactNoticeOut(Schema):
    """How the superadmin hears of new messages."""

    channel: NoticeChannel
