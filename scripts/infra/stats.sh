#!/bin/sh
# Runs install.py with a landing on a Debian 13 with systemd running and GoatCounter installed:
# GoatCounter counts the pages and the downloads of the log of Caddy, and not the files of the
# pages, the errors, the other methods nor the bots; it keeps totals, with no address of the
# visitor, and keeps counting after the log rolls; the first run prints the password of the panel,
# which answers on loopback under /stats, shows its dashboard without it and asks it for the
# settings, and the next ones keep the settings of the panel and give the import a new key; the
# backup takes its dump, which pg_restore --clean brings back; without a landing its units go and
# its data stays; and uninstall.py app takes its database, its account and its log.
#
#     sh stats.sh <canone>
set -eu
infra=$1/plantilla/infra
work=$(mktemp -d)
log=/var/log/demo-stats/access.log
cleanup() {
    status=$?
    if [ "$status" -ne 0 ]; then
        if [ -f "$work/error" ]; then cat "$work/error"; fi
        journalctl --no-pager -n 60 -u demo-stats.service -u demo-stats-import.service || true
    fi
    rm -rf "$work"
    exit "$status"
}
trap cleanup EXIT
step() { printf '\n== %s\n' "$*"; }
not() { if "$@"; then echo "should have failed: $*"; exit 1; fi; }
for name in a b s1 s2; do ssh-keygen -q -t ed25519 -N '' -f "$work/$name"; done
key() { cat "$work/$1.pub"; }
install() {
    python3 "$infra/install.py" demo demo.example 64mb --admin operador --key "$(key a)" \
        --key "$(key b)" --signer "$(key s1)" --signer "$(key s2)" --owner owner "$@"
}
id operador > /dev/null 2>&1 || useradd --create-home --groups sudo operador
stats() { runuser -u postgres -- psql -X -At -d demo_stats -c "$1"; }
# The total of a path, in the counts GoatCounter keeps.
total() {
    stats "SELECT coalesce(sum(total), 0) FROM hit_counts JOIN paths USING (path_id) WHERE path = '$1'"
}
# Waits until the path reaches its total: GoatCounter stores what it counts every 10 seconds.
counts() {
    i=0
    until [ "$(total "$1")" = "$2" ]; do
        i=$((i + 1))
        if [ "$i" -ge 60 ]; then echo "$1 counts $(total "$1"), not $2"; exit 1; fi
        sleep 1
    done
}
# Appends a line to the log as Caddy writes it, with the filter of the landing, as caddy.
request() {
    method=$1 uri=$2 status=$3 type=$4 agent=$5
    printf '{"level":"info","ts":%s,"logger":"http.log.access.log0","msg":"handled request","request":{"proto":"HTTP/2.0","method":"%s","host":"demo.example","uri":"%s","headers":{"User-Agent":["%s"],"Accept-Language":["es-MX,es;q=0.9"],"Referer":["https://l.facebook.com/"]}},"bytes_read":0,"user_id":"","duration":0.001,"size":14,"status":%s,"resp_headers":{"Content-Type":["%s"]}}\n' \
        "$(date +%s.%N)" "$method" "$uri" "$agent" "$status" "$type" |
        runuser -u caddy -- sh -c "cat >> $log"
}
phone='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
bot='Googlebot/2.1 (+http://www.google.com/bot.html)'
html='text/html; charset=utf-8'

step "The first run creates the panel and prints its password"
install > "$work/out"
grep -q '^The panel of the statistics: operador@demo.example, with the password ' "$work/out"
password=$(sed -n 's/^The panel of the statistics: .*, with the password //p' "$work/out")
systemctl is-active --quiet demo-stats.service demo-stats-import.service
test "$(stats "SELECT settings->>'data_retention', settings->>'collect', settings->>'public' FROM sites")" = '760|6|public'
test "$(stat -c '%U %G %a' /var/log/demo-stats)" = 'caddy demo_stats 2750'

