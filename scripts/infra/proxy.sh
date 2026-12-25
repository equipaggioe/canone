#!/bin/sh
# Runs the Caddyfile of plantilla/infra in Caddy with the proxy.caddy that install.py --proxy
# writes, behind a proxy at 127.0.0.1, with a server on 8000 that answers the address it gets:
# from the proxy, the address of the PROXY header, v2, reaches the server in X-Forwarded-For, by
# HTTPS, and HTTP goes to HTTPS with 308; the LOCAL header of a health check is taken; a PROXY
# header from another address is cut, by HTTP and by HTTPS; a connection without a header is
# served with its own address. Also, that install.py without --proxy deletes proxy.caddy, and that
# proxies.py prints each address that opens with a PROXY header and not another, with 443 free and
# with Caddy on it. Caddy signs its own certificates.
#
#     sh proxy.sh <canone>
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
caddy=$work/caddy
mkdir -p "$caddy/sites/app"
cp "$infra/Caddyfile" "$caddy/Caddyfile"
sed -e s/PRODUCTO/app/g -e s/DOMINIO/example.com/g -e 's/PERMISOS/geolocation=()/g' -e s/SUBIDA/10MB/g \
    "$infra/PRODUCTO.caddy" > "$caddy/sites/app.caddy"
# The proxy.caddy of install.py, written in nat/ next to the Caddyfile, and without --proxy deleted.
python3 - "$infra" "$caddy/nat/proxy.caddy" <<'EOF'
import ipaddress
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import install

install.PROXY = Path(sys.argv[2])
install.write_proxy([])
assert not install.PROXY.exists()
install.write_proxy([ipaddress.ip_network("192.0.2.1"), ipaddress.ip_network("127.0.0.1/32")])
assert "allow 192.0.2.1/32 127.0.0.1/32\n" in install.PROXY.read_text(encoding="utf-8")
EOF
# The global block of proxy.caddy is the first one of the Caddyfile: the certificates go in it.
sed -i 's/^{$/{\n\tlocal_certs\n\tskip_install_trust/' "$caddy/nat/proxy.caddy"
# The server answers 200 with the address of the visitor and the scheme Caddy hands it.
cat > "$work/server.py" <<'EOF'
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        text = f"{self.headers['X-Forwarded-For']} {self.headers['X-Forwarded-Proto']}".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text)

    def log_message(self, *args: object) -> None:
        pass


HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
EOF
# Connects to an address, sends the PROXY v2 header of a visitor, a LOCAL one or none, and asks for
# a path by HTTP or HTTPS. Prints the status and the Location or the body, or cut if Caddy closed.
cat > "$work/send.py" <<'EOF'
import socket
import ssl
import struct
import sys

address, scheme, header, path = sys.argv[1:5]
port = 443 if scheme == "https" else 80
SIGNATURE = b"\r\n\r\n\x00\r\nQUIT\n"
if header == "none":
    prefix = b""
elif header == "local":
    prefix = SIGNATURE + bytes([0x20, 0x00]) + struct.pack("!H", 0)
else:
    block = socket.inet_aton(header) + socket.inet_aton("192.0.2.10") + struct.pack("!HH", 50000, port)
    prefix = SIGNATURE + bytes([0x21, 0x11]) + struct.pack("!H", len(block)) + block
answer = b""
try:
    connection = socket.create_connection((address, port), timeout=5)
    connection.sendall(prefix)
    if scheme == "https":
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        connection = context.wrap_socket(connection, server_hostname="example.com")
    request = f"GET {path} HTTP/1.1\r\nHost: example.com\r\nConnection: close\r\n\r\n"
    connection.sendall(request.encode())
    while chunk := connection.recv(65536):
        answer += chunk
except (OSError, ssl.SSLError):
    pass
if not answer:
    print("cut")
    sys.exit()
head, _, body = answer.partition(b"\r\n\r\n")
lines = head.decode().split("\r\n")
location = [line.split(":", 1)[1].strip() for line in lines if line.lower().startswith("location:")]
print(lines[0].split()[1], *location, body.decode())
EOF
# An address of the machine that is not the loopback: the one it goes out by.
other=$(python3 -c '
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.connect(("192.0.2.1", 9))
print(s.getsockname()[0])')
send() { python3 "$work/send.py" "$@"; }

# Runs proxies.py while each address sends a header or none, and checks it prints the ones with one.
proxies() {
    expected=$1
    shift
    python3 "$infra/proxies.py" --seconds 3 > "$work/proxies.out" &
    watcher=$!
    sleep 0.5
    while [ $# -gt 0 ]; do
        send "$1" https "$2" / > /dev/null
        shift 2
    done
    wait "$watcher"
    found=$(sort "$work/proxies.out" | tr '\n' ' ')
    expected=$(printf '%s\n' $expected | sort | tr '\n' ' ')
    if [ "$found" != "$expected" ]; then
        echo "proxies.py printed «$found», not «$expected»"
        exit 1
    fi
}

step "proxies.py, with 443 free, prints each address that opens with a PROXY header, not another"
proxies "127.0.0.1 $other" 127.0.0.1 local "$other" local
proxies 127.0.0.1 127.0.0.1 local "$other" none

python3 "$work/server.py" &
pids="$pids $!"
caddy run --config "$caddy/Caddyfile" > "$work/caddy.log" 2>&1 &
pids="$pids $!"
i=0
until [ "$(send 127.0.0.1 https 198.51.100.7 /api/ready)" != cut ]; do
    i=$((i + 1))
    if [ "$i" -ge 50 ]; then cat "$work/caddy.log"; exit 1; fi
    sleep 0.2
done
expect() {
    found=$(send "$1" "$2" "$3" "$4")
    if [ "$found" != "$5" ]; then
        echo "$*: got «$found»"
        cat "$work/caddy.log"
        exit 1
    fi
}

step "proxies.py, with Caddy on 443, reads the packets: each address with a PROXY header, not another"
proxies "127.0.0.1 $other" 127.0.0.1 local "$other" local
proxies 127.0.0.1 127.0.0.1 local "$other" none

step "From the proxy, the address of the header reaches the server by HTTPS"
expect 127.0.0.1 https 198.51.100.7 /api/who "200 198.51.100.7 https"

step "From the proxy, HTTP goes to HTTPS with 308"
expect 127.0.0.1 http 198.51.100.7 /api/who "308 https://example.com/api/who "

step "The LOCAL header of a health check is taken, with the address of the proxy"
expect 127.0.0.1 https local /api/who "200 127.0.0.1 https"
expect 127.0.0.1 http local /api/who "308 https://example.com/api/who "

step "A PROXY header from another address is cut, by HTTPS and by HTTP: $other"
expect "$other" https 198.51.100.7 /api/who cut
expect "$other" http 198.51.100.7 /api/who cut

step "Without a header, a connection is served with its own address"
expect "$other" https none /api/who "200 $other https"
expect "$other" http none /api/who "308 https://example.com/api/who "

printf '\nAll the checks passed.\n'
