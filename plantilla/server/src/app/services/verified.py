"""What the product asks to verify a person, and does once decided.

fastapi.md, «Verificación»: each repository completes it. The country
and the photos of each document, how long an approval holds and how long
the photos stay are of the product, and its privacy notice says them.
"""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import IdentityDocument, IdentityPhoto
from app.models.verification.verification import Verification

# The documents the product takes from each country, in ISO 3166-1, and
# the photos of each one.
DOCUMENTS: dict[str, dict[IdentityDocument, tuple[IdentityPhoto, ...]]] = {
    "MX": {
        IdentityDocument.NATIONAL_ID: (
            IdentityPhoto.ID_FRONT,
            IdentityPhoto.ID_BACK,
            IdentityPhoto.FACE,
        ),
        IdentityDocument.PASSPORT: (IdentityPhoto.PASSPORT, IdentityPhoto.FACE),
    }
}

# How long an approval holds; None, until the product takes it back.
VALID: timedelta | None = timedelta(days=365)

# How long the photos stay after the last change of their verification,
# approved or not; None, as long as the account.
KEPT: timedelta | None = timedelta(days=90)


async def decided(session: AsyncSession, verification: Verification) -> None:
    """Do what the decision means here, as letting the person work.

    It runs in the transaction of the decision, which is in status: if
    it fails, nothing was decided.
    """
    del session, verification
