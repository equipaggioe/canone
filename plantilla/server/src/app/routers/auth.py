"""Registering, refreshing, signing out, and what methods share."""

from http import HTTPStatus
from typing import Annotated, Any
from urllib.parse import parse_qsl
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import JSONResponse

from app.dependencies import ClientDep, PrincipalDep, SessionDep, public
from app.enums import SessionKind, TokenErrorCode
from app.errors import PROBLEM_JSON, TokenRefusal
from app.models.account.account import Account
from app.routers.messages import monitor
from app.schemas.auth import (
    Acceptance,
    Founding,
    Identifier,
    InvitationToken,
    InvitationView,
    Join,
    JoinCode,
    JoinTenant,
    OpenJoin,
    Registration,
    SetupState,
    TokenError,
    TokenResponse,
)
from app.schemas.messages import MessageView
from app.services import authorization, invitations, recovery, registration, sessions
from app.services.sessions import Client, Principal
from app.translations import language

router = APIRouter(prefix="/auth", tags=["auth"])
# The code of a new account, mounted only where anyone registers.
signup = APIRouter(prefix="/auth", tags=["auth"])
# Joining a tenant without an approval, mounted only with OPEN_ROLES.
open_join = APIRouter(prefix="/auth", tags=["auth"])
# Founding a tenant, mounted only with FOUNDER_ROLE.
founding = APIRouter(prefix="/auth", tags=["auth"])

FORM = "application/x-www-form-urlencoded"
# RFC 6749: the tokens are not cached.
NO_STORE = {"Cache-Control": "no-store", "Pragma": "no-cache"}

TOKEN_FORM: dict[str, Any] = {
    "requestBody": {
        "required": True,
        "content": {
            FORM: {
                "schema": {
                    "type": "object",
                    "properties": {
                        "grant_type": {
                            "type": "string",
                            "enum": ["authorization_code", "refresh_token"],
                        },
                        "code": {"type": "string"},
                        "client_id": {"type": "string"},
                        "redirect_uri": {"type": "string"},
                        "code_verifier": {"type": "string"},
                        "refresh_token": {"type": "string"},
                    },
                    "required": ["grant_type"],
                }
            }
        },
    }
}
# The token endpoint answers its errors as RFC 6749; a client too old
# for the server is still a problem.
TOKEN_ERRORS: dict[int | str, dict[str, Any]] = {
    HTTPStatus.BAD_REQUEST.value: {
        "model": TokenError,
        "description": "Error of the token endpoint, or client outdated",
        "content": {PROBLEM_JSON: {"schema": {"$ref": "#/components/schemas/Problem"}}},
    }
}
# Authenticating again answers as the session it renews: the tokens of
# an app, or the cookie of the web.
RENEWED: dict[int | str, dict[str, Any]] = {
    HTTPStatus.NO_CONTENT.value: {"description": "The web session, renewed in its cookie"}
}


def accepted(request: Request) -> str:
    """Choose the language of Accept-Language, or the base."""
    return language(request.headers.get("accept-language", ""))


def token_response(issued: sessions.Issued, response: Response) -> TokenResponse:
    """Answer the tokens of an app, not to be cached."""
    response.headers.update(NO_STORE)
    return TokenResponse(
        access_token=issued.access_token,
        token_type="Bearer",
        expires_in=int(sessions.ACCESS_LIFETIME.total_seconds()),
        refresh_token=issued.refresh_token,
    )


async def read_form(request: Request) -> dict[str, str]:
    """Read the parameters of the token endpoint.

    A parameter without a value is absent and one repeated is refused.
    """
    media_type = request.headers.get("content-type", "").partition(";")[0].strip().lower()
    if media_type != FORM:
        raise TokenRefusal(TokenErrorCode.INVALID_REQUEST)
    try:
        pairs = parse_qsl((await request.body()).decode(), keep_blank_values=True)
    except UnicodeDecodeError as error:
        raise TokenRefusal(TokenErrorCode.INVALID_REQUEST) from error
    names = [name for name, _ in pairs]
    if len(names) != len(set(names)):
        raise TokenRefusal(TokenErrorCode.INVALID_REQUEST)
    return {name: value for name, value in pairs if value}


def grant_type(params: dict[str, str]) -> str:
    """Return the grant of a request, or refuse it."""
    if "grant_type" not in params:
        raise TokenRefusal(TokenErrorCode.INVALID_REQUEST)
    if "scope" in params:
        raise TokenRefusal(TokenErrorCode.INVALID_SCOPE)
    if params["grant_type"] not in ("authorization_code", "refresh_token"):
        raise TokenRefusal(TokenErrorCode.UNSUPPORTED_GRANT_TYPE)
    return params["grant_type"]


