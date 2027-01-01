"""The app error, its problem types and their problem+json handlers."""

import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ConfigDict
from pydantic.json_schema import JsonSchemaMode, models_json_schema
from starlette.exceptions import HTTPException

from app.enums import EventLevel, TokenErrorCode
from app.schemas.base import Schema
from app.services import events
from app.tracing import trace_id

logger = logging.getLogger(__name__)

PROBLEM_JSON = "application/problem+json"
LOCATIONS = ("query", "path", "header", "cookie")

PROBLEMS = "https://DOMINIO/api/problems/"


@dataclass(frozen=True)
class ProblemType:
    """An RFC 9457 problem type and the page its URI serves."""

    name: str
    title: str
    status: HTTPStatus
    resolution: str

    @property
    def uri(self) -> str:
        """Identify the type."""
        return f"{PROBLEMS}{self.name}"


VALIDATION = ProblemType(
    "validation",
    "Invalid request",
    HTTPStatus.UNPROCESSABLE_CONTENT,
    "Fix each field or parameter listed in errors and send the request again.",
)
CLIENT_OUTDATED = ProblemType(
    "client-outdated",
    "Client outdated",
    HTTPStatus.BAD_REQUEST,
    "Install the latest version of the app.",
)
AUTHENTICATOR_DISABLED = ProblemType(
    "authenticator-disabled",
    "Authenticator disabled",
    HTTPStatus.FORBIDDEN,
    "Sign in another way and enable it again, or reset the password.",
)
USER_VERIFICATION_REQUIRED = ProblemType(
    "user-verification-required",
    "User verification required",
    HTTPStatus.FORBIDDEN,
    "Unlock the passkey with its PIN or biometrics, or use a passkey that does.",
)
REAUTHENTICATION_REQUIRED = ProblemType(
    "reauthentication-required",
    "Reauthentication required",
    HTTPStatus.FORBIDDEN,
    "Authenticate again with a way to sign in of the account, and repeat the request.",
)
INVALID_CODE = ProblemType(
    "invalid-code",
    "Invalid code",
    HTTPStatus.BAD_REQUEST,
    "Check the code, or ask for a new one: a code lasts 10 minutes and three attempts.",
)
PASSWORD_BLOCKED = ProblemType(
    "password-blocked",
    "Password blocked",
    HTTPStatus.UNPROCESSABLE_CONTENT,
    "Choose another password: this one is common or leaked.",
)
RECOVERY_DISABLED = ProblemType(
    "recovery-disabled",
    "Recovery disabled",
    HTTPStatus.FORBIDDEN,
    "Recover the account another way, or ask the administrator.",
)
ACCOUNT_DISABLED = ProblemType(
    "account-disabled",
    "Account disabled",
    HTTPStatus.FORBIDDEN,
    "Write to the administrator of the product, who disabled the account.",
)
TENANT_REQUIRED = ProblemType(
    "tenant-required",
    "Tenant required",
    HTTPStatus.CONFLICT,
    "Choose one of the tenants in tenants, and send the request again with its tenantId.",
)
TENANT_DISABLED = ProblemType(
    "tenant-disabled",
    "Tenant disabled",
    HTTPStatus.FORBIDDEN,
    "Write to the administrator of the product, who disabled the tenant.",
)
DIVISION_DISABLED = ProblemType(
    "division-disabled",
    "Division disabled",
    HTTPStatus.FORBIDDEN,
    "Write to the administrator of the tenant, who disabled the division.",
)
APPROVAL_PENDING = ProblemType(
    "approval-pending",
    "Approval pending",
    HTTPStatus.FORBIDDEN,
    "Wait until the tenant approves the account, and sign in again.",
)
ADDRESS_HELD = ProblemType(
    "address-held",
    "Address held",
    HTTPStatus.CONFLICT,
    "The account of the address was deleted: write to the administrator, who frees it.",
)
INVITATION_MISMATCH = ProblemType(
    "invitation-mismatch",
    "Invitation mismatch",
    HTTPStatus.BAD_REQUEST,
    "Check what you wrote: the fifth answer that does not match blocks the invitation.",
)
MESSAGE_NOT_SENT = ProblemType(
    "message-not-sent",
    "Message not sent",
    HTTPStatus.SERVICE_UNAVAILABLE,
    "Try again in a few minutes: the server could not send the email or the SMS.",
)
IMAGE_REJECTED = ProblemType(
    "image-rejected",
    "Image rejected",
    HTTPStatus.UNPROCESSABLE_CONTENT,
    "Send a JPEG, PNG or WebP image, whole and within the size limit.",
)
NOBODY_ATTENDS = ProblemType(
    "nobody-attends",
    "Nobody attends",
    HTTPStatus.CONFLICT,
    "Nobody attends the calls now: try again in the hours of the product.",
)
TYPES = {
    problem.name: problem
    for problem in (
        VALIDATION,
        CLIENT_OUTDATED,
        AUTHENTICATOR_DISABLED,
        ACCOUNT_DISABLED,
        USER_VERIFICATION_REQUIRED,
        REAUTHENTICATION_REQUIRED,
        INVALID_CODE,
        PASSWORD_BLOCKED,
        RECOVERY_DISABLED,
        TENANT_REQUIRED,
        TENANT_DISABLED,
        DIVISION_DISABLED,
        APPROVAL_PENDING,
        ADDRESS_HELD,
        INVITATION_MISMATCH,
        MESSAGE_NOT_SENT,
        IMAGE_REJECTED,
        NOBODY_ATTENDS,
    )
}


