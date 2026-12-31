"""The verifications: what a person sends, and what is decided."""

from enum import StrEnum
from typing import Annotated, Self
from uuid import UUID

from pydantic import AfterValidator, StringConstraints, model_validator

from app.enums import IdentityDocument, IdentityPhoto
from app.models.verification.verification import VerificationMethod, VerificationStatus
from app.schemas.base import InputSchema, Schema, Timestamp
from app.schemas.page import PageParams

# ISO 3166-1, two letters.
Country = Annotated[str, StringConstraints(pattern=r"^[A-Z]{2}$")]


def accepted(value: bool) -> bool:
    """Let through only the consent given."""
    if not value:
        raise ValueError("The person must consent.")
    return value


class DocumentPhotos(Schema):
    """A document the product takes, and the photos it asks for."""

    document: IdentityDocument
    photos: list[IdentityPhoto]


class CountryDocuments(Schema):
    """The documents the product takes from a country."""

    country: str
    documents: list[DocumentPhotos]


class VerificationPut(InputSchema):
    """The document the person picks, and the consent to its use."""

    country: Country
    document: IdentityDocument
    # The version of the privacy notice the person read.
    notice: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    consent: Annotated[bool, AfterValidator(accepted)]


class VerificationPhoto(Schema):
    """A photo that came, and whether it has to be sent again."""

    id: UUID
    photo: IdentityPhoto
    refused: bool
    created_at: Timestamp


class OwnVerification(Schema):
    """A verification, as its person sees it."""

    id: UUID
    country: str
    document: IdentityDocument
    status: VerificationStatus
    # Why it was rejected, or what a photo to repeat lacks.
    reason: str | None
    created_at: Timestamp
    submitted_at: Timestamp | None
    decided_at: Timestamp | None
    expires_at: Timestamp | None
    # What is left to send: what never came, and what was refused.
    missing: list[IdentityPhoto]


class OwnVerifications(Schema):
    """The last verification of the person, and the one that holds."""

    latest: OwnVerification | None
    approved: OwnVerification | None


class VerificationFilter(PageParams):
    """The page of a list, of one status or one account if asked."""

    status: VerificationStatus | None = None
    account_id: UUID | None = None


class VerificationSummary(Schema):
    """A verification in the list of whoever decides."""

    id: UUID
    account_id: UUID
    country: str
    document: IdentityDocument
    status: VerificationStatus
    submitted_at: Timestamp
    decided_at: Timestamp | None
    expires_at: Timestamp | None


class VerificationDetail(VerificationSummary):
    """A verification with its photos, and how it was decided."""

    notice: str
    consented_at: Timestamp
    decided_by: UUID | None
    method: VerificationMethod | None
    reason: str | None
    photos: list[VerificationPhoto]


class VerificationOutcome(StrEnum):
    """What may be decided on a verification."""

    APPROVED = "approved"
    REJECTED = "rejected"
    RETURNED = "returned"


class DecisionPut(InputSchema):
    """The decision, on the verification as whoever decides read it."""

    outcome: VerificationOutcome
    # The submittedAt that was read: photos sent later are not decided.
    submitted_at: Timestamp
    method: VerificationMethod | None = None
    reason: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
        | None
    ) = None
    # The photos to send again.
    photos: set[IdentityPhoto] = set()

    @model_validator(mode="after")
    def check_outcome(self) -> Self:
        """Ask of each outcome what it needs, and nothing else."""
        approved = self.outcome == VerificationOutcome.APPROVED
        returned = self.outcome == VerificationOutcome.RETURNED
        if approved != (self.method is not None):
            raise ValueError("An approval says how it was checked, and only it.")
        if approved == (self.reason is not None):
            raise ValueError("A rejection or a return says why, and an approval does not.")
        if returned != bool(self.photos):
            raise ValueError("A return names the photos to repeat, and only it.")
        return self
