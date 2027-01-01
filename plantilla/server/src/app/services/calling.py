"""Why a person calls an operator in this product.

fastapi.md, «Videollamada»: each repository completes it. A reason says
who attends, when the person may call, and what is done with the photo
the operator asks for.
"""

from datetime import timedelta

from app.enums import CallReason, Permission
from app.services import verification_calls
from app.services.call_reason import Photos, Reason

REASONS: dict[CallReason, Reason] = {
    CallReason.VERIFICATION: Reason(
        Permission.VERIFY,
        opening=verification_calls.submitted,
        photos=Photos(ask=verification_calls.ask, keep=verification_calls.keep),
    )
}

# What the push to whoever attends opens, and in which pieces.
PAGE = "/video-calls"
PIECES = frozenset({"panel"})

# How long the server keeps who called and who attended; None, as long
# as the account.
KEPT: timedelta | None = timedelta(days=90)
