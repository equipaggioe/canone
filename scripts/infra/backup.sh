#!/bin/sh
# Runs a backup on a Debian 13 that install.py set up, asked by a receiver in another namespace
# with plantilla/receiver/backup.sh: without the tunnel nothing starts, the receiver keeps the dump,
# the files and the dump of the statistics and the server cannot delete them, install.py adds the
# key of each receiver once, one with its own key and port enters too, that key opens no shell nor
# another tunnel, a backup cut in the middle does not stop the next, a backup cut by its time limit
# fails, the database.py of a machine without a version restores the tar the receiver takes out of a
# backup, the receiver forgets a backup older than a year, and its check fails without a pack of its copy. The receiver logs
# in as the account receptora, with the rest-server 0.15.0 of its release, and the server is 192.0.2.2.
#
#     sh backup.sh <canone>
set -eu
canone=$1
work=$(mktemp -d)
repo=$work/repo
limit=/etc/systemd/system/demo-backup.service.d/limit.conf
password=backup-password-$$
pids=
cleanup() {
    status=$?
    for pid in $pids; do kill "$pid" 2>/dev/null || true; done
    # The output of the last command that was meant to fail.
    if [ "$status" -ne 0 ] && [ -f "$work/error" ]; then cat "$work/error"; fi
    ip netns del receiver 2>/dev/null || true
    rm -rf "$work" "$(dirname "$limit")"
    systemctl daemon-reload
    exit "$status"
}
trap cleanup EXIT
step() { printf '\n== %s\n' "$*"; }
fails() { if "$@" > "$work/error" 2>&1; then exit 1; fi; }
# As the receiver: in its namespace, with its account.
receptora() { ip netns exec receiver runuser -u receptora -- "$@"; }
ssh_receiver() { receptora ssh -T -o BatchMode=yes "$@" demo-receiver@192.0.2.2; }
backups() { RESTIC_PASSWORD=$password restic --no-cache --repo "$repo/demo" snapshots --json | python3 -c 'import json, sys; print(len(json.load(sys.stdin)))'; }
hosts() { RESTIC_PASSWORD=$password restic --no-cache --repo "$repo/demo" snapshots --json | python3 -c 'import json, sys; print(" ".join(sorted({s["hostname"] for s in json.load(sys.stdin)})))'; }
latest() { RESTIC_PASSWORD=$password restic --no-cache --repo "$repo/demo" snapshots --json | python3 -c 'import json, sys; print(max(json.load(sys.stdin), key=lambda s: s["time"])["id"])'; }
invocation() { systemctl show --property=InvocationID --value demo-backup.service; }
for name in a b s1 s2; do ssh-keygen -q -t ed25519 -N '' -f "$work/$name"; done
key() { cat "$work/$1.pub"; }
# An account that already administers: install.py only adds its keys, and asks no password.
id operador > /dev/null 2>&1 || useradd --create-home --groups sudo operador
setup() {
    python3 "$canone/plantilla/infra/install.py" demo demo.example 64mb --admin operador \
        --key "$(key a)" --key "$(key b)" --signer "$(key s1)" --signer "$(key s2)" --owner owner "$@"
}
setup
test -f /etc/demo/receivers && test ! -s /etc/demo/receivers
echo "restic_password=$password" | python3 "$canone/plantilla/infra/credentials.py" demo

step "The receiver, at 192.0.2.1, with its key in /etc/demo/receivers"
ip netns add receiver
ip -n receiver link set lo up
ip link add to-receiver type veth peer name receiver netns receiver
ip addr add 192.0.2.2/24 dev to-receiver
ip link set to-receiver up
ip -n receiver addr add 192.0.2.1/24 dev receiver
ip -n receiver link set receiver up
useradd --create-home receptora
runuser -u receptora -- sh -c 'mkdir -m 700 ~/.ssh && cd ~/.ssh &&
    ssh-keygen -q -t ed25519 -N "" -f id_ed25519 && ssh-keygen -q -t ed25519 -N "" -f backups'
