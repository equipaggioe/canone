#!/bin/sh
# Runs the Caddyfile and the sites of plantilla/infra in Caddy, with a server on 8000 that counts
# what reaches it: the domain serves the landing at /, the web at /web/ and the panel at /panel/,
# each with the headers of Security Headers, the Permissions-Policy of deploy.py and its charset,
# without Server, X-Powered-By, COEP nor the headers the cheat sheet advises against, /web and
# /panel go to their folder, only the landing is indexed, also under /api/*, a piece without
# index.html serves 200.html at its root and at any other route, one without 200.html answers a
# route that does not exist with its 404.html and a 404, /api/* carries the headers too and
# no-store unless the server set its own Cache-Control, a body over its limit gets 413, by its
# Content-Length or cut by request_body, and never reaches the server whole, UPLOAD_MB raises only the
# limit of multipart, /downloads/ serves the
# installers, and each app of mobile/ from /downloads/<name>, the only one also from /downloads/,
# the log of the landing keeps its pages and the downloads, without the address of the visitor,
# /stats/ reaches GoatCounter only with the session of a superadmin and stays out of the log,
# each piece and /downloads/ go with no-cache, except the files of _app/immutable/, which have a hash
# in their name, and not the page a missing one gets,
# a PWA serves its build at its route with the piece block, its 200.html at a route that
# is not a file, with no-cache and noindex, and stays out of the log of the landing,
# without a landing the root goes to the web, or to the panel without a web, and a path that no
# piece serves answers 404. Caddy signs its own certificates.
#
#     sh caddy.sh <canone>
set -eu
canone=$1
infra=$canone/plantilla/infra
work=$(mktemp -d)
pids=
cleanup() {
    status=$?
    for pid in $pids; do kill "$pid" 2>/dev/null || true; done
    rm -rf "$work"
    exit "$status"
}
trap cleanup EXIT
step() { printf '\n== %s\n' "$*"; }
# The placeholders take the values deploy.py writes, here with geolocation in permissions.
policy=$(python3 - "$infra" <<'EOF'
import sys

sys.path.insert(0, sys.argv[1])
import deploy

print(deploy.policy(["geolocation"]))
EOF
)
sites=$work/caddy/sites
mkdir -p "$sites"
printf '{\n\tlocal_certs\n\tskip_install_trust\n}\n' | cat - "$infra/Caddyfile" > "$work/caddy/Caddyfile"
upload=10MB
# Writes a site of plantilla/infra as deploy.py does: the site in sites/, a piece in sites/app/.
place() {
    target=$sites/app/$(basename "$1" | sed s/PRODUCTO/app/)
    if [ "$(basename "$1")" = PRODUCTO.caddy ]; then target=$sites/app.caddy; fi
    sed -e s/PRODUCTO/app/g -e s/DOMINIO/example.com/g -e "s/PERMISOS/$policy/g" \
        -e "s/SUBIDA/$upload/g" -e "s/ENTRADA/$2/g" "$1" > "$target"
}
# Writes the pieces it receives in a new sites/app/, and reloads Caddy if it runs.
pieces() {
    rm -rf "$sites/app"
    mkdir "$sites/app"
    entry=$1
    shift
    for piece in "$@"; do place "$infra/PRODUCTO-$piece.caddy" "$entry"; done
    if [ -n "$pids" ]; then caddy reload --config "$work/caddy/Caddyfile"; fi
}
place "$infra/PRODUCTO.caddy" ""
pieces "" landing web panel
for piece in web panel landing; do
    mkdir -p "/srv/app/current/$piece"
    echo "$piece" > "/srv/app/current/$piece/index.html"
