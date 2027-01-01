"""Open the session of two people and of an operator, and print their cookies as JSON."""

import asyncio
import json
import sys

from app.database import SessionFactory
from app.enums import Role
from app.models.account.account import Account
from app.services import scope, sessions
from app.services.sessions import Client


async def main() -> None:
    """Create the accounts, each with a session of the web."""
    tokens: dict[str, str] = {}
    async with SessionFactory() as session:
        people = (("person", Role.USER), ("caller", Role.USER), ("operator", Role.SUPERADMIN))
        for name, role in people:
            await scope.platform(session)
            account = Account(email=f"{name}@sample.example", role=role, language="es")
            session.add(account)
            await session.flush()
            client = Client("127.0.0.1", "test")
            tokens[name], _ = await sessions.open_web(session, account, client, "es")
        await session.commit()
    json.dump(tokens, sys.stdout)


asyncio.run(main())