default=$(cat ~receptora/.ssh/id_ed25519.pub)
own=$(cat ~receptora/.ssh/backups.pub)
setup --receiver "$default"
# Another run adds the second one, and none twice.
setup --receiver "$default" --receiver "$own"
test "$(cat /etc/demo/receivers)" = "$(printf '%s\n%s' "$default" "$own")"
host=$(cat /etc/ssh/ssh_host_ed25519_key.pub)
printf '192.0.2.2 %s\n[192.0.2.2]:3338 %s\n' "$host" "$host" > ~receptora/.ssh/known_hosts
chown receptora: ~receptora/.ssh/known_hosts
install -d -o receptora "$repo"
printf %s "$password" > "$work/password"
chown receptora "$work/password"
chmod 600 "$work/password"
chmod 755 "$work"

step "Data in the database and in the files"
runuser -u demo_owner -- psql -X -v ON_ERROR_STOP=1 --dbname=demo \
    -c "CREATE TABLE place (id int PRIMARY KEY, name text)" -c "INSERT INTO place VALUES (1, 'first-$$')"
install -d -o demo -g demo /var/lib/demo/files
echo "file-$$" > /var/lib/demo/files/one

step "Without the tunnel, nothing starts"
before=$(invocation)
fails ssh_receiver
grep -qxF 'backup: no tunnel on 127.0.0.1:8001' "$work/error"
test "$(invocation)" = "$before"
test ! -e /var/lib/demo/last-backup

step "The receiver asks, and keeps the dump and the files"
receptora sh "$canone/plantilla/receiver/backup.sh" demo 192.0.2.2 "$repo" "$work/password" > "$work/first" 2>&1 \
    || { cat "$work/first"; exit 1; }
grep -qxF 'backup: success' "$work/first"
test "$(backups)" = 1
first=$(stat -c %Y /var/lib/demo/last-backup)
one=$(latest)

step "A second backup, with a key of its own and the port a provider forwards, moves last-backup"
nft add table ip provider
nft add chain ip provider prerouting '{ type nat hook prerouting priority dstnat; }'
nft add rule ip provider prerouting ip saddr 192.0.2.1 tcp dport 3338 redirect to :22
sleep 1
# Without the keys ssh takes by itself, only the one given enters.
mv ~receptora/.ssh/id_ed25519 ~receptora/.ssh/away
fails receptora sh "$canone/plantilla/receiver/backup.sh" demo 192.0.2.2 "$repo" "$work/password"
receptora sh "$canone/plantilla/receiver/backup.sh" demo 192.0.2.2 "$repo" "$work/password" \
    ~receptora/.ssh/backups 3338 > /dev/null
mv ~receptora/.ssh/away ~receptora/.ssh/id_ed25519
nft delete table ip provider
test "$(latest)" != "$one"
two=$(latest)
test "$(stat -c %Y /var/lib/demo/last-backup)" -gt "$first"

step "With the flags of backup.sh, rest-server lets restic add but not delete"
flags=$(sed -n 's/^"$server" \(.*\) &$/\1/p' "$canone/plantilla/receiver/backup.sh" | sed "s#\"\$repos\"#$repo#")
test -n "$flags"
# setpriv execs rest-server, so kill reaches it, and the repository stays the one of receptora.
# shellcheck disable=SC2086
ip netns exec receiver setpriv --reuid=receptora --regid=receptora --init-groups \
    rest-server $flags > /dev/null 2>&1 &
rest=$!
pids="$pids $rest"
until receptora curl -s -o /dev/null http://127.0.0.1:8001/; do sleep 0.2; done
remote=rest:http://127.0.0.1:8001/demo/
count=$(backups)
fails receptora env RESTIC_PASSWORD="$password" restic --no-cache --repo "$remote" forget "$two" --prune
test "$(backups)" = "$count"
kill "$rest"