done
mkdir -p /srv/app/downloads
echo installer > /srv/app/downloads/desktop-linux.bin
# despliegue.md, «Estadísticas»: the folder of the log of the landing, which tmpfiles.d creates.
mkdir -p /var/log/app-stats
log=/var/log/app-stats/access.log
# The server answers 200 with the size of the body it read, and logs each request. It sends
# X-Powered-By, which Caddy takes away, and on /api/cached its own Cache-Control, which Caddy keeps.
# Its /api/stats/access answers as the server of the template: 204 to the session of a superadmin,
# here the cookie superadmin, 403 to another, and 401 without one.
cat > "$work/server.py" <<'EOF'
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def body(self) -> int:
        if self.headers.get("Transfer-Encoding") == "chunked":
            size = 0
            while chunk := int(self.rfile.readline().split(b";")[0], 16):
                size += len(self.rfile.read(chunk))
                self.rfile.readline()
            self.rfile.readline()
            return size
        return len(self.rfile.read(int(self.headers.get("Content-Length", 0))))

    def answer(self) -> None:
        size = self.body()
        print(self.command, self.path, size, file=sys.stderr, flush=True)
        if self.path == "/api/stats/access":
            cookie = self.headers.get("Cookie", "")
            code = 204 if "__Host-session=superadmin" in cookie else 403 if cookie else 401
            self.send_response(code)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        text = str(size).encode()
        self.send_response(200)
        self.send_header("X-Powered-By", "server")
        if self.path == "/api/cached":
            self.send_header("Cache-Control", "max-age=60")
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text)

    do_GET = do_POST = answer

    def log_message(self, *args: object) -> None:
        pass


# With a thread for each connection: Caddy keeps its idle ones open two minutes, and one would hold
# the next request.
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
EOF
python3 "$work/server.py" 8000 2> "$work/server.log" &
pids="$pids $!"
# GoatCounter, on 8002, is the same server, with its own log.
python3 "$work/server.py" 8002 2> "$work/stats.log" &
pids="$pids $!"
caddy run --config "$work/caddy/Caddyfile" > "$work/caddy.log" 2>&1 &
pids="$pids $!"
https() { curl -sk --resolve example.com:443:127.0.0.1 --resolve example.com:80:127.0.0.1 "$@"; }
i=0
until https -o /dev/null https://example.com/; do
    i=$((i + 1))
    if [ "$i" -ge 50 ]; then cat "$work/caddy.log"; exit 1; fi
    sleep 0.2
done
status() { https -o /dev/null -w '%{http_code}' "$@"; }
reached() { grep -c -- "$1" "$work/server.log" || true; }
headers() {
    grep -qix 'strict-transport-security: max-age=63072000; includeSubDomains; preload' "$1"
    grep -qix 'x-content-type-options: nosniff' "$1"
    grep -qix 'x-frame-options: DENY' "$1"
    grep -qix "content-security-policy: frame-ancestors 'none'" "$1"
    grep -qix 'referrer-policy: strict-origin-when-cross-origin' "$1"
    grep -qix 'cross-origin-opener-policy: same-origin' "$1"
    grep -qix 'cross-origin-resource-policy: same-site' "$1"
    grep -qixF "permissions-policy: $policy" "$1"
    # Server and X-Powered-By, COEP, and those the cheat sheet advises against.
    for name in server x-powered-by cross-origin-embedder-policy x-xss-protection expect-ct \
        public-key-pins public-key-pins-report-only x-aspnet-version x-aspnetmvc-version; do
        if grep -qi "^$name:" "$1"; then echo "$name in $1"; exit 1; fi
    done
}
# Asks for a URL and leaves its headers in $work/clean and its body in $work/body.
fetch() {
    https -D "$work/headers" -o "$work/body" "$@"
    tr -d '\r' < "$work/headers" > "$work/clean"
}

step "Each path serves its piece, with the headers and its charset, and only the landing is indexed"
for pair in /:landing /web/:web /panel/:panel; do
    fetch "https://example.com${pair%%:*}"
    test "$(cat "$work/body")" = "${pair#*:}"
    headers "$work/clean"
    grep -qix 'content-type: text/html; charset=utf-8' "$work/clean"
    test "$(grep -i '^cache-control:' "$work/clean")" = 'cache-control: no-cache'
    if [ "${pair#*:}" = landing ]; then
        grep -qix 'x-robots-tag: index, follow' "$work/clean"
    else
        grep -qix 'x-robots-tag: noindex, nofollow' "$work/clean"
    fi