class FieldError(Schema):
    """One invalid field or parameter, open to new members."""

    # A problem leaves out a member without a value, instead of null.
    model_config = ConfigDict(extra="ignore", json_schema_serialization_defaults_required=False)

    detail: str
    pointer: str | None = None
    parameter: str | None = None


class Problem(Schema):
    """An RFC 9457 problem details object.

    It does not forbid other members: a client ignores an extension it
    does not know (transversal.md, «Errores»).
    """

    model_config = ConfigDict(extra="ignore", json_schema_serialization_defaults_required=False)

    type: str
    title: str
    status: int
    detail: str | None = None
    trace_id: str


class ValidationProblem(Problem):
    """A problem of type validation, with one entry per field."""

    errors: list[FieldError]


class TenantName(Schema):
    """A tenant a credential matched, by its ID and its name."""

    id: str
    name: str


class TenantProblem(Problem):
    """A problem of type tenant-required, with the tenants to choose.

    Only those where the credential matched.
    """

    tenants: list[TenantName]


def described(description: str, schema: str) -> dict[str, Any]:
    """Describe an error response whose body is a problem schema."""
    return {
        "description": description,
        "content": {PROBLEM_JSON: {"schema": {"$ref": f"#/components/schemas/{schema}"}}},
    }


# Every operation declares its errors as problem+json.
RESPONSES: dict[int | str, dict[str, Any]] = {
    HTTPStatus.UNPROCESSABLE_CONTENT.value: described("Validation error", "ValidationProblem"),
    "4XX": described("Client error", "Problem"),
    "5XX": described("Server error", "Problem"),
}


class AppError(Exception):
    """An error of the application, with its problem type."""

    def __init__(
        self,
        problem: ProblemType,
        detail: str | None = None,
        extensions: Mapping[str, Any] | None = None,
    ) -> None:
        """Keep the problem type, the detail and the extensions."""
        super().__init__(detail or problem.title)
        self.problem = problem
        self.detail = detail
        self.extensions = dict(extensions or {})


class KeptError(Exception):
    """An error that keeps what the request wrote before it.

    The session of the request commits, and then error leaves as if it
    had been raised alone: the failure of a password stays counted.
    """

    def __init__(self, error: Exception) -> None:
        """Keep the error that answers the request."""
        super().__init__(str(error))
        self.error = error


class TokenRefusal(Exception):
    """An error of the token endpoint, as RFC 6749 writes it."""

    def __init__(self, code: TokenErrorCode) -> None:
        """Keep the error code."""
        super().__init__(code.value)
        self.code = code


def respond(problem: Problem, headers: Mapping[str, str] | None = None) -> JSONResponse:
    """Serialize a problem with its media type."""
    return JSONResponse(
        problem.model_dump(mode="json", exclude_none=True),
        status_code=problem.status,
        headers=headers,
        media_type=PROBLEM_JSON,
    )


def blank(status: int, detail: str | None = None) -> Problem:
    """Build an about:blank problem, whose status says it all."""
    title = HTTPStatus(status).phrase
    return Problem(
        type="about:blank", title=title, status=status, detail=detail, traceId=trace_id()
    )


def pointer(path: tuple[int | str, ...]) -> str:
    """Build the RFC 6901 JSON Pointer of a body field."""
    tokens = (str(token).replace("~", "~0").replace("/", "~1") for token in path)
    return "".join(f"/{token}" for token in tokens)


