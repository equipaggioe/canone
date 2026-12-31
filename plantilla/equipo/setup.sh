#!/usr/bin/env bash
# equipo.md: install on a NixOS the tools a developer works with, in the versions of stack.md.
#
#     bash setup.sh status
#     sudo bash setup.sh install [--tools <tool>,...] [--android <folder>] [--flutter <folder>]
#         [<folder of the NixOS configuration>]
#
# status prints one line per tool, with four columns separated by tabs: the tool, its state, the
# version of canone and the one found, or -. The state is ok, missing, or different: another version
# than the one of this canone. It changes nothing, and works after the first install.
#
# install writes in /etc/nixos a flake that extends the configuration of the developer with
# setup.nix, and applies it with nixos-rebuild: the tools, and what changed in the configuration.
# It can run again. --tools adds those tools to the ones it installed before, and without it, it
# installs all of them. An empty --tools adds none: it brings those of before to the version of this
# canone, which NixOS does with all of them at once, and applies the configuration. The configuration is a folder with a flake.nix, which is only read, and the name
# of this machine is one of its nixosConfigurations. The first time it needs that folder, and then it
# remembers it, as the folders of Android and Flutter, ~/Android/Sdk and ~/flutter if none is given.
# The tools are those of the account that calls sudo.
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

# The value of an option in the flake of the last install, or nothing.
written() {
    [ ! -e "$target" ] || sed -n "s/^ *$1 = \"\(.*\)\";\$/\1/p" "$target"
}

install() {
    all=$(sed -n 's/^  tools = "\(.*\)";$/\1/p' "$here/setup.nix")
    chosen=$all android='' flutter='' given=''
    while [ $# -gt 0 ]; do
        case $1 in
            --tools | --android | --flutter)
                [ $# -gt 1 ] || fail "$1 needs a value."
                case $1 in
                    --tools) chosen=${2//,/ } ;;
                    --android) android=$2 ;;
                    --flutter) flutter=$2 ;;
                esac
                shift 2
                ;;
            -*) fail "Unknown option: $1." ;;
            *)
                [ -z "$given" ] || fail "install takes one folder."
                given=$1
                shift
                ;;
        esac
    done
    for tool in $chosen; do
        case " $all " in *" $tool "*) ;; *) fail "Unknown tool: $tool." ;; esac
    done
    [ -e /etc/NIXOS ] || fail "setup.sh runs on NixOS."
    user=${SUDO_USER-}
    if [ "$(id -u)" -ne 0 ] || [ -z "$user" ] || [ "$user" = root ]; then
        fail "install runs with sudo, from the account of the developer."
    fi
    if [ -e "$target" ] && ! grep -qxF "$mark" "$target"; then
        fail "$target is not of this program, and it was not touched."
    fi
    base=$(written 'inputs\.base\.url')
    base=${given:-${base#path:}}
    [ -n "$base" ] || fail "The first time, install needs the folder of the NixOS configuration."
    [ -f "$base/flake.nix" ] || fail "$base has no flake.nix."
    base=$(readlink -f "$base")
    home=$(getent passwd "$user" | cut -d : -f 6)
    android=${android:-$(written 'canone\.android')}
    android=${android:-$home/Android/Sdk}
    flutter=${flutter:-$(written 'canone\.flutter')}
    flutter=${flutter:-$home/flutter}
    for path in "$base" "$here" "$android" "$flutter"; do
        case $path in
            [!/]*) fail "$path: the folder has to start with /." ;;
            *[!A-Za-z0-9/._+-]*) fail "$path: the folder can only have letters without accents, digits and / . _ + -" ;;
        esac
    done
    host=$(uname -n)
    # In the order of canone, and without one that canone no longer has.
    before=$(written 'canone\.tools')
    tools=
    for tool in $all; do
        case " $chosen $before " in *" $tool "*) tools="$tools $tool" ;; esac
    done
    tools=${tools# }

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
          {
            canone.user = "$user";
            canone.android = "$android";
            canone.flutter = "$flutter";
            canone.tools = "$tools";
          }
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
    for tool in $tools; do
        printf '%s\n' "$states" | grep -q "^$tool	ok	" || fail "$tool is not ok."
    done
    echo "Log out and in again: the variables of the tools enter with the session."
}

case ${1-} in
    status) status ;;
    install)
        shift
        install "$@"
        ;;
    *) fail "setup.sh status | install [--tools <tool>,...] [--android <folder>] [--flutter <folder>] [<folder>]" ;;
esac
