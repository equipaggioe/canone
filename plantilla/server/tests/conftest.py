"""Fixtures: every session of a test joins one transaction."""

from collections.abc import AsyncIterator

import httpx
import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.engine import AdaptedConnection
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession
from sqlalchemy.pool import ConnectionPoolEntry

from app import store
from app.database import SessionFactory, engine
from app.main import app
from app.models.event.event_log import EventLog
from app.services import scope, transport

# The roles of the server and of the owner of the schema, as
# install.py creates them.
SERVER = "PRODUCTO"
OWNER = "PRODUCTO_owner"
# postgres.md, «Aislamiento por tenant»: the tables with tenant_id and
# without RLS, shared on purpose; the template has none.
SHARED: frozenset[str] = frozenset()
# autenticacion.md, «Tenants»: what one who joins writes, the fields of
# JoinData of methods.py; the template asks for nothing.
JOIN_DATA: dict[str, object] = {}
# And what one who joins with an open role writes, OpenJoinData.
OPEN_JOIN_DATA: dict[str, object] = {}
# And what whoever founds a tenant writes, FoundData.
FOUND_DATA: dict[str, object] = {}
# autenticacion.md, «Invitaciones»: what whoever invites writes, the
# fields of InviteData, and an answer that matches it, of AcceptData.
INVITE_DATA: dict[str, object] = {}
ACCEPT_DATA: dict[str, object] = {}
# The test sets up and reads its rows across the tenants, like a task;
# each request of the app sets its own scope (scope.py).
PLATFORM = sa.text(
    "SELECT set_config('app.tenant_id', 'none', true), set_config('app.scope', 'platform', true)"
)


@event.listens_for(engine.sync_engine, "connect")
def run_as_server(connection: AdaptedConnection, entry: ConnectionPoolEntry) -> None:
    """Give each connection the privileges of the server.

    The role lasts the whole connection, outside any transaction.
    """
    connection.run_async(lambda driver: driver.execute(f"SET ROLE {SERVER}"))


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    """Run the tests on asyncio, the only loop asyncpg supports."""
    return "asyncio"


@pytest.fixture
async def database(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncConnection]:
    """Bind the session factory to a transaction that is rolled back.

    Valkey starts empty: a count does not pass from a test to the next.
    """
    valkey = store.client
    await valkey.flushdb()
    async with engine.connect() as connection:
        transaction = await connection.begin()
        await connection.execute(PLATFORM)
        monkeypatch.setitem(SessionFactory.kw, "bind", connection)
        monkeypatch.setitem(SessionFactory.kw, "join_transaction_mode", "create_savepoint")
        yield connection
        await transaction.rollback()
    # Each test runs in its own event loop, and a pooled
    # connection belongs to the old one.
    await engine.dispose()
    await valkey.connection_pool.disconnect()


@pytest.fixture
async def owner(database: AsyncConnection) -> None:
    """Run the test as the owner of the schema, like the purge."""
    await database.exec_driver_sql(f"SET LOCAL ROLE {OWNER}")


@pytest.fixture
async def session(database: AsyncConnection) -> AsyncIterator[AsyncSession]:
    """Open a session of the test, inside its transaction."""
    async with SessionFactory() as session:
        session.info[scope.KEY] = (scope.NONE, scope.PLATFORM)
        yield session


@pytest.fixture
async def client(database: AsyncConnection) -> AsyncIterator[AsyncClient]:
    """Call the app in process, inside the transaction of the test.

    The scope of the test comes back after each request.
    """

    async def back(_: httpx.Response) -> None:
        """Put back the scope of the test, which the request changed."""
        await database.execute(PLATFORM)

    asgi = ASGITransport(app=app)
    hooks = {"response": [back]}
    async with AsyncClient(transport=asgi, base_url="http://test", event_hooks=hooks) as client:
        yield client


@pytest.fixture
async def committed() -> AsyncIterator[list[int]]:
    """Collect the events a test commits; the owner deletes them."""
    ids: list[int] = []
    yield ids
    async with engine.begin() as connection:
        await connection.exec_driver_sql(f"SET LOCAL ROLE {OWNER}")
        await connection.execute(sa.delete(EventLog).where(EventLog.id.in_(ids)))


@pytest.fixture(autouse=True)
def sent(monkeypatch: pytest.MonkeyPatch) -> list[httpx.Request]:
    """Answer and keep each call to Equipaggio: no test sends one."""
    requests: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        """Accept the message, as Equipaggio queues it."""
        requests.append(request)
        return httpx.Response(200, json={})

    headers = dict(transport.client.headers)
    fake = httpx.AsyncClient(
        base_url=transport.API, transport=httpx.MockTransport(answer), headers=headers
    )
    monkeypatch.setattr(transport, "client", fake)
    return requests
