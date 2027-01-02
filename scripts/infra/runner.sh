#!/bin/sh
# Runs runner.py install on a Debian 13 with a token that GitHub rejects: the registration fails,
# and the machine is ready all the same, with the account runner without sudo, the packages of the
# jobs, PostgreSQL and Valkey off, vm.overcommit_memory = 1, the tools of Android with
# platform-tools and their licenses, the hooks of the jobs and the timer of the cleanup. The cleanup
# deletes, in each tool, the versions that are not its newest and did not change in 30 days. The
# hook of the start lets run at a time as many jobs as --jobs says, by arrival and before them the
# runs given to first, and the one of the end leaves the folder of the job empty. In a container the machine gets no swap. runner.slice caps the
# memory, prepare puts in it the service of a runner already here, and a new --memory holds at once
# without starting the runner again. list names the repositories
# with a runner here, and status how the machine is set. A remove cut after taking off the service
# is run again and ends. remove --uninstall takes off the runner of
# a repository not given, without unregistering it, and the runners off the machine. prepare
# readies it again and registers no runner.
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
echo rejected | fails python3 "$program" install equipaggioe canone-pruebas --prepare
grep -q "config.sh" "$work/error"
test ! -e /var/lib/runner/canone-pruebas/.runner

step "the machine is ready"
id runner
if id -nG runner | grep -qw sudo; then exit 1; fi
sudo -l -U runner 2>/dev/null | grep -q "not allowed to run sudo"
for package in gh git jq python3 postgresql-17-postgis-3 valkey-server libegl1 xvfb libgtk-3-dev libnss3 \
    chromium-headless-shell; do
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
test -n "$(ls /var/lib/runner/android-sdk/licenses)"
test -x /var/lib/runner/android-sdk/platform-tools/adb
grep -qx "ANDROID_HOME=/var/lib/runner/android-sdk" /var/lib/runner/canone-pruebas/.env
grep -qx "CHROME_EXECUTABLE=/usr/bin/chromium-headless-shell" /var/lib/runner/canone-pruebas/.env
test -x /usr/bin/chromium-headless-shell
grep -qx "RUNNER_TOOL_CACHE=/var/lib/runner/_tool" /var/lib/runner/canone-pruebas/.env
grep -qx "ACTIONS_RUNNER_HOOK_JOB_STARTED=/usr/local/lib/runner/job-started.sh" /var/lib/runner/canone-pruebas/.env
grep -qx "ACTIONS_RUNNER_HOOK_JOB_COMPLETED=/usr/local/lib/runner/job-completed.sh" /var/lib/runner/canone-pruebas/.env
test "$(stat -c %U /var/lib/runner/_tool)" = runner
grep -q "slot.py 1$" /usr/local/lib/runner/job-started.sh
test ! -e /swapfile
test "$(systemctl show runner.slice -p MemoryMax --value)" != infinity

step "the cleanup keeps the newest version of each tool and those of the last 30 days"
tools=/var/lib/runner/_tool
mkdir -p "$tools/node/20.0.0/x64" "$tools/node/24.0.0/x64" "$tools/node/26.0.0/x64" "$tools/Java/21.0.0/x64"
touch -d "40 days ago" "$tools/node/20.0.0" "$tools/Java/21.0.0"
touch -d "10 days ago" "$tools/node/24.0.0"
chown -R runner:runner "$tools"
systemctl start runner-cleanup.service
test ! -e "$tools/node/20.0.0"
test -d "$tools/node/24.0.0"
test -d "$tools/node/26.0.0"
test -d "$tools/Java/21.0.0"
rm -rf "$tools/node" "$tools/Java"

# A job: a process named Runner.Worker, of the account runner, that runs the hook of the start
# with the RUNNER_TRACKING_ID of the runner and the id of its run, and then waits. It writes its pid in <name>.pid, and
# <name>.ready when the hook ends.
cp /bin/bash "$work/Runner.Worker"
chown runner "$work"
job() {
    runuser -u runner -- env RUNNER_TRACKING_ID=github_probe GITHUB_RUN_ID="${2:-0}" "$work/Runner.Worker" -c \
        "echo \$\$ > $work/$1.pid; bash /usr/local/lib/runner/job-started.sh > $work/$1.out; touch $work/$1.ready; sleep 600" &
    for attempt in $(seq 50); do [ -s "$work/$1.pid" ] && break; sleep 0.1; done
}
ready() { for attempt in $(seq "$2"); do [ -e "$work/$1.ready" ] && return 0; sleep 1; done; return 1; }
end() { kill "$(cat "$work/$1.pid")"; }

step "with --jobs 1 a job waits for the one before"
job first
ready first 20
job second
if ready second 8; then exit 1; fi
grep -q "busy" "$work/second.out"
holder=$(pgrep -f "slot.py hold $(cat "$work/first.pid")")
if tr '\0' '\n' < "/proc/$holder/environ" | grep -q RUNNER_TRACKING_ID; then exit 1; fi
end first
ready second 10
end second

