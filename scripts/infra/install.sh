#!/bin/sh
# Runs install.py on a Debian 13 with systemd running: a new machine needs two --signer, which
# go to allowed_signers for the namespace deploy.py checks and are only added afterwards; it fails
# without systemd-timesyncd enabled, without ca-certificates or with a Caddy of another series; apt
# reads the automatic reboot at 04:00; without a version the site of the domain has only the landing;
# with one it imports only the pieces the version declares, a site of the app that an earlier run
# left goes, also when it left Caddy stopped, each app of mobile/ downloads from its path, a PWA has
# its route, and without a landing the root goes to the web, or to the panel without a web; an active
# version without release.json fails; credentials.py
# encrypts each field where its unit loads it; Valkey opens only its socket, for the group of the
# app, with its maxmemory; systemd-resolved answers neither LLMNR nor mDNS; root has no password,
# and an account of the app does not administer; and a name of the app that would make an account
# systemd does not take fails; the keys of the account live in a file of root, and a weak key
# fails.
# install.py runs as root, with an account that already administers, so it asks no password.
#
#     sh install.sh <canone>
set -eu
canone=$1
install=$1/plantilla/infra/install.py
credentials=$1/plantilla/infra/credentials.py
work=$(mktemp -d)
signers=/etc/demo/allowed_signers
certificates=/etc/ssl/certs/ca-certificates.crt
cleanup() {
    status=$?
    systemctl enable --quiet systemd-timesyncd.service
    if [ -f "$work/certificates" ]; then mv "$work/certificates" "$certificates"; fi
    rm -rf "$work"
    exit "$status"
}
trap cleanup EXIT
step() { printf '\n== %s\n' "$*"; }
fails() { if "$@" 2> "$work/error"; then exit 1; fi; }
for name in a b s1 s2 s3 x; do ssh-keygen -q -t ed25519 -N '' -f "$work/$name"; done
ssh-keygen -q -t rsa -b 1024 -N '' -f "$work/weak"
key() { cat "$work/$1.pub"; }
run() {
    python3 "$install" demo demo.example 64mb --admin operador --key "$(key a)" --key "$(key b)" \
        --owner owner "$@"
}
# version <fields>: an active version that declares those fields of release.json.
version() {
    mkdir -p /srv/demo/releases/v0.0.1
    python3 - "$canone/plantilla/infra" "$1" > /srv/demo/releases/v0.0.1/release.json <<'EOF'
import dataclasses
import json
import sys

sys.path.insert(0, sys.argv[1])
import deploy

declared = {**dataclasses.asdict(deploy.NOTHING), **json.loads(sys.argv[2])}
print(json.dumps(declared))
EOF
    ln -sfn /srv/demo/releases/v0.0.1 /srv/demo/current
}
# An account that already administers: install.py only adds its keys, and asks no password.
id operador > /dev/null 2>&1 || useradd --create-home --groups sudo operador
# root with a password, as a provider delivers the machine: the image of debootstrap has none.
echo 'root:password-of-the-provider' | chpasswd
test "$(passwd --status root | cut -d ' ' -f 2)" = P

step "The name of the app makes accounts systemd takes"
for app in abcdefghijklmnopqrstuvw 1demo 'de mo'; do
    fails python3 "$install" "$app" demo.example 64mb --admin operador --key "$(key a)" \
        --key "$(key b)" --owner owner
    grep -qF "is not a name for the accounts of the app" "$work/error"
done

step "A new machine needs two --signer, and each must be a key"
fails run --signer "$(key s1)"
grep -qF 'A new machine needs two --signer: yours and one kept elsewhere.' "$work/error"
test ! -s "$signers"
fails run --signer "$(key s1)" --signer "not a key"
test ! -s "$signers"

step "Each signer signs for the namespace deploy, and no other"
run --signer "$(key s1)" --signer "$(key s2)"
test "$(grep -c '^deploy namespaces="deploy" ssh-ed25519 ' "$signers")" = 2
echo release > "$work/sums"
for name in s1 s2; do
    ssh-keygen -Y sign -q -n deploy -f "$work/$name" "$work/sums"
    ssh-keygen -Y verify -q -f "$signers" -I deploy -n deploy -s "$work/sums.sig" < "$work/sums"
    rm "$work/sums.sig"
