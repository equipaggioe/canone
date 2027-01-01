"""The video calls: who waits, who attends, and how each one ends.

fastapi.md, «Videollamada». Equipaggio joins the two sides; what a call
is for, and who attends it, is of its reason, in calling.py.
"""

import logging
import time
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from functools import partial
from http import HTTPStatus
from uuid import UUID

import sqlalchemy as sa
from fastapi import HTTPException, UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import store
from app.database import SessionFactory
from app.enums import CallReason, EventLevel, Role
from app.errors import NOBODY_ATTENDS, AppError
from app.models.account.account import Account
from app.models.call.video_call import VideoCall, VideoCallStatus
from app.schemas.video_calls import VideoCallPut, VideoRoomEvent
from app.services import calling, events, limits, messages, push, roles, rows, scope, video_rooms
from app.services.call_reason import Reason
from app.services.fcm import Content
from app.services.uploads import Caller
from app.services.video_rooms import Side
from app.translations import catalog

logger = logging.getLogger(__name__)

# The longest a call lasts, with its wait.
LONGEST = timedelta(hours=2)
# The panel renews its attendance every minute, and a browser slows the
# timers of a tab that is not seen.
PRESENCE = timedelta(minutes=3)
# The calls an account starts, and the keys it asks for: one each time
# it enters, or comes back after a cut.
CALLS = (20, timedelta(hours=1))
KEYS = (120, timedelta(hours=1))
# A push about somebody who waits is of no use much later.
ALERT = timedelta(minutes=2)
TITLE = "Somebody waits for a video call"
BODY = "Open the calls to attend it."
CHANNEL = "calls"
# What stands for every tenant, and for every division of one.
EVERY = "*"


def log(session: AsyncSession, action: str, caller: Caller, row: VideoCall, what: str) -> None:
    """Log what was done to a call."""
    session.add(
        events.event(
            action,
            EventLevel.WARN,
            actor_id=caller.principal.account.id,
            target_type="video_call",
            target_id=str(row.id),
            ip_address=caller.client.ip_address,
            user_agent=caller.client.user_agent,
            details={"event": what},
        )
    )


def reason_of(name: CallReason) -> Reason:
    """Return the rules of a reason, or 422 if the product has none."""
    reason = calling.REASONS.get(name)
    if reason is None:
        raise HTTPException(HTTPStatus.UNPROCESSABLE_CONTENT, "Nobody is called for that here")
    return reason


# Who attends now: a sorted set for each reason and each reach, with the
# accounts by the moment their attendance ends.


def place(reason: CallReason, tenant: UUID | str | None, division: UUID | str) -> str:
    """Name the set of those who attend a reason in a reach."""
    return f"attending:{reason}:{tenant}:{division}"


def reach(reason: CallReason, caller: Caller) -> str:
    """Name the set where the caller attends: its tenant or division.

    The superadmin attends every tenant.
    """
    account = caller.principal.account
    if account.role == Role.SUPERADMIN:
        return place(reason, EVERY, EVERY)
    return place(reason, account.tenant_id, account.division_id or EVERY)


async def attended(session: AsyncSession, caller: Caller) -> list[CallReason]:
    """List the reasons whose calls the caller may attend."""
    permissions = await roles.of(session, caller.principal.account)
    return [name for name, reason in calling.REASONS.items() if reason.permission in permissions]


async def attend(session: AsyncSession, caller: Caller) -> None:
    """Say that the caller attends, until it stops renewing it."""
    until = time.time() + PRESENCE.total_seconds()
    for name in await attended(session, caller):
        key = reach(name, caller)
        await store.client.zadd(key, {str(caller.principal.account.id): until})
        await store.client.expire(key, PRESENCE)


async def leave(session: AsyncSession, caller: Caller) -> None:
    """Say that the caller attends no more."""
    for name in await attended(session, caller):
        await store.client.zrem(reach(name, caller), str(caller.principal.account.id))


async def present(reason: CallReason, account: Account) -> set[UUID]:
    """Return who attends now a reason for a person, but itself."""
    keys = [place(reason, EVERY, EVERY), place(reason, account.tenant_id, EVERY)]
    if account.division_id is not None:
        keys.append(place(reason, account.tenant_id, account.division_id))
    found: set[UUID] = set()
    for key in keys:
        members = await store.client.zrangebyscore(key, time.time(), "+inf")
        found |= {UUID(bytes(member).decode()) for member in members}
    return found - {account.id}


