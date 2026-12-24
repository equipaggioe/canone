"""The services this product sends a push through.

fastapi.md, «Push»: each repository chooses them, any of them or none.
"""

from app.enums import Push

PUSH: frozenset[Push] = frozenset({Push.FCM, Push.WEB})

# transversal.md, «Push»: the pieces of mobile/ that the product also
# serves as a PWA, which subscribe as their folder. The web subscribes
# as web.
PWAS: frozenset[str] = frozenset()
