r"""Undo what install.py, credentials.py, deploy.py and the installers of the machine leave.

    sudo python3 uninstall.py <app> database|app|machine [--dry-run]

database drops the database, its roles, their credentials and the files of the users, and stops
what uses them: install.py creates them again. app also takes every file, unit, account and
folder of the app, with the database of its statistics. machine also takes the swap, uv,
GoatCounter, the files install.py writes for the whole machine and the journal tunnel. --dry-run prints what it would do, and does nothing.

The packages stay, with the files install.py overwrote in them, like the Caddyfile or
nftables.conf: what the image brought is not known. To leave the machine as the provider delivers
it, the provider reinstalls it. Each level keeps the account that administers, its keys and
00-<app>.conf of ssh, and root stays locked: they are the way in.

From canone: plataformas/despliegue.md, «Desinstalar».
"""

import argparse
import os
import shutil
import subprocess
from pathlib import Path

from database import psql
from swap import FSTAB, SWAPFILE

UNITS = Path("/etc/systemd/system")
SITES = Path("/etc/caddy/sites")
CREDENTIALS = Path("/etc/credstore.encrypted")
HBA = Path("/etc/postgresql/17/main/pg_hba.conf")
IDENT = Path("/etc/postgresql/17/main/pg_ident.conf")
LEVELS = ("database", "app", "machine")
# The configuration of journald that install.py writes for the app.
JOURNAL = "/etc/systemd/journald.conf.d/00-PRODUCTO.conf"
# The files of the app, besides its units, sites and credentials. 00-PRODUCTO.conf of ssh stays.
FILES = (
    "/etc/PRODUCTO",
    "/etc/sysusers.d/PRODUCTO.conf",
    "/etc/tmpfiles.d/PRODUCTO.conf",
    "/etc/valkey/valkey-PRODUCTO.conf",
    f"{UNITS}/valkey-server@PRODUCTO.service.d",
    "/etc/ssh/sshd_config.d/PRODUCTO-receiver.conf",
    "/etc/postgresql/17/main/conf.d/PRODUCTO.conf",
    JOURNAL,
    "/etc/systemd/resolved.conf.d/00-PRODUCTO.conf",
    "/etc/systemd/journal-upload.conf.d/00-PRODUCTO.conf",
    f"{UNITS}/systemd-journal-upload.service.d/PRODUCTO.conf",
    f"{UNITS}/systemd-journal-remote.socket.d/PRODUCTO.conf",
    f"{UNITS}/systemd-journal-remote.service.d/PRODUCTO.conf",
    f"{UNITS}/coturn.service.d/PRODUCTO.conf",
    "/etc/tmpfiles.d/PRODUCTO-central.conf",
    "/etc/sysusers.d/PRODUCTO-stats.conf",
    "/etc/tmpfiles.d/PRODUCTO-stats.conf",
    "/var/log/PRODUCTO-stats",
    "/var/lib/PRODUCTO-stats-dump",
    "/usr/local/lib/PRODUCTO",
    "/usr/local/share/PRODUCTO",
    "/usr/local/sbin/PRODUCTO-deploy",
    "/usr/local/sbin/PRODUCTO-database",
    "/srv/PRODUCTO",
    "/var/lib/PRODUCTO",
    "/var/lib/PRODUCTO-dump",
    "/var/lib/valkey/PRODUCTO.rdb",
    "/var/cache/private/PRODUCTO-backup",
    "/run/PRODUCTO-receiver",
)
# The files install.py writes for the whole machine that no package brings. What it overwrote of a
# package, like the Caddyfile, nftables.conf or 20auto-upgrades, stays.
MACHINE = (
    "/etc/apt/apt.conf.d/52automatic-reboot",
    "/etc/sysctl.d/valkey.conf",
    "/etc/nftables.d/turn.nft",
    "/etc/nftables.d/mail.nft",
    "/etc/nftables.d/central.nft",
    "/etc/wireguard/logs.conf",
    "/etc/wireguard/central.conf",
    # nat.md, «Caddy»: the PROXY header of --proxy.
    "/etc/caddy/nat",
    "/usr/local/bin/uv",
    "/root/.cache/uv",
    "/usr/local/bin/goatcounter",
)
# The tunnel of --logs, and the end and the receiver of --central, which install.py enables.
TUNNEL = (
    "wg-quick@logs.service",
    "systemd-journal-upload.service",
    "wg-quick@central.service",
    "systemd-journal-remote.socket",
    "systemd-journal-remote.service",
)


class Plan:
    """With --dry-run, what each step would do, in place of doing it."""

    dry = False
    steps: list[str] = []


def run(*command: str, check: bool = True) -> None:
    """Run a command, or note it with --dry-run."""
    if Plan.dry:
        Plan.steps.append(" ".join(command))
        return
    subprocess.run(command, check=check)


def systemctl(*arguments: str) -> None:
    """Run systemctl, which fails on nothing that is missing."""
    run("systemctl", *arguments, check=False)


def delete(path: Path) -> None:
    """Delete a file or a folder, if there is one."""
    if not path.exists() and not path.is_symlink():
        return
    if Plan.dry:
        Plan.steps.append(f"rm -r {path}")
    elif path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink()


def remove_lines(path: Path, start: str) -> None:
    """Remove the lines of path that start with start."""
    if not path.is_file():
        return
    lines = path.read_text(encoding="utf-8").splitlines()
    gone = [line for line in lines if line.startswith(start)]
    if Plan.dry:
        Plan.steps.extend(f"remove from {path}: {line}" for line in gone)
    elif gone:
        kept = [line for line in lines if not line.startswith(start)]
        path.write_text("".join(f"{line}\n" for line in kept), encoding="utf-8")