async def own(session: AsyncSession, caller: Caller, call_id: UUID) -> VideoCall | None:
    """Return a call of the caller, locked, or none."""
    return await session.scalar(
        sa.select(VideoCall)
        .where(VideoCall.id == call_id, VideoCall.account_id == caller.principal.account.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def owned(session: AsyncSession, caller: Caller, call_id: UUID) -> VideoCall:
    """Return a call of the caller that did not end; 404 or 409."""
    row = await own(session, caller, call_id)
    if row is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    going(row)
    return row


def going(row: VideoCall) -> None:
    """Answer 409 if the call ended."""
    if row.ended_at is not None or row.created_at <= datetime.now(UTC) - LONGEST:
        raise HTTPException(HTTPStatus.CONFLICT, "The call ended")


async def current(session: AsyncSession, caller: Caller) -> VideoCall | None:
    """Return the call of the caller that did not end, if any."""
    return await session.scalar(
        sa.select(VideoCall).where(
            VideoCall.account_id == caller.principal.account.id,
            VideoCall.ended_at.is_(None),
            VideoCall.created_at > datetime.now(UTC) - LONGEST,
        )
    )


async def put(
    session: AsyncSession, caller: Caller, call_id: UUID, body: VideoCallPut
) -> tuple[VideoCall, bool]:
    """Start a call; tell if it is new.

    Only while somebody attends its reason. The account is locked: two
    requests at once do not start two.
    """
    reason = reason_of(body.reason)
    account = await session.get_one(Account, caller.principal.account.id, with_for_update=True)
    row = await own(session, caller, call_id)
    if row is not None:
        if (row.reason, row.subject_id) != (body.reason, body.subject_id):
            raise HTTPException(HTTPStatus.CONFLICT, "The call is for something else")
        return row, False
    limit, window = CALLS
    rule = limits.Rule(f"video-call:{account.id}", limit, window, "Too many calls of this account")
    await limits.take(caller.client, rule)
    now = datetime.now(UTC)
    row = VideoCall(
        id=call_id,
        account_id=account.id,
        reason=body.reason,
        subject_id=body.subject_id,
        status=VideoCallStatus.OPEN,
    )
    await reason.opening(session, row)
    if not await present(body.reason, account):
        raise AppError(NOBODY_ATTENDS)
    # One that outlived its room, whose webhook never came.
    await session.execute(
        sa.update(VideoCall)
        .where(
            VideoCall.account_id == account.id,
            VideoCall.ended_at.is_(None),
            VideoCall.created_at <= now - LONGEST,
        )
        .values(status=VideoCallStatus.ENDED, ended_at=now)
    )
    try:
        async with session.begin_nested():
            session.add(row)
    except IntegrityError as error:
        if rows.of_another(error, VideoCall):
            raise HTTPException(HTTPStatus.NOT_FOUND) from error
        raise HTTPException(HTTPStatus.CONFLICT, "The account has another call open") from error
    log(session, "sensitive_create", caller, row, "started")
    await video_rooms.put(row.id, now + LONGEST)
    return row, True


async def key(caller: Caller, row: VideoCall, side: Side) -> str:
    """Ask for a new key of a side, within the limit of the account."""
    limit, window = KEYS
    who = caller.principal.account.id
    await limits.take(
        caller.client,
        limits.Rule(f"video-key:{who}", limit, window, "Too many entries to calls"),
    )
    return await video_rooms.key(row.id, side)


async def enter(session: AsyncSession, caller: Caller, call_id: UUID) -> str:
    """Return a key for the person, also after a cut."""
    return await key(caller, await owned(session, caller, call_id), Side.GUEST)


def reached(caller: Caller, reasons: Sequence[CallReason]) -> sa.Select[VideoCall]:
    """Select the calls the caller attends, in its reach.

    The policy leaves only its tenant, and whoever is of a division
    reaches only the people of its division.
    """
    query = sa.select(VideoCall).where(VideoCall.reason.in_(reasons))
    division_id = caller.principal.account.division_id
    if division_id is None:
        return query
    inside = sa.select(Account.id).where(Account.division_id == division_id)
    return query.where(VideoCall.account_id.in_(inside))


async def listing(
    session: AsyncSession, caller: Caller, reasons: Sequence[CallReason]
) -> Sequence[VideoCall]:
    """Return those who wait and those who talk, the oldest first."""
    query = (
        reached(caller, reasons)
        .where(
            VideoCall.ended_at.is_(None),
            VideoCall.created_at > datetime.now(UTC) - LONGEST,
            VideoCall.status.in_([VideoCallStatus.WAITING, VideoCallStatus.ACTIVE]),
        )
        .order_by(VideoCall.created_at, VideoCall.id)
    )
    return (await session.scalars(query)).all()


async def find(
    session: AsyncSession, caller: Caller, reasons: Sequence[CallReason], call_id: UUID
) -> VideoCall:
    """Return a call the caller attends, locked, or answer 404."""
    row = await session.scalar(
        reached(caller, reasons)
        .where(VideoCall.id == call_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if row is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    return row


def dropped(row: VideoCall) -> bool:
    """Tell whether whoever attended left the person waiting."""
    return (
        row.status == VideoCallStatus.WAITING
        and row.status_at is not None
        and row.attended_at is not None
        and row.status_at > row.attended_at
    )


async def take(
    session: AsyncSession, caller: Caller, reasons: Sequence[CallReason], call_id: UUID
) -> str:
    """Attend a call, and return the key of the operator.

    Again, whoever attends it comes back. Another one gets a 409, unless
    the first left the person waiting. Nobody attends its own call.
    """
    row = await find(session, caller, reasons, call_id)
    account_id = caller.principal.account.id
    if row.account_id == account_id:
        raise HTTPException(HTTPStatus.FORBIDDEN, "Nobody attends its own call")
    going(row)
    if row.attended_by != account_id:
        if row.attended_by is not None and not dropped(row):
            raise HTTPException(HTTPStatus.CONFLICT, "Somebody else attends the call")
        row.attended_by, row.attended_at = account_id, datetime.now(UTC)
        log(session, "sensitive_update", caller, row, "attended")
    return await key(caller, row, Side.HOST)


async def ask(
    session: AsyncSession,
    caller: Caller,
    reasons: Sequence[CallReason],
    call_id: UUID,
    photo: str,
) -> None:
    """Ask the person for a photo: only whoever attends the call."""
    row = await find(session, caller, reasons, call_id)
    going(row)
    if row.attended_by != caller.principal.account.id:
        raise HTTPException(HTTPStatus.CONFLICT, "Somebody else attends the call")
    photos = reason_of(row.reason).photos
    if photos is None:
        raise HTTPException(HTTPStatus.NOT_FOUND, "These calls ask for no photo")
    await photos.ask(session, row, photo)
    row.asked, row.answered_at = photo, None
    log(session, "sensitive_update", caller, row, "photo asked")


async def answer(
    session: AsyncSession, caller: Caller, call_id: UUID, photo: str, upload: UploadFile
) -> None:
    """Keep the photo the operator asked for; repeated, the last one."""
    row = await owned(session, caller, call_id)
    photos = reason_of(row.reason).photos
    if photos is None or row.asked != photo:
        raise HTTPException(HTTPStatus.CONFLICT, "Nobody asked for that photo")
    await photos.keep(session, caller, row, photo, upload)
    row.answered_at = datetime.now(UTC)


async def finish(session: AsyncSession, row: VideoCall, now: datetime) -> None:
    """Keep that a call ended, and do what its reason says."""
    row.status, row.ended_at = VideoCallStatus.ENDED, now
    await session.flush()
    await reason_of(row.reason).ended(session, row)


async def end(session: AsyncSession, caller: Caller, call_id: UUID) -> None:
    """Hang up for both: the person, or who attends; again, the same."""
    row = await own(session, caller, call_id)
    if row is None:
        row = await find(session, caller, await attended(session, caller), call_id)
    if row.ended_at is not None:
        return
    await finish(session, row, datetime.now(UTC))
    log(session, "sensitive_update", caller, row, "ended")
    await video_rooms.end(row.id)


async def told(body: bytes) -> None:
    """Keep what a webhook video_room.* says of who is in a room.

    One older than the last is left out: two may come out of order. A
    person who waits is told to those who attend.
    """
    event = VideoRoomEvent.model_validate_json(body)
    async with SessionFactory.begin() as session:
        await scope.platform(session)
        row = await session.get(
            VideoCall, event.data.id, with_for_update=True, populate_existing=True
        )
        if row is None:
            logger.warning("Equipaggio told of a room without a call: %s", event.data.id)
            return
        late = row.status_at is not None and event.timestamp < row.status_at
        if late or row.ended_at is not None:
            return
        row.status_at = event.timestamp
        if event.data.status == VideoCallStatus.ENDED:
            await finish(session, row, event.timestamp)
            return
        row.status = event.data.status
        if row.status == VideoCallStatus.ACTIVE and row.started_at is None:
            row.started_at = event.timestamp
        if row.status == VideoCallStatus.WAITING:
            await alert(session, row)
    await messages.flush(session)


def content(language: str, tag: str) -> Content:
    """Write the push that somebody waits, in a language."""
    t = catalog(language).gettext
    return Content(t(TITLE), t(BODY), calling.PAGE, CHANNEL, ALERT, tag)


async def alert(session: AsyncSession, row: VideoCall) -> None:
    """Push to those who attend that a person waits."""
    account = await session.get_one(Account, row.account_id)
    render = partial(content, tag=f"video-call-{row.id}")
    for account_id in await present(row.reason, account):
        await push.later(session, account_id, render, calling.PIECES)


async def purge(session: AsyncSession) -> None:
    """Delete the calls past the time the product keeps them."""
    if calling.KEPT is None:
        return
    old = datetime.now(UTC) - calling.KEPT
    await session.execute(sa.delete(VideoCall).where(VideoCall.created_at <= old))
    await session.commit()
