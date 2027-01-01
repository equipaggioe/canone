"""The enums of the app."""

from enum import StrEnum


class EventLevel(StrEnum):
    """The level that the OWASP vocabulary gives each event."""

    INFO = "info"
    WARN = "warn"
    CRITICAL = "critical"


class MessageStatus(StrEnum):
    """Where an email or an SMS is, as Equipaggio tells it.

    A review phone gets no SMS: its message stays in review.
    """

    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    EXPIRED = "expired"
    BOUNCED = "bounced"
    REVIEW = "review"


class Role(StrEnum):
    """What an account may do: the roles of this product.

    The superadmin owns the product (autenticacion.md,
    «Superadministrador»), and user has no permission: the account that
    registers by itself, or waits for its approval. The product adds
    its own, with their permissions in methods.PERMISSIONS.
    """

    SUPERADMIN = "superadmin"
    USER = "user"


class Permission(StrEnum):
    """What a role may do: the permissions of this product.

    approve and recover are to the accounts of its tenant
    (autenticacion.md, «Tenants»), and verify decides who a person is
    (fastapi.md, «Verificación»). The product adds its own, and what
    each role starts with goes in methods.PERMISSIONS.
    """

    APPROVE = "approve"
    RECOVER = "recover"
    VERIFY = "verify"


class IdentityDocument(StrEnum):
    """A document that says who a person is, and may be asked for.

    fastapi.md, «Verificación»: the product adds its own.
    """

    NATIONAL_ID = "national_id"
    PASSPORT = "passport"


class IdentityPhoto(StrEnum):
    """A photo that a verification may ask for: a side, or the face.

    fastapi.md, «Verificación»: the product adds its own.
    """

    ID_FRONT = "id_front"
    ID_BACK = "id_back"
    PASSPORT = "passport"
    FACE = "face"


class CallReason(StrEnum):
    """Why a person calls an operator.

    fastapi.md, «Videollamada»: the product adds its own, with its rules
    in services/calling.py.
    """

    VERIFICATION = "verification"


class Method(StrEnum):
    """A way to sign in that a product may offer."""

    PASSKEY = "passkey"
    PASSWORD = "password"
    SMS = "sms"


class Push(StrEnum):
    """A service that a product may send a push through."""

    FCM = "fcm"
    WEB = "web"


class Address(StrEnum):
    """Where a code of the account goes: its email or its phone."""

    EMAIL = "email"
    PHONE = "phone"


class Credential(StrEnum):
    """What a failed attempt presented: an authenticator or a code."""

    PASSWORD = "password"
    PASSKEY = "passkey"
    SMS_CODE = "sms_code"
    EMAIL_RECOVERY = "email_recovery"
    PHONE_RECOVERY = "phone_recovery"
    SAVED_CODE = "saved_code"
    REFRESH_TOKEN = "refresh_token"


class SessionKind(StrEnum):
    """How a session is presented: a cookie, or the tokens of an app."""

    WEB = "web"
    APP = "app"


class TokenErrorCode(StrEnum):
    """The errors of RFC 6749 that the token endpoint answers."""

    INVALID_REQUEST = "invalid_request"
    INVALID_GRANT = "invalid_grant"
    UNSUPPORTED_GRANT_TYPE = "unsupported_grant_type"
    INVALID_SCOPE = "invalid_scope"
