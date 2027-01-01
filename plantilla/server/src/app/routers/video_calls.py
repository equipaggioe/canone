"""The video calls (fastapi.md, «Videollamada»).

A person calls and waits; whoever has the permission of the reason
attends. Each side enters the room of Equipaggio with its own key.
"""

from http import HTTPStatus
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query, Request, Response, UploadFile

from app.dependencies import ClientDep, PrincipalDep, SessionDep, refuse
from app.enums import CallReason
from app.models.call.video_call import VideoCall
from app.schemas.video_calls import (
    CallAvailability,
    CurrentVideoCall,
    OwnVideoCall,
    PhotoName,
    PhotoRequest,
    VideoCallEntry,
    VideoCallPut,
    VideoCallView,
)
from app.services import video_calls, video_rooms
from app.services.uploads import Caller

router = APIRouter(prefix="/video-calls", tags=["videoCalls"])

# transversal.md: a PUT that creates answers 201, and another, 200.
FOUND: dict[int | str, dict[str, Any]] = {
    HTTPStatus.OK.value: {"model": OwnVideoCall, "description": "The call, already started"}
}


async def person(principal: PrincipalDep, client: ClientDep) -> Caller:
    """Say who calls."""
    return Caller(principal, client)


CallerDep = Annotated[Caller, Depends(person)]


async def reasons(
    request: Request, session: SessionDep, principal: PrincipalDep, client: ClientDep
) -> list[CallReason]:
    """List what the caller attends, or answer 403."""
    found = await video_calls.attended(session, Caller(principal, client))
    if not found:
        await refuse(request, principal, client, "The role attends no calls")
    return found


ReasonsDep = Annotated[list[CallReason], Depends(reasons)]


def shown(row: VideoCall) -> OwnVideoCall:
    """Write a call as its person sees it."""
    return OwnVideoCall(
        id=row.id,
        reason=row.reason,
        subject_id=row.subject_id,
        status=row.status,
        created_at=row.created_at,
        started_at=row.started_at,
        ended_at=row.ended_at,
        asked=row.asked if row.answered_at is None else None,
    )


@router.get("/availability")
async def availability(
    caller: CallerDep, reason: Annotated[CallReason, Query()]
) -> CallAvailability:
    """Tell a person whether somebody attends that reason now."""
    video_calls.reason_of(reason)
    found = await video_calls.present(reason, caller.principal.account)
    return CallAvailability(available=bool(found))


@router.put("/attendance", status_code=HTTPStatus.NO_CONTENT)
async def attend(session: SessionDep, caller: CallerDep, _: ReasonsDep) -> None:
    """Say that the caller attends; the panel repeats it each minute."""
    await video_calls.attend(session, caller)


@router.delete("/attendance", status_code=HTTPStatus.NO_CONTENT)
async def leave(session: SessionDep, caller: CallerDep, _: ReasonsDep) -> None:
    """Say that the caller attends no more."""
    await video_calls.leave(session, caller)


@router.get("/current")
async def current(session: SessionDep, caller: CallerDep) -> CurrentVideoCall:
    """Give the person its call that did not end, to come back to it."""
    row = await video_calls.current(session, caller)
    return CurrentVideoCall(video_call=shown(row) if row else None)


@router.get("")
async def listing(
    session: SessionDep, caller: CallerDep, attended: ReasonsDep
) -> list[VideoCallView]:
    """List who waits and who talks, the oldest first; short."""
    rows = await video_calls.listing(session, caller, attended)
    return [VideoCallView.model_validate(row) for row in rows]


@router.put("/{call_id}", status_code=HTTPStatus.CREATED, responses=FOUND)
async def put(
    call_id: UUID, session: SessionDep, caller: CallerDep, body: VideoCallPut, response: Response
) -> OwnVideoCall:
    """Start a call, if somebody attends its reason."""
    row, new = await video_calls.put(session, caller, call_id, body)
    if not new:
        response.status_code = HTTPStatus.OK
    return shown(row)


@router.get("/{call_id}")
async def get(
    call_id: UUID, session: SessionDep, caller: CallerDep, attended: ReasonsDep
) -> VideoCallView:
    """Give a call to whoever attends."""
    row = await video_calls.find(session, caller, attended, call_id)
    return VideoCallView.model_validate(row)


@router.post("/{call_id}/key")
async def enter(call_id: UUID, session: SessionDep, caller: CallerDep) -> VideoCallEntry:
    """Let the person in, or back in after a cut."""
    key = await video_calls.enter(session, caller, call_id)
    return VideoCallEntry(url=video_rooms.WEBSOCKET, key=key)


@router.post("/{call_id}/attendance")
async def take(
    call_id: UUID, session: SessionDep, caller: CallerDep, attended: ReasonsDep
) -> VideoCallEntry:
    """Attend a call, or come back to it after a cut."""
    key = await video_calls.take(session, caller, attended, call_id)
    return VideoCallEntry(url=video_rooms.WEBSOCKET, key=key)


@router.put("/{call_id}/asked", status_code=HTTPStatus.NO_CONTENT)
async def ask(
    call_id: UUID,
    session: SessionDep,
    caller: CallerDep,
    attended: ReasonsDep,
    body: PhotoRequest,
) -> None:
    """Ask the person for a photo during the call."""
    await video_calls.ask(session, caller, attended, call_id, body.photo)


@router.put("/{call_id}/photos/{photo}", status_code=HTTPStatus.NO_CONTENT)
async def answer(
    call_id: UUID,
    photo: Annotated[PhotoName, Path()],
    session: SessionDep,
    caller: CallerDep,
    file: UploadFile,
) -> None:
    """Send the photo the operator asked for."""
    await video_calls.answer(session, caller, call_id, photo, file)


@router.post("/{call_id}/end", status_code=HTTPStatus.NO_CONTENT)
async def end(call_id: UUID, session: SessionDep, caller: CallerDep) -> None:
    """Hang up, either side."""
    await video_calls.end(session, caller, call_id)
