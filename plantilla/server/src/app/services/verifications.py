"""Who a person is: the photos it sends, and what is decided on them.

fastapi.md, «Verificación». The photos and the decision are of this
server; what the product asks for, and what a decision means in it, is
in verified.py.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from http import HTTPStatus
from uuid import UUID

import sqlalchemy as sa
from fastapi import HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import EventLevel, IdentityDocument, IdentityPhoto
from app.models.account.account import Account
from app.models.verification.verification import Verification, VerificationStatus
from app.models.verification.verification_file import VerificationFile
from app.schemas.verifications import (
    DecisionPut,
    VerificationFilter,
    VerificationOutcome,
    VerificationPut,
)
from app.services import events, rows, uploads, verified
from app.services.uploads import Accepted, Caller

# What the camera of a phone or of a browser gives.
PHOTOS = Accepted(frozenset({"JPEG", "PNG", "WEBP"}), 8 * 1024 * 1024)
# The person still changes it.
EDITABLE = frozenset({VerificationStatus.DRAFT, VerificationStatus.RETURNED})
DECIDED = frozenset({VerificationStatus.APPROVED, VerificationStatus.REJECTED})

Files = Sequence[VerificationFile]


def asked(country: str, document: IdentityDocument) -> tuple[IdentityPhoto, ...]:
    """Return the photos of a document, or 422 if it is not taken."""
    photos = verified.DOCUMENTS.get(country, {}).get(document)
    if photos is None:
        raise HTTPException(
            HTTPStatus.UNPROCESSABLE_CONTENT, "The product does not take that document"
        )
    return photos


def missing(row: Verification, files: Files) -> list[IdentityPhoto]:
    """List the photos left to send, in the order they are asked.

    None of a document the product no longer takes.
    """
    if row.status not in EDITABLE:
        return []
    sent = {file.photo for file in files if not file.refused}
    photos = verified.DOCUMENTS.get(row.country, {}).get(row.document, ())
    return [photo for photo in photos if photo not in sent]


def log(session: AsyncSession, action: str, caller: Caller, row: Verification, what: str) -> None:
    """Log what was done to a verification, without its data."""
    session.add(
        events.event(
            action,
            EventLevel.WARN,
            actor_id=caller.principal.account.id,
            target_type="verification",
            target_id=str(row.id),
            ip_address=caller.client.ip_address,
            user_agent=caller.client.user_agent,
            details={"event": what},
        )
    )


async def files_of(session: AsyncSession, row: Verification) -> Files:
    """Return the photos of a verification, the first sent first."""
    query = (
        sa.select(VerificationFile)
        .where(VerificationFile.verification_id == row.id)
        .order_by(VerificationFile.created_at, VerificationFile.id)
        .execution_options(populate_existing=True)
    )
    return (await session.scalars(query)).all()


async def drop(session: AsyncSession, *which: sa.ColumnElement[bool]) -> None:
    """Delete photos; the sweep deletes them from disk."""
    query = sa.delete(VerificationFile).where(*which).returning(VerificationFile.id)
    session.add_all(
        events.event("upload_delete", EventLevel.INFO, target_type="file", target_id=str(file_id))
        for file_id in (await session.scalars(query)).all()
    )


async def latest(session: AsyncSession, account_id: UUID) -> Verification | None:
    """Return the last verification an account started."""
    return await session.scalar(
        sa.select(Verification)
        .where(Verification.account_id == account_id)
        .order_by(Verification.created_at.desc(), Verification.id.desc())
        .limit(1)
    )


async def approved(session: AsyncSession, account_id: UUID) -> Verification | None:
    """Return the approved one that holds, if any."""
    return await session.scalar(
        sa.select(Verification)
        .where(
            Verification.account_id == account_id,
            Verification.status == VerificationStatus.APPROVED,
            Verification.expires_at.is_(None) | (Verification.expires_at > datetime.now(UTC)),
        )
        .order_by(Verification.decided_at.desc(), Verification.id.desc())
        .limit(1)
    )


async def own(session: AsyncSession, caller: Caller, verification_id: UUID) -> Verification | None:
    """Return a verification of the caller, locked, or none."""
    return await session.scalar(
        sa.select(Verification)
        .where(
            Verification.id == verification_id,
            Verification.account_id == caller.principal.account.id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def editable(session: AsyncSession, caller: Caller, verification_id: UUID) -> Verification:
    """Return one the caller still changes; 404 if none, 409 if not."""
    row = await own(session, caller, verification_id)
    if row is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    if row.status not in EDITABLE:
        raise HTTPException(HTTPStatus.CONFLICT, "The verification was already submitted")
    return row


async def put(
    session: AsyncSession, caller: Caller, verification_id: UUID, body: VerificationPut
) -> tuple[Verification, bool]:
    """Start a verification, or change its document; tell if it is new.

    The account is locked: two requests at once do not start two. What
    another document does not ask for is deleted.
    """
    photos = asked(body.country, body.document)
    account = await session.get_one(Account, caller.principal.account.id, with_for_update=True)
    row = await own(session, caller, verification_id)
    now = datetime.now(UTC)
    if row is None:
        row = Verification(
            id=verification_id,
            account_id=account.id,
            country=body.country,
            document=body.document,
            notice=body.notice,
            consented_at=now,
            status=VerificationStatus.DRAFT,
        )
        try:
            async with session.begin_nested():
                session.add(row)
        except IntegrityError as error:
            if rows.of_another(error, Verification):
                raise HTTPException(HTTPStatus.NOT_FOUND) from error
            raise HTTPException(
                HTTPStatus.CONFLICT, "The account has another verification open"
            ) from error
        log(session, "sensitive_create", caller, row, "started")
        return row, True
    if (row.country, row.document, row.notice) == (body.country, body.document, body.notice):
        return row, False
    if row.status not in EDITABLE:
        raise HTTPException(HTTPStatus.CONFLICT, "The verification was already submitted")
    row.country, row.document = body.country, body.document
    row.notice, row.consented_at = body.notice, now
    await drop(
        session, VerificationFile.verification_id == row.id, VerificationFile.photo.not_in(photos)
    )
    log(session, "sensitive_update", caller, row, "changed")
    return row, False


async def add_photo(
    session: AsyncSession,
    caller: Caller,
    verification_id: UUID,
    photo: IdentityPhoto,
    upload: UploadFile,
) -> None:
    """Keep a photo of a verification the person still changes."""
    row = await editable(session, caller, verification_id)
    await keep_photo(session, caller, row, photo, upload)


async def keep_photo(
    session: AsyncSession,
    caller: Caller,
    row: Verification,
    photo: IdentityPhoto,
    upload: UploadFile,
) -> None:
    """Keep a photo of a verification, in place of the previous one."""
    if photo not in asked(row.country, row.document):
        raise HTTPException(HTTPStatus.NOT_FOUND, "The document does not ask for that photo")
    await drop(
        session, VerificationFile.verification_id == row.id, VerificationFile.photo == photo
    )
    file = VerificationFile(verification_id=row.id, tenant_id=row.tenant_id, photo=photo)
    await uploads.keep(session, caller, upload, PHOTOS, file)
    row.updated_at = datetime.now(UTC)


async def submit(session: AsyncSession, caller: Caller, verification_id: UUID) -> None:
    """Send a verification to whoever decides; repeated, the same."""
    row = await own(session, caller, verification_id)
    if row is not None and row.status == VerificationStatus.SUBMITTED:
        return
    row = await editable(session, caller, verification_id)
    asked(row.country, row.document)
    if missing(row, await files_of(session, row)):
        raise HTTPException(HTTPStatus.CONFLICT, "Photos of the document are missing")
    row.status = VerificationStatus.SUBMITTED
    row.submitted_at = datetime.now(UTC)
    row.decided_at = row.decided_by = row.reason = None
    log(session, "sensitive_update", caller, row, "submitted")


def reached(caller: Caller) -> sa.Select[Verification]:
    """Select what the caller decides: what was sent, in its reach.

    The policy leaves only its tenant, and whoever is of a division
    reaches only the people of its division.
    """
    query = sa.select(Verification).where(Verification.submitted_at.is_not(None))
    division_id = caller.principal.account.division_id
    if division_id is None:
        return query
    inside = sa.select(Account.id).where(Account.division_id == division_id)
    return query.where(Verification.account_id.in_(inside))


async def listing(
    session: AsyncSession,
    caller: Caller,
    filters: VerificationFilter,
    after: tuple[datetime, UUID] | None,
) -> Sequence[Verification]:
    """Return a page, the one that waits longest first."""
    query = reached(caller)
    if filters.status is not None:
        query = query.where(Verification.status == filters.status)
    if filters.account_id is not None:
        query = query.where(Verification.account_id == filters.account_id)
    if after is not None:
        query = query.where(sa.tuple_(Verification.submitted_at, Verification.id) > after)
    query = query.order_by(Verification.submitted_at, Verification.id).limit(filters.page_size)
    return (await session.scalars(query)).all()


async def find(
    session: AsyncSession, caller: Caller, verification_id: UUID, *, lock: bool = False
) -> Verification:
    """Return one the caller decides, or answer 404."""
    query = reached(caller).where(Verification.id == verification_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = await session.scalar(query)
    if row is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    return row


async def photo(
    session: AsyncSession, caller: Caller, verification_id: UUID, file_id: UUID
) -> FileResponse:
    """Give a photo to whoever decides, and log who read it."""
    row = await find(session, caller, verification_id)
    file = await session.get(VerificationFile, file_id)
    if file is None or file.verification_id != row.id:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    session.add(uploads.event("sensitive_read", EventLevel.WARN, caller, file.id))
    return await uploads.give(caller, file)


async def decide(
    session: AsyncSession, caller: Caller, verification_id: UUID, body: DecisionPut
) -> None:
    """Decide on a verification as it was read; repeated, the same.

    Nobody decides on its own. One decided by another, or sent again
    since it was read, is a 409.
    """
    row = await find(session, caller, verification_id, lock=True)
    account = caller.principal.account
    if row.account_id == account.id:
        raise HTTPException(HTTPStatus.FORBIDDEN, "Nobody decides on its own verification")
    status = VerificationStatus(body.outcome.value)
    read = row.submitted_at == body.submitted_at
    if read and (row.status, row.decided_by) == (status, account.id):
        return
    if not read or row.status != VerificationStatus.SUBMITTED:
        raise HTTPException(HTTPStatus.CONFLICT, "The verification changed since it was read")
    now = datetime.now(UTC)
    row.status, row.decided_at, row.decided_by = status, now, account.id
    row.method, row.reason = body.method, body.reason
    if body.outcome == VerificationOutcome.APPROVED and verified.VALID is not None:
        row.expires_at = now + verified.VALID
    if body.outcome == VerificationOutcome.RETURNED:
        await refuse(session, row, body.photos)
    log(session, "sensitive_update", caller, row, status.value)
    await session.flush()
    await verified.decided(session, row)


async def refuse(session: AsyncSession, row: Verification, photos: set[IdentityPhoto]) -> None:
    """Mark the photos to send again; 422 for one it does not have."""
    files = {file.photo: file for file in await files_of(session, row)}
    if photos - files.keys():
        raise HTTPException(HTTPStatus.UNPROCESSABLE_CONTENT, "The verification has no such photo")
    for name in photos:
        files[name].refused = True


async def purge(session: AsyncSession) -> None:
    """Delete the photos past the time the product keeps them.

    One never decided goes with them; a decision stays without its
    photos. One that waits for a decision keeps its own.
    """
    if verified.KEPT is None:
        return
    old = Verification.updated_at <= datetime.now(UTC) - verified.KEPT
    ended = sa.select(Verification.id).where(old, Verification.status.in_(EDITABLE | DECIDED))
    await drop(session, VerificationFile.verification_id.in_(ended))
    await session.execute(sa.delete(Verification).where(old, Verification.status.in_(EDITABLE)))
    await session.commit()