async def open_cookie(
    request: Request, response: Response, session: SessionDep, account: Account, caller: Client
) -> None:
    """Open a web session in its cookie, closing the one it brings.

    The cookie is read from the request: the route does not require it.
    """
    presented = request.cookies.get(sessions.COOKIE)
    if presented is not None:
        await sessions.discard(session, presented, SessionKind.WEB)
    token, _ = await sessions.open_web(session, account, caller, accepted(request))
    await recovery.signed_in(session, account, caller)
    sessions.set_cookie(response, token)


async def open_token(
    request: Request, response: Response, session: SessionDep, account: Account, caller: Client
) -> TokenResponse:
    """Open an app session, closing the one of the token it brings.

    The token is read from the request: the route does not require it.
    """
    scheme, _, presented = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() == "bearer" and presented:
        await sessions.discard(session, presented, SessionKind.APP)
    issued = await sessions.open_app(session, account, caller, accepted(request))
    await recovery.signed_in(session, account, caller)
    return token_response(issued, response)


@router.post(
    "/token", responses=TOKEN_ERRORS, openapi_extra=TOKEN_FORM, dependencies=[Depends(public)]
)
async def token(
    request: Request, response: Response, session: SessionDep, caller: ClientDep
) -> TokenResponse:
    """Exchange a code, or refresh a session, rotating its secret."""
    params = await read_form(request)
    if grant_type(params) == "refresh_token":
        presented = authorization.required(params, "refresh_token")
        return token_response(await sessions.refresh(session, presented, caller), response)
    account = await authorization.redeem(session, params)
    issued = await sessions.open_app(session, account, caller, accepted(request))
    await recovery.signed_in(session, account, caller)
    await authorization.spent(params["code"], issued.session_id)
    return token_response(issued, response)


@router.post("/logout", status_code=HTTPStatus.NO_CONTENT)
async def logout(
    response: Response, session: SessionDep, principal: PrincipalDep, caller: ClientDep
) -> None:
    """Close the session that calls."""
    await sessions.close(session, principal.session, caller)
    if principal.session.kind == SessionKind.WEB:
        sessions.clear_cookie(response)


@signup.post("/register/code", status_code=HTTPStatus.ACCEPTED, dependencies=[Depends(public)])
async def register_code(
    request: Request, response: Response, session: SessionDep, body: Identifier, caller: ClientDep
) -> MessageView:
    """Send the code of a new account to its email or its phone."""
    host = request.headers.get("host", "")
    message_id = await registration.send_code(session, body, caller, accepted(request), host)
    return await monitor(message_id, response)


@router.get("/join/{tenant_id}", dependencies=[Depends(public)])
async def joinable(
    tenant_id: UUID,
    session: SessionDep,
    division_id: Annotated[UUID | None, Query(alias="divisionId")] = None,
) -> JoinTenant:
    """Name the tenant of a link, and its division if it is of one."""
    tenant, division = await registration.linked(session, tenant_id, division_id)
    return JoinTenant(
        name=tenant.name,
        division=division.name if division else None,
        open_roles=registration.open_roles(division),
    )


@router.post("/join/code", status_code=HTTPStatus.ACCEPTED, dependencies=[Depends(public)])
async def join_code(
    request: Request, response: Response, session: SessionDep, body: JoinCode, caller: ClientDep
) -> MessageView:
    """Send the code of one who joins a tenant by its link."""
    host = request.headers.get("host", "")
    message_id = await registration.send_join_code(session, body, caller, accepted(request), host)
    return await monitor(message_id, response)


@router.post(
    "/join",
    status_code=HTTPStatus.ACCEPTED,
    response_class=Response,
    dependencies=[Depends(public)],
)
async def join(request: Request, session: SessionDep, body: Join, caller: ClientDep) -> Response:
    """Join a tenant by its link: the account waits for its approval.

    It opens no session: it signs in once approved.
    """
    await registration.join(session, body, caller, accepted(request))
    return Response(status_code=HTTPStatus.ACCEPTED)


@open_join.post("/join/cookie", status_code=HTTPStatus.NO_CONTENT, dependencies=[Depends(public)])
async def join_cookie(
    request: Request, response: Response, session: SessionDep, body: OpenJoin, caller: ClientDep
) -> None:
    """Join a tenant with an open role, and sign in the web."""
    account = await registration.join(session, body, caller, accepted(request))
    await open_cookie(request, response, session, account, caller)


