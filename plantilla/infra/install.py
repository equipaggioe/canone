r"""Install the users, database, units, Valkey, Caddy, firewall, journal, coturn, Postfix and ssh.

    python3 install.py <app> <domain> <memory> --admin <name> --key <key> --key <key> \
        --signer <key> --signer <key> --owner <owner> [--private] [--without landing] \
        [--extension <name>] \
        [--turn [--turn-ip <public ipv4>]] [--mail <host> [--mail-domain <domain>]] [--central] \
        [--logs <host:port> --logs-key <key of equipaggio> --logs-ip <address in the tunnel>] \
        [--proxy <address>] [--receiver <key>] [--development]

The first time it runs as root, and creates the account that administers the machine with its
keys and the password it asks for. Afterwards ssh only takes keys and root does not log in, so it
runs with sudo from that account, and --admin, --key and --signer only add keys.

It takes what belongs to the machine. What each version declares, its tasks, its workers, its
pieces, its largest upload and the features of the browser it uses, comes in the release.json of
the version, which deploy.py applies: install.py leaves the units and the sites it uses, and ends
running <app>-deploy --apply. An active version without release.json fails before anything changes.

--mail installs Postfix, for the machine of equipaggio: it delivers the email of the app, and hands
the mail it receives for <host>, and for each --mail-domain, to the app. --central installs, for
the same machine, the end of the tunnel of the machines that send their journal, its receiver, the
program that applies the [Peer] the app writes, and the timer that closes each day of the copy.

--proxy takes, on a machine behind the NAT of its provider, the PROXY header of the TCP proxy that
reaches it from that address, one --proxy for each; without it, Caddy takes none (nat.md).

--receiver adds the key of a receiver of the backups, which only asks for one; it is not the key of
an account.

--development marks a machine whose database database.py may empty; without it, the mark goes.

With a landing, GoatCounter counts its pages and downloads from the log of Caddy, with the binary
of goatcounter.py. The first time it creates its site and the user of its panel, and prints the
password; afterwards the panel holds its settings. Without a landing, its units go and its data
stays.

From canone: plataformas/despliegue.md, and plataformas/nat.md behind a NAT.
"""

import argparse
import getpass
import ipaddress
import json
import os
import pwd
import re
import secrets
import shutil
import socket
import subprocess
import time
from pathlib import Path

from database import create_database, psql

