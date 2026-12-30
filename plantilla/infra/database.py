#!/usr/bin/python3
r"""Empty, migrate, seed or restore the database of the app on this machine.

    sudo PRODUCTO-database empty
    sudo PRODUCTO-database migrate
    sudo PRODUCTO-database seed [--mock]
    sudo PRODUCTO-database restore <archive>

empty stops the server, deletes the database and the files of the
users, and creates the database again as install.py does: empty and
without migrations. migrate runs the migrations and the seeders of the
active version and starts the server. seed runs them without touching
the server, and with --mock, the example data. empty and seed --mock
run only on a machine that install.py set up with --development.

restore puts back the database, the files of the users and, with a
landing, its statistics, from the tar that the receiver takes out of a
backup:

    restic dump --archive tar --target <archive> <backup> /

What the machine had goes. It is restored next to what is live, which
it replaces at the end, with the migrations of the active version: if
something fails before, the machine keeps what it had.

install.py installs it with the name of the app. From canone:
plataformas/despliegue.md, «PostgreSQL».
"""

import argparse
import contextlib
import importlib.machinery
import importlib.util
import shutil
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Iterator
from pathlib import Path

APP = "PRODUCTO"
SERVICE = f"{APP}.service"
# install.py --development leaves it, and without it, deletes it.
MARK = Path("/etc") / APP / "development"
FILES = Path("/var/lib") / APP / "files"
CURRENT = Path("/srv") / APP / "current"
MIGRATE = "PRODUCTO-migrate@{}.service"
MOCK = "PRODUCTO-mock@{}.service"
# despliegue.md, «PostgreSQL»: the workers use the database too.
RUNNING = (SERVICE, f"{APP}-worker@*.service")
# What a timer starts, which would find half of a restore.
TIMED = [f"{APP}-{name}.service" for name in ("task@*", "browser@*", "purge", "sweep")]
# restore: the database and the files that wait, and those that were live.
RESTORED = f"{APP}_restored"
PREVIOUS = f"{APP}_previous"
KEPT = FILES.with_name("files-previous")
# despliegue.md, «Estadísticas»: its database, and its units in the order they stop.
STATS = f"{APP}_stats"
STATS_UNITS = (f"{APP}-stats-import.service", f"{APP}-stats.service")


def psql(script: str, database: str = "postgres") -> str:
    """Run script as postgres on database and return what it prints."""
    command = ["runuser", "-u", "postgres", "--", "psql", "-X", "-q", "-At"]
    command += ["-v", "ON_ERROR_STOP=1", f"--dbname={database}"]
    result = subprocess.run(
        command, input=script, capture_output=True, text=True, cwd="/", check=True
    )
    return result.stdout


def create_database(app: str, extensions: list[str], database: str = "") -> None:
    """Create the database, its roles and its extensions.

    The database has the name of the app, unless it receives another.
    """
    database = database or app
    owner, reader = f"{app}_owner", f"{app}_read"
    script = [
        f"SELECT 'CREATE ROLE {role} LOGIN' WHERE NOT EXISTS "
        f"(SELECT FROM pg_roles WHERE rolname = '{role}') \\gexec"
        for role in (app, owner, reader)
    ]
    script += [
        # despliegue.md, «PostgreSQL»: the order of the text is the one of
        # Spanish, and not the one of the locale of the machine.
        (
            f"SELECT 'CREATE DATABASE {database} OWNER {owner} TEMPLATE template0 "
            "ENCODING ''UTF8'' LOCALE ''C.UTF-8'' LOCALE_PROVIDER icu ICU_LOCALE ''es''' "
            f"WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '{database}') \\gexec"
        ),
        f"\\connect {database}",
        # An extension that is not trusted, like postgis, needs a
        # superuser.
        # Quoted: a name like uuid-ossp is not an identifier without the quotes.
        *(f'CREATE EXTENSION IF NOT EXISTS "{name}";' for name in extensions),
        # The reader sees what the owner creates, and changes nothing.
        f"ALTER DEFAULT PRIVILEGES FOR ROLE {owner} IN SCHEMA public "
        f"GRANT SELECT ON TABLES TO {reader};",
        f"GRANT SELECT ON ALL TABLES IN SCHEMA public TO {reader};",
        # fastapi.md: only the server and the owner read event_log.
        "DO $$ BEGIN IF to_regclass('public.event_log') IS NOT NULL THEN "
        f"REVOKE SELECT ON event_log FROM {reader}; END IF; END $$;",
    ]
    psql("\n".join(script))


