#!/bin/sh
# Runs runner.py install on a Debian 13 with a token that GitHub rejects: the registration fails,
# and the machine is ready all the same, with the account runner without sudo, the packages of the
# jobs, PostgreSQL and Valkey off, vm.overcommit_memory = 1, the tools of Android and the timer of
# the cleanup. The cleanup deletes, in each tool, the versions that are not its newest and did
# not change in 30 days.
#
#     sh runner.sh <canone>
set -eu
canone=$1
program=$canone/plantilla/runner/runner.py
work=$(mktemp -d)
cleanup() {
    status=$?
    if [ "$status" -ne 0 ] && [ -f "$work/error" ]; then cat "$work/error"; fi
    rm -rf "$work"
    exit "$status"
}
trap cleanup EXIT
step() { printf '\n== %s\n' "$*"; }
fails() { if "$@" > "$work/error" 2>&1; then exit 1; fi; }

step "a token that GitHub rejects fails the registration"
echo rejected | fails python3 "$program" install equipaggioe canone-pruebas
grep -q "config.sh" "$work/error"
test ! -e /var/lib/runner/canone-pruebas/.runner

step "the machine is ready"
id runner
if id -nG runner | grep -qw sudo; then exit 1; fi
sudo -l -U runner 2>/dev/null | grep -q "not allowed to run sudo"
for package in git jq python3 postgresql-17-postgis-3 valkey-server libegl1 xvfb libgtk-3-dev libnss3; do
    dpkg -s "$package" > /dev/null
done
for service in postgresql valkey-server; do
    if systemctl is-enabled --quiet "$service"; then exit 1; fi
    if systemctl is-active --quiet "$service"; then exit 1; fi
done
test "$(sysctl -n vm.overcommit_memory)" = 1
systemctl is-enabled --quiet runner-cleanup.timer
test -x /var/lib/runner/android-sdk/cmdline-tools/latest/bin/android
test "$(stat -c %U /var/lib/runner/android-sdk)" = runner
grep -qx "ANDROID_HOME=/var/lib/runner/android-sdk" /var/lib/runner/canone-pruebas/.env

step "the cleanup keeps the newest version of each tool and those of the last 30 days"
tools=/var/lib/runner/probe/_work/_tool
mkdir -p "$tools/node/20.0.0/x64" "$tools/node/24.0.0/x64" "$tools/node/26.0.0/x64" "$tools/Java/21.0.0/x64"
touch -d "40 days ago" "$tools/node/20.0.0" "$tools/Java/21.0.0"
touch -d "10 days ago" "$tools/node/24.0.0"
chown -R runner:runner /var/lib/runner/probe
systemctl start runner-cleanup.service
test ! -e "$tools/node/20.0.0"
test -d "$tools/node/24.0.0"
test -d "$tools/node/26.0.0"
test -d "$tools/Java/21.0.0"
rm -rf /var/lib/runner/probe

step "run again it fails the same, without installing twice"
echo rejected | fails python3 "$program" install equipaggioe canone-pruebas
test "$(find /var/lib/runner/android-sdk -maxdepth 1 -name cmdline-tools | wc -l)" = 1