HERE = Path(__file__).parent
UNITS = Path("/etc/systemd/system")
CREDENTIALS = Path("/etc/credstore.encrypted")
# The files that are not units or sites, and where each one goes.
TARGETS = {
    "sysusers.conf": "/etc/sysusers.d/PRODUCTO.conf",
    "valkey.conf": "/etc/valkey/valkey-PRODUCTO.conf",
    "valkey-group.conf": f"{UNITS}/valkey-server@PRODUCTO.service.d/group.conf",
    "sysctl.conf": "/etc/sysctl.d/valkey.conf",
    "tmpfiles.conf": "/etc/tmpfiles.d/PRODUCTO.conf",
    "sshd.conf": "/etc/ssh/sshd_config.d/00-PRODUCTO.conf",
    "sshd-receiver.conf": "/etc/ssh/sshd_config.d/PRODUCTO-receiver.conf",
    "backup-request": "/usr/local/lib/PRODUCTO/backup-request",
    "deploy.py": "/usr/local/sbin/PRODUCTO-deploy",
    "database.py": "/usr/local/sbin/PRODUCTO-database",
    "Caddyfile": "/etc/caddy/Caddyfile",
    "nftables.conf": "/etc/nftables.conf",
    "20auto-upgrades": "/etc/apt/apt.conf.d/20auto-upgrades",
    "52automatic-reboot": "/etc/apt/apt.conf.d/52automatic-reboot",
    "journald.conf": "/etc/systemd/journald.conf.d/00-PRODUCTO.conf",
    "resolved.conf": "/etc/systemd/resolved.conf.d/00-PRODUCTO.conf",
    "postgresql.conf": "/etc/postgresql/17/main/conf.d/PRODUCTO.conf",
}
# The files that run, the file that holds the keys of the receivers, and the one that holds the
# keys that sign the releases.
EXECUTABLES = ("backup-request", "deploy.py", "database.py")
RECEIVERS = "/etc/PRODUCTO/receivers"
# The keys of each account that logs in, which sshd.conf names.
KEYS = Path("/etc/ssh/authorized_keys")
# What sshd reads only when it starts; the keys it reads at each login.
SSHD_CONFIG = Path("/etc/ssh/sshd_config")
SSHD_INCLUDED = Path("/etc/ssh/sshd_config.d")
SIGNERS = "/etc/PRODUCTO/allowed_signers"
# The mark of a machine in development, which database.py asks for.
DEVELOPMENT = "/etc/PRODUCTO/development"
# Where the account that administers logs in as the reader.
HBA = Path("/etc/postgresql/17/main/pg_hba.conf")
IDENT = Path("/etc/postgresql/17/main/pg_ident.conf")
# despliegue.md, «Firewall»: the resolver that answers LLMNR, which an image may not bring.
RESOLVED = Path("/usr/lib/systemd/system/systemd-resolved.service")
# despliegue.md, «Firewall»: the daemon of mDNS that some images bring, and its units.
AVAHI = Path("/usr/lib/systemd/system/avahi-daemon.service")
AVAHI_UNITS = ("avahi-daemon.socket", "avahi-daemon.service")
# The files of coturn and its ports, only with --turn.
TURN = {"turnserver.conf": "/etc/turnserver.conf", "turn.nft": "/etc/nftables.d/turn.nft"}
# Postfix, its port and the program that hands its mail to the app, only with --mail.
MAIL = {
    "main.cf": "/etc/postfix/main.cf",
    "master.cf": "/etc/postfix/master.cf",
    "mail.nft": "/etc/nftables.d/mail.nft",
    "mail": "/usr/local/lib/PRODUCTO/mail",
}
# The certificate of ssl-cert, which Postfix offers with STARTTLS.
SNAKEOIL = Path("/etc/ssl/certs/ssl-cert-snakeoil.pem")
# The tunnel to equipaggio and its uploader, only with --logs.
LOGS = {
    "logs.conf": "/etc/wireguard/logs.conf",
    "journal-upload.conf": "/etc/systemd/journal-upload.conf.d/00-PRODUCTO.conf",
    "journal-upload-retry.conf": f"{UNITS}/systemd-journal-upload.service.d/PRODUCTO.conf",
}
UPLOADER = Path("/usr/lib/systemd/systemd-journal-upload")
# The end of the tunnel, its receiver, the program that applies the [Peer] of the app and the one
# that closes each day of the copy, only with --central.
CENTRAL = {
    "central.conf": "/etc/wireguard/central.conf",
    "central.nft": "/etc/nftables.d/central.nft",
    "journal-remote-socket.conf": f"{UNITS}/systemd-journal-remote.socket.d/PRODUCTO.conf",
    "journal-remote.conf": f"{UNITS}/systemd-journal-remote.service.d/PRODUCTO.conf",
    "central-tmpfiles.conf": "/etc/tmpfiles.d/PRODUCTO-central.conf",
    "central-server.conf": f"{UNITS}/PRODUCTO.service.d/central.conf",
    "central-coturn.conf": f"{UNITS}/coturn.service.d/PRODUCTO.conf",
    "peers": "/usr/local/lib/PRODUCTO/peers",
    "journal-days": "/usr/local/lib/PRODUCTO/journal-days",
}
RECEIVER = Path("/usr/lib/systemd/systemd-journal-remote")
PEERS_UNIT = "PRODUCTO-peers."
DAYS_UNIT = "PRODUCTO-journal-days."
# despliegue.md, «Estadísticas»: the account, the folder of the log and the backup of GoatCounter,
# only with a landing. Its units are PRODUCTO-stats*.
STATS = {
    "stats-sysusers.conf": "/etc/sysusers.d/PRODUCTO-stats.conf",
    "stats-tmpfiles.conf": "/etc/tmpfiles.d/PRODUCTO-stats.conf",
    "stats-backup.conf": f"{UNITS}/PRODUCTO-backup.service.d/stats.conf",
}
STATS_UNIT = "PRODUCTO-stats"
GOATCOUNTER = Path("/usr/local/bin/goatcounter")
# What the panel keeps the first time: 25 months, and only the referrer and the browser, which
# carry no address of the visitor (the flags of collect in settings.go of GoatCounter). Its
# dashboard is public, since Caddy lets only a superadmin reach it; its settings ask the password.
STATS_SETTINGS = '{"data_retention": 760, "collect": 6, "public": "public"}'
# nat.md, «Caddy»: the PROXY header of the proxy of the provider, only with --proxy.
PROXY = Path("/etc/caddy/nat/proxy.caddy")
# The certificates of ca-certificates, which deploy.py checks GitHub against.
CERTIFICATES = Path("/etc/ssl/certs/ca-certificates.crt")
# The piece the app may not have that takes more than its files: the landing brings GoatCounter.
OPTIONAL = ("landing",)
# despliegue.md, «Caddy»: the site of the domain and of each piece, which deploy.py takes with what
# the active version declares.
SITES = "/usr/local/share/PRODUCTO/sites"
# despliegue.md, «Versiones»: what the active version declares.
CURRENT = "/srv/PRODUCTO/current"
DECLARED = "release.json"
# despliegue.md, «Procesos»: deploy.py enables it if the version has the task.
SWEEP = "PRODUCTO-sweep.timer"


def sshd_files() -> dict[Path, bytes]:
    """Return what sshd reads when it starts, by file."""
    included = sorted(SSHD_INCLUDED.iterdir()) if SSHD_INCLUDED.is_dir() else []
    return {path: path.read_bytes() for path in (SSHD_CONFIG, *included) if path.is_file()}


