#!/bin/sh
# Runs goatcounter.py on a Debian 13: an archive that does not match its SHA-256, served from this
# machine in place of GitHub, installs nothing and leaves the GoatCounter there was, and the archive
# of GitHub installs in /usr/local/bin, owned by root, the version of stack.md, also over itself.
#
#     sh goatcounter.sh <canone>
set -eu
canone=$1
work=$(mktemp -d)
pid=
cleanup() {
    status=$?
    if [ -n "$pid" ]; then kill "$pid" 2>/dev/null || true; fi
    # The output of the last command that was meant to fail.
    if [ "$status" -ne 0 ] && [ -f "$work/error" ]; then cat "$work/error"; fi
    rm -rf "$work"
    exit "$status"
}
trap cleanup EXIT
step() { printf '\n== %s\n' "$*"; }
fails() { if "$@" > "$work/error" 2>&1; then exit 1; fi; }
# The version of goatcounter.py, which is the one of stack.md.
version=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' "$canone/plantilla/infra/goatcounter.py")
grep -Eq "^\| GoatCounter(,[^|]*)? \| $version \|" "$canone/stack.md"
releases=https://github.com/arp242/goatcounter/releases/download
case $(uname -m) in
    x86_64) processor=amd64 ;;
    aarch64) processor=arm64 ;;
esac
archive=goatcounter-v$version-linux-$processor.gz
installed() { /usr/local/bin/goatcounter version | grep -q "^version=v$version;"; }

# The archive of GitHub with one more byte, served from this machine.
mkdir -p "$work/releases/v$version"
curl -fsSL -o "$work/releases/v$version/$archive" "$releases/v$version/$archive"
printf x >> "$work/releases/v$version/$archive"
python3 -m http.server --bind 127.0.0.1 --directory "$work/releases" 9000 > /dev/null 2>&1 &
pid=$!
until curl -s -o /dev/null http://127.0.0.1:9000/; do sleep 0.1; done
sed "s#$releases#http://127.0.0.1:9000#" "$canone/plantilla/infra/goatcounter.py" > "$work/goatcounter.py"

step "an archive that does not match installs nothing"
test ! -e /usr/local/bin/goatcounter
fails python3 "$work/goatcounter.py"
grep -q "does not match its SHA-256" "$work/error"
test ! -e /usr/local/bin/goatcounter
test ! -e /usr/local/bin/goatcounter.new

step "the archive of GitHub installs the version of stack.md"
python3 "$canone/plantilla/infra/goatcounter.py"
installed
test "$(stat -c '%a %U' /usr/local/bin/goatcounter)" = "755 root"

step "an archive that does not match leaves the GoatCounter there was"
fails python3 "$work/goatcounter.py"
installed

step "it installs again over itself"
python3 "$canone/plantilla/infra/goatcounter.py"
installed
test ! -e /usr/local/bin/goatcounter.new
