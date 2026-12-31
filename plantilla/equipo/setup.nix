# equipo.md: the tools a developer works with, as a NixOS module, in the versions of stack.md.
#
# setup.sh, in this folder, adds it to the configuration of the machine, with canone.user = the
# account of the developer, and canone.tools = the tools it has.
#
# Everything but Android and Flutter is part of the system. Those two write in their own folder, so
# they are files of the account: canone-equipo.service downloads them when their version is not the
# one of canone, on nixos-rebuild and on boot, and replaces a Flutter of another version.
#
# canone-equipo status prints one line per tool, with four columns separated by tabs: the tool, its
# state, the version of canone and the one found, or -. The state is ok, missing, or different:
# another version than the one of canone. It changes nothing. setup.sh gives it the versions of the
# folder of canone, as <tool>=<version>: those written here are the ones of the last install.
#
# Each file has its SHA-256 here, and one that does not match is not installed. A new PostgreSQL
# takes the password postgres for the account postgres; one with databases is not touched.
#
# From canone: plataformas/equipo.md.
{
  config,
  lib,
  pkgs,
  ...
}:
let
  cfg = config.canone;
  home = config.users.users.${cfg.user}.home;

  # Every tool, in the order of status. setup.sh reads this line.
  tools = "git gh python node java postgres postgis ssh uv pnpm vscode android flutter restic rest-server";
  # What a tool does not work without.
  needs = {
    postgis = [ "postgres" ];
    pnpm = [ "node" ];
    android = [ "java" ];
    flutter = [ "git" ];
  };
  chosen = lib.remove "" (lib.splitString " " cfg.tools);
  has = tool: lib.elem tool chosen || lib.any (other: lib.elem tool (needs.${other} or [ ])) chosen;

  # stack.md. Git, OpenSSH and VS Code are the ones of this NixOS. setup.sh reads these lines.
  versions = {
    gh = "2.108.0";
    python = "3.13";
    node = "26.13.1";
    java = "25.0.5";
    postgres = "17";
    postgis = "3";
    uv = "0.13.10";
    pnpm = "12.23.0";
    android = "23.0";
    flutter = "3.50.1";
    restic = "0.18.0";
    rest-server = "0.15.0";
  };
  # The platform of compileSdk and the build-tools that AGP takes by default.
  androidPackages = [
    "platform-tools"
    "emulator"
    "platforms/android-37.2"
    "build-tools/36.0.0"
  ];
  androidTools = {
    url = "https://dl.google.com/android/repository/commandlinetools-linux-16111833_latest.zip";
    sha256 = "0877a1d048fe4a24efe2eff536ca4223f7adeb58648bb81909d33c446918cfa8";
  };
  flutterFile = {
    url = "https://storage.googleapis.com/flutter_infra_release/releases/stable/linux/flutter_linux_3.50.1-stable.tar.xz";
    sha256 = "4ad17fc8462fbcef2ba19ff4a78c0a16b7147fde1add8578e267ea62cdb92678";
  };

  # Programs as their publisher releases them, with the paths of NixOS in those that need them.
  release =
    pname: src: installPhase:
    pkgs.stdenv.mkDerivation {
      inherit pname src installPhase;
      version = versions.${pname};
      sourceRoot = ".";
      nativeBuildInputs = [ pkgs.autoPatchelfHook ];
      buildInputs = [ pkgs.stdenv.cc.cc.lib ];
      dontStrip = true;
    };
  gh = release "gh" (pkgs.fetchurl {
    url = "https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_linux_amd64.tar.gz";
    sha256 = "09e70fd99387e52be0194131aafbac111d3404970ccc0a936f77654bba5f691e";
  }) "install -D gh_*/bin/gh $out/bin/gh; mkdir -p $out/share; cp -r gh_*/share/man $out/share/";
  node = release "node" (pkgs.fetchurl {
    url = "https://nodejs.org/dist/v26.13.1/node-v26.13.1-linux-x64.tar.xz";
    sha256 = "5c063e46bab0fbc1c17cc445d7ff129cbdcd0471be6ed83b6ab864f8143bc864";
  }) "mkdir $out; cp -r node-*/{bin,include,lib,share} $out/";
  uv = release "uv" (pkgs.fetchurl {
    url = "https://github.com/astral-sh/uv/releases/download/0.13.10/uv-x86_64-unknown-linux-musl.tar.gz";
    sha256 = "5597970380083a340b7983af05a84824b4db1c62b7059c796935b7fd6dc95fd2";
  }) "install -D -t $out/bin uv-*/uv uv-*/uvx";
  rest-server = release "rest-server" (pkgs.fetchurl {
    url = "https://github.com/restic/rest-server/releases/download/v0.15.0/rest-server_0.15.0_linux_amd64.tar.gz";
    sha256 = "822e3d7211077305ec358a8c6548ef46307ae53f71bc6a4a6da72ac53e35e007";
  }) "install -D rest-server_*/rest-server $out/bin/rest-server";
  restic =
    (release "restic" (pkgs.fetchurl {
      url = "https://github.com/restic/restic/releases/download/v0.18.0/restic_0.18.0_linux_amd64.bz2";
      sha256 = "98f6dd8bf5b59058d04bfd8dab58e196cc2a680666ccee90275a3b722374438e";
    }) "bzcat $src > restic; install -D restic $out/bin/restic").overrideAttrs
      { dontUnpack = true; };
  # Its npm package, with the program for this system in place, as its install.js leaves it.
  pnpm =
    let
      program = pkgs.fetchurl {
        url = "https://registry.npmjs.org/@pnpm/exe.linux-x64/-/exe.linux-x64-12.23.0.tgz";
        hash = "sha512-vu/N1nUJxLA0IIumbxL/rR6leGA+++SQY0XL+5KPJ1O2kyvzJoLQYL1ibLGO7TRqsZ90wclboEdhIIWvr3Qsig==";
      };
    in
    release "pnpm"
      (pkgs.fetchurl {
        url = "https://registry.npmjs.org/pnpm/-/pnpm-12.23.0.tgz";
        hash = "sha512-AtqU/68TP0YHQyKv5VL5DUC19xriWa77zNrMUIWx1hfpjWXgEx9XSLm2dEWXjuUFXX1ZpHPx7vDVBIVP781ZdQ==";
      })
      ''
        mkdir -p $out/lib $out/bin program
        cp -r package $out/lib/pnpm
        tar -xzf ${program} -C program
        for name in pnpm pn pnpx pnx; do
          install -m 755 program/package/pnpm $out/lib/pnpm/$name
          ln -s $out/lib/pnpm/$name $out/bin/$name
        done
      '';
  java =
    (release "java" (pkgs.fetchurl {
      url = "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.5%2B8/OpenJDK25U-jdk_x64_linux_hotspot_25.0.5_8.tar.gz";
      sha256 = "68982529869257d0ee6b824ec5aa270ff8b118bb438670da0b97ebdab178d7fb";
    }) "mv jdk-* $out").overrideAttrs
      {
        # What its sound and its windows load.
        buildInputs = with pkgs; [
          alsa-lib
          fontconfig
          freetype
          libx11
          libxext
          libxi
          libxrender
          libxtst
          stdenv.cc.cc.lib
          zlib
        ];
      };

  # Without the keys of Debian, it installs packages whose signature nobody checked.
  debootstrap = pkgs.writeShellScriptBin "debootstrap" ''
    exec ${lib.getExe pkgs.debootstrap} --keyring=${pkgs.debian-archive-keyring}/share/keyrings/debian-archive-keyring.gpg "$@"
  '';

  equipo = pkgs.writeShellApplication {
    name = "canone-equipo";
    runtimeInputs = with pkgs; [
      bash
      coreutils
      curl
      findutils
      gawk
      git
      gnugrep
      gnused
      gnutar
      jq
      unzip
      which
      xz
    ];
    text = ''
      export ANDROID_HOME=${lib.escapeShellArg cfg.android}
      export JAVA_HOME=${java}
      flutter=${lib.escapeShellArg cfg.flutter}
      latest=$ANDROID_HOME/cmdline-tools/latest
      system=/run/current-system/sw
      packages=(${lib.escapeShellArgs androidPackages})
      # A systemd unit has no session to take them from, and Flutter and Android are not patched.
      export NIX_LD=/run/current-system/sw/share/nix-ld/lib/ld.so
      export NIX_LD_LIBRARY_PATH=/run/current-system/sw/share/nix-ld/lib

      lacking() {
        for package in "''${packages[@]}"; do
          [ -e "$ANDROID_HOME/$package" ] || printf '%s\n' "$package"
        done
      }
      # The first version in the output of a program, or nothing if it is not there.
      version() { "$@" 2>&1 | grep -oE -m 1 '[0-9]+(\.[0-9]+)+[a-z0-9]*' | head -n 1 || true; }
      property() { sed -n "s/^ *$2 *= *[\"']\{0,1\}\([^\"']*\).*/\1/p" "$1" 2>/dev/null || true; }
      android_version() { property "$latest/source.properties" Pkg.Revision; }
      flutter_version() {
        if [ -f "$flutter/bin/cache/flutter.version.json" ]; then
          jq -r .frameworkVersion "$flutter/bin/cache/flutter.version.json"
        elif [ -e "$flutter/bin/flutter" ]; then
          # Before its first run, a Flutter has only its folder.
          echo '?'
        fi
      }

      declare -A versions=(
        ${lib.concatStringsSep "\n  " (lib.mapAttrsToList (tool: version: "[${tool}]=${version}") versions)}
      )
      line() {
        tool=$1 found=$2 state=different
        wanted=''${versions[$tool]--}
        unset "versions[$tool]"
        if [ -z "$found" ]; then
          state=missing found=-
        elif [ "$wanted" = - ] || [ "$found" = "$wanted" ]; then
          state=ok
        else
          case $tool in
            # The series of stack.md, in any of its minor versions.
            python | postgres | postgis) case $found in "$wanted".*) state=ok ;; esac ;;
          esac
        fi
        if [ "$tool" = android ] && [ "$state" = ok ]; then
          missing=$(lacking | paste -sd , | sed 's/,/, /g')
          if [ -n "$missing" ]; then state=different found="$found, without $missing"; fi
        fi
        printf '%s\t%s\t%s\t%s\n' "$tool" "$state" "$wanted" "$found"
      }
      status() {
        for pair in "$@"; do versions[''${pair%%=*}]=''${pair#*=}; done
        # This program carries its own git and the java of canone: those of the system are asked.
        line git "$(version "$system/bin/git" --version)"
        line gh "$(version gh --version)"
        line python "$(version python3 --version)"
        line node "$(version node --version)"
        line java "$(if [ -e "$system/bin/java" ]; then property "$JAVA_HOME/release" JAVA_VERSION; fi)"
        line postgres "$(version psql --version)"
        line postgis \
          "$(property "$system/share/postgresql/extension/postgis.control" default_version)"
        line ssh "$(version ssh -V)"
        line uv "$(version uv --version)"
        line pnpm "$(version pnpm --version)"
        line vscode "$(version code --version)"
        line android "$(android_version)"
        line flutter "$(flutter_version)"
        line restic "$(version restic version)"
        line rest-server "$(version rest-server --version)"
        # A tool that canone added after the last install.
        for tool in "''${!versions[@]}"; do line "$tool" ""; done
      }

      # Download a file next to where it goes, which may be another disk than /tmp.
      download() {
        echo "Downloading $1"
        curl --fail --location --silent --show-error --output "$3" "$1"
        echo "$2  $3" | sha256sum --check --quiet
      }
      install_android() {
        if [ "$(android_version)" != ${versions.android} ]; then
          mkdir -p "$ANDROID_HOME/cmdline-tools"
          work=$ANDROID_HOME/.canone-equipo
          rm -rf "$work"
          mkdir "$work"
          download ${androidTools.url} ${androidTools.sha256} "$work/tools.zip"
          unzip -q "$work/tools.zip" -d "$work"
          rm -rf "$latest"
          mv "$work/cmdline-tools" "$latest"
          rm -rf "$work"
        fi
        mapfile -t pending < <(lacking)
        if [ "''${#pending[@]}" -gt 0 ]; then
          # Installing the first one leaves the licenses of the SDK accepted.
          "$latest/bin/android" --no-metrics "--sdk=$ANDROID_HOME" sdk install "''${pending[@]}"
        fi
        mkdir -p "$ANDROID_HOME/avd"
      }
      install_flutter() {
        if [ "$(flutter_version)" = ${versions.flutter} ]; then return; fi
        # Only a folder with a Flutter in it goes.
        if [ -n "$(ls -A "$flutter" 2>/dev/null)" ] && [ ! -e "$flutter/bin/flutter" ]; then
          echo "$flutter has something that is not Flutter." >&2
          exit 1
        fi
        mkdir -p "$(dirname "$flutter")"
        # The same name each time: a run that the power cut leaves nothing behind.
        work=$(dirname "$flutter")/.canone-equipo
        rm -rf "$work"
        mkdir "$work"
        download ${flutterFile.url} ${flutterFile.sha256} "$work/flutter.tar.xz"
        tar -xJf "$work/flutter.tar.xz" -C "$work"
        rm -rf "$flutter"
        mv "$work/flutter" "$flutter"
        rm -rf "$work"
        # Its first run downloads what it lacks. One that does not run is not left as installed.
        if ! "$flutter/bin/flutter" --version; then
          rm -rf "$flutter"
          exit 1
        fi
      }

      case ''${1-} in
        status)
          shift
          status "$@"
          ;;
        install)
          work=
          trap 'if [ -n "$work" ]; then rm -rf "$work"; fi' EXIT
          if ${lib.boolToString (has "android")}; then install_android; fi
          if ${lib.boolToString (has "flutter")}; then install_flutter; fi
          ;;
        *)
          echo "canone-equipo status [<tool>=<version> ...] | install" >&2
          exit 2
          ;;
      esac
    '';
  };
