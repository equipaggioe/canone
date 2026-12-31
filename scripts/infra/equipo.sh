#!/bin/sh
# Boots a NixOS whose configuration does not name canone, in systemd-nspawn, prepares it with
# plantilla/equipo/setup.sh, and works in it as its developer: only the chosen tools are there; the
# button of Consola adds the others, and every tool is ok, and stays so when setup.sh runs again and
# after a nixos-rebuild without a folder; what changes in the configuration is applied; PostgreSQL takes the password postgres and creates PostGIS; the Python of uv opens a
# window of Qt; the Chromium of Playwright opens a page; the emulator starts; and, on a disk with
# the NTFS of Windows, git, pnpm, Consola and an app of Flutter for Android work.
#
# It runs as root on a Linux with systemd and the ntfs3 driver, and needs curl, xz, systemd-nspawn
# and ntfs-3g. It takes about 25 GB in the folder it is given, where it also keeps the store of
# Nix, and deletes it at the end.
#
#     sh equipo.sh <canone> <folder>
set -eu
canone=$1
work=$2/equipo-$$
nix=nix-2.36.1-x86_64-linux
nix_sha256=f2e2db957cdd61d1553e1080e984044413cf46c714ce06ba2e2cc9b84297e678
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
    # Without --one-file-system, what cannot be unmounted would be deleted through its mount.
    umount "$work/data" 2>/dev/null || true
    chattr -i "$work/root/var/empty" 2>/dev/null || true
    rm -rf --one-file-system "$work"
    exit "$status"
}
step() { printf '\n== %s\n' "$*"; }
inside() { program=$1; shift; systemd-run --quiet --machine "$machine" --pipe --wait "/run/current-system/sw/bin/$program" "$@"; }
developer() { inside runuser --login dev --command "$1"; }

