"""The video calls of a person with an operator."""

from typing import Annotated
from uuid import UUID

from pydantic import ConfigDict, StringConstraints

from app.enums import CallReason
from app.models.call.video_call import VideoCallStatus
from app.schemas.base import InputSchema, Schema, Timestamp

# The name of a photo, as it goes in a path.
PhotoName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,50}$")]


class CallAvailability(Schema):
    """Whether somebody attends the calls of a reason now."""

    available: bool


class VideoCallPut(InputSchema):
    """Why the person calls, and what about if the reason needs it."""

    reason: CallReason
    subject_id: UUID | None = None


class OwnVideoCall(Schema):
    """A call, as its person sees it."""

    id: UUID
    reason: CallReason
    subject_id: UUID | None
    status: VideoCallStatus
    created_at: Timestamp
    started_at: Timestamp | None
    ended_at: Timestamp | None
    # The photo the operator waits for; null once it came.
    asked: str | None


class CurrentVideoCall(Schema):
    """The call of the person that did not end, if any."""

    # Not call: freezed does not compile a field with that name.
    video_call: OwnVideoCall | None


class VideoCallView(Schema):
    """A call, as whoever attends sees it."""

    id: UUID
    account_id: UUID
    reason: CallReason
    subject_id: UUID | None
    status: VideoCallStatus
    created_at: Timestamp
    attended_by: UUID | None
    started_at: Timestamp | None
    ended_at: Timestamp | None
    asked: str | None
    answered_at: Timestamp | None


class VideoCallEntry(Schema):
    """What opens the WebSocket of a side; a new one replaces it."""

    url: str
    key: str


class PhotoRequest(InputSchema):
    """The photo the operator asks for during the call."""

    photo: PhotoName


class VideoRoomData(Schema):
    """The room a webhook of Equipaggio tells of."""

    # transversal.md: the answer of an external service ignores what
    # the server does not read.
    model_config = ConfigDict(extra="ignore")

    id: UUID
    status: VideoCallStatus


class VideoRoomEvent(Schema):
    """A webhook video_room.* of Equipaggio."""

    model_config = ConfigDict(extra="ignore")

    type: str
    timestamp: Timestamp
    data: VideoRoomData