@open_join.post("/join/token", dependencies=[Depends(public)])
async def join_token(
    request: Request, response: Response, session: SessionDep, body: OpenJoin, caller: ClientDep
) -> TokenResponse:
    """Join a tenant with an open role, and sign in an app."""
    account = await registration.join(session, body, caller, accepted(request))
    return await open_token(request, response, session, account, caller)


@founding.post("/found/code", status_code=HTTPStatus.ACCEPTED, dependencies=[Depends(public)])
async def found_code(
    request: Request, response: Response, session: SessionDep, body: Identifier, caller: ClientDep
) -> MessageView:
    """Send the code of one who founds a tenant."""
    host = request.headers.get("host", "")
    message_id = await registration.send_found_code(session, body, caller, accepted(request), host)
    return await monitor(message_id, response)


@founding.post("/found/cookie", status_code=HTTPStatus.NO_CONTENT, dependencies=[Depends(public)])
async def found_cookie(
    request: Request, response: Response, session: SessionDep, body: Founding, caller: ClientDep
) -> None:
    """Found a tenant with its first account, and sign in the web."""
    account = await registration.found(session, body, caller, accepted(request))
    await open_cookie(request, response, session, account, caller)


@founding.post("/found/token", dependencies=[Depends(public)])
async def found_token(
    request: Request, response: Response, session: SessionDep, body: Founding, caller: ClientDep
) -> TokenResponse:
    """Found a tenant with its first account, and sign in an app."""
    account = await registration.found(session, body, caller, accepted(request))
    return await open_token(request, response, session, account, caller)


@router.post("/invitation", dependencies=[Depends(public)])
async def invitation(
    response: Response, session: SessionDep, body: InvitationToken
) -> InvitationView:
    """Show the invitation of a link, before accepting it.

    A POST: the token goes in the body, and no log keeps it.
    """
    response.headers.update(NO_STORE)
    row, tenant, division = await invitations.opened(session, body.token)
    return InvitationView(
        tenant=tenant, division=division, email=row.email, phone=row.phone, role=row.role
    )


@router.post(
    "/invitation/cookie", status_code=HTTPStatus.NO_CONTENT, dependencies=[Depends(public)]
)
async def invitation_cookie(
    request: Request, response: Response, session: SessionDep, body: Acceptance, caller: ClientDep
) -> None:
    """Accept an invitation, and sign in the web."""
    account = await registration.accept(session, body, caller, accepted(request))
    await open_cookie(request, response, session, account, caller)


@router.post("/invitation/token", dependencies=[Depends(public)])
async def invitation_token(
    request: Request, response: Response, session: SessionDep, body: Acceptance, caller: ClientDep
) -> TokenResponse:
    """Accept an invitation, and sign in an app."""
    account = await registration.accept(session, body, caller, accepted(request))
    return await open_token(request, response, session, account, caller)


@router.get("/setup", dependencies=[Depends(public)])
async def setup(response: Response, session: SessionDep) -> SetupState:
    """Say whether the first superadmin is still to register.

    The client of the superadmin offers the registration with the
    setup code while it is, and signing in once it is not.
    """
    response.headers.update(NO_STORE)
    return SetupState(pending=await registration.setup_pending(session))


@router.post("/register/cookie", status_code=HTTPStatus.NO_CONTENT, dependencies=[Depends(public)])
async def register_cookie(
    request: Request,
    response: Response,
    session: SessionDep,
    body: Registration,
    caller: ClientDep,
) -> None:
    """Register an account, and sign in the web."""
    account = await registration.register(session, body, caller, accepted(request))
    await open_cookie(request, response, session, account, caller)


@router.post("/register/token", dependencies=[Depends(public)])
async def register_token(
    request: Request,
    response: Response,
    session: SessionDep,
    body: Registration,
    caller: ClientDep,
) -> TokenResponse:
    """Register an account, and sign in an app."""
    account = await registration.register(session, body, caller, accepted(request))
    return await open_token(request, response, session, account, caller)


def renew(session: SessionDep, principal: Principal, caller: Client) -> Response:
    """Renew the session that authenticated again, by its kind."""
    if principal.session.kind == SessionKind.WEB:
        response = Response(status_code=HTTPStatus.NO_CONTENT)
        sessions.set_cookie(response, sessions.renew_web(session, principal.session, caller))
        return response
    issued = sessions.renew_app(session, principal.session, caller)
    body = token_response(issued, Response())
    return JSONResponse(body.model_dump(mode="json"), headers=NO_STORE)
