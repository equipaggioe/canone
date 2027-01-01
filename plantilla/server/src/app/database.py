"""The engine, the session factory, and the migrations."""

import importlib
import inspect
import pkgutil
from collections.abc import Awaitable, Callable

import sqlalchemy as sa
from alembic.config import Config
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from alembic import command
from app.config import settings

# fastapi.md, «Base de datos»: a pooled connection that PostgreSQL
# closed on a restart fails the request that takes it; the ping
# replaces it first.
engine = create_async_engine(settings.database_url, pool_pre_ping=True)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)

Seeder = Callable[[AsyncSession], Awaitable[None]]
# postgres.md, «Aislamiento por tenant»: what lets a role cross the
# policies of RLS.
CROSSING = sa.text(
    "SELECT rolsuper OR rolbypassrls OR EXISTS ("
    "SELECT 1 FROM pg_tables WHERE schemaname = 'public' AND tableowner = current_user"
    ") FROM pg_roles WHERE rolname = current_user"
)
# postgres.md, «Aislamiento por tenant»: the example data is of every
# tenant, and it runs with the role of the server. Without RLS nothing
# reads it.
ACROSS = sa.text(
    "SELECT set_config('app.tenant_id', 'none', true), set_config('app.scope', 'platform', true)"
)


async def check_role() -> None:
    """Refuse to start with a role that crosses the policies of RLS.

    The owner of a table, a superuser, or one with BYPASSRLS.
    """
    async with SessionFactory() as session:
        if await session.scalar(CROSSING):
            raise RuntimeError("The role of the app crosses RLS: it owns a table, or bypasses it")


def seeders(package: str) -> list[Seeder]:
    """Return the seed_ functions of each module of package, by name."""
    found: list[Seeder] = []
    modules = pkgutil.iter_modules(importlib.import_module(package).__path__)
    for name in sorted(module.name for module in modules):
        module = importlib.import_module(f"{package}.{name}")
        for attribute, value in sorted(vars(module).items()):
            defined = getattr(value, "__module__", None) == module.__name__
            if attribute.startswith("seed_") and inspect.iscoroutinefunction(value) and defined:
                found.append(value)
    return found


async def seed(connection: AsyncConnection, package: str) -> None:
    """Run the seeders of package in the transaction of connection."""
    async with AsyncSession(bind=connection) as session:
        for seeder in seeders(package):
            await seeder(session)
        await session.flush()


def upgrade(connection: Connection, config: Config) -> None:
    """Run the migrations on connection, in its transaction."""
    config.attributes["connection"] = connection
    command.upgrade(config, "head")


async def migrate() -> None:
    """Run the migrations and the seeders in one transaction.

    A seeder that fails undoes the migrations, and deploy.py goes back
    to the previous version.
    """
    async with engine.begin() as connection:
        await connection.run_sync(upgrade, Config("alembic.ini"))
        await seed(connection, "app.seeders")


async def mock() -> None:
    """Load the example data, only in development."""
    async with engine.begin() as connection:
        await connection.execute(ACROSS)
        await seed(connection, "app.mock_data")
