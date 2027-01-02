"""The ways to sign in that the product chooses."""

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncConnection

from app import errors, methods
from app.enums import Method, Permission, Role
from app.main import api_router
from app.methods import OPEN_REGISTRATION
from app.services import roles
from tests.authenticator import Authenticator


@pytest.mark.usefixtures("database")
async def test_a_method_the_product_does_not_use_has_no_routes() -> None:
    """Without a method its routes are gone; the rest of /api stays.

    The authorization code goes with the passkey, which its page asks,
    the code of a new account with the open registration, joining a
    tenant without an approval with the roles that may, and founding a
    tenant with the role of its founder.
    """
    probe = FastAPI()
    errors.install(probe)
    probe.include_router(
        api_router(
            frozenset(),
            frozenset(),
            open_registration=False,
            open_roles=frozenset(),
            hold_addresses=False,
            founder_role=None,
        )
    )
    async with AsyncClient(transport=ASGITransport(app=probe), base_url="http://test") as client:
        for path in (
            "/api/auth/password/token",
            "/api/auth/password/cookie",
            "/api/auth/reauth/password",
            "/api/auth/passkey/options",
            "/api/auth/passkey/token",
            "/api/auth/reauth/passkey",
            "/api/auth/register/options",
            "/api/auth/register/code",
            "/api/auth/found/code",
            "/api/auth/found/cookie",
            "/api/auth/found/token",
            "/api/account/passkeys/options",
            "/api/auth/authorize",
            "/api/auth/sms/code",
            "/api/auth/sms/cookie",
            "/api/auth/sms/token",
            "/api/auth/reauth/sms/code",
            "/api/auth/reauth/sms",
            "/api/auth/recovery/code",
            "/api/auth/recovery/password",
            "/api/auth/recovery/options",
            "/api/auth/recovery/passkey",
            "/api/account/phone/enable",
            "/api/account/passkeys/00000000-0000-4000-8000-000000000000/enable",
        ):
            assert (await client.post(path, json={})).status_code == 404, path
        # Their path is also the one of GET /api/auth/join/{tenant_id}.
        for path in ("/api/auth/join/cookie", "/api/auth/join/token"):
            assert (await client.post(path, json={})).status_code == 405, path
        assert (await client.get("/api/held-addresses")).status_code == 404
        assert (await client.put("/api/account/password", json={})).status_code == 404
        assert (await client.get("/api/auth/web/start")).status_code == 404
        assert (await client.put("/api/account/recovery-code", json={})).status_code == 404
        assert (await client.get("/api/account/recovery")).status_code == 404
        assert (await client.get("/api/health")).status_code == 204


@pytest.mark.skipif(not OPEN_REGISTRATION, reason="the registration is closed")
@pytest.mark.parametrize(
    ("chosen", "field"), [(Method.PASSKEY, "password"), (Method.PASSWORD, "credential")]
)
async def test_registration_takes_only_the_methods_of_the_product(
    client: AsyncClient,
    database: AsyncConnection,
    monkeypatch: pytest.MonkeyPatch,
    chosen: Method,
    field: str,
) -> None:
    """An authenticator the product does not offer is a 422 on it."""
    monkeypatch.setattr(methods, "METHODS", frozenset({chosen}))
    body: dict[str, object] = {"email": "bea@example.com", "code": "123456"}
    if field == "password":
        body["password"] = "Staple of a purple ocean"
    else:
        body["passkeyName"] = "Phone"
        body["credential"] = Authenticator().create("AAAA")
    response = await client.post("/api/auth/register/token", json=body)
    assert response.status_code == 422
    other = Method.PASSWORD if chosen == Method.PASSKEY else Method.PASSKEY
    assert response.json()["errors"] == [
        {"detail": f"The product takes no {other}", "pointer": f"/{field}"}
    ]


def test_a_user_has_only_methods_of_the_product() -> None:
    """A user has a method at least, and each is one of the product."""
    assert methods.USER_METHODS
    assert methods.USER_METHODS <= methods.METHODS


def test_a_role_starts_only_with_what_it_may_be_given() -> None:
    """An open role with nothing; one of a division, within it."""
    for role, permissions in methods.PERMISSIONS.items():
        assert permissions <= roles.assignable(role), role


@pytest.mark.skipif(methods.FOUNDER_ROLE is None, reason="only a superadmin creates a tenant")
def test_whoever_founds_a_tenant_manages_it() -> None:
    """The founder has a role of the whole tenant, and approves.

    Not the superadmin, who has no tenant, nor one that anybody takes.
    """
    founder = methods.FOUNDER_ROLE
    assert founder is not None
    assert founder not in {Role.SUPERADMIN, Role.USER}
    assert founder not in methods.DIVISION_ROLES
    assert founder not in methods.OPEN_ROLES
    assert Permission.APPROVE in methods.PERMISSIONS.get(founder, frozenset())