done

step "/web and /panel go to their folder"
for piece in web panel; do
    fetch "https://example.com/$piece"
    grep -qx "location: /$piece/" "$work/clean"
done

step "A file with a hash in its name stays in the browser, and the page a missing one gets does not"
for piece in landing web; do
    mkdir -p "/srv/app/current/$piece/_app/immutable"
    echo hashed > "/srv/app/current/$piece/_app/immutable/start.abc.js"
done
echo version > /srv/app/current/web/_app/version.json
for path in _app/immutable/start.abc.js web/_app/immutable/start.abc.js; do
    fetch "https://example.com/$path"
    test "$(cat "$work/body")" = hashed
    test "$(grep -i '^cache-control:' "$work/clean")" = 'cache-control: public, max-age=31536000, immutable'
done
echo fallback > /srv/app/current/web/200.html
for path in _app/version.json _app/immutable/old.js login; do
    fetch "https://example.com/web/$path"
    test "$(grep -i '^cache-control:' "$work/clean")" = 'cache-control: no-cache'
done
rm /srv/app/current/web/200.html

step "A piece without index.html serves 200.html at its root and at any other route"
rm /srv/app/current/panel/index.html
echo fallback > /srv/app/current/panel/200.html
test "$(https https://example.com/panel/)" = fallback
test "$(https https://example.com/panel/login)" = fallback
test "$(https https://example.com/)" = landing

