#!/bin/sh
# Runs install.py --central on a Debian 13 with systemd running: the end of the tunnel comes up with
# its key, which a second run keeps, and its receiver listens only there; the program applies the
# [Peer] the app writes, each time it writes them and each time the interface comes up, takes those
# it no longer names, and refuses a file with any other line; a machine in another namespace sends
# its journal through the tunnel, and it arrives in the file of its address; each day the copy
# closes in a folder of its date, what comes after goes to a new one, and the days past 365 go;
# --central with --logs
# fails, and so does a run without --central on a machine that receives; uninstall.py machine takes
# it all.
#
#     sh central.sh <canone>
set -eu
install=$1/plantilla/infra/install.py
logs=$1/plantilla/infra/logs.conf
work=$(mktemp -d)
peers=/var/lib/demo/peers
# The tunnel of the product goes under /etc/wireguard/, as logs.sh does.
keys=/etc/wireguard/canone-central
cleanup() {
    status=$?
    ip netns del product 2>/dev/null || true
    rm -rf "$work" "$keys"
    exit "$status"
}
trap cleanup EXIT
step() { printf '\n== %s\n' "$*"; }
fails() { if "$@" 2> "$work/error"; then exit 1; fi; }
for name in a b s1 s2; do ssh-keygen -q -t ed25519 -N '' -f "$work/$name"; done
run() {
    python3 "$install" demo demo.example 64mb --admin operador \
        --key "$(cat "$work/a.pub")" --key "$(cat "$work/b.pub")" \
        --signer "$(cat "$work/s1.pub")" --signer "$(cat "$work/s2.pub")" --owner owner "$@"
}
# An account that already administers: install.py only adds its keys, and asks no password.
id operador > /dev/null 2>&1 || useradd --create-home --groups sudo operador
# Write the peers as the app does, as its account: a draft, then a rename.
publish() {
    runuser -u demo -- sh -c "cat > $peers/peers.conf.new && mv $peers/peers.conf.new $peers/peers.conf"
}
# Wait until the interface has a key among its peers, or does not.
peered() {
    i=0
    while :; do
        if wg show central peers | grep -qxF "$1"; then found=yes; else found=no; fi
        if [ "$found" = "$2" ]; then return 0; fi
        i=$((i + 1))
        if [ "$i" -ge 30 ]; then
            echo "the peer $1 should be there: $2"
            ls -la "$peers"
            systemctl status --no-pager demo-peers.path demo-peers.service || true
            exit 1
        fi
        sleep 1
    done
}

step "--central with --logs fails"
fails run --central --logs central.demo.example:51820 --logs-key "$(wg genkey | wg pubkey)" \
    --logs-ip 10.77.0.2
grep -qF 'sends none with --logs' "$work/error"

step "install.py --central brings up the end of the tunnel, its receiver and the folder of the peers"
run --central > "$work/out"
key=$(sed -n 's/^The key of the central log, for --logs-key: //p' "$work/out")
test "$(wg show central public-key)" = "$key"
test "$(wg show central listen-port)" = 51820
ip -4 addr show central | grep -qF 10.77.0.1/24
test "$(stat -c '%a' /etc/wireguard/central.conf)" = 600
test "$(stat -c '%U %a' "$peers")" = 'demo 750'
systemctl is-active --quiet systemd-journal-remote.socket
ss -ltnH | grep -qF 10.77.0.1:19532
systemctl is-active --quiet demo-peers.path
test -e /etc/nftables.d/central.nft
grep -qxF "ReadWritePaths=$peers" /etc/systemd/system/demo.service.d/central.conf
grep -qxF SocketBindDeny=udp:51820 /etc/systemd/system/coturn.service.d/demo.conf

step "A second run keeps the key"
run --central > /dev/null
test "$(wg show central public-key)" = "$key"

step "The app writes a [Peer], and the interface takes it"
mkdir -m 700 "$keys"
(umask 077 && wg genkey > "$keys/product.key")
product=$(wg pubkey < "$keys/product.key")
printf '# by the app\n\n[Peer]\nPublicKey = %s\nAllowedIPs = 10.77.0.2/32\n' "$product" | publish
peered "$product" yes

step "The peers come back when the interface comes up again"
systemctl restart wg-quick@central.service
peered "$product" yes

step "A file with another line, or an address out of the tunnel, changes nothing"
other=$(wg genkey | wg pubkey)
printf '[Peer]\nPublicKey = %s\nAllowedIPs = 10.77.0.3/32\nEndpoint = 192.0.2.9:1\n' "$other" |
    publish
