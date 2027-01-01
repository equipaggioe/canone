#!/bin/sh
# Runs plantilla/pruebas/server.py on the server of plantilla/, as whoever takes screenshots or
# tests an app does (pruebas.md, «Servidor de ejemplo»): it serves the example data with the roles
# of production, goes back to it with POST /reset, and leaves nothing when its input closes.
#
#     sh sample.sh <canone>
#
# It needs what plantilla/pruebas/setup.sh installs, as root.
set -eu
canone=$(realpath "$1")
work=$(mktemp -d)
app=producto
launched=
cleanup() {
    status=$?
    exec 3>&-
    if [ -n "$launched" ]; then wait "$launched" || true; fi
    rm -rf "$work"
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

repo=$work/$app
mkdir "$repo"
(cd "$canone/plantilla" && git -c safe.directory='*' ls-files -co --exclude-standard server | tar -cf - -T -) |
    tar -xf - -C "$repo"
grep -rl PRODUCTO "$repo" | xargs sed -i "s/PRODUCTO/$app/g"
# A tenant named after the moment, and a division of it, which RLS holds.
cat > "$repo/server/src/app/mock_data/tenant.py" <<'EOF'
"""Write a tenant, named after the moment."""

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession


async def seed_tenant(session: AsyncSession) -> None:
    """Write the tenant, and a division of it."""
    await session.execute(sa.text("INSERT INTO tenant (name) VALUES (now()::text)"))
    await session.execute(
        sa.text("INSERT INTO division (tenant_id, name) SELECT id, 'sample' FROM tenant")
    )
EOF
git -C "$repo" init -q
# Each word is a port.
# shellcheck disable=SC2046
set -- $(python3 -c '
import socket

probes = [socket.create_server(("127.0.0.1", 0)) for _ in range(2)]
print(*(probe.getsockname()[1] for probe in probes))
')
port=$1
control=$2

mkfifo "$work/input"
python3 "$canone/plantilla/pruebas/server.py" "$repo" --port "$port" --control "$control" --credentials \
    < "$work/input" > "$work/log" 2>&1 &
launched=$!
exec 3> "$work/input"
# A credential by its input, and the empty line that ends them.
printf 'health_token=given\n\n' >&3
for _ in $(seq 240); do
    if grep -q '^Ready on ' "$work/log"; then break; fi
    if ! kill -0 "$launched" 2>/dev/null; then break; fi
    sleep 0.5
done
if ! grep -qx "Ready on http://localhost:$port" "$work/log"; then cat "$work/log"; exit 1; fi

test "$(cat "/testing/$app-server/$app/app_health_token")" = given
curl -fsS "http://localhost:$port/api/health"
echo "It serves the example data: ok"

if python3 "$canone/plantilla/pruebas/server.py" "$repo" --port 0 --control 0 < /dev/null > "$work/second" 2>&1; then
    echo "A second one started" >&2
    exit 1
fi
grep -q 'already running' "$work/second"
echo "A second one does not start: ok"

reset() {
    curl -fsS -X POST "http://localhost:$control/reset" |
        python3 -c 'import json, sys; print(json.load(sys.stdin)["cookie"])'
}
tenants() {
    curl -fsS -H "Cookie: __Host-session=$1" "http://localhost:$port/api/tenants"
}
first=$(tenants "$(reset)")
second=$(tenants "$(reset)")
python3 - "$first" "$second" <<'EOF'
import json
import sys

first, second = (json.loads(text)["items"] for text in sys.argv[1:])
assert len(first) == len(second) == 1, (first, second)
assert first[0]["name"] != second[0]["name"]
EOF
echo "POST /reset writes the example data again, and a superadmin reads it: ok"

exec 3>&-
wait "$launched"
launched=
if [ -e "/testing/$app-server" ]; then echo "It left its folder" >&2; exit 1; fi
if curl -s -o /dev/null "http://localhost:$port/api/health"; then echo "It is still running" >&2; exit 1; fi
echo "It leaves nothing when its input closes: ok"