def field_error(error: Mapping[str, Any]) -> FieldError:
    """Turn one Pydantic error into a pointer or a parameter."""
    location = tuple(error["loc"])
    detail = str(error["msg"])
    if location and location[0] in LOCATIONS:
        return FieldError(detail=detail, parameter=".".join(map(str, location[1:])))
    return FieldError(detail=detail, pointer=pointer(location[1:]))


async def app_error(_: Request, exc: Exception) -> JSONResponse:
    """Answer an AppError."""
    assert isinstance(exc, AppError)
    problem = Problem(
        type=exc.problem.uri,
        title=exc.problem.title,
        status=exc.problem.status,
        detail=exc.detail,
        traceId=trace_id(),
    )
    body = problem.model_dump(mode="json", exclude_none=True) | exc.extensions
    return JSONResponse(body, status_code=problem.status, media_type=PROBLEM_JSON)


async def token_refusal(_: Request, exc: Exception) -> JSONResponse:
    """Answer an error of the token endpoint: a 400 with its code."""
    assert isinstance(exc, TokenRefusal)
    return JSONResponse({"error": exc.code.value}, status_code=HTTPStatus.BAD_REQUEST)


async def http_error(_: Request, exc: Exception) -> JSONResponse:
    """Answer a Starlette HTTPException, keeping its headers."""
    assert isinstance(exc, HTTPException)
    detail = exc.detail if exc.detail != HTTPStatus(exc.status_code).phrase else None
    return respond(blank(exc.status_code, detail), exc.headers)


def validation_event(found: Sequence[Mapping[str, Any]]) -> tuple[str, EventLevel]:
    """Name the event of a validation error in the OWASP vocabulary.

    A field the server does not expect is probing; a value outside its
    list means a client that was tampered with.
    """
    kinds = {error["type"] for error in found}
    if "extra_forbidden" in kinds:
        return "malicious_extraneous", EventLevel.CRITICAL
    if kinds & {"enum", "literal_error"}:
        return "input_validation_discrete_fail", EventLevel.WARN
    return "input_validation_fail", EventLevel.WARN


async def invalid(
    found: Sequence[Mapping[str, Any]], ip_address: str | None, user_agent: str | None
) -> Problem:
    """Build the problem of a validation error, and log it.

    One entry per field; a body that is not JSON is a 400, with no
    entries.
    """
    fields = [field_error(error) for error in found]
    action, level = validation_event(found)
    await events.record(
        events.event(
            action,
            level,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"fields": sorted(field.pointer or field.parameter or "" for field in fields)},
        )
    )
    # RFC 9110: a 422 says the syntax is right, so not JSON is a 400.
    if {error["type"] for error in found} == {"json_invalid"}:
        return blank(HTTPStatus.BAD_REQUEST, "The body is not JSON")
    return ValidationProblem(
        type=VALIDATION.uri,
        title=VALIDATION.title,
        status=VALIDATION.status,
        errors=fields,
        traceId=trace_id(),
    )


async def validation_error(request: Request, exc: Exception) -> JSONResponse:
    """Answer a validation error."""
    assert isinstance(exc, RequestValidationError)
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return respond(await invalid(list(exc.errors()), ip_address, user_agent))


async def server_error(_: Request, exc: Exception) -> JSONResponse:
    """Answer an unexpected exception."""
    logger.exception("Unhandled error", exc_info=exc)
    return respond(blank(HTTPStatus.INTERNAL_SERVER_ERROR))


def with_schemas(
    build: Callable[[], dict[str, Any]],
    models: Sequence[tuple[type[Schema], JsonSchemaMode]],
) -> Callable[[], dict[str, Any]]:
    """Add to the OpenAPI schemas that no route declares."""

    def openapi() -> dict[str, Any]:
        """Build the OpenAPI once, with the schemas."""
        document = build()
        _, schemas = models_json_schema(models, ref_template="#/components/schemas/{model}")
        document.setdefault("components", {}).setdefault("schemas", {}).update(schemas["$defs"])
        return document

    return openapi


def install(app: FastAPI) -> None:
    """Register the handlers, and the schemas of the problems."""
    app.add_exception_handler(AppError, app_error)
    app.add_exception_handler(TokenRefusal, token_refusal)
    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(RequestValidationError, validation_error)
    app.add_exception_handler(Exception, server_error)
    # FastAPI documents this way to extend the OpenAPI of an app.
    app.openapi = with_schemas(  # pyrefly: ignore[method-assign]
        app.openapi,
        [
            (Problem, "serialization"),
            (ValidationProblem, "serialization"),
            (TenantProblem, "serialization"),
        ],
    )