printf '[Interface]\nListenPort = 1\n' | publish
printf '[Peer]\nPublicKey = %s\nAllowedIPs = 0.0.0.0/0\n' "$other" | publish
sleep 5
peered "$product" yes
peered "$other" no
test "$(wg show central listen-port)" = 51820

step "A [Peer] the app no longer names leaves the interface"
printf '# by the app\n' | publish
peered "$product" no

step "A machine sends its journal through the tunnel, and it arrives in the file of its address"
printf '[Peer]\nPublicKey = %s\nAllowedIPs = 10.77.0.2/32\n' "$product" | publish
ip netns add product
ip -n product link set lo up
ip link add to-product type veth peer name product netns product
ip addr add 192.0.2.2/24 dev to-product
ip link set to-product up
ip -n product addr add 192.0.2.1/24 dev product
ip -n product link set product up
sed -e "s|LLAVE|$(cat "$keys/product.key")|" -e "s|TUNEL|10.77.0.2|" \
    -e "s|CENTRAL|$key|" -e "s|EXTREMO|192.0.2.2:51820|" "$logs" > "$keys/logs.conf"
ip netns exec product wg-quick up "$keys/logs.conf"
printf '__REALTIME_TIMESTAMP=%s000000\n__MONOTONIC_TIMESTAMP=1\n_BOOT_ID=%s\nMESSAGE=%s\n\n' \
    "$(date +%s)" "$(tr -d - < /proc/sys/kernel/random/boot_id)" through-the-tunnel |
    /usr/lib/systemd/systemd-journal-remote --output="$work/product.journal" -
timeout --signal=KILL 20 ip netns exec product /usr/lib/systemd/systemd-journal-upload \
    --url=http://10.77.0.1:19532 --file="$work/product.journal" --save-state="$work/state" \
    --follow=no
ls /var/log/journal/remote | grep -q '^remote-10\.77\.0\.2'
journalctl --directory=/var/log/journal/remote --output=cat MESSAGE=through-the-tunnel |
    grep -qxF through-the-tunnel

step "Each day the copy closes in the folder of its date, and the days past 365 go"
days=/var/log/journal/remote-days
today=$(date -u +%F)
kept=$(date -u -d '364 days ago' +%F)
gone=$(date -u -d '365 days ago' +%F)
mkdir -p "$days/$kept" "$days/$gone" "$days/not-a-date"
systemctl is-active --quiet demo-journal-days.timer
systemctl start demo-journal-days.service
journalctl --directory="$days/$today" --output=cat MESSAGE=through-the-tunnel |
    grep -qxF through-the-tunnel
test ! -e "$days/$gone"
test -d "$days/$kept"
test -d "$days/not-a-date"
test ! -e /var/log/journal/remote
systemctl is-active --quiet systemd-journal-remote.socket
# What the machine sends after goes to a new folder.
printf '__REALTIME_TIMESTAMP=%s000000\n__MONOTONIC_TIMESTAMP=2\n_BOOT_ID=%s\nMESSAGE=%s\n\n' \
    "$(date +%s)" "$(tr -d - < /proc/sys/kernel/random/boot_id)" after-the-day |
    /usr/lib/systemd/systemd-journal-remote --output="$work/after.journal" -
timeout --signal=KILL 20 ip netns exec product /usr/lib/systemd/systemd-journal-upload \
    --url=http://10.77.0.1:19532 --file="$work/after.journal" --follow=no
test "$(journalctl --directory=/var/log/journal/remote --output=cat)" = after-the-day
# A second run the same day keeps the folder of today, and the new one waits for tomorrow.
systemctl start demo-journal-days.service
journalctl --directory=/var/log/journal/remote --output=cat | grep -qxF after-the-day

step "A run without --central fails on a machine that receives"
fails run
grep -qF 'needs --central' "$work/error"

step "uninstall.py machine takes the end of the tunnel, its receiver and the program"
python3 "$1/plantilla/infra/uninstall.py" demo machine > /dev/null
for path in /etc/wireguard/central.conf /etc/nftables.d/central.nft /usr/local/lib/demo/peers \
    /usr/local/lib/demo/journal-days /etc/systemd/system/demo-journal-days.timer \
    /etc/systemd/system/systemd-journal-remote.socket.d/demo.conf \
    /etc/systemd/system/systemd-journal-remote.service.d/demo.conf \
    /etc/systemd/system/coturn.service.d/demo.conf \
    /etc/tmpfiles.d/demo-central.conf /etc/systemd/system/demo-peers.path "$peers"; do
    if [ -e "$path" ]; then echo "$path is still there"; exit 1; fi
done
if systemctl is-active --quiet wg-quick@central.service; then exit 1; fi
