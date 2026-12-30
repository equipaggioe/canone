#!/bin/sh
# Runs the deploy.py that install.py installs on a Debian 13, with releases served from this machine
# in place of GitHub: the first version migrates and goes live, the live tag does not go in again,
# an unhealthy version goes back to the previous and leaves nothing, a failed migration leaves
# nothing, a checksum signed by a key outside allowed_signers or of another version installs
# nothing, releases/ keeps the five newest, and a kept version goes live again with its installers
# only if its migrations are those of the active one. A private repository deploys only with
# --private and its token, which does not follow the redirect of a download to another host. The
# server reads the credentials of credentials.py, and the daily purge and sweep run on what goes
# live. Each version brings what it declares in the release.json of scripts/release.py: its tasks run
# on their calendar as the server, its workers in rounds, and Caddy takes its pieces, its largest
# upload and its features of the browser. The next version changes them, going back brings them back,
# install.py leaves them as they were, and a version that does not start, or whose sites Caddy
# rejects, leaves those of the previous. A version that declares what deploy.py does not take, or
# what the machine or the artifact lacks, changes nothing. A round of a worker that fails goes to the
# log in one line with its trace-id and does not end it, deploy.py and credentials.py restart the
# worker, and it ends its round and exits when systemd stops it. The database.py that install.py installs empties the database only on a machine set up with
# --development, with the extensions of install.py, and migrate runs the migrations of the active
# version. The account that administers reads as <app>_read, also over a tunnel to the socket, and
# changes nothing. Each deployment runs the seeders after the migrations without duplicating a row,
# a seeder that fails undoes the migrations and leaves the previous version, and the example data
# loads only on a machine in development. database.py restore puts back the database, the files and the
# statistics of a backup, with the migrations of the active version over an older one, and a backup it
# cannot restore, or whose migrations the active version does not know, changes nothing. uv finds every package in UV_CACHE_DIR, filled before the
# machine lost its network.
#
#     sh deploy.sh <canone>
set -eu
canone=$1
work=$(mktemp -d)
api=$work/api
desktop="desktop-linux.bin desktop-windows.exe desktop-macos.dmg mobile-customer.apk"
pids=
cleanup() {
    status=$?
    for pid in $pids; do kill "$pid" 2>/dev/null || true; done
    # The output of the last command that was meant to fail.
    if [ "$status" -ne 0 ] && [ -f "$work/error" ]; then cat "$work/error"; fi
    rm -rf "$work"
    exit "$status"
}
trap cleanup EXIT
step() { printf '\n== %s\n' "$*"; }
fails() { if "$@" > "$work/error" 2>&1; then exit 1; fi; }
current() { basename "$(readlink /srv/demo/current)"; }
# The last migration of the template, which the migrations of the test follow.
head=$(python3 - "$canone/plantilla/server/alembic/versions" <<'HEAD'
import re
import sys
from pathlib import Path

revisions, downs = set(), set()
for path in Path(sys.argv[1]).glob("*.py"):
    text = path.read_text(encoding="utf-8")
    revisions.add(re.search(r"^revision: str = '(\w+)'", text, re.M).group(1))
    down = re.search(r"^down_revision: .*= '(\w+)'", text, re.M)
    if down:
        downs.add(down.group(1))
(last,) = revisions - downs
print(last)
HEAD
)
healthy() { test "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/health)" = 204; }
for name in a b s1 s2 x; do ssh-keygen -q -t ed25519 -N '' -f "$work/$name"; done
key() { cat "$work/$1.pub"; }
# An account that already administers: install.py only adds its keys, and asks no password.
id operador > /dev/null 2>&1 || useradd --create-home --groups sudo operador
# install [<flag>]: install.py with the keys of demo.
install() {
    python3 "$canone/plantilla/infra/install.py" demo demo.example 64mb --admin operador \
        --key "$(key a)" --key "$(key b)" --signer "$(key s1)" --signer "$(key s2)" \
        --owner owner "$@"
}
# setup [<flag>]: install.py, and its deploy.py with GitHub answering from this machine.
setup() {
    install "$@"
    sed 's#https://api.github.com#http://127.0.0.1:9000#' /usr/local/sbin/demo-deploy \
        > "$work/deploy.py"
}
setup
# The fields of Settings besides the database_url and valkey_url of install.py.
python3 "$canone/plantilla/infra/credentials.py" demo <<'EOF'
health_token=test-health-token
min_client_versions={}
refresh_key=3q6Yv1nOQ9i1mXk0jv4XrQ7Wl8l7z3p2c4b5a6d7e8E
domain=demo.example
app_origins=[]
contact=ayuda@demo.example
equipaggio_key=test-equipaggio-key
equipaggio_webhook_key=whpk_AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=
setup_code=test-setup-code
firebase_credentials={}
vapid_key=q83vEjRWeJCrze8SNFZ4kKvN7xI0VniQq83vEjRWeJA
sms_hashes={}
review_codes={}
EOF
deploy() { UV_OFFLINE=1 python3 "$work/deploy.py" "$1"; }