def write(source: Path, target: Path, values: dict[str, str]) -> None:
    """Write source into target with the values of the app."""
    text = source.read_text(encoding="utf-8")
    for name, value in values.items():
        text = text.replace(name, value)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def parse() -> argparse.Namespace:
    """Read the arguments of the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("app", help="the name of the repository")
    parser.add_argument("domain", help="the domain of the landing")
    parser.add_argument("memory", help="the maxmemory of its Valkey, like 256mb")
    parser.add_argument("--without", action="append", default=[], choices=OPTIONAL)
    parser.add_argument("--extension", action="append", default=[], help="like postgis")
    parser.add_argument("--admin", help="the account that administers the machine")
    parser.add_argument("--key", action="append", default=[], help="a public key of --admin")
    parser.add_argument(
        "--signer", action="append", default=[], help="a public key that signs the releases"
    )
    parser.add_argument("--owner", required=True, help="the owner of the repository on GitHub")
    parser.add_argument(
        "--private", action="store_true", help="the repository is private, and needs a token"
    )
    parser.add_argument("--turn", action="store_true", help="the app relays calls with coturn")
    parser.add_argument(
        "--turn-ip",
        type=ipaddress.IPv4Address,
        help="the public IPv4 of the machine, when its interface has only a private one",
    )
    parser.add_argument(
        "--mail", type=mail_host, help="the host Postfix answers as and receives for"
    )
    parser.add_argument(
        "--mail-domain",
        action="append",
        default=[],
        type=mail_host,
        help="another domain Postfix receives for, like the domain of the addresses",
    )
    parser.add_argument(
        "--central", action="store_true", help="the machine receives the journal of the others"
    )
    parser.add_argument("--logs", help="the WireGuard endpoint of equipaggio, like host:51820")
    parser.add_argument("--logs-key", help="the WireGuard public key of equipaggio")
    parser.add_argument(
        "--logs-ip", type=ipaddress.IPv4Address, help="the address equipaggio gave the machine"
    )
    # nat.md, «Caddy».
    parser.add_argument(
        "--proxy",
        action="append",
        default=[],
        type=ipaddress.ip_network,
        help="the address the TCP proxy of the provider reaches the machine from, like 10.0.0.57",
    )
    parser.add_argument(
        "--receiver", action="append", default=[], help="the public key of a receiver"
    )
    parser.add_argument(
        "--development", action="store_true", help="database.py may empty the database"
    )
    return parser.parse_args()


def check_app(app: str) -> None:
    """Fail on a name that would make an account systemd does not take, like <app>-receiver."""
    # systemd.exec, User=: at most 31 characters, and <app>-receiver adds 9.
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,21}", app):
        raise SystemExit(
            f"{app} is not a name for the accounts of the app: up to 22 ASCII letters, digits,"
            " _ and -, starting with a letter or _."
        )


def find_admin(arguments: argparse.Namespace) -> str:
    """Return the account that administers the machine, the way in once root cannot."""
    if shutil.which("sudo") is None:
        raise SystemExit("sudo is not installed, and root will not log in.")
    if arguments.admin is not None:
        if not arguments.key:
            raise SystemExit("--admin needs its keys in --key.")
        user = arguments.admin
    else:
        if arguments.key:
            raise SystemExit("--key needs the account in --admin.")
        user = os.environ.get("SUDO_USER")
        if user is None or user == "root":
            raise SystemExit(
                "Run install.py as root with --admin and --key, or with sudo from it."
            )
    app = arguments.app
    # despliegue.md, «SSH»: sysusers keeps an account that exists, and the app would run in sudo.
    if user in (app, f"{app}_owner", f"{app}-receiver"):
        raise SystemExit(f"{user} is an account of the app, not the one that administers.")
    return user


def check_keys(keys: list[str]) -> None:
    """Fail on a key that ssh-keygen cannot read, or on a weak one."""
    for key in keys:
        found = subprocess.run(
            ["ssh-keygen", "-l", "-f", "-"], input=key, capture_output=True, text=True, check=True
        )
        # NIST IR 7966, 5.1.2: Ed25519, ECDSA or RSA of 2048 bits or more, as in NIST SP 800-131A.
        fields = found.stdout.split()
        bits, kind = fields[0], fields[-1].strip("()")
        if not (kind.startswith(("ED25519", "ECDSA")) or (kind == "RSA" and int(bits) >= 2048)):
            raise SystemExit(f"A {bits} bit {kind} key is weak: use Ed25519, ECDSA or RSA of 2048.")


def create_admin(name: str, keys: list[str]) -> None:
    """Create the account in sudo with the password it asks for, and add the keys it lacks."""
    try:
        pwd.getpwnam(name)
    except KeyError:
        # despliegue.md, «SSH»: a key kept off your computer lets you in when that computer is
        # lost.
        if len(keys) < 2:
            raise SystemExit("A new account needs two keys: yours and one kept elsewhere.")
        password = getpass.getpass(f"Password of {name}: ")
        if not password or password != getpass.getpass("Again: "):
            raise SystemExit("The passwords are empty or do not match.")
        subprocess.run(
            ["useradd", "--create-home", "--shell", "/bin/bash", "--groups", "sudo", name],
            check=True,
        )
        subprocess.run(["chpasswd"], input=f"{name}:{password}", text=True, check=True)
    # NIST IR 7966, 5.1.2: a file of root, which the account cannot change to add a key.
    target = KEYS / name
    KEYS.mkdir(mode=0o755, exist_ok=True)
    present = target.read_text(encoding="utf-8").splitlines() if target.is_file() else []
    lines = present + [key for key in keys if key not in present]
    if not any(line.strip() for line in lines):
        raise SystemExit(f"{target} has no key, and ssh will only take keys: pass --key.")
    target.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
    target.chmod(0o644)


def add_signers(app: str, keys: list[str]) -> None:
    """Add the keys that sign the releases, for the namespace deploy.py checks."""
    target = Path(SIGNERS.replace("PRODUCTO", app))
    present = target.read_text(encoding="utf-8").splitlines() if target.is_file() else []
    # despliegue.md, «Versiones»: a key kept off your computer lets you deploy when that computer
    # is lost.
    if not any(line.strip() for line in present) and len(keys) < 2:
        raise SystemExit("A new machine needs two --signer: yours and one kept elsewhere.")
    lines = [f'deploy namespaces="deploy" {key}' for key in keys]
    lines = present + [line for line in lines if line not in present]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")


def add_receivers(app: str, keys: list[str]) -> None:
    """Add the keys of the receivers, which only ask for the backup."""
    # despliegue.md, «Respaldos»: a file of root, there also with no receiver.
    target = Path(RECEIVERS.replace("PRODUCTO", app))
    present = target.read_text(encoding="utf-8").splitlines() if target.is_file() else []
    lines = present + [key for key in dict.fromkeys(keys) if key not in present]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")


def allow_reader(app: str, admin: str) -> None:
    """Let the account that administers log in as the reader, by peer."""
    rule = f"local {app} {app}_read peer map={app}_read"
    lines = HBA.read_text(encoding="utf-8").splitlines()
    # PostgreSQL takes the first line that matches, and the one of Debian for every local user
    # has no map.
    if rule not in lines:
        HBA.write_text("".join(f"{line}\n" for line in [rule, *lines]), encoding="utf-8")
    entry = f"{app}_read {admin} {app}_read"
    lines = IDENT.read_text(encoding="utf-8").splitlines()
    if entry not in lines:
        IDENT.write_text("".join(f"{line}\n" for line in [*lines, entry]), encoding="utf-8")


def encrypt(folder: str, name: str, value: str) -> None:
    """Write value as the credential app_<name> of folder, encrypted."""
    target = CREDENTIALS / folder / name
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["systemd-creds", "encrypt", f"--name=app_{name}", "-", str(target)],
        input=value,
        text=True,
        check=True,
    )


def mail_host(name: str) -> str:
    """Return name if it is a host name: Postfix answers as it."""
    if not re.fullmatch(r"([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}", name):
        raise argparse.ArgumentTypeError(f"{name} is not a host name in lowercase")
    return name


def mail_secret(app: str) -> str:
    """Return the secret the app takes the mail with, new the first time: the app keeps it."""
    program = Path(MAIL["mail"].replace("PRODUCTO", app))
    if program.is_file():
        for line in program.read_text(encoding="utf-8").splitlines():
            if line.startswith('SECRET = "'):
                return line.removeprefix('SECRET = "').removesuffix('"')
    return secrets.token_urlsafe(32)


def turn_secret() -> str:
    """Return the secret of coturn, new the first time: a credential handed out keeps working."""
    for line in Path(TURN["turnserver.conf"]).read_text(encoding="utf-8").splitlines():
        if line.startswith("static-auth-secret="):
            return line.removeprefix("static-auth-secret=")
    return secrets.token_urlsafe(32)


def check_logs(arguments: argparse.Namespace) -> None:
    """Fail on --logs without its tools or its two other flags, or on those flags without it.

    Fail without --logs on a machine that sends: equipaggio knows the key of its tunnel.
    """
    given = (arguments.logs_key is not None, arguments.logs_ip is not None)
    if arguments.logs is None:
        if any(given):
            raise SystemExit("--logs-key and --logs-ip need --logs.")
        if Path(LOGS["logs.conf"]).exists():
            raise SystemExit(
                f"This machine sends its journal to equipaggio, so it needs --logs. To stop, "
                f"disable wg-quick@logs and systemd-journal-upload, and delete {LOGS['logs.conf']}."
            )
        return
    if not all(given):
        raise SystemExit("--logs needs --logs-key and --logs-ip.")
    if shutil.which("wg-quick") is None or not UPLOADER.is_file():
        raise SystemExit(
            "wireguard-tools or systemd-journal-remote is not installed, and --logs needs them."
        )


def check_central(arguments: argparse.Namespace) -> None:
    """Fail on --central without its tools or with --logs.

    Fail without --central on a machine that receives: each machine knows the key of its end.
    """
    if not arguments.central:
        if Path(CENTRAL["central.conf"]).exists():
            raise SystemExit(
                "This machine receives the journal of the others, so it needs --central: each one"
                f" knows the key in {CENTRAL['central.conf']}."
            )
        return
    if arguments.logs is not None:
        raise SystemExit("--central receives the journal, and the machine sends none with --logs.")
    if shutil.which("wg-quick") is None or not RECEIVER.is_file():
        raise SystemExit(
            "wireguard-tools or systemd-journal-remote is not installed, and --central needs them."
        )


def goatcounter(app: str, *arguments: str) -> None:
    """Run goatcounter db with arguments on the database of the statistics, as its account."""
    database = f"postgresql+host=/run/postgresql dbname={app}_stats sslmode=disable"
    command = ["runuser", "-u", f"{app}_stats", "--", str(GOATCOUNTER), "db", *arguments]
    subprocess.run([*command, "-db", database], stdout=subprocess.DEVNULL, cwd="/", check=True)


def install_stats(app: str, domain: str, admin: str) -> None:
    """Create the database, the site and the panel of the statistics, and the key of the import."""
    database = f"{app}_stats"
    psql(
        f"SELECT 'CREATE ROLE {database} LOGIN' WHERE NOT EXISTS "
        f"(SELECT FROM pg_roles WHERE rolname = '{database}') \\gexec\n"
        f"SELECT 'CREATE DATABASE {database} OWNER {database} TEMPLATE template0 "
        "ENCODING ''UTF8'' LOCALE ''C.UTF-8''' "
        f"WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '{database}') \\gexec\n"
    )
    # -createdb creates the tables in a database that has none.
    goatcounter(app, "migrate", "all", "-createdb")
    # despliegue.md, «Estadísticas»: the panel holds the settings after the first time.
    if psql("SELECT count(*) FROM sites;", database).strip() == "0":
        email, password = f"{admin}@{domain}", secrets.token_urlsafe(18)
        # With =: a password that starts with - would be read as a flag.
        user = [f"-user.email={email}", f"-user.password={password}"]
        goatcounter(app, "create", "site", f"-vhost={domain}", *user)
        psql(f"UPDATE sites SET settings = settings || '{STATS_SETTINGS}'::jsonb;", database)
        print(f"The panel of the statistics: {email}, with the password {password}")
    # A new key on each run: a database that a backup brought back has the key of another one.
    psql("DELETE FROM api_tokens WHERE name = 'import';", database)
    user = psql("SELECT min(user_id) FROM users;", database).strip()
    goatcounter(app, "create", "apitoken", "-user", user, "-perm", "count", "-name", "import")
    token = psql("SELECT token FROM api_tokens WHERE name = 'import';", database).strip()
    target = CREDENTIALS / f"{app}-stats" / "api_key"
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["systemd-creds", "encrypt", "--name=api_key", "-", str(target)],
        input=token,
        text=True,
        check=True,
    )


def wait_stats(unit: str) -> None:
    """Wait until GoatCounter answers on its port, for 30 seconds."""
    for _ in range(30):
        try:
            socket.create_connection(("127.0.0.1", 8002), 1).close()
            return
        except OSError:
            time.sleep(1)
    raise SystemExit(f"GoatCounter does not answer on 127.0.0.1:8002: see journalctl -u {unit}.")


def remove_stats(app: str) -> None:
    """Stop and delete the units of the statistics of a machine without a landing.

    Their database, their account and their log stay, until uninstall.py app.
    """
    prefix = STATS_UNIT.replace("PRODUCTO", app)
    units = sorted(UNITS.glob(f"{prefix}*.service"))
    if units:
        names = [unit.name for unit in units]
        subprocess.run(["systemctl", "disable", "--now", *names], check=True)
    for unit in units:
        unit.unlink()
    Path(STATS["stats-backup.conf"].replace("PRODUCTO", app)).unlink(missing_ok=True)
    shutil.rmtree(CREDENTIALS / f"{prefix}", ignore_errors=True)


def write_proxy(proxies: list[ipaddress.IPv4Network | ipaddress.IPv6Network]) -> None:
    """Write the PROXY header of Caddy for the proxies, or delete it without them."""
    # nat.md, «Caddy»: without --proxy, nobody puts a header in front, and Caddy reads none.
    if not proxies:
        PROXY.unlink(missing_ok=True)
        return
    write(HERE / "proxy.caddy", PROXY, {"ORIGENES": " ".join(str(proxy) for proxy in proxies)})


def central_key() -> str:
    """Return the private key of the end of the tunnel, new the first time: machines know it."""
    config = Path(CENTRAL["central.conf"])
    if config.is_file():
        for line in config.read_text(encoding="utf-8").splitlines():
            if line.startswith("PrivateKey = "):
                return line.removeprefix("PrivateKey = ")
    key = subprocess.run(["wg", "genkey"], capture_output=True, text=True, check=True)
    return key.stdout.strip()


def logs_key() -> str:
    """Return the private key of the tunnel, new the first time: equipaggio knows its pair."""
    config = Path(LOGS["logs.conf"])
    if config.is_file():
        for line in config.read_text(encoding="utf-8").splitlines():
            if line.startswith("PrivateKey = "):
                return line.removeprefix("PrivateKey = ")
    key = subprocess.run(["wg", "genkey"], capture_output=True, text=True, check=True)
    return key.stdout.strip()


def private_ip() -> str:
    """Return the IPv4 the machine goes out to the internet with, behind the NAT of --turn-ip."""
    # Any address of the internet takes the default route, and route get sends nothing.
    route = subprocess.run(
        ["ip", "-json", "-4", "route", "get", "192.0.2.1"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(route.stdout)[0]["prefsrc"]


def check_swap() -> None:
    """Fail if the machine has less swap than memory, as Valkey setup tips asks."""
    meminfo = dict(
        line.split(":", 1)
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines()
    )
    memory = int(meminfo["MemTotal"].split()[0])
    swap = int(meminfo["SwapTotal"].split()[0])
    if swap < memory:
        raise SystemExit(f"The machine has {swap} kB of swap and {memory} kB of memory.")


def check_caddy() -> None:
    """Fail unless Caddy is of the series of caddy.pref, the one packages.py installs."""
    # despliegue.md, «Máquina»: a machine that did not run this packages.py keeps another Caddy,
    # and says nothing.
    preferences = (HERE / "caddy.pref").read_text(encoding="utf-8")
    series = re.search(r"^Pin: version (.+)\*$", preferences, re.M).group(1)
    query = ["dpkg-query", "-W", "-f", "${Version}", "caddy"]
    version = subprocess.run(query, capture_output=True, text=True, check=False).stdout
    if not version.startswith(series):
        found = version or "not installed"
        raise SystemExit(f"Caddy is {found}, not of the series {series}*: run packages.py.")


def main() -> None:
    """Write the files of the app, and enable its services."""
    # Each service reads its files as its own account, whatever the umask of whoever deploys.
    os.umask(0o022)
    arguments = parse()
    check_app(arguments.app)
    # despliegue.md, «Versiones»: deploy.py applies it again at the end.
    current = Path(CURRENT.replace("PRODUCTO", arguments.app))
    if current.exists() and not (current / DECLARED).is_file():
        raise SystemExit(f"The active version has no {DECLARED}: deploy one that has it first.")
    check_swap()
    check_caddy()
    # despliegue.md, «Máquina»: without it, 20auto-upgrades turns on nothing and nothing says so.
    if shutil.which("unattended-upgrade") is None:
        raise SystemExit("unattended-upgrades is not installed, and Debian would not update.")
    if not CERTIFICATES.is_file():
        raise SystemExit("ca-certificates is not installed, and deploy.py would not reach GitHub.")
    # despliegue.md, «Máquina»: the credentials of TURN, the sessions and the journal go by the
    # clock.
    timesyncd = ["systemctl", "is-enabled", "--quiet", "systemd-timesyncd.service"]
    if subprocess.run(timesyncd, check=False).returncode != 0:
        raise SystemExit("systemd-timesyncd is not enabled, and the clock would drift.")
    if arguments.turn and shutil.which("turnserver") is None:
        raise SystemExit("coturn is not installed, and --turn needs it.")
    if arguments.turn_ip is not None and not arguments.turn:
        raise SystemExit("--turn-ip needs --turn.")
    if arguments.mail and (shutil.which("postfix") is None or not SNAKEOIL.is_file()):
        raise SystemExit("postfix or ssl-cert is not installed, and --mail needs them.")
    if arguments.mail_domain and not arguments.mail:
        raise SystemExit("--mail-domain needs --mail.")
    stats = "landing" not in arguments.without
    if stats and not GOATCOUNTER.is_file():
        raise SystemExit("GoatCounter is not installed, and the landing needs it: goatcounter.py.")
    check_logs(arguments)
    check_central(arguments)
    admin = find_admin(arguments)
    check_keys(arguments.key + arguments.signer + arguments.receiver)
    create_admin(admin, arguments.key)
    app = arguments.app
    add_signers(app, arguments.signer)
    values = {
        "PRODUCTO": app,
        "DOMINIO": arguments.domain,
        "MEMORIA": arguments.memory,
        "SECRETO": turn_secret() if arguments.turn else "",
        "CORREO": arguments.mail or "",
        "DESTINOS": ", ".join([arguments.mail, *arguments.mail_domain]) if arguments.mail else "",
        "CLAVE": mail_secret(app) if arguments.mail else "",
        "LLAVE": logs_key() if arguments.logs else "",
        "TUNEL": str(arguments.logs_ip),
        "CENTRAL": arguments.logs_key or "",
        "EXTREMO": arguments.logs or "",
        "PRIVADA": central_key() if arguments.central else "",
        # despliegue.md, «Versiones»: what deploy.py reads of the machine.
        "DUENO": arguments.owner,
        "PRIVADO": str(arguments.private),
        "PORTADA": str(stats),
    }
    journal = Path(TARGETS["journald.conf"].replace("PRODUCTO", app))
    journal_before = journal.read_bytes() if journal.is_file() else None
    sshd_before = sshd_files()
    for name, target in TARGETS.items():
        path = Path(target.replace("PRODUCTO", app))
        write(HERE / name, path, values)
        if name in EXECUTABLES:
            path.chmod(0o755)
    write_proxy(arguments.proxy)
    # despliegue.md, «Coturn»: coturn relays only for an app with calls, and its secret is not for
    # everyone.
    if arguments.turn:
        for name, target in TURN.items():
            write(HERE / name, Path(target), values)
        # despliegue.md, «Coturn»: behind a NAT, coturn hands out its public address, not the
        # private one.
        if arguments.turn_ip is not None:
            with Path(TURN["turnserver.conf"]).open("a", encoding="utf-8") as config:
                config.write(f"external-ip={arguments.turn_ip}/{private_ip()}\n")
        shutil.chown(TURN["turnserver.conf"], "root", "turnserver")
        Path(TURN["turnserver.conf"]).chmod(0o640)
        encrypt(app, "turn_secret", values["SECRETO"])
    else:
        Path(TURN["turn.nft"]).unlink(missing_ok=True)
    # despliegue.md, «Registros»: the journal goes to equipaggio only from a machine whose key it
    # knows.
    if arguments.logs:
        for name, target in LOGS.items():
            write(HERE / name, Path(target.replace("PRODUCTO", app)), values)
        Path(LOGS["logs.conf"]).chmod(0o600)
    add_receivers(app, arguments.receiver)
    development = Path(DEVELOPMENT.replace("PRODUCTO", app))
    if arguments.development:
        development.touch()
    else:
        development.unlink(missing_ok=True)
    skipped = tuple(f"PRODUCTO-{name}." for name in arguments.without)
    if not arguments.central:
        skipped += (PEERS_UNIT, DAYS_UNIT)
    if not stats:
        skipped += (STATS_UNIT,)
        remove_stats(app)
    sites = Path(SITES.replace("PRODUCTO", app))
    if sites.is_dir():
        shutil.rmtree(sites)
    triggers = []
    for source in sorted(HERE.glob("PRODUCTO*")):
        if source.name.startswith(skipped):
            continue
        folder = sites if source.suffix == ".caddy" else UNITS
        target = folder / source.name.replace("PRODUCTO", app)
        write(source, target, values)
        # deploy.py enables the instances of a template, and the sweep.
        started = target.suffix in (".timer", ".path") and source.name != SWEEP
        if started and "@." not in target.name:
            triggers.append(target.name)
    if stats:
        for name, target in STATS.items():
            write(HERE / name, Path(target.replace("PRODUCTO", app)), values)
    subprocess.run(["systemd-sysusers"], check=True)
    # Postfix hands the mail for the machine to the app, and its program holds the secret.
    if arguments.mail:
        for name, target in MAIL.items():
            write(HERE / name, Path(target.replace("PRODUCTO", app)), values)
        program = Path(MAIL["mail"].replace("PRODUCTO", app))
        shutil.chown(program, "root", app)
        program.chmod(0o750)
        encrypt(app, "mail_secret", values["CLAVE"])
    else:
        Path(MAIL["mail.nft"]).unlink(missing_ok=True)
        Path(MAIL["mail"].replace("PRODUCTO", app)).unlink(missing_ok=True)
    # The end of the tunnel of the machines that send, and the [Peer] the app writes for them.
    if arguments.central:
        for name, target in CENTRAL.items():
            write(HERE / name, Path(target.replace("PRODUCTO", app)), values)
        Path(CENTRAL["central.conf"]).chmod(0o600)
        Path(CENTRAL["peers"].replace("PRODUCTO", app)).chmod(0o755)
        Path(CENTRAL["journal-days"].replace("PRODUCTO", app)).chmod(0o755)
        subprocess.run(
            ["systemd-tmpfiles", "--create", f"/etc/tmpfiles.d/{app}-central.conf"], check=True
        )
    else:
        for name, target in CENTRAL.items():
            Path(target.replace("PRODUCTO", app)).unlink(missing_ok=True)
        for suffix in ("service", "path"):
            (UNITS / f"{PEERS_UNIT.replace('PRODUCTO', app)}{suffix}").unlink(missing_ok=True)
        for suffix in ("service", "timer"):
            (UNITS / f"{DAYS_UNIT.replace('PRODUCTO', app)}{suffix}").unlink(missing_ok=True)
    subprocess.run(["systemd-tmpfiles", "--create", f"/etc/tmpfiles.d/{app}.conf"], check=True)
    if stats:
        tmpfiles = STATS["stats-tmpfiles.conf"].replace("PRODUCTO", app)
        subprocess.run(["systemd-tmpfiles", "--create", tmpfiles], check=True)
    subprocess.run(["sysctl", "--system"], check=True)
    # despliegue.md, «Firewall»: what comes in is denied unless the ruleset lists it.
    subprocess.run(["systemctl", "enable", "nftables.service"], check=True)
    subprocess.run(["systemctl", "reload-or-restart", "nftables.service"], check=True)
    # despliegue.md, «Firewall»: no LLMNR nor mDNS. systemd-resolved reads resolved.conf when it
    # starts, and only if it runs; avahi-daemon, which some images bring, answers mDNS too.
    # try-restart fails on a unit that is not installed.
    if RESOLVED.exists():
        subprocess.run(["systemctl", "try-restart", "systemd-resolved.service"], check=True)
    if AVAHI.exists():
        subprocess.run(["systemctl", "disable", "--now", *AVAHI_UNITS], check=True)
    # despliegue.md, «PostgreSQL»: each role logs in by peer, from the account of its name.
    create_database(app, arguments.extension)
    allow_reader(app, admin)
    for folder, role in ((app, app), (f"{app}-migrate", f"{app}_owner")):
        encrypt(folder, "database_url", f"postgresql+asyncpg://{role}@/{app}?host=/run/postgresql")
    encrypt(app, "valkey_url", f"unix:///run/valkey-{app}/valkey-server.sock")
    subprocess.run(["systemctl", "daemon-reload"], check=True)
    # journald reads its configuration only when it starts, and systemd refuses a sixth start in
    # ten seconds: it restarts only when its file changed, not on each reinstall.
    if journal.read_bytes() != journal_before:
        subprocess.run(["systemctl", "restart", "systemd-journald.service"], check=True)
    subprocess.run(["systemctl", "reload", "postgresql@17-main.service"], check=True)
    # despliegue.md, «Valkey»: the app has its own instance, apart from the one of the package.
    subprocess.run(["systemctl", "disable", "--now", "valkey-server.service"], check=True)
    subprocess.run(["systemctl", "enable", "--now", f"valkey-server@{app}.service"], check=True)
    # deploy.py starts the server once there is a current version.
    subprocess.run(["systemctl", "enable", f"{app}.service"], check=True)
    subprocess.run(["systemctl", "enable", "--now", *triggers], check=True)
    # despliegue.md, «Versiones»: the instances and the sites of the active version.
    subprocess.run([TARGETS["deploy.py"].replace("PRODUCTO", app), "--apply"], check=True)
    # A Caddy that a broken site left stopped starts with the sites of this run.
    subprocess.run(["systemctl", "reload-or-restart", "caddy.service"], check=True)
    # despliegue.md, «Estadísticas»: after Caddy, which opens the log the import follows. They
    # restart with the key of this run, and with the binary goatcounter.py left.
    if stats:
        install_stats(app, arguments.domain, admin)
        server, reader = f"{app}-stats.service", f"{app}-stats-import.service"
        subprocess.run(["systemctl", "enable", server, reader], check=True)
        subprocess.run(["systemctl", "restart", server], check=True)
        # The import follows the log from its end: started before GoatCounter answers, it ends and
        # starts again, and what Caddy writes meanwhile is not counted.
        wait_stats(server)
        subprocess.run(["systemctl", "restart", reader], check=True)
    if arguments.turn:
        subprocess.run(["systemctl", "enable", "coturn.service"], check=True)
        subprocess.run(["systemctl", "restart", "coturn.service"], check=True)
    if arguments.mail:
        subprocess.run(["systemctl", "enable", "postfix.service"], check=True)
        subprocess.run(["systemctl", "restart", "postfix.service"], check=True)
    if arguments.central:
        peers = f"{PEERS_UNIT.replace('PRODUCTO', app)}service"
        subprocess.run(["systemctl", "enable", "systemd-journal-remote.socket", peers], check=True)
        subprocess.run(["systemctl", "restart", "systemd-journal-remote.socket"], check=True)
        subprocess.run(["systemctl", "enable", "wg-quick@central.service"], check=True)
        subprocess.run(["systemctl", "restart", "wg-quick@central.service"], check=True)
        public = subprocess.run(
            ["wg", "pubkey"], input=values["PRIVADA"], capture_output=True, text=True, check=True
        )
        print(f"The key of the central log, for --logs-key: {public.stdout.strip()}")
    if arguments.logs:
        for unit in ("wg-quick@logs.service", "systemd-journal-upload.service"):
            subprocess.run(["systemctl", "enable", unit], check=True)
            subprocess.run(["systemctl", "restart", unit], check=True)
        public = subprocess.run(
            ["wg", "pubkey"], input=values["LLAVE"], capture_output=True, text=True, check=True
        )
        print(f"The key of this machine, for equipaggio: {public.stdout.strip()}")
    subprocess.run(["sshd", "-t"], check=True)
    # A reload fails where ssh.socket hands the port to sshd: on SIGHUP sshd runs itself again and
    # cannot bind the port systemd holds. Seen on 2026-11-30 on a Debian 13.8 of a provider. A
    # restart keeps the open sessions. Like journald, it restarts only when what it reads changed
    # or it is not running: systemd refuses a sixth start in ten seconds.
    running = subprocess.run(["systemctl", "is-active", "--quiet", "ssh.service"], check=False)
    if sshd_files() != sshd_before or running.returncode != 0:
        subprocess.run(["systemctl", "restart", "ssh.service"], check=True)
    # despliegue.md, «SSH»: the console of the provider takes the account that administers, not
    # root.
    subprocess.run(["passwd", "--lock", "root"], check=True)


if __name__ == "__main__":
    main()
