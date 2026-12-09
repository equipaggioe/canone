"""The ways to sign in that this product offers.

autenticacion.md: each repository chooses them, any of them.
"""

from app.enums import Method

METHODS: frozenset[Method] = frozenset({Method.PASSKEY, Method.PASSWORD, Method.SMS})

# autenticacion.md, «Cuentas»: the methods of an account that is not a
# superadmin, among METHODS: the ones the pieces it uses offer.
USER_METHODS: frozenset[Method] = METHODS

# autenticacion.md, «Cuentas»: whoever has an address registers, or
# else only the first superadmin, and a superadmin creates the rest.
OPEN_REGISTRATION = True
