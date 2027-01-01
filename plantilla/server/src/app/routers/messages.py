"""How a message is, and the webhook of Equipaggio that tells it."""

from datetime import UTC, datetime
from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.dependencies import public
from app.schemas.messages import MessageView, ReceivedEvent, WebhookEvent, WebhookKind
from app.services import received_mail, sending, transport, webhooks

router = APIRouter(tags=["messages"])

# The webhook of an email that came to an address of the server.
RECEIVED = "email.received"


async def monitor(message_id: UUID, response: Response) -> MessageView:
    """Answer a sent message and where to follow it (RFC 9110, 202)."""
    found = await sending.find(message_id)
    if found is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    response.headers["Location"] = f"/api/messages/{message_id}"
    return MessageView(id=message_id, status=found.status, error=found.error)


@router.get("/messages/{message_id}", dependencies=[Depends(public)])
async def status(message_id: UUID) -> MessageView:
    """Show how a message is, or answer 404 once it is gone."""
    found = await sending.find(message_id)
    if found is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    return MessageView(id=message_id, status=found.status, error=found.error)


@router.post(
    "/webhooks/equipaggio", status_code=HTTPStatus.NO_CONTENT, dependencies=[Depends(public)]
)
async def webhook(request: Request) -> None:
    """Keep how a message ended, or take an email that came.

    An email.received fetches its message and passes it to
    received_mail.py; if that fails, the answer is not a 2xx and
    Equipaggio tries again. What is not of a message goes to its
    handler, as a video_room.*.
    """
    body = await request.body()
    webhook_id = webhooks.verify(request.headers, body, datetime.now(UTC))
    if await webhooks.seen(webhook_id):
        return
    try:
        kind = WebhookKind.model_validate_json(body).type
        handler = webhooks.HANDLERS.get(kind.partition(".")[0])
        if handler is not None:
            await handler(body)
        elif kind == RECEIVED:
            email = ReceivedEvent.model_validate_json(body).data
            await received_mail.received(email, await transport.received_email(email.id))
        else:
            event = WebhookEvent.model_validate_json(body)
            await sending.record(event.data.id, event.data.status, event.data.error)
    except ValidationError as error:
        raise RequestValidationError(error.errors()) from error
    await webhooks.remember(webhook_id)
