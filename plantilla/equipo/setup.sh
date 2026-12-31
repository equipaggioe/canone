#!/usr/bin/env bash
# equipo.md: install on a NixOS the tools a developer works with, in the versions of stack.md.
#
#     bash setup.sh status
#     sudo bash setup.sh install [<folder of the NixOS configuration>]
#
# status prints one line per tool, with four columns separated by tabs: the tool, its state, the
# version of canone and the one found, or -. The state is ok, missing, or different: another version
# than the one of this canone. It changes nothing, and works after the first install.
#
# install writes in /etc/nixos a flake that extends the configuration of the developer with
# setup.nix, and applies it with nixos-rebuild: the tools, and what changed in the configuration.
# It can run again. The configuration is a folder with a flake.nix, which is only read, and the name
# of this machine is one of its nixosConfigurations. The first time it needs that folder, and then it
# remembers it. The tools are those of the account that calls sudo.
#
# nixos-rebuild without --flake uses the flake of /etc/nixos, and keeps the tools. A flake.nix there
# that is not of this program is not touched, and it stops.
#
# From canone: plataformas/equipo.md.
set -euo pipefail

here=$(dirname "$(readlink -f "$0")")
target=/etc/nixos/flake.nix
mark="# Written by setup.sh of canone (plataformas/equipo.md): what is changed here is lost."

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

status() {
    command -v canone-equipo > /dev/null || fail "This NixOS has no tools of canone yet: run install."
    # The versions of this folder: canone-equipo has those of the last install.
    mapfile -t versions < <(sed -n '/^  versions = {/,/^  };/s/^    \([a-z-]*\) = "\(.*\)";$/\1=\2/p' "$here/setup.nix")
    canone-equipo status "${versions[@]}"
}

install() {
    [ -e /etc/NIXOS ] || fail "setup.sh runs on NixOS."
    user=${SUDO_USER-}
    if [ "$(id -u)" -ne 0 ] || [ -z "$user" ] || [ "$user" = root ]; then
        fail "install runs with sudo, from the account of the developer."
    fi
    written=
    if [ -e "$target" ]; then
        grep -qxF "$mark" "$target" || fail "$target is not of this program, and it was not touched."
        written=$(sed -n 's/^  inputs\.base\.url = "path:\(.*\)";$/\1/p' "$target")
    fi
    base=${1:-$written}
    [ -n "$base" ] || fail "The first time, install needs the folder of the NixOS configuration."
    [ -f "$base/flake.nix" ] || fail "$base has no flake.nix."
    base=$(readlink -f "$base")
    for path in "$base" "$here"; do
        case $path in
            *[!A-Za-z0-9/._+-]*) fail "$path: the folder can only have letters without accents, digits and / . _ + -" ;;
        esac
    done
    host=$(uname -n)

    mkdir -p "$(dirname "$target")"
    # path: and not git+file:, which does not read the repository of another account.
    cat > "$target.new" << FLAKE
$mark
{
  inputs.base.url = "path:$base";
  inputs.equipo = {
    url = "path:$here";
    flake = false;
  };
  outputs =
    { base, equipo, ... }:
    {
      nixosConfigurations."$host" = base.nixosConfigurations."$host".extendModules {
        modules = [
          "\${equipo}/setup.nix"
          { canone.user = "$user"; }
        ];
      };
    };
}
FLAKE
    mv "$target.new" "$target"

    # Nix copied both folders the last time, and does not look at them again without this.
    nix --extra-experimental-features "nix-command flakes" flake update --flake /etc/nixos
    nixos-rebuild switch --flake "/etc/nixos#$host"

    # With the environment of a new session, and not the one of sudo.
    states=$(runuser --login "$user" --command "canone-equipo status")
    printf '%s\n' "$states"
    if printf '%s\n' "$states" | cut -f 2 | grep -qvx ok; then fail "Not every tool is ok."; fi
    echo "Log out and in again: the variables of the tools enter with the session."
}

case ${1-} in
    status) status ;;
    install) install "${2-}" ;;
    *) fail "setup.sh status | install [<folder of the NixOS configuration>]" ;;
esac