step "A piece without 200.html answers a route that does not exist with its 404.html, a 404 and the headers"
echo missing > /srv/app/current/landing/404.html
code=$(https -D "$work/headers" -o "$work/body" -w '%{http_code}' https://example.com/nothing)
test "$code" = 404
test "$(cat "$work/body")" = missing
tr -d '\r' < "$work/headers" > "$work/clean"
headers "$work/clean"
grep -qix 'content-type: text/html; charset=utf-8' "$work/clean"
grep -qix 'x-robots-tag: index, follow' "$work/clean"
test "$(https https://example.com/)" = landing
# A prerendered page with data: page.html, and page/ with its __data.json.
echo privacy > /srv/app/current/landing/privacy.html
mkdir /srv/app/current/landing/privacy
echo '{}' > /srv/app/current/landing/privacy/__data.json
test "$(https https://example.com/privacy)" = privacy
test "$(https https://example.com/privacy/__data.json)" = '{}'
# A page built as a folder with its index.html.
mkdir /srv/app/current/landing/help
echo help > /srv/app/current/landing/help/index.html
test "$(https https://example.com/help)" = help
# Without 404.html either, Caddy answers 404 with no page.
test "$(status https://example.com/web/nothing)" = 404
# With 200.html, a route that does not exist is still the fallback's.
test "$(https https://example.com/panel/nothing)" = fallback

step "/api/* reaches the server with the headers, and is not cached nor indexed"
fetch https://example.com/api/ping
headers "$work/clean"
grep -qix 'cache-control: no-store' "$work/clean"
grep -qix 'x-robots-tag: noindex, nofollow' "$work/clean"
test "$(reached 'GET /api/ping')" = 1

step "A Cache-Control of the server stays"
fetch https://example.com/api/cached
grep -qix 'cache-control: max-age=60' "$work/clean"
if grep -qix 'cache-control: no-store' "$work/clean"; then exit 1; fi

step "A body up to its limit reaches the server: 1 MB, and 10 MB in multipart"
head -c 1000000 /dev/zero > "$work/1mb"
head -c 9999000 /dev/zero > "$work/10mb"
test "$(status -H 'Content-Type: application/json' --data-binary @"$work/1mb" https://example.com/api/small)" = 200
test "$(reached 'POST /api/small 1000000')" = 1
test "$(status -F file=@"$work/10mb" https://example.com/api/upload)" = 200
test "$(reached 'POST /api/upload')" = 1

step "Over the limit, 413 by its Content-Length, and nothing reaches the server"
head -c 1000001 /dev/zero > "$work/1mb+"
head -c 10000001 /dev/zero > "$work/10mb+"
test "$(status -H 'Content-Type: application/json' --data-binary @"$work/1mb+" https://example.com/api/big)" = 413
test "$(status -F file=@"$work/10mb+" https://example.com/api/huge)" = 413
test "$(reached /api/big)" = 0
test "$(reached /api/huge)" = 0

step "Over the limit without a Content-Length, request_body cuts it with 413"
test "$(status --http1.1 -H 'Content-Type: application/json' -H 'Transfer-Encoding: chunked' --data-binary @"$work/1mb+" https://example.com/api/chunked)" = 413
if grep -q 'POST /api/chunked 1000001' "$work/server.log"; then exit 1; fi

step "UPLOAD_MB raises the limit of multipart, and only that one"
upload=11MB
place "$infra/PRODUCTO.caddy" ""
caddy reload --config "$work/caddy/Caddyfile"
head -c 11000001 /dev/zero > "$work/11mb+"
test "$(status -F file=@"$work/10mb+" https://example.com/api/raised)" = 200
test "$(reached 'POST /api/raised')" = 1
test "$(status -F file=@"$work/11mb+" https://example.com/api/over)" = 413
test "$(reached /api/over)" = 0
test "$(status -H 'Content-Type: application/json' --data-binary @"$work/1mb+" https://example.com/api/json)" = 413
upload=10MB
place "$infra/PRODUCTO.caddy" ""
caddy reload --config "$work/caddy/Caddyfile"

step "/downloads/ serves the installers"
fetch https://example.com/downloads/desktop-linux.bin
test "$(cat "$work/body")" = installer
grep -qix 'cache-control: no-cache' "$work/clean"

step "The log of the landing has its pages and the downloads, without the address of the visitor"
mkdir -p /srv/app/current/landing/_app
echo 'x' > /srv/app/current/landing/_app/start.js
https -o /dev/null -H 'X-Forwarded-For: 203.0.113.9' -H 'Forwarded: for=203.0.113.9' \
    -H 'X-Real-IP: 203.0.113.9' -H 'Cookie: __Host-session=secret' \
    -H 'Authorization: Bearer secret' -H 'Referer: https://l.facebook.com/' \
    'https://example.com/help?utm_source=whatsapp'
https -o /dev/null https://example.com/privacy.html
https -o /dev/null https://example.com/_app/start.js
https -o /dev/null https://example.com/web/
https -o /dev/null https://example.com/api/ping
grep -qF '"uri":"/help?utm_source=whatsapp"' "$log"
grep -qF '"Referer":["https://l.facebook.com/"]' "$log"
grep -qF '"uri":"/privacy.html"' "$log"
grep -qF '"uri":"/downloads/desktop-linux.bin"' "$log"
for text in remote_ip client_ip remote_port 203.0.113.9 X-Forwarded-For Forwarded X-Real-Ip \
    Cookie Authorization secret '"uri":"/_app' '"uri":"/web' '"uri":"/api' '"uri":"/panel'; do
    if grep -qF "$text" "$log"; then echo "$text in $log"; exit 1; fi
done
test "$(stat -c %a "$log")" = 640

step "/stats/ reaches GoatCounter only with the session of a superadmin, and stays out of the log"
test "$(status https://example.com/stats/)" = 401
test "$(status -H 'Cookie: __Host-session=user' https://example.com/stats/)" = 403
test "$(grep -c . "$work/stats.log" || true)" = 0
fetch -H 'Cookie: __Host-session=superadmin' https://example.com/stats/settings
headers "$work/clean"
grep -qix 'x-robots-tag: noindex, nofollow' "$work/clean"
grep -qx 'GET /stats/settings 0' "$work/stats.log"
test "$(status -H 'Cookie: __Host-session=superadmin' -d x=1 https://example.com/stats/save)" = 200
grep -qx 'POST /stats/save 3' "$work/stats.log"
fetch https://example.com/stats
grep -qx 'location: /stats/' "$work/clean"
if grep -qF '"uri":"/stats' "$log"; then echo "/stats in $log"; exit 1; fi

step "Each app of mobile/ downloads from /downloads/<name>, and the only one from /downloads/ too"
# Writes the paths of deploy.py for the apps it receives, and reloads Caddy.
downloads() {
    python3 - "$infra" "$@" > "$sites/app/app-downloads.caddy" <<'EOF'
import sys

sys.path.insert(0, sys.argv[1])
import deploy

print(deploy.downloads_site([f"{piece}.apk" for piece in sys.argv[2:]]), end="")
EOF
    caddy reload --config "$work/caddy/Caddyfile"
}
goes() {
    fetch "$1"
    grep -qx "location: $2" "$work/clean"
    headers "$work/clean"
}
downloads mobile-customer mobile-vendor
goes https://example.com/downloads/customer /downloads/mobile-customer.apk
goes https://example.com/downloads/vendor /downloads/mobile-vendor.apk
test "$(status https://example.com/downloads/)" = 404
downloads mobile-customer
goes https://example.com/downloads/ /downloads/mobile-customer.apk
goes https://example.com/downloads /downloads/mobile-customer.apk
goes https://example.com/downloads/customer /downloads/mobile-customer.apk
downloads mobile
goes https://example.com/downloads/ /downloads/mobile.apk
rm "$sites/app/app-downloads.caddy"

step "A PWA serves its build at its route, 200.html at a route of the app, with no-cache and noindex, out of the log"
mkdir -p /srv/app/current/mobile-customer/assets
echo pwa > /srv/app/current/mobile-customer/index.html
echo fallback > /srv/app/current/mobile-customer/200.html
echo asset > /srv/app/current/mobile-customer/assets/app.mjs
python3 - "$infra" > "$sites/app/app-pwa-customer.caddy" <<'EOF'
import sys

sys.path.insert(0, sys.argv[1])
import deploy

print(deploy.pwa_site("app", "mobile-customer", "customer"), end="")
EOF
caddy reload --config "$work/caddy/Caddyfile"
for pair in /customer/:pwa /customer/account:fallback /customer/map/vendors/1:fallback /customer/assets/app.mjs:asset; do
    fetch "https://example.com${pair%%:*}"
    test "$(cat "$work/body")" = "${pair#*:}"
    headers "$work/clean"
    grep -qix 'cache-control: no-cache' "$work/clean"
    grep -qix 'x-robots-tag: noindex, nofollow' "$work/clean"
done
grep -qix 'content-type: text/javascript; charset=utf-8' "$work/clean"
fetch https://example.com/customer
grep -qx 'location: /customer/' "$work/clean"
if grep -qF '"uri":"/customer' "$log"; then echo "/customer in $log"; exit 1; fi
rm "$sites/app/app-pwa-customer.caddy"
caddy reload --config "$work/caddy/Caddyfile"
test "$(status https://example.com/customer/)" = 404

step "Without a landing, the root goes to the web, and a path that no piece serves answers 404"
pieces web root web panel
fetch https://example.com/
grep -qx 'location: /web/' "$work/clean"
headers "$work/clean"
test "$(status https://example.com/nothing)" = 404
test "$(https https://example.com/web/)" = web

step "Without a landing nor a web, the root goes to the panel"
pieces panel root panel
fetch https://example.com/
grep -qx 'location: /panel/' "$work/clean"

step "Without pieces, the root answers 404 and /api/* still reaches the server"
pieces ""
test "$(status https://example.com/)" = 404
test "$(status https://example.com/api/alone)" = 200
test "$(reached 'GET /api/alone')" = 1