step "The key of the receiver opens no shell nor another tunnel"
fails receptora ssh -T -o BatchMode=yes demo-receiver@192.0.2.2 sh -c "echo shell-$$"
if grep -qF "shell-$$" "$work/error"; then exit 1; fi
fails receptora ssh -T -o BatchMode=yes -o ExitOnForwardFailure=yes \
    -R 127.0.0.1:9001:127.0.0.1:9001 demo-receiver@192.0.2.2
fails receptora ssh -o BatchMode=yes -W 127.0.0.1:22 demo-receiver@192.0.2.2 < /dev/null
grep -qF 'administratively prohibited' "$work/error"

step "A backup cut while it holds its lock, as by a reboot, does not stop the next one"
head -c 200000000 /dev/urandom > /var/lib/demo/files/big
receptora sh "$canone/plantilla/receiver/backup.sh" demo 192.0.2.2 "$repo" "$work/password" > "$work/cut" 2>&1 &
cut=$!
i=0
until [ -n "$(ls "$repo/demo/locks")" ]; do
    i=$((i + 1))
    if [ "$i" -ge 300 ]; then echo "restic took no lock"; exit 1; fi
    sleep 0.1
done
systemctl kill --signal=SIGKILL demo-backup.service
if wait "$cut"; then exit 1; fi
rm /var/lib/demo/files/big
receptora sh "$canone/plantilla/receiver/backup.sh" demo 192.0.2.2 "$repo" "$work/password" > "$work/next" 2>&1 \
    || { cat "$work/next"; exit 1; }
grep -qxF 'backup: success' "$work/next"
test "$(latest)" != "$two"

step "A backup that reaches its time limit fails, scaled down from 4 h to 5 s"
mkdir -p "$(dirname "$limit")"
printf '[Service]\nTimeoutStartSec=5s\n' > "$limit"
systemctl daemon-reload
# The tunnel opens, but no rest-server answers behind it, and restic retries.
fails ssh_receiver -o ExitOnForwardFailure=yes -R 127.0.0.1:8001:127.0.0.1:8001
grep -qxF 'backup: timeout' "$work/error"
rm "$limit"
systemctl daemon-reload

step "database.py restores the tar the receiver takes out of a backup, on the database install.py creates"
receptora env RESTIC_PASSWORD_FILE="$work/password" restic --no-cache --repo "$repo/demo" dump --archive tar \
    --target "/home/receptora/backup.tar" latest /
runuser -u postgres -- dropdb demo
python3 -c "import sys; sys.path.insert(0, '$canone/plantilla/infra'); import install; install.create_database('demo', [])"
rm -r /var/lib/demo/files
runuser -u postgres -- psql -Xq --dbname=demo_stats -c "UPDATE sites SET cname = 'other'"
python3 /usr/local/sbin/demo-database restore /home/receptora/backup.tar
test "$(runuser -u demo_owner -- psql -XAt --dbname=demo -c "SELECT name FROM place")" = "first-$$"
test "$(cat /var/lib/demo/files/one)" = "file-$$"
test "$(stat -c %U:%G /var/lib/demo/files/one)" = demo:demo
# despliegue.md, «Estadísticas»: with the landing, the dump of its statistics too.
test -z "$(runuser -u postgres -- psql -XAt --dbname=demo_stats -c "SELECT 1 FROM sites WHERE cname = 'other'")"

step "The receiver forgets a backup older than a year"
receptora env RESTIC_PASSWORD_FILE="$work/password" restic --no-cache --repo "$repo/demo" backup --quiet --host old --time "2020-01-01 00:00:00" /etc/hostname
test "$(hosts)" = "demo old"
receptora sh "$canone/plantilla/receiver/backup.sh" demo 192.0.2.2 "$repo" "$work/password" > /dev/null
test "$(hosts)" = demo

step "The check of the receiver fails when a pack of its copy is missing"
rm "$(find "$repo/demo/data" -type f | head -n 1)"
fails receptora sh "$canone/plantilla/receiver/backup.sh" demo 192.0.2.2 "$repo" "$work/password"