step "the jobs that wait go by arrival, and before them the runs of first"
rm -f "$work"/*.pid "$work"/*.ready
job holds 100
ready holds 20
for run in 101 102 103 104; do job "$run" "$run"; sleep 1; done
fails python3 "$program" first
fails python3 "$program" first 101 x
python3 "$program" first 103 > /dev/null
test "$(python3 "$program" first 104 999 | tr '\n' ' ')" = "waits 104 waits 103 waits 101 waits 102 "
python3 "$program" status | grep -qx "waiting 4"
# A job cancelled while it waits leaves its turn.
end 103
sleep 1
end holds
ready 104 15
if ready 101 6; then exit 1; fi
end 104
ready 101 15
if ready 102 6; then exit 1; fi
end 101
ready 102 15
end 102

step "the hook of the end leaves the folder of the job empty"
workspace=$work/workspace
mkdir -p "$workspace/.git" "$workspace/read-only"
touch "$workspace/file" "$workspace/read-only/file"
chmod 555 "$workspace/read-only"
chown -R runner:runner "$workspace"
runuser -u runner -- env GITHUB_WORKSPACE="$workspace" bash /usr/local/lib/runner/job-completed.sh
test -d "$workspace"
test -z "$(ls -A "$workspace")"

step "run again it fails the same, without installing twice, and with --jobs 2"
echo rejected | fails python3 "$program" install equipaggioe canone-pruebas --prepare --jobs 2
test "$(find /var/lib/runner/android-sdk -maxdepth 1 -name cmdline-tools | wc -l)" = 1

step "with --jobs 2 two jobs run, and a third waits"
rm -f "$work"/*.pid "$work"/*.ready
job first
job second
ready first 20
ready second 20
job third
if ready third 8; then exit 1; fi
python3 "$program" status > "$work/status"
grep -qx "jobs 2" "$work/status"
grep -qx "busy 2" "$work/status"
grep -qx "waiting 1" "$work/status"
end second
ready third 10
end first
end third

step "list names the repositories that have their runner here"
test -z "$(python3 "$program" list)"
mkdir /var/lib/runner/otro
touch /var/lib/runner/otro/.runner
test "$(python3 "$program" list)" = otro
python3 "$program" status | grep -qx "runner otro unknown"

step "prepare puts the service of a runner already here in runner.slice, and starts it again"
unit=actions.runner.equipaggioe-otro.probe-linux.service
printf '[Service]\nExecStart=/bin/sleep infinity\n' > "/etc/systemd/system/$unit"
echo "$unit" > /var/lib/runner/otro/.service
printf '#!/bin/sh\nsystemctl "$1" %s\n' "$unit" > /var/lib/runner/otro/svc.sh
chmod +x /var/lib/runner/otro/svc.sh
systemctl daemon-reload
systemctl start "$unit"
python3 "$program" prepare --jobs 2
test "$(systemctl show "$unit" -p Slice --value)" = runner.slice
systemctl is-active --quiet "$unit"

step "a new --memory holds at once, without starting the runner again"
pid=$(systemctl show "$unit" -p MainPID --value)
python3 "$program" prepare --jobs 2 --memory 512M
test "$(cat "/sys/fs/cgroup$(systemctl show runner.slice -p ControlGroup --value)/memory.max")" = 536870912
test "$(systemctl show "$unit" -p MainPID --value)" = "$pid"
fails python3 "$program" prepare --memory 4X
grep -q "is a size" "$work/error"

step "a remove cut after taking off the service is run again and ends"
cut=/var/lib/runner/cortado
cut_unit=actions.runner.equipaggioe-cortado.probe-linux.service
mkdir "$cut"
cp -r /var/lib/runner/canone-pruebas/bin "$cut/bin"
# The svc.sh that config.sh writes on registering.
sed "s/{{SvcNameVar}}/$cut_unit/; s/{{SvcDescription}}/cortado/" "$cut/bin/systemd.svc.sh.template" > "$cut/svc.sh"
printf '#!/bin/sh\ntest -e /var/lib/runner/cortado/answers\n' > "$cut/config.sh"
chmod +x "$cut/svc.sh" "$cut/config.sh"
touch "$cut/.runner"
printf '[Service]\nExecStart=/bin/sleep infinity\n[Install]\nWantedBy=multi-user.target\n' > "/etc/systemd/system/$cut_unit"
echo "$cut_unit" > "$cut/.service"
chown -R runner:runner "$cut"
systemctl daemon-reload
systemctl enable --now "$cut_unit"
echo token | fails python3 "$program" remove equipaggioe cortado
test ! -e "/etc/systemd/system/$cut_unit"
test -e "$cut/.runner"
touch "$cut/answers"
echo token | python3 "$program" remove equipaggioe cortado
test ! -e "$cut"

step "remove --uninstall takes off the runner of a repository not given, and the runners off the machine"
python3 "$program" remove equipaggioe --uninstall < /dev/null > "$work/error" 2>&1
grep -q "otro is not given" "$work/error"
test ! -e "/etc/systemd/system/$unit.d"
rm -f "/etc/systemd/system/$unit"
systemctl daemon-reload
if id runner 2> /dev/null; then exit 1; fi
test ! -e /var/lib/runner
test ! -e /usr/local/lib/runner
test ! -e /etc/sysctl.d/runner.conf
test ! -e /etc/systemd/system/runner-cleanup.timer
test ! -e /etc/systemd/system/runner-cleanup.service
test ! -e /etc/systemd/system/runner.slice
test ! -e /run/systemd/system.control/runner.slice.d
dpkg -s git postgresql valkey-server > /dev/null

step "prepare readies the machine and registers no runner"
python3 "$program" prepare --jobs 3
id runner > /dev/null
systemctl is-enabled --quiet runner-cleanup.timer
grep -q "slot.py 3$" /usr/local/lib/runner/job-started.sh
test -z "$(python3 "$program" list)"
python3 "$program" status | grep -qx "jobs 3"
python3 "$program" remove equipaggioe --uninstall < /dev/null