# What demo publishes outside of the web: its variables of GitHub Actions.
variables='{"RELEASE_DESKTOP_LINUX": "true", "RELEASE_DESKTOP_WINDOWS": "true",
    "RELEASE_DESKTOP_MACOS": "true", "RELEASE_MOBILE_CUSTOMER_ANDROID": "true"}'
# release <version> <signing key> [<function that changes the tree>]: what release.yml publishes.
release() {
    tree=$work/tree-$1
    assets=$api/assets/$1
    mkdir -p "$tree/web" "$tree/landing" "$tree/mobile-customer" "$assets"
    tar -C "$canone/plantilla" --exclude=.venv --exclude=__pycache__ --exclude=.pytest_cache \
        --exclude=.ruff_cache -cf - server | tar -C "$tree" -xf -
    sed -i 's/PRODUCTO/demo/' "$tree"/server/alembic/versions/*.py
    echo "$1" > "$tree/web/index.html"
    echo landing > "$tree/landing/index.html"
    if [ $# -ge 3 ]; then "$3" "$tree"; fi
    (cd "$tree" && python3 "$canone/plantilla/scripts/release.py" release.json --variables "$variables")
    tar -czf "$assets/demo-$1.tar.gz" -C "$tree" .
    for name in $desktop; do echo "$name $1" > "$assets/$name"; done
    (cd "$assets" && sha256sum -- *) > "$work/sums"
    mv "$work/sums" "$assets/demo-$1.sha256"
    sign "$1" "$2"
}
sign() {
    rm -f "$api/assets/$1/demo-$1.sha256.sig"
    ssh-keygen -Y sign -q -n deploy -f "$work/$2" "$api/assets/$1/demo-$1.sha256"
    python3 - "$api" "$1" <<'EOF'
import json
import sys
from pathlib import Path

api, version = Path(sys.argv[1]), sys.argv[2]
folder = api / "assets" / version
assets = [
    {"name": path.name, "url": f"http://127.0.0.1:9000/assets/{version}/{path.name}"}
    for path in sorted(folder.iterdir())
]
tags = api / "repos/owner/demo/releases/tags"
tags.mkdir(parents=True, exist_ok=True)
(tags / version).write_text(json.dumps({"assets": assets}), encoding="utf-8")
EOF
}
broken() { echo 'raise RuntimeError("broken")' >> "$1/server/src/app/main.py"; }
# replace <file> <old> <new>: a place that moved fails here, and not later.
replace() {
    python3 - "$@" <<'EOF'
import sys
from pathlib import Path

path, old, new = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
text = path.read_text(encoding="utf-8")
if text.count(old) != 1:
    sys.exit(f"{path} does not have {old!r} once")
path.write_text(text.replace(old, new), encoding="utf-8")
EOF
}
timers='TIMERS: dict[str, str] = {"contact": "hourly", "recover": "minutely"'
# declaring <tree> <calendar>: a task and a worker, which write the account they run as; each round
# of the worker fails. Its largest upload is 20 MB, and the app uses the camera.
declaring() {
    tasks=$1/server/src/app/tasks.py
    replace "$tasks" 'import argparse
' 'import argparse
import getpass
'
    replace "$tasks" 'TASKS: dict[str, Callable[[], Awaitable[None]]] = {
' 'async def tick() -> None:
    """Write the account the task runs as."""
    print(f"tick as {getpass.getuser()}")


async def beat() -> None:
    """Write the account the worker runs as, and fail."""
    print(f"beat as {getpass.getuser()}", flush=True)
    raise RuntimeError("the round fails")


TASKS: dict[str, Callable[[], Awaitable[None]]] = {
    "tick": tick,
    "beat": beat,
'
    replace "$tasks" "$timers" "$timers, \"tick\": \"$2\""
    replace "$tasks" 'WORKERS: dict[str, float] = {' 'WORKERS: dict[str, float] = {"beat": 1'
    echo 'UPLOAD_MB = 20' >> "$1/server/src/app/config.py"
    echo camera > "$1/permissions"
}
ticking() { declaring "$1" minutely; }
hourly() { declaring "$1" hourly; }
whenever() { declaring "$1" whenever; }
unstarted() { declaring "$1" minutely; broken "$1"; }
browsing() { echo 'BROWSER_TIMERS = {"purge_page": "minutely"}' | cat - "$1/server/src/app/tasks.py" > "$1/tasks" && mv "$1/tasks" "$1/server/src/app/tasks.py"; replace "$1/server/src/app/tasks.py" '    "sweep": files.sweep,
' '    "sweep": files.sweep,
    "purge_page": files.sweep,
'; }
landless() { rm -r "$1/landing"; }
larger() { echo 'UPLOAD_MB = 30' >> "$1/server/src/app/config.py"; }
failing() {
    cat > "$1/server/alembic/versions/ffffffffffff_fail.py" <<EOF
"""A migration that fails."""

revision = "ffffffffffff"
down_revision = "$head"
branch_labels = None
depends_on = None


def upgrade() -> None:
    raise RuntimeError("the migration fails")


def downgrade() -> None:
    pass
EOF
}
# seeding <tree>: a seeder and an example that each write one event, once.
seeding() {
    for kind in seeders mock_data; do
        cat > "$1/server/src/app/$kind/events.py" <<EOF2
"""Write the event $kind, once."""

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession


async def seed_event(session: AsyncSession) -> None:
    """Write the event if it is missing."""
    await session.execute(
        sa.text(
            "INSERT INTO event_log (action, level, trace_id) SELECT '$kind', 'info', 't' "
            "WHERE NOT EXISTS (SELECT FROM event_log WHERE action = '$kind')"
        )
    )
EOF2
    done
}
# breaking <tree>: a new migration, and a seeder that fails after it.
breaking() {
    migrating "$1"
    cat > "$1/server/alembic/versions/dddddddddddd_table.py" <<'EOF2'
"""A table, which the failing seeder undoes."""

from alembic import op

revision = "dddddddddddd"
down_revision = "eeeeeeeeeeee"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE TABLE undone (id int)")


def downgrade() -> None:
    op.execute("DROP TABLE undone")
EOF2
    cat > "$1/server/src/app/seeders/broken.py" <<'EOF2'
"""A seeder that fails."""

from sqlalchemy.ext.asyncio import AsyncSession


async def seed_broken(session: AsyncSession) -> None:
    """Fail."""
    raise RuntimeError("the seeder fails")
EOF2
}
migrating() {
    cat > "$1/server/alembic/versions/eeeeeeeeeeee_noop.py" <<EOF
"""A migration that changes nothing."""

revision = "eeeeeeeeeeee"
down_revision = "$head"
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
EOF
}

mkdir -p "$api"
# GitHub: the API on 9000 and its downloads, redirected to another host. With $work/token, the
# repository is private: without a token it answers 404, and with another token, 401.
cat > "$work/github.py" <<'EOF'
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

api, token = Path(sys.argv[1]), Path(sys.argv[2])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *arguments):
        pass

    def send_file(self):
        path = api / self.path.lstrip("/")
        if not path.is_file():
            self.send_error(404)
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Api(Handler):
    def do_GET(self):
        if token.exists():
            given = self.headers.get("Authorization")
            if given is None:
                self.send_error(404)
                return
            if given != f"Bearer {token.read_text(encoding='utf-8')}":
                self.send_error(401)
                return
        if self.path.startswith("/assets/"):
            self.send_response(302)
            self.send_header("Location", f"http://localhost:9001{self.path}")
            self.end_headers()
            return
        self.send_file()


class Downloads(Handler):
    def do_GET(self):
        # The token is for the API, and another host must not receive it.
        if "Authorization" in self.headers:
            self.send_error(403)
            return
        self.send_file()


servers = [
    ThreadingHTTPServer(("127.0.0.1", 9000), Api),
    ThreadingHTTPServer(("127.0.0.1", 9001), Downloads),
]
for server in servers:
    threading.Thread(target=server.serve_forever).start()
EOF
python3 "$work/github.py" "$api" "$work/token" &
pids="$pids $!"
until curl -s -o /dev/null http://127.0.0.1:9000/; do sleep 0.2; done

step "The first version migrates, goes live and publishes its installers"
release v1.0.0 s1
deploy v1.0.0
test "$(current)" = v1.0.0
healthy
# The app and its packages go compiled, outside of src/: the units cannot write the env.
find /srv/demo/current/server/.venv/lib/python3.13/site-packages/app -name '*.pyc' | grep -q .
find /srv/demo/current/server/.venv/lib/python3.13/site-packages/sqlalchemy -name '*.pyc' | grep -q .
test "$(runuser -u postgres -- psql -XAt --dbname=demo -c "SELECT to_regclass('event_log')")" = event_log
test "$(cat /srv/demo/downloads/desktop-linux.bin)" = "desktop-linux.bin v1.0.0"
test "$(cat /srv/demo/downloads/mobile-customer.apk)" = "mobile-customer.apk v1.0.0"

step "The purge and the sweep run every day, and each ends well"
for task in purge sweep; do
    systemctl is-active --quiet "demo-$task.timer"
    systemctl show --property=TimersCalendar --value "demo-$task.timer" | grep -qF 'OnCalendar=*-*-* 00:00:00 ;'
    systemctl start "demo-$task.service"
done

site=/etc/caddy/sites/demo.caddy
# nothing: the machine has no task, worker, upload nor feature of declaring.
nothing() {
    test ! -e /etc/systemd/system/demo-task@tick.timer.d
    test ! -e /etc/systemd/system/timers.target.wants/demo-task@tick.timer
    test "$(systemctl is-active demo-task@tick.timer)" != active
    test ! -e /etc/systemd/system/multi-user.target.wants/demo-worker@beat.service
    test "$(systemctl is-active demo-worker@beat.service)" != active
    grep -qF 'camera=()' "$site"
    grep -qE ' 10MB$' "$site"
    systemctl is-active --quiet demo-task@recover.timer
}
calendar() { systemctl show --property=TimersCalendar --value demo-task@tick.timer; }
declares() {
    systemctl is-active --quiet demo-task@tick.timer
    systemctl is-enabled --quiet demo-worker@beat.service
    systemctl is-active --quiet demo-worker@beat.service
    grep -qF 'camera=(self)' "$site"
    grep -qE ' 20MB$' "$site"
}

step "A version brings its tasks, its workers, its upload and its features, without install.py"
nothing
release v1.0.10 s1 ticking
deploy v1.0.10
healthy
declares
calendar | grep -qF 'OnCalendar=*-*-* *:*:00 ;'
systemctl start demo-task@tick.service
test "$(systemctl show --property=Result --value demo-task@tick.service)" = success
journalctl --unit=demo-task@tick.service --output=cat | grep -qx 'tick as demo'
ls /etc/caddy/sites/demo | tr '\n' ' ' | grep -qx 'demo-downloads.caddy demo-landing.caddy demo-web.caddy '

step "A worker runs its rounds as the server, deploy.py and credentials.py restart it, and it exits when stopped"
beats() { journalctl --unit=demo-worker@beat.service --output=cat | grep -cx 'beat as demo' || true; }
for attempt in $(seq 30); do
    [ "$(beats)" -ge 2 ] && break
    sleep 1
done
test "$(beats)" -ge 2
# One line, with the trace-id and the traceback escaped.
journalctl --unit=demo-worker@beat.service --output=cat |
    grep -qE '^ERROR [a-z_.]+ [0-9a-f]{32} A round of beat failed\\n.*RuntimeError: the round fails$'
systemctl is-active --quiet demo-worker@beat.service
before=$(systemctl show -p InvocationID --value demo-worker@beat.service)
python3 - <<'EOF'
import importlib.machinery
import importlib.util
import sys

loader = importlib.machinery.SourceFileLoader("deploy", "/usr/local/sbin/demo-deploy")
deploy = importlib.util.module_from_spec(importlib.util.spec_from_loader("deploy", loader))
sys.modules["deploy"] = deploy
loader.exec_module(deploy)
deploy.restart(deploy.read(deploy.CURRENT))
EOF
test "$(systemctl show -p InvocationID --value demo-worker@beat.service)" != "$before"
systemctl is-active --quiet demo-worker@beat.service
# It read the credentials when it started: credentials.py restarts it with the server.
before=$(systemctl show -p InvocationID --value demo-worker@beat.service)
echo health_token=test-health-token | python3 "$canone/plantilla/infra/credentials.py" demo
now=$(systemctl show -p InvocationID --value demo-worker@beat.service)
test "$now" != "$before"
systemctl is-active --quiet demo-worker@beat.service
# The worker takes SIGTERM once its rounds start: before, Python is still loading the app, and
# the signal kills it.
for attempt in $(seq 30); do
    journalctl _SYSTEMD_INVOCATION_ID="$now" --output=cat | grep -qx 'beat as demo' && break
    sleep 1
done
systemctl stop demo-worker@beat.service
# A worker that SIGTERM killed would end with CLD_KILLED, 2, and status 15.
test "$(systemctl show -p ExecMainCode --value demo-worker@beat.service)" = 1
test "$(systemctl show -p ExecMainStatus --value demo-worker@beat.service)" = 0

step "install.py leaves what the active version declares, and starts its workers"
setup
declares
healthy

step "The next version changes the calendar, and going back brings back what each version declares"
release v1.0.11 s1 hourly
deploy v1.0.11
declares
calendar | grep -qF 'OnCalendar=*-*-* *:00:00 ;'
deploy v1.0.0
test "$(current)" = v1.0.0
nothing
deploy v1.0.10
declares
calendar | grep -qF 'OnCalendar=*-*-* *:*:00 ;'
deploy v1.0.0
nothing
healthy

step "A version that does not start leaves what the previous declares"
release v1.0.12 s1 unstarted
fails deploy v1.0.12
grep -qF 'current is back on v1.0.0' "$work/error"
test ! -e /srv/demo/releases/v1.0.12
nothing
healthy

step "A version whose sites Caddy rejects goes back too"
release v1.0.13 s1 larger
cat > /etc/caddy/sites/other.caddy <<'EOF'
other.example {
	import surface other
}
EOF
fails deploy v1.0.13
grep -qF 'systemctl reload-or-restart caddy.service failed' "$work/error"
grep -qF 'current is back on v1.0.0' "$work/error"
test ! -e /srv/demo/releases/v1.0.13
nothing
healthy
systemctl is-active --quiet caddy.service
rm /etc/caddy/sites/other.caddy
systemctl reload caddy.service

step "What the machine or the artifact lacks, or systemd does not read, changes nothing"
# refused <version> <function> <message>
refused() {
    release "$1" s1 "$2"
    fails deploy "$1"
    grep -qF "$3" "$work/error"
    test ! -e "/srv/demo/releases/$1"
    test "$(current)" = v1.0.0
    nothing
}
refused v1.0.14 whenever 'whenever is not an OnCalendar='
refused v1.0.15 browsing 'needs chromium-headless-shell, which is not installed'
refused v1.0.16 landless 'run install.py with --without landing'
healthy

step "release.json has only the names, calendars and numbers that deploy.py takes"
python3 - "$canone/plantilla/infra" <<'EOF'
import dataclasses
import sys

sys.path.insert(0, sys.argv[1])
import deploy

base = dataclasses.asdict(deploy.NOTHING)
assert deploy.declared(base) == deploy.NOTHING
wrong = [
    [],
    {},
    {**base, "units": []},
    {**base, "tasks": {"purge": "daily"}},
    {**base, "tasks": {"Tick": "daily"}},
    {**base, "tasks": {"tick": "daily\nExecStart=/bin/sh"}},
    {**base, "tasks": {"tick": ""}},
    {**base, "tasks": {"tick": 1}},
    {**base, "tasks": ["tick"]},
    {**base, "tasks": {"tick": "daily"}, "browsers": {"tick": "daily"}},
    {**base, "tasks": {"tick": "daily"}, "workers": ["tick"]},
    {**base, "workers": ["beat", "beat"]},
    {**base, "workers": ["../beat"]},
    {**base, "java": ["ping/.."]},
    {**base, "permissions": ["camera=*"]},
    {**base, "permissions": ["cameras"]},
    {**base, "upload": 9},
    {**base, "upload": True},
    {**base, "upload": "20"},
    {**base, "pwas": {"mobile": "web"}},
    {**base, "pwas": {"mobile": "a/b"}},
    {**base, "pwas": {"mobile-a": "a", "mobile-b": "a"}},
    {**base, "pwas": {"web": "a"}},
    {**base, "installers": ["../mobile.apk"]},
    {**base, "pieces": ["server"]},
    {**base, "sweep": 1},
]
for data in wrong:
    try:
        deploy.declared(data)
    except deploy.DeployError:
        continue
    sys.exit(f"deploy.py takes {data}")
EOF

step "The live tag does not go in again"
fails deploy v1.0.0
grep -qF 'v1.0.0 is already live' "$work/error"

step "An unhealthy version without migrations goes back to the previous and is deleted, signed by the second key"
release v1.0.1 s2 broken
fails deploy v1.0.1
grep -qF 'current is back on v1.0.0' "$work/error"
test ! -e /srv/demo/releases/v1.0.1
test "$(current)" = v1.0.0
healthy
test "$(cat /srv/demo/downloads/desktop-linux.bin)" = "desktop-linux.bin v1.0.0"

step "A failed migration deletes the version, and the previous one runs again"
release v1.0.2 s1 failing
fails deploy v1.0.2
test ! -e /srv/demo/releases/v1.0.2
test "$(current)" = v1.0.0
healthy

step "A checksum signed by a key outside allowed_signers installs nothing"
release v1.0.3 x
fails deploy v1.0.3
grep -qF 'ssh-keygen -Y find-principals' "$work/error"
test ! -e /srv/demo/releases/v1.0.3

step "The signed checksums of another version install nothing"
release v1.0.4 s1
cp "$api/assets/v1.0.0/demo-v1.0.0.sha256" "$api/assets/v1.0.4/demo-v1.0.4.sha256"
sign v1.0.4 s1
fails deploy v1.0.4
grep -qF 'the signed checksums do not name demo-v1.0.4.tar.gz' "$work/error"
test ! -e /srv/demo/releases/v1.0.4
test "$(current)" = v1.0.0

step "releases/ keeps the five newest, the active one among them"
for patch in 0 1 2 3 4 5; do
    release "v1.1.$patch" s2
    deploy "v1.1.$patch"
done
test "$(current)" = v1.1.5
healthy
test "$(ls /srv/demo/releases | tr '\n' ' ')" = "v1.1.1 v1.1.2 v1.1.3 v1.1.4 v1.1.5 "
test "$(cat /srv/demo/downloads/desktop-linux.bin)" = "desktop-linux.bin v1.1.5"

step "A kept version with the same migrations goes live again, with its installers"
deploy v1.1.3
test "$(current)" = v1.1.3
healthy
test "$(cat /srv/demo/downloads/desktop-linux.bin)" = "desktop-linux.bin v1.1.3"
test ! -e /srv/demo/releases/v1.1.3/downloads
deploy v1.1.5
test "$(current)" = v1.1.5
test "$(cat /srv/demo/downloads/desktop-linux.bin)" = "desktop-linux.bin v1.1.5"

# backup <tar>: what the receiver takes out of a backup, as restic dump writes it.
backup() {
    systemctl start demo-dump.service demo-stats-dump.service
    tar -cf "$1" -C / var/lib/demo-dump var/lib/demo/files var/lib/demo-stats-dump
}
echo older > /var/lib/demo/files/older
backup "$work/older.tar"
rm /var/lib/demo/files/older

step "A kept version with other migrations does not go live again"
release v1.1.6 s1 migrating
deploy v1.1.6
test "$(current)" = v1.1.6
fails deploy v1.1.5
grep -qF 'v1.1.5 has other migrations than v1.1.6' "$work/error"
test "$(current)" = v1.1.6
healthy
test "$(cat /srv/demo/downloads/desktop-linux.bin)" = "desktop-linux.bin v1.1.6"

step "A private repository answers 404 without --private, and 401 with another token"
printf %s test-github-token > "$work/token"
release v1.2.0 s1 migrating
fails deploy v1.2.0
grep -qF ': 404 Not Found' "$work/error"
setup --private
echo github_token=another-token | python3 "$canone/plantilla/infra/credentials.py" demo
fails deploy v1.2.0
grep -qF ': 401 Unauthorized' "$work/error"
test ! -e /srv/demo/releases/v1.2.0
test "$(current)" = v1.1.6

step "With its token it deploys, and the token does not follow a download to another host"
echo github_token=test-github-token | python3 "$canone/plantilla/infra/credentials.py" demo
deploy v1.2.0
test "$(current)" = v1.2.0
healthy
test "$(cat /srv/demo/downloads/desktop-linux.bin)" = "desktop-linux.bin v1.2.0"

sleep 10
step "Without the mark of development, database.py empty changes nothing"
database() { python3 /usr/local/sbin/demo-database "$@"; }
fails database empty
grep -qF '/etc/demo/development does not exist' "$work/error"
healthy
test "$(runuser -u postgres -- psql -XAt --dbname=demo -c "SELECT to_regclass('event_log')")" = event_log

step "With --development, empty stops the server and leaves the database and the files empty, with the extensions of install.py"
setup --private --development --extension pgcrypto
test -e /etc/demo/development
echo photo > /var/lib/demo/files/photo
mkdir -p /var/lib/demo/files/album
database empty
fails systemctl is-active --quiet demo.service
test "$(runuser -u postgres -- psql -XAt --dbname=demo -c "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'")" = 0
test "$(runuser -u postgres -- psql -XAt --dbname=demo -c "SELECT extname FROM pg_extension WHERE extname = 'pgcrypto'")" = pgcrypto
test -d /var/lib/demo/files
test -z "$(ls -A /var/lib/demo/files)"

step "migrate runs the migrations of the active version and starts the server"
database migrate
test "$(current)" = v1.2.0
healthy
test "$(runuser -u postgres -- psql -XAt --dbname=demo -c "SELECT to_regclass('event_log')")" = event_log

step "The account that administers reads as demo_read, over a tunnel to the socket, and changes nothing"
read_as() { runuser -u "$1" -- psql -XAt --dbname=demo --username=demo_read -c "$2"; }
read_as operador "SELECT version_num FROM alembic_version" > /dev/null
fails read_as operador "UPDATE alembic_version SET version_num = 'x'"
fails read_as operador "SELECT count(*) FROM event_log"
fails read_as operador "CREATE TABLE other (id int)"
fails read_as nobody "SELECT 1"
fails runuser -u operador -- psql -XAt --dbname=demo --username=demo_owner -c "SELECT 1"
# PostgreSQL sees the account that sshd runs the tunnel with.
mkdir "$work/tunnel"
ssh -i "$work/a" -o BatchMode=yes -o StrictHostKeyChecking=accept-new \
    -o UserKnownHostsFile="$work/known_hosts" -N \
    -L "$work/tunnel/.s.PGSQL.5432:/run/postgresql/.s.PGSQL.5432" operador@127.0.0.1 &
pids="$pids $!"
until [ -S "$work/tunnel/.s.PGSQL.5432" ]; do sleep 0.2; done
tunnel() { psql -XAt --host="$work/tunnel" --dbname=demo --username="$1" -c "$2"; }
test "$(tunnel demo_read "SELECT current_user")" = demo_read
fails tunnel demo_read "DELETE FROM alembic_version"
fails tunnel demo_owner "SELECT 1"

step "install.py without --development deletes the mark, and empty fails again"
setup --private
test ! -e /etc/demo/development
fails database empty
healthy

sleep 10
step "Each deployment runs the seeders after the migrations, and they write each row once"
events() { runuser -u postgres -- psql -XAt --dbname=demo -c "SELECT count(*) FROM event_log WHERE action = '$1'"; }
seeded() { migrating "$1"; seeding "$1"; }
release v1.3.0 s1 seeded
deploy v1.3.0
test "$(events seeders)" = 1
release v1.3.1 s1 seeded
deploy v1.3.1
test "$(events seeders)" = 1
database seed
test "$(events seeders)" = 1
test "$(events mock_data)" = 0
healthy

step "A seeder that fails undoes the migrations, and the previous version runs again"
release v1.3.2 s1 breaking
fails deploy v1.3.2
test ! -e /srv/demo/releases/v1.3.2
test "$(current)" = v1.3.1
test -z "$(runuser -u postgres -- psql -XAt --dbname=demo -c "SELECT to_regclass('undone')")"
test "$(runuser -u postgres -- psql -XAt --dbname=demo -c "SELECT version_num FROM alembic_version")" = eeeeeeeeeeee
healthy

step "The example data loads only with the mark of development"
fails database seed --mock
grep -qF '/etc/demo/development does not exist' "$work/error"
test "$(events mock_data)" = 0
setup --private --development
database seed --mock
test "$(events mock_data)" = 1
# As the server, with its folder of files: the example data can write files like the app.
test "$(systemctl show --property=User --value "demo-mock@$(current).service")" = demo
systemctl show --property=StateDirectory --value "demo-mock@$(current).service" | grep -qx 'demo/files'

step "restore puts back the database, the files and the statistics of a backup"
sql() { runuser -u postgres -- psql -XAt -v ON_ERROR_STOP=1 --dbname="${2:-demo}" -c "$1"; }
as_owner() { runuser -u demo_owner -- psql -Xq -v ON_ERROR_STOP=1 --dbname=demo -c "$1"; }
invocation() { systemctl show --property=InvocationID --value demo.service; }
timers() { systemctl list-units --plain --no-legend --state=active 'demo-*.timer' | cut -d' ' -f1 | sort; }
# Nothing of a restore stays: its databases, its files and its folder.
clean() {
    test "$(sql "SELECT count(*) FROM pg_database WHERE datname LIKE 'demo%'")" = 2
    test -z "$(find /var/lib/demo -maxdepth 1 -name 'restore-*' -o -maxdepth 1 -name files-previous)"
}
# An extension that a migration would create is of the owner, unlike those of install.py.
as_owner "CREATE EXTENSION citext"
as_owner "CREATE TABLE place (name citext)"
as_owner "INSERT INTO place VALUES ('kept')"
mkdir /var/lib/demo/files/album
echo kept > /var/lib/demo/files/album/photo
backup "$work/backup.tar"
as_owner "UPDATE place SET name = 'later'"
rm -r /var/lib/demo/files/album
echo later > /var/lib/demo/files/later
active=$(timers)
test -n "$active"
sleep 10
database restore "$work/backup.tar"
healthy
clean
test "$(sql "SELECT name FROM place WHERE name = 'KEPT'")" = kept
test "$(cat /var/lib/demo/files/album/photo)" = kept
test "$(stat -c %U:%G /var/lib/demo/files/album/photo)" = demo:demo
test ! -e /var/lib/demo/files/later
test "$(timers)" = "$active"
owner_of() { sql "SELECT rolname FROM pg_extension e JOIN pg_roles r ON r.oid = e.extowner WHERE extname = '$1'"; }
test "$(owner_of citext)" = demo_owner
test "$(owner_of pgcrypto)" = postgres
read_as operador "SELECT count(*) FROM place" > /dev/null
fails read_as operador "SELECT count(*) FROM event_log"
# The import still enters with the key of its unit.
test "$(sql "SELECT token FROM api_tokens WHERE name = 'import'" demo_stats)" = \
    "$(systemd-creds decrypt --name=api_key /etc/credstore.encrypted/demo-stats/api_key -)"

step "What is not a whole backup of demo changes nothing, and the server does not stop"
before=$(invocation)
fails database restore "$work/missing.tar"
tar -cf "$work/other.tar" -C / etc/hostname
fails database restore "$work/other.tar"
grep -qF 'is not a backup of demo' "$work/error"
head -c 20000 "$work/backup.tar" > "$work/cut.tar"
fails database restore "$work/cut.tar"
mkdir -p "$work/bad/var/lib/demo-dump"
echo "not a dump" > "$work/bad/var/lib/demo-dump/demo.dump"
tar -cf "$work/bad.tar" -C "$work/bad" var
fails database restore "$work/bad.tar"
test "$(invocation)" = "$before"
test "$(sql "SELECT name FROM place")" = kept
# What a restore that was cut leaves is the live data of before.
mkdir /var/lib/demo/files-previous
fails database restore "$work/backup.tar"
grep -qF 'a restore was cut' "$work/error"
rmdir /var/lib/demo/files-previous
clean

step "A backup with migrations that the active version does not know leaves what there was"
as_owner "UPDATE alembic_version SET version_num = 'ffffffffffff'"
as_owner "UPDATE place SET name = 'future'"
backup "$work/newer.tar"
as_owner "UPDATE alembic_version SET version_num = 'eeeeeeeeeeee'"
as_owner "UPDATE place SET name = 'kept'"
echo now > /var/lib/demo/files/now
sleep 10
fails database restore "$work/newer.tar"
grep -qF 'the machine keeps what it had' "$work/error"
healthy
clean
test "$(sql "SELECT name FROM place")" = kept
test "$(cat /var/lib/demo/files/now)" = now
test "$(timers)" = "$active"

step "A backup of an older version takes the migrations of the active one"
sleep 10
database restore "$work/older.tar"
healthy
clean
test "$(sql "SELECT version_num FROM alembic_version")" = eeeeeeeeeeee
test -z "$(sql "SELECT to_regclass('place')")"
test "$(cat /var/lib/demo/files/older)" = older
test ! -e /var/lib/demo/files/now
