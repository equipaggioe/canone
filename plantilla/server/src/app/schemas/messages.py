"""An email or an SMS sent, and the webhook that tells how it ended."""

from uuid import UUID

from pydantic import ConfigDict, Field

from app.enums import MessageStatus
from app.schemas.base import Schema, Timestamp


class MessageView(Schema):
    """A message the server sent, and how it is."""

    id: UUID
    status: MessageStatus
    error: str | None


class WebhookData(Schema):
    """The message a webhook of Equipaggio tells of."""

    # transversal.md: the answer of an external service ignores what
    # the server does not read.
    model_config = ConfigDict(extra="ignore")

    id: UUID
    status: MessageStatus
    error: str | None


class WebhookEvent(Schema):
    """A webhook of Equipaggio: sms.* or email.*."""

    model_config = ConfigDict(extra="ignore")

    type: str
    timestamp: Timestamp
    data: WebhookData


class WebhookKind(Schema):
    """The type of a webhook of Equipaggio, before reading its data."""

    model_config = ConfigDict(extra="ignore")

    type: str


class ReceivedEmail(Schema):
    """An email that came to an address the server registered."""

    model_config = ConfigDict(extra="ignore")

    id: UUID
    to: str
    sender: str = Field(alias="from")
    subject: str
    received_at: Timestamp


class ReceivedEvent(Schema):
    """The webhook email.received of Equipaggio."""

    model_config = ConfigDict(extra="ignore")

    type: str
    timestamp: Timestamp
    data: ReceivedEmail