done
ssh-keygen -Y sign -q -n other -f "$work/s1" "$work/sums"
fails ssh-keygen -Y verify -q -f "$signers" -I deploy -n other -s "$work/sums.sig" < "$work/sums"
rm "$work/sums.sig"
ssh-keygen -Y sign -q -n deploy -f "$work/x" "$work/sums"
fails ssh-keygen -Y verify -q -f "$signers" -I deploy -n deploy -s "$work/sums.sig" < "$work/sums"

step "Afterwards --signer only adds, once"
run
test "$(wc -l < "$signers")" = 2
run --signer "$(key s3)" --signer "$(key s1)"
test "$(wc -l < "$signers")" = 3
grep -qF "$(key s3)" "$signers"

step "The site imports only the pieces of the version, and without a landing the root goes to a surface"
sites=/etc/caddy/sites
pieces() { ls "$sites/demo" | tr '\n' ' '; }
test -f "$sites/demo.caddy"
test "$(pieces)" = "demo-landing.caddy "
version '{"pieces": ["landing", "panel", "web"]}'
run
test "$(pieces)" = "demo-landing.caddy demo-panel.caddy demo-web.caddy "
version '{"pieces": ["panel", "web"]}'
run --without landing
test "$(pieces)" = "demo-panel.caddy demo-root.caddy demo-web.caddy "
grep -qx 'redir / /web/' "$sites/demo/demo-root.caddy"
version '{"pieces": ["panel"]}'
demo-deploy --apply
test "$(pieces)" = "demo-panel.caddy demo-root.caddy "
grep -qx 'redir / /panel/' "$sites/demo/demo-root.caddy"
version '{}'
demo-deploy --apply
test "$(pieces)" = ""
version '{"pieces": ["landing", "panel", "web"]}'
run
test "$(pieces)" = "demo-landing.caddy demo-panel.caddy demo-web.caddy "
# A site of the app that an earlier run left and this one does not write goes, and one of another
# name stays.
cat > "$sites/demo-landing.caddy" << 'EOF'
old.example {
	import surface demo landing
}
EOF
mkdir "$sites/demo-old"
cat > "$sites/demox.caddy" << 'EOF'
other.example {
	respond 200
}
EOF
# The broken site stopped Caddy, as the automatic reboot does with one that a reload never read.
fails systemctl restart caddy.service
run
systemctl is-active --quiet caddy.service
test ! -e "$sites/demo-landing.caddy"
test ! -e "$sites/demo-old"
test -f "$sites/demox.caddy"
rm "$sites/demox.caddy"
test "$(ls "$sites" | tr '
' ' ')" = "demo demo.caddy "
# Each app of mobile/ downloads from its path, and a PWA has its route, while the version has them.
version '{"pieces": ["landing"], "installers": ["mobile-customer.apk", "mobile-vendor.apk"],
    "pwas": {"mobile-customer": "customer"}}'
demo-deploy --apply
test "$(pieces)" = "demo-downloads.caddy demo-landing.caddy demo-pwa-customer.caddy "
grep -qx 'redir /downloads/customer /downloads/mobile-customer.apk' "$sites/demo/demo-downloads.caddy"
grep -qx 'redir /downloads/vendor /downloads/mobile-vendor.apk' "$sites/demo/demo-downloads.caddy"
grep -qx 'handle_path /customer/\* {' "$sites/demo/demo-pwa-customer.caddy"
systemctl is-active --quiet caddy.service

step "The sweep runs only if the version has it"
test "$(systemctl is-active demo-sweep.timer)" != active
version '{"pieces": ["landing"], "sweep": true}'
demo-deploy --apply
test "$(pieces)" = "demo-landing.caddy "
systemctl is-active --quiet demo-sweep.timer
systemctl is-enabled --quiet demo-sweep.timer

step "An active version without release.json fails, before anything changes"
rm /srv/demo/releases/v0.0.1/release.json /usr/local/sbin/demo-deploy
fails run
grep -qxF 'The active version has no release.json: deploy one that has it first.' "$work/error"
test ! -e /usr/local/sbin/demo-deploy
rm -r /srv/demo
run

step "Without systemd-timesyncd enabled, it fails"
systemctl disable --quiet systemd-timesyncd.service
fails run
grep -qxF 'systemd-timesyncd is not enabled, and the clock would drift.' "$work/error"
systemctl enable --quiet systemd-timesyncd.service

