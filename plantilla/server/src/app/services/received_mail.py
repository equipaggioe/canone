"""What the server does with an email that came to one of its addresses.

fastapi.md, «Correo y SMS»: each repository declares it here. The
webhook of Equipaggio passes each email.received, with its whole
message as it came (message/rfc822). The template takes the email to
the addresses of the contact (fastapi.md, «Contacto»); a server
without it registers no address, so it gets none.
"""

import logging
from typing import TYPE_CHECKING

from app.database import SessionFactory
from app.services import contact

# Only a server with accounts has schemas/messages.py and its webhook.
if TYPE_CHECKING:
    from app.schemas.messages import ReceivedEmail

logger = logging.getLogger(__name__)


async def received(email: "ReceivedEmail", message: bytes) -> None:
    """Take an email that came; an error makes Equipaggio try again."""
    async with SessionFactory.begin() as session:
        if not await contact.received(session, email, message):
            logger.info("An email came to %s, which is no address of the contact", email.to)
