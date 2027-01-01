#!/bin/sh
# Builds a small product with plantilla/ alone (scripts/infra/verification/assemble.py) and runs
# the verification of a person in it. First each web by itself, as the job web of the CI does:
# format, ESLint, build, knip, svelte-check, Vitest and Playwright with a fake API. Then all of it
# together: a person takes its photos with the fake camera of Chromium, an operator asks for one
# again and approves, and another person is verified in a video call, on the server, PostgreSQL,
# Valkey and the Caddyfile of plantilla/, with HTTPS and the Permissions-Policy that `camera` and
# `microphone` in permissions give. The rooms of Equipaggio are those of verification/rooms.py.
#
#     sh verification.sh <canone>
#     sh verification.sh <canone> serve    leaves it running, to try it by hand
#
# It needs what plantilla/pruebas/setup.sh installs. Each server listens on a free port.
set -eu
canone=$(realpath "$1")
mode=${2:-test}
here=$canone/scripts/infra/verification
work=$(mktemp -d)
chmod 755 "$work"
export RUNNER_TEMP=$work GITHUB_ENV=$work/env UV_LINK_MODE=copy
pids=
cleanup() {
    status=$?
    for pid in $pids; do kill "$pid" 2>/dev/null || true; done
    for pid in $pids; do wait "$pid" 2>/dev/null || true; done
    python3 "$canone/plantilla/scripts/services.py" stop || true
    rm -rf "$work"
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
step() { printf '\n== %s\n' "$*"; }

# The server, Caddy, the build of each web in its tests, and the rooms: theirs, and by HTTPS.
set -- $(python3 -c '
import socket

probes = [socket.create_server(("", 0)) for _ in range(6)]
print(*(probe.getsockname()[1] for probe in probes))
')
app=$1
site=localhost:$2
rooms=$5
ROOMS=$6
export ROOMS

step "The product"
repo=$work/repo
mkdir "$repo"
python3 "$here/assemble.py" "$canone" "$repo" "$3" "$4"

# Leaves the server ready: its database, its credentials and its packages.
server() {
    cd "$repo/server"
    uv sync --locked --quiet
    python3 "$canone/plantilla/scripts/services.py" start
    set -a; . "$work/env"; set +a
    folder=$work/credentials
    mkdir "$folder"
    put() { printf %s "$2" > "$folder/app_$1"; }
    put database_url "postgresql+asyncpg://sample:server@localhost:$PGPORT/sample"
    put valkey_url "valkey://localhost:$VALKEY_PORT/0"
    put domain sample.example
    put contact help@sample.example
    put health_token test-health-token
    put min_client_versions '{}'
    put app_origins '[]'
    put equipaggio_key test-equipaggio-key
    put equipaggio_webhook_key "$(uv run python "$here/rooms.py" key)"
    put setup_code test-setup-code
    put firebase_credentials '{}'
    put review_codes '{}'
    put sms_hashes '{}'
    put refresh_key "$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
    put vapid_key "$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
    cp -r "$folder" "$work/owner"
    printf %s "postgresql+asyncpg://sample_owner:owner@localhost:$PGPORT/sample" > "$work/owner/app_database_url"
    psql -q -d postgres -c "CREATE ROLE sample LOGIN PASSWORD 'server'" -c "CREATE ROLE sample_read" \
        -c "CREATE ROLE sample_owner LOGIN PASSWORD 'owner'" \
        -c "CREATE DATABASE sample OWNER sample_owner"
    CREDENTIALS_DIRECTORY=$work/owner uv run python -m app.tasks migrate
    uv run python "$here/picture.py" "$work/picture.mjpeg"
}

# Runs on a web what the job web of the CI runs, and leaves its build.
piece() {
    cd "$repo/$1"
    pnpm install --silent
    # The JSON that assemble.py wrote; the sources come formatted.
    pnpm exec prettier --write package.json messages >/dev/null
    pnpm api >/dev/null
    if [ "$mode" = serve ]; then pnpm build; return; fi
    pnpm exec prettier --check .
    pnpm build
    # After the build, which writes the types of .svelte-kit/. None of them writes the sources.
    running=
    for tool in "eslint ." "knip --dependencies" "svelte-check --fail-on-warnings" "vitest run"; do
        # Each word of the tool is an argument.
        # shellcheck disable=SC2086
        pnpm exec $tool > "$work/$1.${tool%% *}" 2>&1 &
        running="$running $!:${tool%% *}"
    done
    broken=
    for tool in $running; do
        if ! wait "${tool%%:*}"; then
            broken=yes
            cat "$work/$1.${tool#*:}"
        fi
    done
    [ -z "$broken" ]
    # Alone: with the machine busy, its first page takes longer than the limit of a test.
    pnpm exec playwright test
}

step "The server and each web, at once"
jobs=
for job in server "piece web" "piece panel"; do
    name=${job#piece }
    (set -eu; trap - EXIT; $job) > "$work/$name.log" 2>&1 &
    jobs="$jobs $!:$name"
done
failed=
for job in $jobs; do
    if wait "${job%%:*}"; then echo "${job#*:}: ok"; else failed="$failed ${job#*:}"; fi
done
for name in $failed; do step "$name failed"; cat "$work/$name.log"; done
if [ -n "$failed" ]; then exit 1; fi
for name in web panel; do
    if [ "$mode" = test ]; then tail -n 2 "$work/$name.log"; fi
done

step "All of it together"
set -a; . "$work/env"; set +a
policy=$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import deploy; print(deploy.policy(["camera", "microphone"]))' \
    "$canone/plantilla/infra")
mkdir -p "$work/caddy/sites/sample" "$work/srv/sample/current" "$work/files"
for name in web panel; do
    ln -s "$repo/$name/build" "$work/srv/sample/current/$name"
    sed s/PRODUCTO/sample/g "$canone/plantilla/infra/PRODUCTO-$name.caddy" > "$work/caddy/sites/sample/$name.caddy"
done
printf '{\n\tlocal_certs\n\tskip_install_trust\n\tadmin off\n\tauto_https disable_redirects\n}\n' > "$work/caddy/Caddyfile"
sed -e "s#/srv/#$work/srv/#g" -e "s/127.0.0.1:8000/127.0.0.1:$app/" "$canone/plantilla/infra/Caddyfile" >> "$work/caddy/Caddyfile"
sed -e s/PRODUCTO/sample/g -e s/DOMINIO/$site/g -e "s/PERMISOS/$policy/g" -e s/SUBIDA/10MB/g \
    "$canone/plantilla/infra/PRODUCTO.caddy" > "$work/caddy/sites/sample.caddy"
printf 'https://equipaggio.net:%s {\n\treverse_proxy 127.0.0.1:%s\n}\n' "$ROOMS" "$rooms" > "$work/caddy/sites/rooms.caddy"

cd "$repo/server"
export CREDENTIALS_DIRECTORY=$work/credentials STATE_DIRECTORY=$work/files
TOKENS=$(uv run python "$here/seed.py")
export TOKENS
if [ "$mode" = serve ]; then
    # The page that opens a session by hand: only this product, on this machine, has it.
    for name in person operator; do
        token=$(printf %s "$TOKENS" | python3 -c 'import json, sys; print(json.load(sys.stdin)[sys.argv[1]])' $name)
        to=/web/verification
        if [ $name = operator ]; then to=/panel/verifications; fi
        printf 'handle /enter/%s {\n\theader Set-Cookie "__Host-session=%s; Path=/; Secure; HttpOnly; SameSite=Strict"\n\tredir * %s\n}\n' \
            $name "$token" $to
    done > "$work/caddy/sites/sample/enter.caddy"
fi
uv run python "$here/serve.py" "$app" "$rooms" > "$work/uvicorn.log" 2>&1 &
pids="$pids $!"
uv run python "$here/rooms.py" "$rooms" "$app" > "$work/rooms.log" 2>&1 &
pids="$pids $!"
XDG_DATA_HOME=$work/caddy-data XDG_CONFIG_HOME=$work/caddy-config caddy run --config "$work/caddy/Caddyfile" > "$work/caddy.log" 2>&1 &
pids="$pids $!"
ready=
for _ in $(seq 60); do
    code=$(curl -ks -o /dev/null -w '%{http_code}' "https://$site/api/verifications/current" || true)
    if [ "$code" = 401 ]; then ready=yes; break; fi
    sleep 0.5
done
if [ -z "$ready" ]; then cat "$work/uvicorn.log" "$work/caddy.log"; exit 1; fi

if [ "$mode" = serve ]; then
    echo "The person:   https://$site/enter/person"
    echo "The operator: https://$site/enter/operator"
    echo "For a call, each in a Chromium with --host-resolver-rules='MAP equipaggio.net:443 127.0.0.1:$ROOMS'"
    token=$(printf %s "$TOKENS" | python3 -c 'import json, sys; print(json.load(sys.stdin)["person"])')
    echo "The app:      sh scripts/infra/verification-app.sh . http://localhost:$app $token app.apk"
    echo "Ctrl+C stops it and deletes everything."
    wait
    exit 1
fi
# Playwright resolves its package from the folder of the test.
mkdir "$repo/web/whole"
cp "$here/config.ts" "$here/whole.spec.ts" "$repo/web/whole"
cd "$repo/web"
SITE=https://$site PICTURE=$work/picture.mjpeg pnpm exec playwright test --config whole/config.ts || {
    cat "$work/uvicorn.log" "$work/rooms.log"
    exit 1
}
echo
echo "The verification works from the camera to the decision, with the photos and in a video call."
