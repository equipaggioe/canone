"""How a message is, and the webhook of Equipaggio that tells it."""

from datetime import UTC, datetime
from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.dependencies import public
from app.schemas.messages import MessageView, WebhookEvent
from app.services import deliveries, webhooks

router = APIRouter(tags=["messages"])


async def monitor(message_id: UUID, response: Response) -> MessageView:
    """Answer a sent message and where to follow it (RFC 9110, 202)."""
    found = await deliveries.find(message_id)
    if found is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    response.headers["Location"] = f"/api/messages/{message_id}"
    return MessageView(id=message_id, status=found.status, error=found.error)


@router.get("/messages/{message_id}", dependencies=[Depends(public)])
async def status(message_id: UUID) -> MessageView:
    """Show how a message is, or answer 404 once it is gone."""
    found = await deliveries.find(message_id)
    if found is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    return MessageView(id=message_id, status=found.status, error=found.error)


@router.post(
    "/webhooks/equipaggio", status_code=HTTPStatus.NO_CONTENT, dependencies=[Depends(public)]
)
async def webhook(request: Request) -> None:
    """Keep how a message ended, as Equipaggio tells it."""
    body = await request.body()
    webhook_id = webhooks.verify(request.headers, body, datetime.now(UTC))
    if await webhooks.seen(webhook_id):
        return
    try:
        event = WebhookEvent.model_validate_json(body)
    except ValidationError as error:
        raise RequestValidationError(error.errors()) from error
    await deliveries.record(event.data.id, event.data.status, event.data.error)
    await webhooks.remember(webhook_id)