in
{
  options.canone = {
    user = lib.mkOption {
      type = lib.types.str;
      description = "The account of the developer, which owns Android and Flutter.";
    };
    tools = lib.mkOption {
      type = lib.types.str;
      default = tools;
      description = "The tools of this machine, with a space between them. What one needs is also installed.";
    };
    android = lib.mkOption {
      type = lib.types.path;
      default = "${home}/Android/Sdk";
      defaultText = "~/Android/Sdk";
      description = "The folder of the Android SDK.";
    };
    flutter = lib.mkOption {
      type = lib.types.path;
      default = "${home}/flutter";
      defaultText = "~/flutter";
      description = "The folder of Flutter.";
    };
  };

  config = {
    assertions = [
      {
        assertion = pkgs.stdenv.hostPlatform.system == "x86_64-linux";
        message = "setup.nix has the tools of x86_64-linux.";
      }
    ];

    environment.systemPackages = [
      equipo
      # A Debian in systemd-nspawn is here what WSL is on Windows: the runner and the tests go in it.
      debootstrap
      # What flutter runs.
      pkgs.unzip
      pkgs.which
      pkgs.xz
    ]
    ++ lib.attrValues (
      lib.filterAttrs (tool: _: has tool) {
        inherit
          gh
          java
          node
          pnpm
          rest-server
          restic
          uv
          ;
        git = pkgs.git;
        ssh = pkgs.openssh;
        python = pkgs.python313;
        vscode = pkgs.vscode;
      }
    );
    # The license of VS Code is not free.
    nixpkgs.config.allowUnfreePackages = [ "vscode" ];

    environment.sessionVariables = {
      # The wheels of PyPI expect the Python of any Linux, which uv downloads, not the one of NixOS.
      UV_PYTHON_PREFERENCE = "only-managed";
      PATH =
        lib.optionals (has "android") [
          "${cfg.android}/platform-tools"
          "${cfg.android}/emulator"
          "${cfg.android}/cmdline-tools/latest/bin"
        ]
        ++ lib.optional (has "flutter") "${cfg.flutter}/bin";
    }
    // lib.optionalAttrs (has "java") { JAVA_HOME = "${java}"; }
    // lib.optionalAttrs (has "android") {
      ANDROID_HOME = cfg.android;
      ANDROID_AVD_HOME = "${cfg.android}/avd";
    }
    // lib.optionalAttrs (has "flutter") { FLUTTER_HOME = cfg.flutter; };

    # What a project downloads is compiled for any Linux: the Python of uv, the wheels of Qt, the
    # Chromium of Playwright, the aapt2 of Gradle, Dart and the emulator.
    programs.nix-ld.enable = true;
    programs.nix-ld.libraries = with pkgs; [
      alsa-lib
      at-spi2-core
      brotli
      cairo
      cups
      dbus
      expat
      fontconfig
      freetype
      gdk-pixbuf
      glib
      gtk3
      harfbuzz
      libbsd
      libdrm
      libgbm
      libGL
      libice
      libkrb5
      libpng
      libpulseaudio
      libsm
      libx11
      libxcb
      libxcb-cursor
      libxcb-image
      libxcb-keysyms
      libxcb-render-util
      libxcb-util
      libxcb-wm
      libxcomposite
      libxcursor
      libxdamage
      libxext
      libxfixes
      libxi
      libxkbcommon
      libxkbfile
      libxrandr
      libxrender
      libxtst
      nspr
      nss
      pango
      vulkan-loader
      wayland
    ];

    services.postgresql = lib.mkIf (has "postgres") {
      enable = true;
      package = pkgs.postgresql_17;
      extensions = postgresql: lib.optional (has "postgis") postgresql.postgis;
      # Only a new cluster runs it.
      initialScript = pkgs.writeText "postgres.sql" "ALTER ROLE postgres PASSWORD 'postgres';";
    };

    systemd.services.canone-equipo = lib.mkIf (has "android" || has "flutter") {
      description = "Android SDK and Flutter in the versions of canone";
      wantedBy = [ "multi-user.target" ];
      wants = [ "network-online.target" ];
      after = [ "network-online.target" ];
      serviceConfig = {
        Type = "oneshot";
        RemainAfterExit = true;
        User = cfg.user;
        ExecStart = "${lib.getExe equipo} install";
        # Without network, it waits for it.
        Restart = "on-failure";
        RestartSec = 60;
      };
    };
  };
}
