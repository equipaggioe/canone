"""The video call of a verification of who a person is.

fastapi.md, «Videollamada»: only in a server with both. calling.py
declares it as a reason, and verified.py asks for it if an approval
needs one.
"""

from datetime import UTC, datetime
from http import HTTPStatus

import sqlalchemy as sa
from fastapi import HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import IdentityPhoto
from app.models.call.video_call import VideoCall
from app.models.verification.verification import (
    Verification,
    VerificationMethod,
    VerificationStatus,
)
from app.services import verifications
from app.services.uploads import Caller


async def of(session: AsyncSession, call: VideoCall) -> Verification:
    """Return the verification of a call while it waits for a decision.

    Locked: the operator does not decide on it meanwhile.
    """
    row = await session.scalar(
        sa.select(Verification)
        .where(Verification.id == call.subject_id, Verification.account_id == call.account_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if row is None:
        raise HTTPException(HTTPStatus.NOT_FOUND, "The person has no such verification")
    if row.status != VerificationStatus.SUBMITTED:
        raise HTTPException(HTTPStatus.CONFLICT, "The verification does not wait for a decision")
    return row


async def submitted(session: AsyncSession, call: VideoCall) -> None:
    """Let the person call once its photos were sent."""
    await of(session, call)


def known(row: Verification, photo: str) -> IdentityPhoto:
    """Return a photo of the document of a verification, or 422."""
    for asked in verifications.asked(row.country, row.document):
        if asked == photo:
            return asked
    raise HTTPException(HTTPStatus.UNPROCESSABLE_CONTENT, "The document has no such photo")


async def ask(session: AsyncSession, call: VideoCall, photo: str) -> None:
    """Refuse a photo that the document does not have."""
    known(await of(session, call), photo)


async def keep(
    session: AsyncSession, caller: Caller, call: VideoCall, photo: str, upload: UploadFile
) -> None:
    """Keep a photo of the call in place of the one that was sent.

    It is the only way what was submitted changes. The verification
    counts as sent now: a decision on what was read before is a 409.
    """
    row = await of(session, call)
    await verifications.keep_photo(session, caller, row, known(row, photo), upload)
    row.submitted_at = datetime.now(UTC)
    verifications.log(session, "sensitive_update", caller, row, "photo of a call")


async def require(session: AsyncSession, row: Verification) -> None:
    """Refuse an approval without a call that its decider attended.

    decided() of verified.py calls it in a product that demands the
    call.
    """
    if row.status != VerificationStatus.APPROVED:
        return
    query = sa.select(VideoCall.id).where(
        VideoCall.subject_id == row.id,
        VideoCall.attended_by == row.decided_by,
        VideoCall.started_at.is_not(None),
    )
    talked = await session.scalar(query.limit(1)) is not None
    if row.method != VerificationMethod.VIDEO_CALL or not talked:
        raise HTTPException(HTTPStatus.CONFLICT, "The approval needs a video call")
