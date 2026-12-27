#!/bin/sh
# Runs a task of BROWSER_TIMERS on a Debian 13 with systemd running (despliegue.md, «Procesos»):
# a version that declares it fails without chromium-headless-shell; its timer runs on its calendar
# and ends a round at its limit; the task drives the Chromium of Debian with Playwright, as the server
# account; without each exception of its filter, or with MemoryDenyWriteExecute=, the same task does not
# open it; a version without it takes the timer, and uninstall.py app the unit. uv finds
# Playwright in UV_CACHE_DIR, filled before the machine lost its network.
#
#     sh browser.sh <canone>
set -eu
canone=$1
install=$canone/plantilla/infra/install.py
unit=$canone/plantilla/infra/PRODUCTO-browser@.service
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
step() { printf '\n== %s\n' "$*"; }
fails() { if "$@" 2> "$work/error"; then exit 1; fi; }
for name in a b s1 s2; do ssh-keygen -q -t ed25519 -N '' -f "$work/$name"; done
key() { cat "$work/$1.pub"; }
run() {
    python3 "$install" demo demo.example 64mb --admin operador --key "$(key a)" --key "$(key b)" \
        --signer "$(key s1)" --signer "$(key s2)" --owner owner "$@"
}
# version <fields>: an active version with a landing that declares those fields of release.json.
version() {
    mkdir -p /srv/demo/releases/v0.0.1
    python3 - "$canone/plantilla/infra" "$1" > /srv/demo/releases/v0.0.1/release.json <<'EOF'
import dataclasses
import json
import sys

sys.path.insert(0, sys.argv[1])
import deploy

declared = {**dataclasses.asdict(deploy.NOTHING), "pieces": ["landing"], **json.loads(sys.argv[2])}
print(json.dumps(declared))
EOF
    ln -sfn /srv/demo/releases/v0.0.1 /srv/demo/current
}
id operador > /dev/null 2>&1 || useradd --create-home --groups sudo operador
service=demo-browser@probe.service
drop_in=/etc/systemd/system/$service.d
# probe: start the task once and print its result. systemd refuses a sixth start in ten seconds,
# and the checks start it more often.
probe() {
    systemctl reset-failed "$service"
    systemctl start "$service" || true
    systemctl show --property=Result --value "$service"
}

run
mkdir -p /srv/demo/releases/v0.0.1/landing
version '{"browsers": {"probe": "minutely"}}'

step "Without chromium-headless-shell, the version is not supported"
supported() {
    python3 - <<'EOF'
import importlib.machinery
import importlib.util
import sys

loader = importlib.machinery.SourceFileLoader("deploy", "/usr/local/sbin/demo-deploy")
deploy = importlib.util.module_from_spec(importlib.util.spec_from_loader("deploy", loader))
sys.modules["deploy"] = deploy
loader.exec_module(deploy)
try:
    deploy.supported(deploy.read(deploy.CURRENT), deploy.CURRENT)
except deploy.DeployError as error:
    sys.exit(str(error))
EOF
}
mv /usr/bin/chromium-headless-shell "$work/chromium"
fails supported
mv "$work/chromium" /usr/bin/chromium-headless-shell
grep -qF "needs chromium-headless-shell, which is not installed" "$work/error"
supported

step "Its timer runs on its calendar, and a round ends at its limit"
run
systemctl is-active --quiet demo-browser@probe.timer
systemctl show --property=TimersCalendar --value demo-browser@probe.timer | grep -qF 'OnCalendar=*-*-* *:*:00 ;'
test "$(systemctl show --property=TimeoutStartUSec --value "$service")" = 1h
# The timer would start a round of its own while a check runs, or right after one ends, and the
# check would read the result of that round.
systemctl stop demo-browser@probe.timer

step "The task drives the Chromium of Debian with Playwright, as the server account"
# A version whose app.tasks opens a page that runs JavaScript.
server=/srv/demo/releases/v0.0.1/server
mkdir -p "$server/app"
uv venv --quiet --clear --python /usr/bin/python3 "$server/.venv"
uv pip install --quiet --offline --python "$server/.venv" playwright==1.65.1
: > "$server/app/__init__.py"
cat > "$server/app/tasks.py" << 'EOF'
"""A task that drives Chromium: python -m app.tasks probe."""

import asyncio
import getpass

from playwright.async_api import async_playwright

PAGE = "data:text/html,<script>document.title = String(6 * 7)</script>"


async def probe() -> None:
    """Open the page in the Chromium of Debian and write its title."""
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            executable_path="/usr/bin/chromium-headless-shell"
        )
        page = await browser.new_page()
        await page.goto(PAGE)
        print(f"title {await page.title()} as {getpass.getuser()}")
        await browser.close()


asyncio.run(probe())
EOF
ln -sfn /srv/demo/releases/v0.0.1 /srv/demo/current
test "$(probe)" = success
journalctl --unit="$service" --output=cat | grep -qx 'title 42 as demo'

step "Without each exception of its filter, or with MemoryDenyWriteExecute=, it does not open the page"
mkdir -p "$drop_in"
for call in setpriority pkey_alloc capset; do
    # An empty SystemCallFilter= resets the filter, and the lines of the unit but one come back.
    # Without an exception Chromium may hang instead of dying: a round ends at 2 min, not at 1 h.
    { echo '[Service]'; echo 'TimeoutStartSec=2min'; echo 'SystemCallFilter='
      grep '^SystemCallFilter=' "$unit" | grep -vx "SystemCallFilter=$call"; } > "$drop_in/test.conf"
    systemctl daemon-reload
    result=$(probe)
    echo "without $call: $result"
    test "$result" != success
done
printf '[Service]\nTimeoutStartSec=2min\nMemoryDenyWriteExecute=yes\n' > "$drop_in/test.conf"
systemctl daemon-reload
result=$(probe)
echo "with MemoryDenyWriteExecute=: $result"
test "$result" != success
rm -r "$drop_in"
systemctl daemon-reload
test "$(probe)" = success

step "A version without it takes the timer, and uninstall.py app the unit"
version '{}'
demo-deploy --apply
test ! -e /etc/systemd/system/demo-browser@probe.timer.d
test "$(systemctl is-active demo-browser@probe.timer)" != active
version '{"browsers": {"probe": "minutely"}}'
demo-deploy --apply
systemctl is-active --quiet demo-browser@probe.timer
python3 "$canone/plantilla/infra/uninstall.py" demo app
test ! -e /etc/systemd/system/demo-browser@.service
test ! -e /etc/systemd/system/demo-browser@probe.timer.d
test ! -e /etc/systemd/system/timers.target.wants/demo-browser@probe.timer