step "It counts the pages and the downloads, and not the files, the errors, POST nor the bots"
# The import follows the end of the log once it runs.
sleep 2
request GET '/?utm_source=whatsapp&utm_campaign=launch' 200 "$html" "$phone"
request GET /help 200 "$html" "$phone"
request GET /downloads/mobile.apk 200 application/vnd.android.package-archive "$phone"
request GET /_app/immutable/start.js 200 text/javascript "$phone"
request GET /nothing 404 "$html" "$phone"
request POST /help 200 "$html" "$phone"
request GET /help 200 "$html" "$bot"
counts / 1
counts /help 1
counts /downloads/mobile.apk 1
test "$(total /_app/immutable/start.js)" = 0
test "$(total /nothing)" = 0
test "$(stats "SELECT name FROM campaigns")" = launch

step "It keeps totals, with no visit and no address of the visitor"
test "$(stats 'SELECT count(*) FROM hits')" = 0
test "$(stats "SELECT count(*) FROM location_stats WHERE location <> ''")" = 0

step "It keeps counting after the log rolls"
mv "$log" "${log%.log}-$(date +%Y-%m-%dT%H-%M-%S.000).log"
runuser -u caddy -- sh -c "umask 027; : > $log"
sleep 2
request GET /help 200 "$html" "$phone"
counts /help 2

step "The panel answers on loopback under /stats: the dashboard without the password, the settings with it"
panel() { curl -s -o /dev/null -w '%{http_code} %{redirect_url}' "$@"; }
test "$(panel http://localhost:8002/stats/)" = '200 '
test "$(panel http://localhost:8002/stats/settings/main)" = '303 http://localhost:8002/stats/user/new'
curl -s -D "$work/headers" -o /dev/null --data-urlencode email=operador@demo.example \
    --data-urlencode "password=$password" http://localhost:8002/stats/user/requestlogin
cookie=$(sed -n 's/^Set-Cookie: \(key=[^;]*\);.*/\1/p' "$work/headers")
test -n "$cookie"
test "$(panel -H "Cookie: $cookie" http://localhost:8002/stats/settings/main)" = '200 '
test "$(ss -Hltn 'sport = :8002' | awk '{print $4}')" = 127.0.0.1:8002

step "A new run keeps the settings of the panel and gives the import a new key"
stats "UPDATE sites SET settings = settings || '{\"data_retention\": 100}'" > /dev/null
before=$(stats "SELECT token FROM api_tokens WHERE name = 'import'")
install > "$work/out"
not grep -q 'The panel of the statistics' "$work/out"
test "$(stats "SELECT settings->>'data_retention' FROM sites")" = 100
test "$(stats "SELECT token FROM api_tokens WHERE name = 'import'")" != "$before"
sleep 2
request GET /help 200 "$html" "$phone"
counts /help 3

step "The backup takes the dump of the statistics"
systemctl cat demo-backup.service | grep -q '/var/lib/demo-stats-dump'
systemctl start demo-stats-dump.service
test -s /var/lib/demo-stats-dump/demo_stats.dump

step "pg_restore --clean brings the dump back, and install.py gives the import a key of it"
sleep 2
request GET /help 200 "$html" "$phone"
counts /help 4
systemctl stop demo-stats-import.service demo-stats.service
runuser -u demo_stats -- pg_restore --clean --if-exists --single-transaction --dbname=demo_stats \
    /var/lib/demo-stats-dump/demo_stats.dump
test "$(total /help)" = 3
install > /dev/null
sleep 2
request GET /help 200 "$html" "$phone"
counts /help 4

step "Without a landing its units go, and its data stays"
install --without landing > /dev/null
not systemctl is-active --quiet demo-stats.service
test ! -e /etc/systemd/system/demo-stats.service
test ! -e /etc/systemd/system/demo-stats-import.service
test ! -e /etc/systemd/system/demo-backup.service.d/stats.conf
test ! -e /etc/credstore.encrypted/demo-stats
test "$(total /help)" = 4
install > /dev/null
systemctl is-active --quiet demo-stats.service demo-stats-import.service

step "uninstall.py app takes its database, its account and its log"
python3 "$infra/uninstall.py" demo app > /dev/null
test -z "$(runuser -u postgres -- psql -X -At -c "SELECT 1 FROM pg_database WHERE datname = 'demo_stats'")"
not id demo_stats > /dev/null 2>&1
test ! -e /var/log/demo-stats
test ! -e /etc/sysusers.d/demo-stats.conf
