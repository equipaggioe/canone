"""What the server does with an email that came to one of its addresses.

fastapi.md, «Correo y SMS»: each repository declares it here. The
webhook of Equipaggio passes each email.received, with its whole
message as it came (message/rfc822); the template registers no address,
so it gets none.
"""

from typing import TYPE_CHECKING

# Only a server with accounts has schemas/messages.py and its webhook.
if TYPE_CHECKING:
    from app.schemas.messages import ReceivedEmail


async def received(email: "ReceivedEmail", message: bytes) -> None:
    """Take an email that came; an error makes Equipaggio try again."""