def owned(folder: Path, app: str) -> list[Path]:
    """Return what folder has under the name of the app: <app>, <app>.<suffix> or <app>-<name>."""
    return sorted(
        path for path in folder.glob(f"{app}*") if path.name == app or path.name[len(app)] in ".-"
    )


def instances(app: str) -> list[str]:
    """Return the timer of each task that deploy.py enabled, from its calendar."""
    return [
        path.name.removesuffix(".d") for path in owned(UNITS, app) if path.name.endswith(".timer.d")
    ]


def triggers(app: str) -> list[str]:
    """Return the server, its workers, and the timers and path units that start the others."""
    # A template is no unit that runs: systemctl takes its instances.
    found = [
        path.name
        for path in owned(UNITS, app)
        if path.suffix in (".timer", ".path") and "@." not in path.name
    ]
    return [f"{app}.service", f"{app}-worker@*.service", *found, *instances(app)]


def drop(kind: str, names: tuple[str, ...], catalog: str, column: str) -> None:
    """Drop the databases or roles of names that exist."""
    listed = ", ".join(f"'{name}'" for name in names)
    found = psql(f"SELECT {column} FROM {catalog} WHERE {column} IN ({listed})").split()
    suffix = " WITH (FORCE)" if kind == "DATABASE" else ""
    script = "".join(f"DROP {kind} {name}{suffix};\n" for name in found)
    if Plan.dry:
        Plan.steps.extend(script.splitlines())
    elif script:
        psql(script)


def drop_database(app: str) -> None:
    """Stop what uses the database, and drop it with its roles, credentials and files."""
    systemctl("stop", *triggers(app))
    if shutil.which("psql") is not None:
        drop("DATABASE", (app,), "pg_database", "datname")
        drop("ROLE", (app, f"{app}_owner", f"{app}_read"), "pg_roles", "rolname")
    remove_lines(HBA, f"local {app} {app}_read ")
    remove_lines(IDENT, f"{app}_read ")
    for path in (CREDENTIALS / app / "database_url", CREDENTIALS / f"{app}-migrate"):
        delete(path)
    for path in (Path(f"/var/lib/{app}/files"), Path(f"/var/lib/{app}-dump")):
        delete(path)
    systemctl("reload", "postgresql@17-main.service")


def remove_app(app: str) -> None:
    """Disable and delete the units, sites, files, credentials and accounts of the app."""
    units = [path.name for path in owned(UNITS, app) if path.is_file()] + instances(app)
    systemctl("disable", "--now", f"valkey-server@{app}.service", *units)
    # despliegue.md, «Estadísticas»: the database of GoatCounter, apart from the one of the app.
    if shutil.which("psql") is not None:
        drop("DATABASE", (f"{app}_stats",), "pg_database", "datname")
        drop("ROLE", (f"{app}_stats",), "pg_roles", "rolname")
    for path in [*owned(UNITS, app), *owned(SITES, app), *owned(CREDENTIALS, app)]:
        delete(path)
    journal = Path(JOURNAL.replace("PRODUCTO", app))
    # journald reads its configuration only when it starts: without the file of the app, there is
    # nothing to apply.
    journal_changed = journal.exists()
    for name in FILES:
        delete(Path(name.replace("PRODUCTO", app)))
    for account in (app, f"{app}_owner", f"{app}-receiver", f"{app}_stats"):
        if subprocess.run(["id", account], capture_output=True, check=False).returncode == 0:
            run("userdel", account)
    systemctl("daemon-reload")
    if journal_changed:
        systemctl("restart", "systemd-journald.service")
    # despliegue.md, «Firewall»: systemd-resolved goes back to its LLMNR, if it runs.
    systemctl("try-restart", "systemd-resolved.service")
    systemctl("reload", "caddy.service", "postgresql@17-main.service")
    # install.py: where ssh.socket hands the port to sshd, a reload cannot bind it again.
    systemctl("restart", "ssh.service")


def remove_machine() -> None:
    """Delete the swap, the journal tunnel, uv and the files install.py writes for the machine."""
    systemctl("disable", "--now", *TUNNEL)
    if SWAPFILE.exists():
        run("swapoff", str(SWAPFILE), check=False)
    delete(SWAPFILE)
    remove_lines(FSTAB, f"{SWAPFILE} ")
    for name in MACHINE:
        delete(Path(name))
    # The default of the kernel, which sysctl.d/valkey.conf changed.
    run("sysctl", "--quiet", "vm.overcommit_memory=0")


def main() -> None:
    """Undo the level it receives, and those below it."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("app", help="the name of the repository")
    parser.add_argument("level", choices=LEVELS)
    parser.add_argument("--dry-run", action="store_true", help="print it, and do nothing")
    arguments = parser.parse_args()
    if os.geteuid() != 0:
        raise SystemExit("uninstall.py runs as root: run it with sudo.")
    app, level = arguments.app, arguments.level
    Plan.dry = arguments.dry_run
    drop_database(app)
    if level in ("app", "machine"):
        remove_app(app)
    if level == "machine":
        remove_machine()
    if Plan.dry:
        print("\n".join(Plan.steps))
        return
    print(f"{app}: {level} uninstalled.")


if __name__ == "__main__":
    main()
