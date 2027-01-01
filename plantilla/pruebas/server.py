"""Run the server of a repository over its example data, and leave nothing behind.

    python3 server.py <repository> [--port 8000] [--control 8001] [--credentials]

It copies the server to /testing/<repository>-server/, with its changes not committed yet,
starts a PostgreSQL and a Valkey of its own (plantilla/scripts/services.py), runs the
migrations, the seeders and mock_data/ with the roles of production, and serves it on
localhost. Every credential is the one of server/sample.json: none is of a deployment.

With --credentials, lines field=value of its input, up to an empty one, replace those of
server/sample.json: the service account of Firebase, to send real pushes.

POST /reset on the port --control starts the server again over the same data, just written:
what a run changes, or what expires, does not reach the next one. It answers {"cookie": ...},
the web session of a superadmin, or null in a server without accounts.

It lives as long as its input: it stops and deletes everything when the input closes, with
Ctrl+C, SIGTERM or SIGHUP. Whoever launches it and dies leaves no server running.

From canone: pruebas.md, «Servidor de ejemplo». It needs what setup.sh installs.
"""

import argparse
import contextlib
import fcntl
import importlib.util
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import tomllib
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import ModuleType
from typing import Any, TextIO

ROOT = Path("/testing")
# What this program sets, and server/sample.json does not say.
OWN = ("database_url", "domain", "valkey_url")
# The passwords of the two roles, in a PostgreSQL that lasts as long as this program.
PASSWORD = "sample"
# adb reverse does not tell that the server closed an idle connection, and the request that
# takes it again fails: the server keeps them open.
KEEP_ALIVE = 300
# Opens the web session of a superadmin, with the modules of the server.
SIGN_IN = """
import asyncio

import sqlalchemy as sa

from app.config import settings
from app.database import SessionFactory
from app.enums import Role
from app.models.account.account import Account
from app.services import scope, sessions


async def main():
    async with SessionFactory.begin() as session:
        await scope.platform(session)
        query = sa.select(Account).where(Account.role == Role.SUPERADMIN).limit(1)
        account = await session.scalar(query)
        if account is None:
            # A screenshot of a panel shows it.
            email = f"admin@{settings.contact.partition('@')[2]}"
            account = Account(email=email, role=Role.SUPERADMIN, language="es")
            session.add(account)
            await session.flush()
            await session.refresh(account)
        client = sessions.Client("127.0.0.1", "sample")
        token, _ = await sessions.open_web(session, account, client, "es")
    print(token)


asyncio.run(main())
"""


