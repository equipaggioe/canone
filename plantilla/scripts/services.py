r"""Start and stop the PostgreSQL and the Valkey of a job of the CI, with the packages of the machine.

    python3 scripts/services.py start
    python3 scripts/services.py stop

The first creates a PostgreSQL 17 with PostGIS and a Valkey in $RUNNER_TEMP/services/, each on a free
port of localhost, and writes PGHOST, PGPORT, PGUSER, PGPASSWORD and VALKEY_PORT to $GITHUB_ENV. The
superuser is postgres, with the password postgres. It fails if the folder already exists.

The second stops both and deletes the folder. A job runs it with `if: always()`: without the folder,
nothing started, and it does nothing.

From canone: repositorio.md, «CI».
"""

import argparse
import os
import shutil
import socket
import subprocess
import tempfile
from pathlib import Path

# stack.md, «PostgreSQL»: the version of Debian 13, which postgresql-17-postgis-3 extends.
POSTGRES = Path("/usr/lib/postgresql/17/bin")
USER = "postgres"
PASSWORD = "postgres"


def folder() -> Path:
    return Path(os.environ["RUNNER_TEMP"]) / "services"


def free_port() -> int:
    """Return a port of localhost that nothing listens on."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def start() -> None:
    root = folder()
    root.mkdir()
    data = root / "postgres"
    with tempfile.NamedTemporaryFile("w", dir=root, delete=False) as secret:
        secret.write(PASSWORD)
    subprocess.run(
        [
            POSTGRES / "initdb",
            f"--pgdata={data}",
            f"--username={USER}",
            f"--pwfile={secret.name}",
            "--auth=scram-sha-256",
            "--encoding=UTF8",
            "--locale=C.UTF-8",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    os.remove(secret.name)
    postgres = free_port()
    # The socket goes in the folder: /run/postgresql/ belongs to the postgres of the machine.
    options = f"-c listen_addresses=localhost -c port={postgres} -c unix_socket_directories={root}"
    subprocess.run(
        [POSTGRES / "pg_ctl", "start", "--wait", f"--pgdata={data}", f"--log={root / 'postgres.log'}", "-o", options],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    valkey = free_port()
    subprocess.run(
        [
            "valkey-server",
            "--bind", "127.0.0.1",
            "--port", str(valkey),
            "--dir", str(root),
            "--pidfile", str(root / "valkey.pid"),
            "--logfile", str(root / "valkey.log"),
            "--save", "",
            "--appendonly", "no",
            "--daemonize", "yes",
        ],
        check=True,
    )
    (root / "valkey.port").write_text(str(valkey), encoding="utf-8")
    subprocess.run(["valkey-cli", "-p", str(valkey), "ping"], check=True, stdout=subprocess.DEVNULL)
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as env:
        env.write(f"PGHOST=localhost\nPGPORT={postgres}\nPGUSER={USER}\nPGPASSWORD={PASSWORD}\nVALKEY_PORT={valkey}\n")


def stop() -> None:
    root = folder()
    if not root.exists():
        return
    if (root / "postgres" / "postmaster.pid").exists():
        subprocess.run(
            [POSTGRES / "pg_ctl", "stop", "--wait", "--mode=fast", f"--pgdata={root / 'postgres'}"],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    if (root / "valkey.pid").exists():
        port = (root / "valkey.port").read_text(encoding="utf-8")
        subprocess.run(["valkey-cli", "-p", port, "shutdown", "nosave"], check=True)
    shutil.rmtree(root)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["start", "stop"])
    {"start": start, "stop": stop}[parser.parse_args().action]()


if __name__ == "__main__":
    main()
