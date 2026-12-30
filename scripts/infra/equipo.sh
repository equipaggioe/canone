#!/bin/sh
# Boots a NixOS that imports plantilla/equipo/setup.nix, in systemd-nspawn, and works in it as its
# developer: every tool is ok, and stays so when canone-equipo runs again; PostgreSQL takes the
# password postgres and creates PostGIS; the Python of uv opens a window of Qt; the Chromium of
# Playwright opens a page; the emulator starts; and Flutter compiles an app for Android.
#
# It runs as root on a Linux with systemd, and needs curl, xz and systemd-nspawn. It takes about
# 25 GB in the folder it is given, where it also keeps the store of Nix, and deletes it at the end.
#
#     sh equipo.sh <canone> <folder>
set -eu
canone=$1
work=$2/equipo-$$
nix=nix-2.36.1-x86_64-linux
nix_sha256=f2e2db957cdd61d1553e1080e984044413cf46c714ce06ba2e2cc9b84297e678
channel=https://channels.nixos.org/nixos-26.11/nixexprs.tar.xz
machine=equipo-$$
if [ -e /nix ]; then echo "/nix is already there." >&2; exit 1; fi
cleanup() {
    status=$?
    if [ "$status" -ne 0 ]; then
        journalctl --no-pager --unit "$machine" | tail -n 40
        inside journalctl --no-pager --unit canone-equipo | tail -n 20 || true
    fi
    machinectl terminate "$machine" 2>/dev/null || true
    while systemctl is-active --quiet "$machine"; do sleep 1; done
    umount /nix 2>/dev/null || true
    rmdir /nix
    chattr -i "$work/root/var/empty" 2>/dev/null || true
    rm -rf "$work"
    exit "$status"
}
step() { printf '\n== %s\n' "$*"; }
inside() { program=$1; shift; systemd-run --quiet --machine "$machine" --pipe --wait "/run/current-system/sw/bin/$program" "$@"; }
developer() { inside runuser --login dev --command "$1"; }

step "The system, with the setup.nix of $canone"
mkdir -p "$work/nix/store" "$work/home" "$work/root/usr" "$work/root/etc" /nix
trap cleanup EXIT
mount --bind "$work/nix" /nix
curl --fail --location --silent --show-error --output "$work/nix.tar.xz" "https://releases.nixos.org/nix/nix-2.36.1/$nix.tar.xz"
echo "$nix_sha256  $work/nix.tar.xz" | sha256sum --check --quiet
tar -xJf "$work/nix.tar.xz" -C "$work"
cp -R "$work/$nix"/store/* /nix/store/
program=$(sed -n 's|^nix="\(/nix/store/[^"]*\)".*|\1|p' "$work/$nix/install")
"$program/bin/nix-store" --load-db < "$work/$nix/.reginfo"
cat > "$work/system.nix" <<EOF
(import <nixpkgs/nixos> {
  configuration = {
    imports = [ $canone/plantilla/equipo/setup.nix ];
    canone.user = "dev";
    users.users.dev.isNormalUser = true;
    boot.isContainer = true;
    # The network is the one of this machine, where another PostgreSQL may listen.
    networking.useDHCP = false;
    networking.firewall.enable = false;
    networking.resolvconf.enable = false;
    networking.useHostResolvConf = false;
    services.postgresql.settings.port = 5499;
    documentation.enable = false;
    system.stateVersion = "26.11";
  };
}).config.system.build.toplevel
EOF
# Without the accounts of its builders, Nix builds in its sandbox.
HOME=$work/home NIX_CONFIG='build-users-group =
sandbox = true' "$program/bin/nix-build" --quiet --no-out-link -I "nixpkgs=$channel" "$work/system.nix" > "$work/system"

step "It boots, and canone-equipo.service installs Android and Flutter"
touch "$work/root/etc/os-release"
systemd-run --quiet --collect --unit "$machine" systemd-nspawn --quiet --machine "$machine" \
    --directory "$work/root" --bind-ro=/nix/store --resolv-conf=replace-host \
    --kill-signal=SIGRTMIN+3 "$(cat "$work/system")/init"
for _ in $(seq 60); do
    if inside true 2>/dev/null; then break; fi
    sleep 1
done
inside systemctl start postgresql-setup.service canone-equipo.service
test -z "$(inside systemctl --failed --plain --no-legend)"
developer 'canone-equipo status' | tee "$work/status"
test "$(wc -l < "$work/status")" -eq 14
test "$(cut -f 2 "$work/status" | sort -u)" = ok

step "Again, it downloads nothing"
downloads() { inside journalctl --no-pager --output cat --unit canone-equipo | grep -c '^Downloading https:'; }
before=$(downloads)
inside systemctl restart canone-equipo.service
test "$(downloads)" -eq "$before"

step "PostgreSQL"
developer "PGPASSWORD=postgres psql -X -v ON_ERROR_STOP=1 -h 127.0.0.1 -p 5499 -U postgres \
    -c 'CREATE EXTENSION postgis' -c 'SELECT postgis_version()'"

step "Qt, with the Python of uv"
developer "QT_QPA_PLATFORM=offscreen uv run --quiet --no-project --python 3.13 --with pyside6-essentials==6.12.0 python -c '
from PySide6.QtWidgets import QApplication, QLabel
app = QApplication([])
label = QLabel(\"text\")
label.show()
assert label.grab().width() > 0'"

step "The Chromium of Playwright"
developer 'uvx --quiet playwright@1.65.1 install --only-shell chromium > /dev/null &&
    uv run --quiet --no-project --with playwright==1.65.1 python -c "
from playwright.sync_api import sync_playwright
with sync_playwright() as playwright:
    page = playwright.chromium.launch().new_page()
    page.set_content(\"<b>text</b>\")
    assert page.inner_text(\"b\") == \"text\""'

step "The emulator"
developer 'emulator -version' | grep 'emulator version'

step "An app for Android"
developer 'flutter --disable-analytics > /dev/null; flutter create --platforms android demo > /dev/null &&
    cd demo && flutter build apk --debug && test -s build/app/outputs/flutter-apk/app-debug.apk'
echo "OK"
