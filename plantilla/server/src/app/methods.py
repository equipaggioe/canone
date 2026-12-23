"""The ways to sign in that this product offers, and what each role may.

autenticacion.md: each repository chooses them, any of them.
"""

from enum import StrEnum

from app.enums import Method, Role

METHODS: frozenset[Method] = frozenset({Method.PASSKEY, Method.PASSWORD, Method.SMS})

# autenticacion.md, «Cuentas»: the methods of an account that is not a
# superadmin, among METHODS: the ones the pieces it uses offer.
USER_METHODS: frozenset[Method] = METHODS

# autenticacion.md, «Cuentas»: whoever has an address registers, or
# else only the first superadmin, and a superadmin creates the rest.
OPEN_REGISTRATION = True

# autenticacion.md, «Cuentas» and «Tenants»: the permissions of each
# role but the superadmin, who has them all, among Permission and the
# product's own. A role grants, and reaches, only the roles whose
# permissions it has.
PERMISSIONS: dict[Role, frozenset[StrEnum]] = {Role.USER: frozenset()}