step "A NixOS whose configuration does not name canone, on a disk with NTFS"
mkdir -p "$work/nix/store" "$work/home" "$work/root/usr" "$work/root/etc" "$work/data" /nix
trap cleanup EXIT
mount --bind "$work/nix" /nix
truncate --size 12G "$work/ntfs.img"
mkfs.ntfs --force --quick --quiet "$work/ntfs.img"
# ntfs-3g leaves the files as Windows does, without an owner of Linux.
ntfs-3g "$work/ntfs.img" "$work/data"
mkdir -p "$work/data/Git/canone/plantilla" "$work/data/Git/nixos"
cp -R "$canone/plantilla/equipo" "$work/data/Git/canone/plantilla/"
cat > "$work/data/Git/nixos/flake.nix" <<'EOF'
{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";
  outputs =
    { nixpkgs, ... }:
    {
      nixosConfigurations.escritorio = nixpkgs.lib.nixosSystem { modules = [ ./configuration.nix ]; };
    };
}
EOF
cat > "$work/data/Git/nixos/configuration.nix" <<'EOF'
{
  nixpkgs.hostPlatform = "x86_64-linux";
  nix.settings.experimental-features = [ "nix-command" "flakes" ];
  users.users.dev = {
    isNormalUser = true;
    extraGroups = [ "wheel" ];
  };
  security.sudo.wheelNeedsPassword = false;
  boot.isContainer = true;
  # systemd-nspawn does not give Nix what its sandbox needs.
  nix.settings.sandbox = false;
  networking.hostName = "escritorio";
  # The network is the one of this machine, where another PostgreSQL may listen.
  networking.useDHCP = false;
  networking.firewall.enable = false;
  networking.resolvconf.enable = false;
  networking.useHostResolvConf = false;
  services.postgresql.settings.port = 5499;
  documentation.enable = false;
  environment.etc.change.text = "before";
  system.stateVersion = "26.11";
}
EOF
umount "$work/data"
# Those files are of dev and users, in the NixOS.
mount -t ntfs3 -o loop,uid=1000,gid=100 "$work/ntfs.img" "$work/data"
curl --fail --location --silent --show-error --output "$work/nix.tar.xz" "https://releases.nixos.org/nix/nix-2.36.1/$nix.tar.xz"
echo "$nix_sha256  $work/nix.tar.xz" | sha256sum --check --quiet
tar -xJf "$work/nix.tar.xz" -C "$work"
cp -R "$work/$nix"/store/* /nix/store/
program=$(sed -n 's|^nix="\(/nix/store/[^"]*\)".*|\1|p' "$work/$nix/install")
"$program/bin/nix-store" --load-db < "$work/$nix/.reginfo"
# Without the accounts of its builders, Nix builds in its sandbox.
HOME=$work/home NIX_CONFIG='build-users-group =
sandbox = true
experimental-features = nix-command flakes' "$program/bin/nix" build --quiet --no-link --print-out-paths \
    "path:$work/data/Git/nixos#nixosConfigurations.escritorio.config.system.build.toplevel" > "$work/system"

step "It boots, and setup.sh installs the chosen tools"
touch "$work/root/etc/os-release"
systemd-run --quiet --collect --unit "$machine" systemd-nspawn --quiet --machine "$machine" \
    --hostname=escritorio --directory "$work/root" --bind=/nix --bind="$work/data:/mnt/data" \
    --resolv-conf=replace-host --kill-signal=SIGRTMIN+3 "$(cat "$work/system")/init"
for _ in $(seq 60); do
    if inside true 2>/dev/null; then break; fi
    sleep 1
done
setup=/mnt/data/Git/canone/plantilla/equipo/setup.sh
ok() {
    developer "bash $setup status" | tee "$work/status"
    test "$(wc -l < "$work/status")" -eq 15
    test "$(cut -f 2 "$work/status" | sort -u)" = ok
}
inside mkdir -p /etc/nixos
inside touch /etc/nixos/flake.nix
if developer "sudo bash $setup install /mnt/data/Git/nixos"; then
    echo "It wrote over a flake.nix that is not its own." >&2
    exit 1
fi
inside rm /etc/nixos/flake.nix
developer "sudo bash $setup install --tools git,python,uv /mnt/data/Git/nixos"
developer "bash $setup status" | tee "$work/status"
# The ssh of every NixOS is there without choosing it.
test "$(awk '$2 == "ok" { print $1 }' "$work/status" | tr '\n' ' ')" = "git python ssh uv "
test "$(cut -f 2 "$work/status" | sort -u | tr '\n' ' ')" = "missing ok "

step "On NTFS, git and Consola, which installs the rest with its button"
developer 'cd /mnt/data/Git && git clone --quiet --depth 1 https://github.com/equipaggioe/consola &&
    cd consola && test -z "$(git status --porcelain)" && cd desktop && uv sync --quiet'
# As its CI compiles its resources, which git ignores.
developer 'cd /mnt/data/Git/consola/desktop && for ts in src/app/translations/*.ts; do
        uv run pyside6-lrelease "$ts" -qm "$(echo "$ts" | sed "s/ts$/qm/")" || exit 1
    done && uv run python -c "
from pathlib import Path
from shutil import copy
from PySide6.QtCore import QLibraryInfo
for file in Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)).glob(\"qtbase_*.qm\"):
    copy(file, \"src/app/translations\")" && uv run pyside6-rcc src/app/resources.qrc -o src/app/rc_resources.py'
# It stays open until timeout closes it, and timeout then ends with 124.
developer 'cd /mnt/data/Git/consola/desktop && code=0
    QT_QPA_PLATFORM=offscreen timeout 30 uv run python -m app.main > ~/consola.log 2>&1 || code=$?
    cat ~/consola.log; test "$code" -eq 124 && ! grep -q Traceback ~/consola.log'
# «Preparar este equipo» of Consola.
developer 'mkdir -p ~/.config/Equipaggio &&
    printf "[machine]\nCANONE_DIR=/mnt/data/Git/canone\n" > ~/.config/Equipaggio/Consola.ini &&
    cd /mnt/data/Git/consola/desktop && uv run consola run prepare_machine \
        tools=gh,node,java,postgres,postgis,pnpm,vscode,android,flutter,restic,rest-server'
test -z "$(inside systemctl --failed --plain --no-legend)"
ok

step "Again, it applies what changed in the configuration, and downloads nothing"
downloads() { inside journalctl --no-pager --output cat --unit canone-equipo | grep -c '^Downloading https:'; }
before=$(downloads)
sed -i 's/"before"/"after"/' "$work/data/Git/nixos/configuration.nix"
developer "sudo bash $setup install --tools ''"
test "$(inside cat /etc/change)" = after
inside systemctl restart canone-equipo.service
test "$(downloads)" -eq "$before"

step "A nixos-rebuild without a folder keeps the tools"
developer 'sudo nixos-rebuild switch'
ok

step "With another version in the folder of canone, the tool is different"
sed -i 's/^    gh = ".*";/    gh = "0.0.1";/' "$work/data/Git/canone/plantilla/equipo/setup.nix"
developer "bash $setup status" | tee "$work/status"
test "$(awk '$2 != "ok" { print $1, $2, $3 }' "$work/status")" = "gh different 0.0.1"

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

step "On NTFS, pnpm"
developer 'mkdir /mnt/data/Git/web && cd /mnt/data/Git/web && pnpm init > /dev/null &&
    pnpm add --save-dev typescript && pnpm exec tsc --version'

step "On NTFS, an app for Android"
developer 'flutter --disable-analytics > /dev/null; cd /mnt/data/Git &&
    flutter create --platforms android demo > /dev/null && cd demo && flutter build apk --debug &&
    test -s build/app/outputs/flutter-apk/app-debug.apk'
echo "OK"
