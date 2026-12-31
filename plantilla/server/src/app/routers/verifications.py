"""Who a person is (fastapi.md, «Verificación»).

The person sends the photos of its document; whoever has the permission
decides on them.
"""

from datetime import datetime
from http import HTTPStatus
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import ClientDep, PrincipalDep, SessionDep, permitted
from app.enums import IdentityPhoto, Permission
from app.models.verification.verification import Verification
from app.schemas.page import Page, decode_token, encode_token
from app.schemas.verifications import (
    CountryDocuments,
    DecisionPut,
    DocumentPhotos,
    OwnVerification,
    OwnVerifications,
    VerificationDetail,
    VerificationFilter,
    VerificationPhoto,
    VerificationPut,
    VerificationSummary,
)
from app.services import verifications, verified
from app.services.sessions import Principal
from app.services.uploads import Caller

router = APIRouter(tags=["verifications"])

# transversal.md: a PUT that creates answers 201, and another, 200.
FOUND: dict[int | str, dict[str, Any]] = {
    HTTPStatus.OK.value: {
        "model": OwnVerification,
        "description": "The verification, already started",
    }
}


async def person(principal: PrincipalDep, client: ClientDep) -> Caller:
    """Say who sends its own verification."""
    return Caller(principal, client)


PersonDep = Annotated[Caller, Depends(person)]


async def decider(
    principal: Annotated[Principal, Depends(permitted(Permission.VERIFY))], client: ClientDep
) -> Caller:
    """Say who decides on the verifications of others."""
    return Caller(principal, client)


DeciderDep = Annotated[Caller, Depends(decider)]


async def shown(session: AsyncSession, row: Verification) -> OwnVerification:
    """Write a verification as its person sees it."""
    files = await verifications.files_of(session, row)
    return OwnVerification(
        id=row.id,
        country=row.country,
        document=row.document,
        status=row.status,
        reason=row.reason,
        created_at=row.created_at,
        submitted_at=row.submitted_at,
        decided_at=row.decided_at,
        expires_at=row.expires_at,
        missing=verifications.missing(row, files),
    )


@router.get("/verification-documents")
async def documents(_: PrincipalDep) -> list[CountryDocuments]:
    """List the documents the product takes from each country."""
    return [
        CountryDocuments(
            country=country,
            documents=[
                DocumentPhotos(document=document, photos=list(photos))
                for document, photos in taken.items()
            ],
        )
        for country, taken in verified.DOCUMENTS.items()
    ]


@router.get("/verifications/current")
async def current(session: SessionDep, caller: PersonDep) -> OwnVerifications:
    """Give the last verification of the person, and the one valid."""
    account_id = caller.principal.account.id
    latest = await verifications.latest(session, account_id)
    approved = await verifications.approved(session, account_id)
    return OwnVerifications(
        latest=await shown(session, latest) if latest else None,
        approved=await shown(session, approved) if approved else None,
    )


@router.put("/verifications/{verification_id}", status_code=HTTPStatus.CREATED, responses=FOUND)
async def put(
    verification_id: UUID,
    session: SessionDep,
    caller: PersonDep,
    body: VerificationPut,
    response: Response,
) -> OwnVerification:
    """Start a verification, or change the document of one not sent."""
    row, new = await verifications.put(session, caller, verification_id, body)
    if not new:
        response.status_code = HTTPStatus.OK
    return await shown(session, row)


@router.put("/verifications/{verification_id}/photos/{photo}", status_code=HTTPStatus.NO_CONTENT)
async def add_photo(
    verification_id: UUID,
    photo: IdentityPhoto,
    session: SessionDep,
    caller: PersonDep,
    file: UploadFile,
) -> None:
    """Send a photo, in place of the previous one."""
    await verifications.add_photo(session, caller, verification_id, photo, file)


@router.put("/verifications/{verification_id}/submission", status_code=HTTPStatus.NO_CONTENT)
async def submit(verification_id: UUID, session: SessionDep, caller: PersonDep) -> None:
    """Send the verification to whoever decides."""
    await verifications.submit(session, caller, verification_id)


@router.get("/verifications")
async def page(
    session: SessionDep, caller: DeciderDep, params: Annotated[VerificationFilter, Query()]
) -> Page[VerificationSummary]:
    """Page the verifications sent, the one that waits longest first."""
    filters = params.model_dump(mode="json", include={"status", "account_id"})
    after = (
        decode_token(params.page_token, filters, tuple[datetime, UUID])
        if params.page_token
        else None
    )
    rows = await verifications.listing(session, caller, params, after)
    full = len(rows) == params.page_size
    next_token = encode_token((rows[-1].submitted_at, rows[-1].id), filters) if full else ""
    return Page(
        items=[VerificationSummary.model_validate(row) for row in rows], next_page_token=next_token
    )


@router.get("/verifications/{verification_id}")
async def get(
    verification_id: UUID, session: SessionDep, caller: DeciderDep
) -> VerificationDetail:
    """Give a verification to whoever decides, with its photos."""
    row = await verifications.find(session, caller, verification_id)
    files = await verifications.files_of(session, row)
    summary = VerificationSummary.model_validate(row)
    return VerificationDetail(
        **summary.model_dump(by_alias=False),
        notice=row.notice,
        consented_at=row.consented_at,
        decided_by=row.decided_by,
        method=row.method,
        reason=row.reason,
        photos=[VerificationPhoto.model_validate(file) for file in files],
    )


@router.get("/verifications/{verification_id}/photos/{file_id}", response_class=FileResponse)
async def photo(
    verification_id: UUID, file_id: UUID, session: SessionDep, caller: DeciderDep
) -> FileResponse:
    """Give a photo to whoever decides."""
    return await verifications.photo(session, caller, verification_id, file_id)


@router.put("/verifications/{verification_id}/decision", status_code=HTTPStatus.NO_CONTENT)
async def decide(
    verification_id: UUID, session: SessionDep, caller: DeciderDep, body: DecisionPut
) -> None:
    """Approve or reject a verification, or ask for photos again."""
    await verifications.decide(session, caller, verification_id, body)
