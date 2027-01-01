"""Run a task of the machine: python -m app.tasks <task>."""

import argparse
import asyncio
import contextlib
import logging
import signal
import sys
from collections.abc import Awaitable, Callable
from uuid import UUID

from opentelemetry import trace

from app import tracing
from app.database import SessionFactory, engine, migrate, mock
from app.services import (
    codes,
    contact,
    events,
    files,
    recovery,
    scope,
    sessions,
    verifications,
    video_calls,
    web_push,
)

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


async def purge() -> None:
    """Delete the expired events and sessions."""
    await events.purge()
    await sessions.purge()


async def contact_notices() -> None:
    """Notify the superadmins, and delete the old requests."""
    async with SessionFactory() as session:
        await scope.platform(session)
        await contact.hourly(session)


async def old_verifications() -> None:
    """Delete the photos of the verifications past their time."""
    async with SessionFactory() as session:
        await scope.platform(session)
        await verifications.purge(session)


async def old_video_calls() -> None:
    """Delete the video calls past their time."""
    async with SessionFactory() as session:
        await scope.platform(session)
        await video_calls.purge(session)


TASKS: dict[str, Callable[[], Awaitable[None]]] = {
    "contact": contact_notices,
    "migrate": migrate,
    "mock": mock,
    "purge": purge,
    "recover": recovery.apply_due,
    "sweep": files.sweep,
    "verifications": old_verifications,
    "video_calls": old_video_calls,
}


async def reset_passkeys(argument: str) -> None:
    """Delete the passkeys of an account, and write its code.

    An address of several tenants comes after it: tenant/address.
    """
    tenant, _, address = argument.rpartition("/")
    code = await recovery.reset_passkeys(address, UUID(tenant) if tenant else None)
    minutes = int(codes.LIFETIME.total_seconds() // 60)
    sys.stdout.write(f"The code of {address}, for {minutes} minutes: {code}\n")


# autenticacion.md, «Recuperación»: the tasks that whoever operates the
# server runs by hand, with the address of an account.
COMMANDS: dict[str, Callable[[str], Awaitable[None]]] = {"reset-passkeys": reset_passkeys}
# fastapi.md: the calendar of each other task, as OnCalendar=.
TIMERS: dict[str, str] = {
    "contact": "hourly",
    "recover": "minutely",
    "verifications": "daily",
    "video_calls": "daily",
}
# fastapi.md: each worker, with the seconds between its rounds.
WORKERS: dict[str, float] = {}


async def work(task: str) -> None:
    """Run the worker in rounds until SIGTERM, and log the failures."""
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()

    def ask(*_: object) -> None:
        """Let the round end, and start no other."""
        loop.call_soon_threadsafe(stop.set)

    # fastapi.md, «Tareas»: systemd stops the worker between two
    # rounds.
    previous = signal.signal(signal.SIGTERM, ask)
    try:
        while not stop.is_set():
            with tracer.start_as_current_span(task):
                # fastapi.md, «Tareas»: a round that fails does not end
                # the worker.
                try:
                    await TASKS[task]()
                except Exception:
                    logger.exception("A round of %s failed", task)
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), WORKERS[task])
    finally:
        signal.signal(signal.SIGTERM, previous)


async def run(task: str, address: str | None = None) -> None:
    """Run the task, worker or command, and close the connections."""
    try:
        if task in COMMANDS:
            assert address is not None
            await COMMANDS[task](address)
        elif task in WORKERS:
            await work(task)
        else:
            with tracer.start_as_current_span(task):
                await TASKS[task]()
    finally:
        await engine.dispose()
        await web_push.client.aclose()


def main() -> None:
    """Read the task from the command line and run it."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=[*TASKS, *COMMANDS])
    parser.add_argument("address", nargs="?", help="the email or the phone of a command")
    arguments = parser.parse_args()
    if (arguments.task in COMMANDS) != (arguments.address is not None):
        parser.error("a command takes an email or a phone, and a task none")
    tracing.install()
    asyncio.run(run(arguments.task, arguments.address))


if __name__ == "__main__":
    main()