def development() -> None:
    """Fail on a machine that is not in development."""
    if not MARK.exists():
        raise SystemExit(
            f"{MARK} does not exist: the machine is not in development, and its database stays."
        )


def active() -> str:
    """Return the active version."""
    if not CURRENT.exists():
        raise SystemExit(f"{CURRENT} does not exist: deploy.py installs a version first.")
    return CURRENT.resolve().name


def extensions(*, migrated: bool) -> list[str]:
    """Return the extensions a migration created, or those of install.py."""
    owned = "=" if migrated else "<>"
    return psql(
        "SELECT extname FROM pg_extension e JOIN pg_roles r ON r.oid = e.extowner "
        f"WHERE r.rolname {owned} '{APP}_owner' AND extname <> 'plpgsql' ORDER BY extname",
        APP,
    ).split()


def empty() -> None:
    """Delete the database and the files, and create it again."""
    development()
    found = extensions(migrated=False)
    subprocess.run(["systemctl", "stop", *RUNNING], check=True)
    # The purge or the sweep may still be connected.
    psql(f"DROP DATABASE {APP} WITH (FORCE)")
    create_database(APP, found)
    # The files point at rows that no longer exist.
    if FILES.is_dir():
        for path in FILES.iterdir():
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()


def migrate() -> None:
    """Run the migrations and the seeders, and start the server."""
    seed(mock=False)
    start()


def start() -> None:
    """Start the server and its workers, and wait for its health check."""
    # install.py imports this file from the template, where deploy.py does not have the data of the
    # app yet. Installed, it lies next to this file as <app>-deploy, without the .py that import
    # needs.
    path = Path(__file__).with_name(f"{APP}-deploy")
    loader = importlib.machinery.SourceFileLoader("deploy", str(path))
    deploy = importlib.util.module_from_spec(importlib.util.spec_from_loader("deploy", loader))
    loader.exec_module(deploy)

    try:
        deploy.restart(deploy.read(deploy.CURRENT))
    except deploy.DeployError as error:
        raise SystemExit(str(error)) from error


def seed(*, mock: bool) -> None:
    """Run the seeders of the active version, or its example data."""
    if mock:
        development()
    unit = MOCK if mock else MIGRATE
    subprocess.run(["systemctl", "start", unit.format(active())], check=True)


def pg_restore(account: str, database: str, dump: Path, *options: str) -> None:
    """Restore the dump on database as account, whole or not at all."""
    command = ["runuser", "-u", account, "--", "pg_restore", "--single-transaction", *options]
    # By its input: the account does not enter the folder of the dump.
    with dump.open("rb") as file:
        subprocess.run(
            [*command, f"--dbname={database}"],
            stdin=file,
            capture_output=True,
            text=True,
            cwd="/",
            check=True,
        )


def load(dump: Path) -> None:
    """Create RESTORED with the dump, next to the live database."""
    create_database(APP, extensions(migrated=False), RESTORED)
    # The dump brings none, and each one keeps its owner.
    script = [f'CREATE EXTENSION IF NOT EXISTS "{name}";' for name in extensions(migrated=True)]
    psql("\n".join([f"SET ROLE {APP}_owner;", *script]), RESTORED)
    pg_restore(f"{APP}_owner", RESTORED, dump)
    # The default privileges gave the reader each table of the dump, event_log too.
    create_database(APP, [], RESTORED)
    psql("ANALYZE;", RESTORED)


def exchange(replacement: str, name: str) -> None:
    """Make replacement the database of the app, and call the live one name."""
    psql(f"ALTER DATABASE {APP} ALLOW_CONNECTIONS false")
    try:
        psql(
            f"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '{APP}';\n"
            f"BEGIN;\nALTER DATABASE {APP} RENAME TO {name};\n"
            f"ALTER DATABASE {replacement} RENAME TO {APP};\nCOMMIT;"
        )
    finally:
        # The one that has the name of the app, whichever it is.
        psql(f"ALTER DATABASE {APP} ALLOW_CONNECTIONS true")