def load_services() -> ModuleType:
    """Return plantilla/scripts/services.py, of this copy of canone."""
    path = Path(__file__).resolve().parents[1] / "scripts/services.py"
    spec = importlib.util.spec_from_file_location("services", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def say(text: str) -> None:
    """Write a line for whoever launched it, at once, if it still reads."""
    with contextlib.suppress(OSError):
        print(text, flush=True)


def git(repo: Path, *arguments: str) -> str:
    """Run git on a repository that another account can own."""
    command = ["git", "-c", "safe.directory=*", "-C", str(repo), *arguments]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def given(stream: TextIO) -> dict[str, str]:
    """Read lines field=value, up to an empty one."""
    values: dict[str, str] = {}
    for line in stream:
        line = line.rstrip("\r\n")
        if not line:
            return values
        field, separator, value = line.partition("=")
        if not separator:
            raise SystemExit("A line of --credentials is not field=value")
        values[field] = value
    raise SystemExit("The input closed before the empty line that ends --credentials")


class Server:
    """The copy of a server, its database and its process."""

    def __init__(self, repo: Path, port: int, values: dict[str, str]) -> None:
        """Take the server of repo, and the values that replace its own."""
        self.repo = repo
        self.app = repo.name
        self.port = port
        self.work = ROOT / f"{self.app}-server"
        self.source = self.work / "repo"
        self.home = self.source / "server"
        self.services = load_services()
        self.process: subprocess.Popen[bytes] | None = None
        # Held through every reset: the port never closes, and a request made meanwhile waits
        # instead of failing. WSL takes a moment to give Windows a port that opens.
        self.listener = socket.create_server(("127.0.0.1", port))
        sample = repo / "server/sample.json"
        if not sample.is_file():
            raise SystemExit(f"{sample} is missing: pruebas.md of canone, «Servidor de ejemplo»")
        self.values: dict[str, Any] = json.loads(sample.read_text(encoding="utf-8")) | values

    # --- the folder ---

    def claim(self) -> None:
        """Take the folder, and clean what a run that died left in it."""
        ROOT.mkdir(exist_ok=True)
        # Out of the folder, which is deleted while this is held.
        self.lock = open(f"/run/{self.app}-server.lock", "w")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(f"The server of {self.app} is already running") from None
        os.environ |= {"RUNNER_TEMP": str(self.work), "GITHUB_ENV": str(self.work / "env")}
        if self.work.exists():
            self.clean()
        self.work.mkdir()

    def clean(self) -> None:
        """Stop everything and delete the folder."""
        self.stop()
        self.services.stop()
        shutil.rmtree(self.work)

    def copy(self) -> None:
        """Copy what git does not ignore of the server and its packages."""
        project = tomllib.loads((self.repo / "server/pyproject.toml").read_text(encoding="utf-8"))
        sources = project.get("tool", {}).get("uv", {}).get("sources", {})
        folders = ["server"]
        for source in sources.values():
            if "path" in source:
                folder = (self.repo / "server" / source["path"]).resolve()
                folders.append(folder.relative_to(self.repo).as_posix())
        # The server that stores geography declares it, as its CI says.
        self.geography = any(
            dependency.lower().startswith("geoalchemy2")
            for dependency in project["project"]["dependencies"]
        )
        listed = git(self.repo, "ls-files", "-z", "-co", "--exclude-standard", "--", *folders)
        for name in filter(None, listed.split("\0")):
            if (self.repo / name).is_file():
                (self.source / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.repo / name, self.source / name)

    # --- the database ---

    def sql(self, *statements: str, database: str = "postgres") -> None:
        """Run statements as the superuser of this PostgreSQL."""
        command = ["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", database]
        for statement in statements:
            command += ["-c", statement]
        subprocess.run(command, check=True, stdin=subprocess.DEVNULL)

    def url(self, role: str) -> str:
        """Return the URL of the database for a role."""
        host = f"localhost:{os.environ['PGPORT']}"
        return f"postgresql+asyncpg://{role}:{PASSWORD}@{host}/{self.app}"

    def prepare(self) -> None:
        """Leave a migrated database, from which each reset starts."""
        self.services.start()
        for line in (self.work / "env").read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            os.environ[name] = value
        owner = f"{self.app}_owner"
        # The roles and the database of install.py (despliegue.md, «PostgreSQL»).
        self.sql(
            f"CREATE ROLE {self.app} LOGIN PASSWORD '{PASSWORD}'",
            f"CREATE ROLE {owner} LOGIN PASSWORD '{PASSWORD}'",
            f"CREATE ROLE {self.app}_read",
            f"CREATE DATABASE {self.app} OWNER {owner} TEMPLATE template0 ENCODING 'UTF8' "
            "LOCALE 'C.UTF-8' LOCALE_PROVIDER icu ICU_LOCALE 'es'",
        )
        if self.geography:
            self.sql("CREATE EXTENSION postgis", database=self.app)
        self.sql(
            f"ALTER DEFAULT PRIVILEGES FOR ROLE {owner} IN SCHEMA public "
            f"GRANT SELECT ON TABLES TO {self.app}_read",
            database=self.app,
        )
        valkey = f"valkey://localhost:{os.environ['VALKEY_PORT']}/0"
        # The Host its clients send, which the code of an SMS has to come from.
        domain = f"localhost:{self.port}"
        for role in (self.app, owner):
            folder = self.work / role
            folder.mkdir()
            for field, value in {
                **self.values,
                "database_url": self.url(role),
                "domain": domain,
                "valkey_url": valkey,
            }.items():
                text = value if isinstance(value, str) else json.dumps(value)
                (folder / f"app_{field}").write_text(text, encoding="utf-8")
        subprocess.run(["uv", "sync", "--locked", "--quiet"], cwd=self.home, check=True)
        if (self.home / "src/app/locale").is_dir():
            babel = ("babel.messages.frontend", "-q", "compile")
            self.run(self.app, "-m", *babel, "-d", "src/app/locale")
        self.run(owner, "-m", "app.tasks", "migrate")
        self.sql(f"ALTER DATABASE {self.app} RENAME TO migrated")

    # --- the process ---

    def environment(self, role: str) -> dict[str, str]:
        """Return the environment of systemd for a role."""
        return os.environ | {
            "CREDENTIALS_DIRECTORY": str(self.work / role),
            "STATE_DIRECTORY": str(self.work / "files"),
        }

    def run(self, role: str, *arguments: str) -> str:
        """Run the Python of the server with the credentials of a role."""
        command = [str(self.home / ".venv/bin/python"), *arguments]
        result = subprocess.run(
            command,
            cwd=self.home,
            env=self.environment(role),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            text=True,
        )
        if result.returncode != 0:
            say(result.stdout)
            raise RuntimeError(f"python {' '.join(arguments[:3])} ended with {result.returncode}")
        return result.stdout

    def start(self) -> str | None:
        """Serve the example data, just written; return the cookie."""
        self.sql(f"CREATE DATABASE {self.app} OWNER {self.app}_owner TEMPLATE migrated")
        (self.work / "files").mkdir()
        # With the role of the server, as database.py seed --mock.
        self.run(self.app, "-m", "app.tasks", "mock")
        cookie = None
        if (self.home / "src/app/services/sessions.py").is_file():
            cookie = self.run(self.app, "-c", SIGN_IN).strip()
        command = [str(self.home / ".venv/bin/python"), "-m", "uvicorn", "app.main:app"]
        command += ["--fd", str(self.listener.fileno()), "--log-level", "warning"]
        command += ["--timeout-keep-alive", str(KEEP_ALIVE), "--timeout-graceful-shutdown", "2"]
        self.process = subprocess.Popen(
            command,
            cwd=self.home,
            env=self.environment(self.app),
            stdin=subprocess.DEVNULL,
            pass_fds=[self.listener.fileno()],
        )
        for _ in range(120):
            if self.process.poll() is not None:
                raise RuntimeError("The server did not start")
            try:
                urllib.request.urlopen(f"http://localhost:{self.port}/api/health", timeout=5)
                return cookie
            except OSError:
                time.sleep(0.25)
        raise RuntimeError("The server did not answer /api/health in 30 s")

    def stop(self) -> None:
        """Stop the process, if it runs."""
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.process = None

    def reset(self) -> str | None:
        """Start again from the example data; return the cookie."""
        self.stop()
        self.sql(f"DROP DATABASE IF EXISTS {self.app} WITH (FORCE)")
        subprocess.run(
            ["valkey-cli", "-p", os.environ["VALKEY_PORT"], "flushall"],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        shutil.rmtree(self.work / "files", ignore_errors=True)
        return self.start()


def control(server: Server, port: int) -> HTTPServer:
    """Listen on the port that starts the server again."""

    class Handler(BaseHTTPRequestHandler):
        """Answer POST /reset, and nothing else."""

        def do_POST(self) -> None:
            """Reset the server, and answer the session it opened."""
            if self.path != "/reset":
                self.send_error(404)
                return
            try:
                body, status = {"cookie": server.reset()}, 200
            except (RuntimeError, subprocess.CalledProcessError) as error:
                body, status = {"detail": str(error)}, 500
            content = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, format: str, *args: object) -> None:
            """Keep the output for the server."""

    return HTTPServer(("127.0.0.1", port), Handler)


def ends(signum: int, _: object) -> None:
    """End as Ctrl+C does."""
    raise KeyboardInterrupt(signal.Signals(signum).name)


def watch() -> None:
    """End this program when its input closes."""
    while sys.stdin.readline():
        pass
    os.kill(os.getpid(), signal.SIGTERM)


def main() -> None:
    """Read the command line, and serve until told to stop."""
    parser = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    parser.add_argument("repository", type=Path)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--control", type=int, default=8001)
    parser.add_argument("--credentials", action="store_true", help="field=value lines by stdin")
    arguments = parser.parse_args()
    values = given(sys.stdin) if arguments.credentials else {}
    unknown = [field for field in values if field in OWN]
    if unknown:
        parser.error(f"--credentials does not take {', '.join(unknown)}")
    # WSL sends SIGHUP when whoever launched it dies.
    for number in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, ends)
    # A busy port stops it here, before anything slow.
    server = Server(arguments.repository.resolve(), arguments.port, values)
    listener = control(server, arguments.control)
    server.claim()
    threading.Thread(target=watch, daemon=True).start()
    try:
        say(f"Copying the server of {server.app}")
        server.copy()
        say("Creating its database")
        server.prepare()
        server.start()
        say(f"Ready on http://localhost:{arguments.port}")
        listener.serve_forever()
    except KeyboardInterrupt:
        say("Stopping")
    finally:
        # A second signal does not leave it half deleted.
        for number in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            signal.signal(number, signal.SIG_IGN)
        server.clean()


if __name__ == "__main__":
    main()