step "Without ca-certificates, it fails"
mv "$certificates" "$work/certificates"
fails run
grep -qxF 'ca-certificates is not installed, and deploy.py would not reach GitHub.' "$work/error"
mv "$work/certificates" "$certificates"

step "With a Caddy of another series, like the one of Debian 13, it fails"
mkdir "$work/bin"
printf '#!/bin/sh\nprintf 2.6.2-12+deb13u1\n' > "$work/bin/dpkg-query"
chmod +x "$work/bin/dpkg-query"
(PATH="$work/bin:$PATH" && fails run)
grep -qF 'Caddy is 2.6.2-12+deb13u1, not of the series ' "$work/error"

step "apt reboots by itself at 04:00 when a package asks for it"
test "$(apt-config dump --format '%v%n' Unattended-Upgrade::Automatic-Reboot)" = true
test "$(apt-config dump --format '%v%n' Unattended-Upgrade::Automatic-Reboot-Time)" = 04:00

step "credentials.py encrypts each field in the folder and under the name its unit loads it with"
credentials() { python3 "$credentials" demo; }
decrypt() { systemd-creds decrypt --name="$1" "/etc/credstore.encrypted/$2" -; }
printf 'health_token=t-1\nrestic_password=r-1\ngithub_token=g-1\n' | credentials
test "$(decrypt app_health_token demo/health_token)" = t-1
test "$(decrypt restic_password demo-backup/restic_password)" = r-1
test "$(decrypt github_token demo-deploy/github_token)" = g-1

step "It writes only the fields it reads, and nothing when a line is wrong"
echo 'health_token=t-2' | credentials
test "$(decrypt app_health_token demo/health_token)" = t-2
test "$(decrypt restic_password demo-backup/restic_password)" = r-1
for input in 'health_token=t-3\nnot a field' 'Health=x' 'health_token=' 'a=1\na=2' '# only a comment'; do
    printf '%b\n' "$input" | fails credentials
done
test "$(decrypt app_health_token demo/health_token)" = t-2
for field in database_url turn_secret valkey_url; do
    echo "$field=x" | fails credentials
    grep -qxF "install.py writes $field." "$work/error"
done

step "Valkey listens only on its socket, which only the group of the app opens, with its maxmemory"
socket=/run/valkey-demo/valkey-server.sock
test "$(stat -c '%G %a' "$socket")" = "demo 770"
test "$(runuser -u demo -- valkey-cli -s "$socket" ping)" = PONG
test "$(decrypt app_valkey_url demo/valkey_url)" = "unix://$socket"
fails runuser -u nobody -- valkey-cli -s "$socket" ping
setting() { runuser -u demo -- valkey-cli -s "$socket" --raw config get "$1" | tail -n 1; }
test "$(setting port)" = 0
test "$(setting maxmemory)" = 67108864
test "$(setting maxmemory-policy)" = noeviction
test "$(systemctl is-enabled valkey-server.service || true)" = disabled
test "$(systemctl is-active valkey-server.service || true)" = inactive
test "$(sysctl -n vm.overcommit_memory)" = 1

step "systemd-resolved answers neither LLMNR nor mDNS"
config=$(systemd-analyze cat-config systemd/resolved.conf)
echo "$config" | grep -qx 'LLMNR=no'
echo "$config" | grep -qx 'MulticastDNS=no'

step "The keys of the account live in a file of root, and a weak key fails"
test "$(stat -c '%U %a' /etc/ssh/authorized_keys/operador)" = "root 644"
grep -qF "$(key a)" /etc/ssh/authorized_keys/operador
fails run --key "$(key weak)"
grep -qF 'A 1024 bit RSA key is weak' "$work/error"
fails grep -qF "$(key weak)" /etc/ssh/authorized_keys/operador

step "root has no password, and the account that administers is not one of the app"
test "$(passwd --status root | cut -d ' ' -f 2)" = L
for account in demo demo_owner demo-receiver; do
    fails python3 "$install" demo demo.example 64mb --admin "$account" --key "$(key a)" \
        --key "$(key b)" --owner owner
    grep -qxF "$account is an account of the app, not the one that administers." "$work/error"
done
