#!/usr/bin/python3
r"""Install a version of the server and the web on this machine.

    sudo PRODUCTO-deploy v1.4.0

A version that releases/ keeps goes live again without installing it,
if its migrations are those of the active one.

Each version brings release.json, with what its code declares: its
tasks, its workers, its pieces, its largest upload and the features of
the browser it uses. It is applied when the version goes live, and the
one of the previous version comes back with it. --apply applies the
one of the active version again, after install.py.

Before that, on the machine that holds the key:

    gh release download v1.4.0 -p "*.sha256"
    ssh-keygen -Y sign -n deploy -f ~/.ssh/id_ed25519 \
        PRODUCTO-v1.4.0.sha256
    gh release upload v1.4.0 PRODUCTO-v1.4.0.sha256.sig

install.py installs it with the data of the app. From canone:
plataformas/despliegue.md, «Versiones».
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, fields
from pathlib import Path

# install.py writes the owner of the repository on GitHub, whether it
# is private, and whether the machine has a landing, with its
# statistics.
APP = "PRODUCTO"
REPO = "DUENO/PRODUCTO"
PRIVATE = "PRIVADO" == "True"
LANDING = "PORTADA" == "True"
# A private repository downloads with a read-only token, which
# credentials.py encrypts.
TOKEN = Path("/etc/credstore.encrypted") / f"{APP}-deploy" / "github_token"
# despliegue.md, «Versiones»: the only unit of the server that install.py installs.
SERVICE = f"{APP}.service"
MIGRATE = "PRODUCTO-migrate@{}.service"
HEALTH_SECONDS = 30
KEEP = 5

ROOT = Path("/srv") / APP
RELEASES = ROOT / "releases"
CURRENT = ROOT / "current"
DOWNLOADS = ROOT / "downloads"
SIGNERS = Path("/etc") / APP / "allowed_signers"
VERSION = re.compile(r"v\d+\.\d+\.\d+")
# despliegue.md, «Procesos»: the server always listens on 8000.
HEALTH = "http://127.0.0.1:8000/api/health"
API = f"https://api.github.com/repos/{REPO}"

# despliegue.md, «Versiones»: what the version declares, at the root of
# the artifact, which scripts/release.py writes in the CI.
DECLARED = "release.json"
UNITS = Path("/etc/systemd/system")
WANTS = UNITS / "multi-user.target.wants"
SITES = Path("/etc/caddy/sites")
# The sites of the pieces, which install.py leaves with the name and the
# domain of the app.
TEMPLATES = Path("/usr/local/share") / APP / "sites"
# despliegue.md, «Procesos»: the units that run one instance for each
# name the version declares.
TASK_UNIT = f"{APP}-task@"
BROWSER_UNIT = f"{APP}-browser@"
WORKER_UNIT = f"{APP}-worker@"
JAVA_UNIT = f"{APP}-java@"
SWEEP = f"{APP}-sweep.timer"
CHROMIUM = Path("/usr/bin/chromium-headless-shell")

# The names a version can declare. The tasks with units of their own
# take no other.
TASK = re.compile(r"[a-z][a-z0-9_]{0,30}")
OWN_UNITS = ("migrate", "mock", "purge", "sweep")
NAME = re.compile(r"[a-z][a-z0-9-]{0,63}")
MOBILE = re.compile(r"mobile(-[a-z]+)?")
# despliegue.md, «Caddy»: the routes that a PWA cannot take.
TAKEN = ("api", "downloads", "panel", "stats", "web")
PIECES = ("landing", "panel", "web")
# transversal.md, «Distribución»: the installers of desktop/, and the
# APK of each app of mobile/, by the name Caddy serves them.
INSTALLER = re.compile(r"desktop-(linux\.bin|windows\.exe|macos\.dmg)|mobile(-[a-z]+)?\.apk")
# despliegue.md, «Caddy»: the megabytes of a multipart request in a
# server that does not declare UPLOAD_MB.
UPLOAD = 10
# despliegue.md, «Caddy»: the standardized features of the W3C registry,
# at commit 2939804, and publickey-credentials-create of Web
# Authentication Level 3. The policy denies the ones the version does
# not declare.
FEATURES = (
    "accelerometer",
    "ambient-light-sensor",
    "attribution-reporting",
    "autoplay",
    "battery",
    "bluetooth",
    "camera",
    "ch-ua",
    "ch-ua-arch",
    "ch-ua-bitness",
    "ch-ua-full-version",
    "ch-ua-full-version-list",
    "ch-ua-high-entropy-values",
    "ch-ua-mobile",
    "ch-ua-model",
    "ch-ua-platform",
    "ch-ua-platform-version",
    "ch-ua-wow64",
    "compute-pressure",
    "cross-origin-isolated",
    "direct-sockets",
    "display-capture",
    "encrypted-media",
    "execution-while-not-rendered",
    "execution-while-out-of-viewport",
    "fullscreen",
    "geolocation",
    "gyroscope",
    "hid",
    "identity-credentials-get",
    "idle-detection",
    "keyboard-map",
    "magnetometer",
    "mediasession",
    "microphone",
    "midi",
    "navigation-override",
    "otp-credentials",
    "payment",
    "picture-in-picture",
    "publickey-credentials-create",
    "publickey-credentials-get",
    "screen-wake-lock",
    "serial",
    "storage-access",
    "sync-xhr",
    "tools",
    "usb",
    "web-share",
    "window-management",
    "xr-spatial-tracking",
)


class DeployError(Exception):
    """A step failed and the deployment stopped."""


class Unhealthy(DeployError):
    """The version did not start, or did not answer 204 in time."""


@dataclass(frozen=True)
class Declared:
    """What a version declares in release.json."""

    tasks: dict[str, str]
    browsers: dict[str, str]
    workers: list[str]
    java: list[str]
    permissions: list[str]
    upload: int
    pwas: dict[str, str]
    installers: list[str]
    pieces: list[str]
    sweep: bool


# What the machine has before its first version.
NOTHING = Declared({}, {}, [], [], [], UPLOAD, {}, [], [], sweep=False)


def run(*command: str, cwd: Path | None = None) -> str:
    """Run a command and return its output; fail on a nonzero exit."""
    return subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True).stdout


def names(field: str, value: object, pattern: re.Pattern[str]) -> list[str]:
    """Return value if it is a list of names of pattern, each once."""
    if not isinstance(value, list) or not all(isinstance(name, str) for name in value):
        raise DeployError(f"{field} of {DECLARED} is not a list of names")
    for name in value:
        if not pattern.fullmatch(name):
            raise DeployError(f"{field} of {DECLARED} cannot have {name!r}")
    if len(set(value)) != len(value):
        raise DeployError(f"{field} of {DECLARED} repeats a name")
    return value


def pairs(field: str, value: object, pattern: re.Pattern[str]) -> dict[str, str]:
    """Return value if it is a dictionary from names to lines of text."""
    if not isinstance(value, dict):
        raise DeployError(f"{field} of {DECLARED} is not a dictionary")
    names(field, list(value), pattern)
    for name, text in value.items():
        # A line break would write another option in a unit or a site.
        if not isinstance(text, str) or not text or not text.isprintable():
            raise DeployError(f"{name} in {field} of {DECLARED} is not a line of text")
    return value


def declared(data: object) -> Declared:
    """Return what release.json declares, or fail on what it cannot."""
    expected = {field.name for field in fields(Declared)}
    if not isinstance(data, dict) or data.keys() != expected:
        raise DeployError(f"{DECLARED} does not have the fields {', '.join(sorted(expected))}")
    result = Declared(
        tasks=pairs("tasks", data["tasks"], TASK),
        browsers=pairs("browsers", data["browsers"], TASK),
        workers=names("workers", data["workers"], TASK),
        java=names("java", data["java"], NAME),
        permissions=names("permissions", data["permissions"], NAME),
        upload=data["upload"],
        pwas=pairs("pwas", data["pwas"], MOBILE),
        installers=names("installers", data["installers"], INSTALLER),
        pieces=names("pieces", data["pieces"], NAME),
        sweep=data["sweep"],
    )
    run_as = [*result.tasks, *result.browsers, *result.workers]
    if len(set(run_as)) != len(run_as):
        raise DeployError(f"a task goes in one of tasks, browsers or workers of {DECLARED}")
    for name in run_as:
        if name in OWN_UNITS:
            raise DeployError(f"{name} has its own unit, and {DECLARED} cannot declare it")
    for name in result.permissions:
        if name not in FEATURES:
            raise DeployError(f"{name} is not a feature of Permissions-Policy")
    for name in result.pieces:
        if name not in PIECES:
            raise DeployError(f"{name} is not one of {', '.join(PIECES)}")
    routes = list(result.pwas.values())
    for route in names("pwas", routes, NAME):
        if route in TAKEN:
            raise DeployError(f"{route} cannot be the route of a PWA")
    if type(result.upload) is not int or result.upload < UPLOAD:
        raise DeployError(f"upload of {DECLARED} is not a whole number from {UPLOAD}")
    if type(result.sweep) is not bool:
        raise DeployError(f"sweep of {DECLARED} is not true or false")
    return result


def read(release: Path) -> Declared:
    """Return what the version in the folder release declares."""
    path = release / DECLARED
    if not path.is_file():
        raise DeployError(f"{release.name} has no {DECLARED}")
    try:
        return declared(json.loads(path.read_text(encoding="utf-8")))
    except json.JSONDecodeError as error:
        raise DeployError(f"{DECLARED} of {release.name} is not JSON: {error}") from error


def supported(version: Declared, release: Path) -> None:
    """Fail if the machine or the artifact lacks what it declares."""
    for calendar in [*version.tasks.values(), *version.browsers.values()]:
        check = ["systemd-analyze", "calendar", "--", calendar]
        if subprocess.run(check, capture_output=True, check=False).returncode != 0:
            raise DeployError(f"{calendar} is not an OnCalendar= that systemd reads")
    if version.browsers and not CHROMIUM.is_file():
        raise DeployError(
            f"{', '.join(version.browsers)} needs chromium-headless-shell, which is not installed: "
            "run packages.py with --browser"
        )
    if version.java and shutil.which("java") is None:
        raise DeployError(
            f"{', '.join(version.java)} needs openjdk-21-jre-headless, which is not installed: "
            "run packages.py with --java"
        )
    if LANDING and "landing" not in version.pieces:
        raise DeployError("the version has no landing: run install.py with --without landing")
    if not LANDING and "landing" in version.pieces:
        raise DeployError("the version has a landing: run install.py without --without landing")
    for piece in [*version.pieces, *version.pwas, *version.java]:
        if not (release / piece).is_dir():
            raise DeployError(f"the artifact does not have {piece}/, which {DECLARED} declares")


def downloads_site(installers: list[str]) -> str:
    """Write the path of each app of mobile/, without its file name.

    mobile-<name> downloads from /downloads/<name>, and the only app
    from /downloads/ as well.
    """
    pieces = [name.removesuffix(".apk") for name in installers if name.endswith(".apk")]
    targets = {piece.removeprefix("mobile-"): piece for piece in pieces if piece != "mobile"}
    if len(pieces) == 1:
        targets[""] = pieces[0]
    lines = ["# despliegue.md, «Caddy»: each app of mobile/, without the name of its file.\n"]
    for name, piece in sorted(targets.items()):
        paths = f"/downloads/{name}" if name else "/downloads /downloads/"
        lines += [f"redir {path} /downloads/{piece}.apk\n" for path in paths.split()]
    return "".join(lines)


def pwa_site(app: str, piece: str, name: str) -> str:
    """Write the piece of the site that serves a PWA at /<name>/.

    flutter.md, «Web»: the URL of the PWA is a route of the app, so the
    piece block answers its 200.html, which release.yml copies from
    index.html, at a path that is not a file. The build of Flutter puts
    no hash in the names of its files: every file goes with no-cache.
    Nothing is indexed, and the log of the landing counts none of it.
    """
    return (
        f"# despliegue.md, «Caddy»: {piece} as a PWA, at /{name}/.\n"
        f"redir /{name} /{name}/\n"
        f"@pwa-{name} path /{name} /{name}/*\n"
        f"log_skip @pwa-{name}\n"
        f"handle_path /{name}/* {{\n"
        f"\timport piece {app} {piece}\n"
        "\theader Cache-Control no-cache\n"
        '\theader X-Robots-Tag "noindex, nofollow"\n'
        "}\n"
    )


def policy(permissions: list[str]) -> str:
    """Return the Permissions-Policy, which denies the other features."""
    return ", ".join(f"{name}=(self)" if name in permissions else f"{name}=()" for name in FEATURES)


def sites(version: Declared) -> dict[Path, str]:
    """Return each site of the app that Caddy serves, with its text."""
    entry = next((piece for piece in ("web", "panel") if piece in version.pieces), "")
    pieces = [piece for piece in ("web", "panel") if piece in version.pieces]
    # install.py: the landing is of the machine, with its statistics.
    if LANDING:
        pieces.append("landing")
    elif entry:
        pieces.append("root")
    values = {
        "PERMISOS": policy(version.permissions),
        "SUBIDA": f"{version.upload}MB",
        "ENTRADA": entry,
    }
    found = {SITES / f"{APP}.caddy": TEMPLATES / f"{APP}.caddy"}
    for piece in pieces:
        found[SITES / APP / f"{APP}-{piece}.caddy"] = TEMPLATES / f"{APP}-{piece}.caddy"
    result = {}
    for path, source in found.items():
        text = source.read_text(encoding="utf-8")
        for name, value in values.items():
            text = text.replace(name, value)
        result[path] = text
    if any(name.endswith(".apk") for name in version.installers):
        result[SITES / APP / f"{APP}-downloads.caddy"] = downloads_site(version.installers)
    for piece, name in version.pwas.items():
        result[SITES / APP / f"{APP}-pwa-{name}.caddy"] = pwa_site(APP, piece, name)
    return result


def owned() -> list[Path]:
    """Return what sites/ has under the name of the app."""
    found = SITES.glob(f"{APP}*")
    return [path for path in found if path.name == APP or path.name[len(APP)] in ".-"]


def write_sites(wanted: dict[Path, str]) -> None:
    """Leave in sites/ only those of wanted under the name of the app."""
    for path in owned():
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
    (SITES / APP).mkdir(parents=True)
    for path, text in wanted.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def serve(version: Declared) -> None:
    """Give Caddy the sites of version, or leave those it had.

    despliegue.md, «Caddy»: what another run left under the name of the
    app goes, since one site that Caddy rejects leaves all of them out.
    """
    files = [file for path in owned() for file in (path.rglob("*") if path.is_dir() else [path])]
    before = {path: path.read_text(encoding="utf-8") for path in files if path.is_file()}
    wanted = sites(version)
    if wanted == before:
        return
    write_sites(wanted)
    try:
        run("systemctl", "reload-or-restart", "caddy.service")
    except subprocess.CalledProcessError:
        write_sites(before)
        raise


def calendars(unit: str, tasks: dict[str, str]) -> list[str]:
    """Write the calendar of each task of unit, and return its timers.

    The timer of a task that is not in tasks goes.
    """
    for folder in sorted(UNITS.glob(f"{unit}*.timer.d")):
        timer = folder.name.removesuffix(".d")
        if timer.removeprefix(unit).removesuffix(".timer") not in tasks:
            run("systemctl", "disable", "--now", timer)
            shutil.rmtree(folder)
    for name, calendar in tasks.items():
        drop_in = UNITS / f"{unit}{name}.timer.d" / "calendar.conf"
        drop_in.parent.mkdir(exist_ok=True)
        drop_in.write_text(f"[Timer]\nOnCalendar={calendar}\n", encoding="utf-8")
    return [f"{unit}{name}.timer" for name in tasks]


def services(version: Declared) -> list[str]:
    """Return the units of its pieces in Java, and of its workers."""
    java = [f"{JAVA_UNIT}{piece}.service" for piece in version.java]
    return java + [f"{WORKER_UNIT}{name}.service" for name in version.workers]


def apply(version: Declared) -> None:
    """Leave the machine with what version declares, and nothing else.

    despliegue.md, «Procesos»: the units are those of install.py, and a
    version only names their instances.
    """
    timers = calendars(TASK_UNIT, version.tasks) + calendars(BROWSER_UNIT, version.browsers)
    enabled = services(version)
    for unit in (JAVA_UNIT, WORKER_UNIT):
        for link in sorted(WANTS.glob(f"{unit}*.service")):
            if link.name not in enabled:
                run("systemctl", "disable", "--now", link.name)
    run("systemctl", "daemon-reload")
    if enabled:
        run("systemctl", "enable", *enabled)
    if version.sweep:
        timers.append(SWEEP)
    else:
        run("systemctl", "disable", "--now", SWEEP)
    if timers:
        run("systemctl", "enable", "--now", *timers)
    serve(version)


def request(url: str, accept: str, token: str | None) -> urllib.request.Request:
    """Build a GitHub request, with the token if there is one."""
    result = urllib.request.Request(url, headers={"Accept": accept})
    if token is not None:
        # Downloads redirect to another host, which must not receive
        # the token.
        result.add_unredirected_header("Authorization", f"Bearer {token}")
    return result


def release_assets(version: str, token: str | None) -> dict[str, str]:
    """Return the API url of each asset of the release, by name."""
    url = f"{API}/releases/tags/{version}"
    with urllib.request.urlopen(request(url, "application/vnd.github+json", token)) as response:
        release = json.load(response)
    return {asset["name"]: asset["url"] for asset in release["assets"]}


def download(url: str, target: Path, token: str | None) -> None:
    """Save the asset at url into target."""
    with urllib.request.urlopen(request(url, "application/octet-stream", token)) as response:
        with target.open("wb") as file:
            shutil.copyfileobj(response, file)


def verify(checksum: Path, signature: Path) -> None:
    """Check that a key of SIGNERS signed the checksum."""
    found = run("ssh-keygen", "-Y", "find-principals", "-f", str(SIGNERS), "-s", str(signature))
    command = ["ssh-keygen", "-Y", "verify", "-f", str(SIGNERS), "-n", "deploy"]
    command += ["-I", found.split()[0], "-s", str(signature)]
    with checksum.open("rb") as data:
        subprocess.run(command, stdin=data, check=True, capture_output=True, text=True)


def checked(name: str, path: Path, sums: dict[str, str]) -> None:
    """Fail unless the signed checksums give path as name."""
    # The checksums of another version do not name this artifact.
    if name not in sums:
        raise DeployError(f"the signed checksums do not name {name}")
    with path.open("rb") as file:
        actual = hashlib.file_digest(file, "sha256").hexdigest()
    if actual != sums[name]:
        raise DeployError(f"{name} does not match its SHA-256")


def signed_sums(
    version: str, assets: dict[str, str], folder: Path, token: str | None
) -> dict[str, str]:
    """Download the checksums of every file and verify them."""
    checksum = folder / f"{APP}-{version}.sha256"
    signature = folder / f"{APP}-{version}.sha256.sig"
    for path in (checksum, signature):
        download(assets[path.name], path, token)
    verify(checksum, signature)
    lines = checksum.read_text(encoding="utf-8").splitlines()
    return {name: expected for expected, name in map(str.split, lines)}


def fetch(
    version: str, assets: dict[str, str], folder: Path, token: str | None
) -> tuple[Path, dict[str, str]]:
    """Download the artifact and the signed checksums of every file."""
    sums = signed_sums(version, assets, folder, token)
    archive = folder / f"{APP}-{version}.tar.gz"
    download(assets[archive.name], archive, token)
    checked(archive.name, archive, sums)
    return archive, sums


def unpack(archive: Path, target: Path) -> None:
    """Unpack the artifact into target."""
    unpacked = archive.parent / "release"
    with tarfile.open(archive) as tar:
        tar.extractall(unpacked, filter="data")
    unpacked.rename(target)


def install(target: Path) -> None:
    """Create the virtual env of the version in target."""
    # The units cannot write the env, so Python would compile every module again in each process:
    # the bytecode goes now, and the app too, outside of src/, where it is compiled as well.
    run(
        "uv", "sync", "--locked", "--no-dev", "--no-editable", "--compile-bytecode",
        cwd=target / "server",
    )


def stage(
    installers: list[str],
    assets: dict[str, str],
    sums: dict[str, str],
    target: Path,
    token: str | None,
) -> None:
    """Download and check the installers into the release."""
    missing = set(installers) - assets.keys()
    if missing:
        raise DeployError(f"the release {target.name} lacks {', '.join(sorted(missing))}")
    folder = target / "downloads"
    folder.mkdir()
    for name in installers:
        download(assets[name], folder / name, token)
        checked(name, folder / name, sums)


def heads(release: Path) -> str:
    """Return the Alembic heads of a release, read from its scripts."""
    server = release / "server"
    return run(str(server / ".venv/bin/alembic"), "heads", cwd=server)


def point(target: Path) -> None:
    """Switch current to target in one rename."""
    link = ROOT / "current.new"
    link.unlink(missing_ok=True)
    link.symlink_to(target)
    link.replace(CURRENT)


def restart(version: Declared) -> None:
    """Restart the units and wait for the health check."""
    url = HEALTH
    # Before the server, which calls the pieces in Java.
    for unit in [*services(version), SERVICE]:
        # systemd refuses a sixth start in ten seconds, and a version that dies as it starts takes
        # them all: without this, the previous one would not start.
        subprocess.run(["systemctl", "reset-failed", unit], capture_output=True, check=False)
        run("systemctl", "restart", unit)
    problem = "no answer"
    for _ in range(HEALTH_SECONDS):
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                if response.status == 204:
                    return
                problem = f"status {response.status}"
        except OSError as error:
            problem = str(error)
        time.sleep(1)
    raise Unhealthy(f"{url}: {problem}")


def activate(target: Path, version: Declared) -> None:
    """Make target current, with what it declares, and start it."""
    point(target)
    try:
        apply(version)
        restart(version)
    except subprocess.CalledProcessError as error:
        raise Unhealthy(f"{' '.join(error.cmd)} failed: {error.stderr.strip()}") from error


def migrate(version: str, target: Path, previous: Path | None, migrates: bool) -> None:
    """Migrate to version, with the server stopped if it changes."""
    # The previous code must not run on the migrated schema.
    if migrates:
        run("systemctl", "stop", SERVICE, f"{WORKER_UNIT}*.service")
    try:
        run("systemctl", "start", MIGRATE.format(version))
    except subprocess.CalledProcessError:
        # app.tasks migrate runs every migration and the seeders in
        # one transaction: the database did not change.
        shutil.rmtree(target)
        if migrates and previous is not None:
            restart(read(previous))
        raise


def publish(target: Path, installers: list[str]) -> None:
    """Leave in downloads/, which Caddy serves, those of target."""
    DOWNLOADS.mkdir(exist_ok=True)
    staged = target / "downloads"
    for name in installers:
        (staged / name).replace(DOWNLOADS / name)
    staged.rmdir()
    for path in DOWNLOADS.iterdir():
        if INSTALLER.fullmatch(path.name) and path.name not in installers:
            path.unlink()


def prune() -> None:
    """Delete the releases older than the KEEP newest, never current."""
    active = CURRENT.resolve()
    installed = [path for path in RELEASES.iterdir() if VERSION.fullmatch(path.name)]
    installed.sort(key=lambda path: tuple(map(int, path.name[1:].split("."))), reverse=True)
    for path in installed[KEEP:]:
        if path != active:
            shutil.rmtree(path)


def unstage(target: Path) -> None:
    """Delete the installers that stage left in target, if any."""
    staged = target / "downloads"
    if staged.exists():
        shutil.rmtree(staged)


def github_token() -> str | None:
    """Return the token of a private repository, or None."""
    return run("systemd-creds", "decrypt", str(TOKEN), "-").strip() if PRIVATE else None


def back(version: str, target: Path, previous: Path) -> None:
    """Make a kept version current again, with its installers."""
    # The code of target would run on a schema it does not know.
    if heads(target) != heads(previous):
        raise DeployError(f"{version} has other migrations than {previous.name}")
    found, active = read(target), read(previous)
    supported(found, target)
    token = github_token() if found.installers else None
    try:
        assets, sums = {}, {}
        if found.installers:
            assets = release_assets(version, token)
            with tempfile.TemporaryDirectory(dir=RELEASES) as folder:
                sums = signed_sums(version, assets, Path(folder), token)
        stage(found.installers, assets, sums, target, token)
    except BaseException:
        unstage(target)
        raise
    try:
        activate(target, found)
    except Unhealthy as error:
        activate(previous, active)
        unstage(target)
        raise DeployError(f"{error}. current is back on {previous.name}") from error
    publish(target, found.installers)


def deploy(version: str) -> None:
    """Install version and make it current, or say why not."""
    target = RELEASES / version
    previous = CURRENT.resolve() if CURRENT.exists() else None
    if target == previous:
        raise DeployError(f"{version} is already live")
    if target.exists() and previous is not None:
        back(version, target, previous)
        return
    if target.exists():
        raise DeployError(f"{target} exists and nothing is live")
    active = None if previous is None else read(previous)
    token = github_token()
    assets = release_assets(version, token)
    artifact = f"{APP}-{version}"
    missing = {f"{artifact}.tar.gz", f"{artifact}.sha256", f"{artifact}.sha256.sig"} - assets.keys()
    if missing:
        raise DeployError(f"the release {version} lacks {', '.join(sorted(missing))}")
    RELEASES.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=RELEASES) as folder:
            archive, sums = fetch(version, assets, Path(folder), token)
            unpack(archive, target)
        found = read(target)
        supported(found, target)
        install(target)
        stage(found.installers, assets, sums, target, token)
        migrates = previous is None or heads(previous) != heads(target)
    except BaseException:
        if target.exists():
            shutil.rmtree(target)
        raise
    migrate(version, target, previous, migrates)
    try:
        activate(target, found)
    except Unhealthy as error:
        if migrates or previous is None or active is None:
            message = f"{error}. It ran migrations, so current stays on {version}"
            raise DeployError(message) from error
        activate(previous, active)
        # A tag goes in again once what failed is fixed.
        shutil.rmtree(target)
        raise DeployError(f"{error}. current is back on {previous.name}") from error
    publish(target, found.installers)
    prune()


def reapply() -> None:
    """Apply what the active version declares, or nothing without one."""
    if not CURRENT.exists():
        apply(NOTHING)
        return
    found = read(CURRENT.resolve())
    apply(found)
    if services(found):
        run("systemctl", "start", *services(found))


def main() -> None:
    """Parse the version and report how the deployment ended."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version", nargs="?", help="the tag, like v1.4.0")
    parser.add_argument(
        "--apply", action="store_true", help="apply again what the active version declares"
    )
    arguments = parser.parse_args()
    version = arguments.version
    if arguments.apply == (version is not None):
        parser.error("it takes a version, or --apply")
    if version is not None and not VERSION.fullmatch(version):
        sys.exit(f"{version} is not a tag like v1.4.0")
    # Caddy and systemd read what it writes, whatever the umask of whoever deploys.
    os.umask(0o022)
    try:
        if version is None:
            reapply()
        else:
            deploy(version)
    except subprocess.CalledProcessError as error:
        sys.exit(f"{' '.join(error.cmd)} failed:\n{error.stderr}")
    except urllib.error.HTTPError as error:
        sys.exit(f"{error.url}: {error.code} {error.reason}")
    except DeployError as error:
        sys.exit(str(error))
    if version is not None:
        print(f"{version} is live")


if __name__ == "__main__":
    main()