@contextlib.contextmanager
def stopped() -> Iterator[None]:
    """Stop what uses the database and the files, and its timers meanwhile."""
    listed = subprocess.run(
        ["systemctl", "list-units", "--plain", "--no-legend", "--state=active", f"{APP}-*.timer"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    timers = [line.split()[0] for line in listed.splitlines()]
    if timers:
        subprocess.run(["systemctl", "stop", *timers], check=True)
    try:
        subprocess.run(["systemctl", "stop", *RUNNING, *TIMED], check=True)
        yield
    finally:
        if timers:
            subprocess.run(["systemctl", "start", *timers], check=True)


def place(files: Path) -> None:
    """Make RESTORED and files the live ones, or leave those there were."""
    live = CURRENT.exists()
    with stopped():
        exchanged = moved = False
        try:
            exchange(RESTORED, PREVIOUS)
            exchanged = True
            if FILES.exists():
                FILES.rename(KEPT)
            moved = True
            files.rename(FILES)
            # Without a version, the first one that deploy.py installs migrates.
            if live:
                migrate()
        except BaseException:
            subprocess.run(["systemctl", "stop", *RUNNING], check=True)
            if moved:
                if FILES.exists():
                    shutil.rmtree(FILES)
                if KEPT.exists():
                    KEPT.rename(FILES)
            if exchanged:
                exchange(PREVIOUS, RESTORED)
            if live:
                start()
            print("the backup did not go live, and the machine keeps what it had", flush=True)
            raise


def restore_stats(dump: Path) -> None:
    """Restore the statistics, which keep the key of the import."""
    # install.py gave the unit this one, and the backup brings another.
    key = psql("SELECT token FROM api_tokens WHERE name = 'import'", STATS).strip()
    subprocess.run(["systemctl", "stop", *STATS_UNITS], check=True)
    try:
        pg_restore(STATS, STATS, dump, "--clean", "--if-exists")
        psql(f"UPDATE api_tokens SET token = '{key}' WHERE name = 'import'", STATS)
    finally:
        subprocess.run(["systemctl", "start", *reversed(STATS_UNITS)], check=True)


def exists(database: str) -> bool:
    """Return whether the machine has that database."""
    return bool(psql(f"SELECT 1 FROM pg_database WHERE datname = '{database}'").strip())


def restore(archive: Path) -> None:
    """Replace the database, the files and the statistics with a backup's."""
    # Only a restore cut in the middle leaves them, and they are what was live.
    if exists(PREVIOUS) or KEPT.exists():
        raise SystemExit(
            f"a restore was cut: the database {PREVIOUS} and {KEPT} are what the machine had. "
            "Put them back or delete them first."
        )
    FILES.parent.mkdir(parents=True, exist_ok=True)
    # Next to the files, which move there with a rename; only root enters.
    with tempfile.TemporaryDirectory(prefix="restore-", dir=FILES.parent) as folder:
        with tarfile.open(archive) as tar:
            tar.extractall(folder, filter="data")
        backup = Path(folder) / "var/lib"
        dump = backup / f"{APP}-dump" / f"{APP}.dump"
        if not dump.is_file():
            raise SystemExit(f"{archive} is not a backup of {APP}: it has no {dump.name}")
        files = backup / APP / "files"
        files.mkdir(parents=True, exist_ok=True)
        # The account may have another number on the machine of the backup.
        owner = f"{APP}:{APP}"
        subprocess.run(["chown", "--recursive", "--no-dereference", owner, files], check=True)
        try:
            print("restoring the database next to the live one", flush=True)
            psql(f"DROP DATABASE IF EXISTS {RESTORED} WITH (FORCE)")
            load(dump)
            print("replacing the live database and files", flush=True)
            place(files)
        except BaseException:
            psql(f"DROP DATABASE IF EXISTS {RESTORED} WITH (FORCE)")
            raise
        psql(f"DROP DATABASE {PREVIOUS} WITH (FORCE)")
        if KEPT.exists():
            shutil.rmtree(KEPT)
        stats = backup / f"{APP}-stats-dump" / f"{STATS}.dump"
        if stats.is_file() and exists(STATS):
            print("restoring the statistics", flush=True)
            restore_stats(stats)


def main() -> None:
    """Run the command it receives."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("empty", "migrate", "seed", "restore"))
    parser.add_argument("archive", nargs="?", type=Path, help="the tar of a backup, with restore")
    parser.add_argument("--mock", action="store_true", help="the example data, with seed")
    arguments = parser.parse_args()
    command = arguments.command
    if arguments.mock and command != "seed":
        parser.error("--mock goes with seed")
    if (arguments.archive is None) == (command == "restore"):
        parser.error("restore takes an archive, and only restore")
    try:
        if command == "empty":
            empty()
        elif command == "migrate":
            migrate()
        elif command == "restore":
            restore(arguments.archive)
        else:
            seed(mock=arguments.mock)
    except subprocess.CalledProcessError as error:
        sys.exit(f"{' '.join(map(str, error.cmd))} failed:\n{error.stderr or ''}")
    except (OSError, tarfile.TarError) as error:
        sys.exit(f"{command}: {error}")
    print(f"{command}: done")


if __name__ == "__main__":
    main()
