#!/bin/sh
# Prepara un Debian 13 para pruebas. Corre como root, en WSL o en Linux nativo,
# y se puede repetir: instala solo lo que falta.
#   sh setup.sh
set -eu

UV_VERSION="${UV_VERSION:-0.13.10}"

[ "$(id -u)" -eq 0 ] || { echo "Correr como root." >&2; exit 1; }

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates curl wget git openssh-client openssh-server sudo jq unzip xz-utils less nano \
  build-essential pkg-config \
  python3 python3-venv python3-dev \
  postgresql postgresql-contrib postgis postgresql-17-postgis-3 valkey-server \
  coturn iproute2 \
  debootstrap systemd-container polkitd \
  libegl1 libgl1 libxkbcommon0 libxkbcommon-x11-0 libfontconfig1 libdbus-1-3 \
  libglib2.0-0t64 fonts-dejavu-core \
  libnss3 libatk1.0-0t64 libatk-bridge2.0-0t64 libatspi2.0-0t64 libxcomposite1 libxdamage1 \
  libxfixes3 libxrandr2 libasound2t64 libgbm1 libcups2t64 libpango-1.0-0 libcairo2 \
  chromium-headless-shell \
  openjdk-21-jre-headless \
  xvfb xauth
# Los paquetes que lista `flet --version --json` de Flet 1.1.2, para `flet build linux` y `flet test`.
apt-get install -y --no-install-recommends \
  binutils clang cmake lld llvm ninja-build libgtk-3-dev libunwind-dev \
  libsecret-1-0 libsecret-1-dev libasound2-dev libmpv-dev mpv \
  libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev libgstreamer-plugins-bad1.0-dev \
  gstreamer1.0-alsa gstreamer1.0-gl gstreamer1.0-gtk3 gstreamer1.0-libav \
  gstreamer1.0-plugins-bad gstreamer1.0-plugins-base gstreamer1.0-plugins-good \
  gstreamer1.0-plugins-ugly gstreamer1.0-pulseaudio gstreamer1.0-qt5 gstreamer1.0-tools \
  gstreamer1.0-x \
  file desktop-file-utils
# El FUSE de un escritorio Debian 13, sin libfuse2, para abrir un AppImage como un usuario más.
apt-get install -y --no-install-recommends fuse3
# El Caddy de despliegue.md, de su repositorio y en la serie de stack.md, sin su servicio: cada
# prueba corre el suyo. El de Debian 13 es el 2.6.2.
CADDY_SERIES="2.11"
mkdir -p /etc/apt/keyrings
curl -fsSL https://dl.cloudsmith.io/public/caddy/stable/gpg.key -o /etc/apt/keyrings/caddy.asc
cat > /etc/apt/sources.list.d/caddy.sources <<'EOF'
Types: deb
URIs: https://dl.cloudsmith.io/public/caddy/stable/deb/debian
Suites: any-version
Components: main
Signed-By: /etc/apt/keyrings/caddy.asc
EOF
cat > /etc/apt/preferences.d/caddy.pref <<EOF
Package: caddy
Pin: version $CADDY_SERIES.*
Pin-Priority: 990

Package: caddy
Pin: version *
Pin-Priority: -1
EOF
apt-get update
apt-get install -y --no-install-recommends caddy
systemctl disable --now caddy >/dev/null 2>&1 || true
# sshd no queda escuchando: la prueba que lo necesita lo levanta en su puerto.
systemctl disable --now ssh ssh.socket >/dev/null 2>&1 || true
apt-get clean

# Los dos Flutter de stack.md, cada uno en /opt/flutter-<versión>: el de Flet y el de las apps de
# Flutter, que es otro.
FLUTTER_VERSION="3.47.9"
FLUTTER_SHA256=25ed8c3c29d51a7353f2a944310b478af8214920639524b19c50a19e6c044c5a
FLUTTER_APP_VERSION="3.50.1"
FLUTTER_APP_SHA256=4ad17fc8462fbcef2ba19ff4a78c0a16b7147fde1add8578e267ea62cdb92678
install_flutter() {
  if [ "$(uname -m)" != x86_64 ] || [ -x "/opt/flutter-$1/bin/flutter" ]; then
    return
  fi
  flutter=$(mktemp)
  curl -fLsS -o "$flutter" \
    "https://storage.googleapis.com/flutter_infra_release/releases/stable/linux/flutter_linux_$1-stable.tar.xz"
  echo "$2  $flutter" | sha256sum -c --quiet
  rm -rf "/opt/flutter-$1"
  mkdir "/opt/flutter-$1"
  tar -xJf "$flutter" -C "/opt/flutter-$1" --strip-components=1
  rm "$flutter"
  git config --system --add safe.directory "/opt/flutter-$1"
}
install_flutter "$FLUTTER_VERSION" "$FLUTTER_SHA256"
install_flutter "$FLUTTER_APP_VERSION" "$FLUTTER_APP_SHA256"

# El JDK que instala actions/setup-java en el CI, en /opt/temurin-25: el JRE de Debian corre lo
# que compila.
TEMURIN_VERSION="25.0.5+8"
case "$(uname -m)" in
  x86_64) TEMURIN_ARCH=x64; TEMURIN_SHA256=68982529869257d0ee6b824ec5aa270ff8b118bb438670da0b97ebdab178d7fb ;;
  aarch64) TEMURIN_ARCH=aarch64; TEMURIN_SHA256=bb5b2ded252f21c6090cf780b0a408ad0d83bbb557e702955643557f13231880 ;;
  *) echo "Sin Temurin para $(uname -m)." >&2; exit 1 ;;
esac
if ! grep -qs "JAVA_RUNTIME_VERSION=\"$TEMURIN_VERSION\"" /opt/temurin-25/release; then
  temurin=$(mktemp)
  file="OpenJDK25U-jdk_${TEMURIN_ARCH}_linux_hotspot_$(echo "$TEMURIN_VERSION" | tr + _).tar.gz"
  curl -fLsS -o "$temurin" \
    "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-$(echo "$TEMURIN_VERSION" | sed 's/+/%2B/')/$file"
  echo "$TEMURIN_SHA256  $temurin" | sha256sum -c --quiet
  rm -rf /opt/temurin-25
  mkdir /opt/temurin-25
  tar -xzf "$temurin" -C /opt/temurin-25 --strip-components=1
  rm "$temurin"
fi

# Node, el de stack.md, en /opt/node-<versión> y enlazado en /usr/local/bin: el de Debian 13 es
# el 20, y SvelteKit 3 no compila con él.
NODE_VERSION="26.13.1"
case "$(uname -m)" in
  x86_64) NODE_ARCH=x64; NODE_SHA256=5c063e46bab0fbc1c17cc445d7ff129cbdcd0471be6ed83b6ab864f8143bc864 ;;
  aarch64) NODE_ARCH=arm64; NODE_SHA256=89e1853138db51e8b82d3e98ba9c0d3f2956a28e5e55ea1b7e12d25aae92d5dd ;;
  *) echo "Sin Node para $(uname -m)." >&2; exit 1 ;;
esac
if [ ! -x "/opt/node-$NODE_VERSION/bin/node" ]; then
  node=$(mktemp)
  curl -fLsS -o "$node" \
    "https://nodejs.org/dist/v$NODE_VERSION/node-v$NODE_VERSION-linux-$NODE_ARCH.tar.xz"
  echo "$NODE_SHA256  $node" | sha256sum -c --quiet
  rm -rf "/opt/node-$NODE_VERSION"
  mkdir "/opt/node-$NODE_VERSION"
  tar -xJf "$node" -C "/opt/node-$NODE_VERSION" --strip-components=1
  rm "$node"
fi
for tool in node npm npx; do
  ln -sf "/opt/node-$NODE_VERSION/bin/$tool" "/usr/local/bin/$tool"
done

# pnpm, el de stack.md, instalado con el npm de ese Node y enlazado en /usr/local/bin.
PNPM_VERSION="12.23.0"
if [ "$("/opt/node-$NODE_VERSION/bin/pnpm" --version 2>/dev/null)" != "$PNPM_VERSION" ]; then
  "/opt/node-$NODE_VERSION/bin/npm" install --global --no-fund --no-audit "pnpm@$PNPM_VERSION"
fi
ln -sf "/opt/node-$NODE_VERSION/bin/pnpm" /usr/local/bin/pnpm

# El Chromium de Playwright, el de stack.md, en /opt/ms-playwright y con PLAYWRIGHT_BROWSERS_PATH
# en cada sesión: cada versión de Playwright corre solo el suyo, no el de Debian.
PLAYWRIGHT_VERSION="1.65.1"
PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
  "/opt/node-$NODE_VERSION/bin/npx" --yes "playwright@$PLAYWRIGHT_VERSION" install chromium >/dev/null
echo 'export PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright' > /etc/profile.d/playwright.sh

# El SDK de Android, para compilar con AGP, en /opt/android-sdk y con ANDROID_HOME en cada
# sesión: las herramientas de línea de comandos, la plataforma de compileSdk de stack.md y las
# build-tools por defecto de AGP 9.5.1. sdkmanager quedó obsoleto: instala la CLI `android`.
ANDROID_TOOLS="16111833"
ANDROID_PACKAGES="platform-tools platforms/android-37.2 build-tools/36.0.0"
ANDROID_TOOLS_SHA256=0877a1d048fe4a24efe2eff536ca4223f7adeb58648bb81909d33c446918cfa8
if [ "$(uname -m)" = x86_64 ] && [ ! -x /opt/android-sdk/cmdline-tools/latest/bin/android ]; then
  tools=$(mktemp)
  curl -fLsS -o "$tools" \
    "https://dl.google.com/android/repository/commandlinetools-linux-${ANDROID_TOOLS}_latest.zip"
  echo "$ANDROID_TOOLS_SHA256  $tools" | sha256sum -c --quiet
  rm -rf /opt/android-sdk/cmdline-tools
  mkdir -p /opt/android-sdk/cmdline-tools
  unzip -q "$tools" -d /opt/android-sdk/cmdline-tools
  mv /opt/android-sdk/cmdline-tools/cmdline-tools /opt/android-sdk/cmdline-tools/latest
  rm "$tools"
fi
if [ -x /opt/android-sdk/cmdline-tools/latest/bin/android ]; then
  # shellcheck disable=SC2086 # ANDROID_PACKAGES is a list.
  JAVA_HOME=/opt/temurin-25 /opt/android-sdk/cmdline-tools/latest/bin/android --no-metrics \
    --sdk=/opt/android-sdk sdk install $ANDROID_PACKAGES >/dev/null
  echo 'export ANDROID_HOME=/opt/android-sdk' > /etc/profile.d/android.sh
fi

# uv en /usr/local/bin, con la versión fija de arriba.
if ! command -v uv >/dev/null 2>&1 || [ "$(uv --version | cut -d' ' -f2)" != "$UV_VERSION" ]; then
  curl -LsSf "https://astral.sh/uv/$UV_VERSION/install.sh" \
    | env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh
fi

# Solo en WSL: systemd encendido, root por defecto y sin el PATH de Windows.
if grep -qi microsoft /proc/version; then
  cat > /etc/wsl.conf <<'EOF'
[boot]
systemd=true

[user]
default=root

[interop]
appendWindowsPath=false
EOF
fi

# PostgreSQL con el usuario postgres y la contraseña postgres, como el servicio del CI.
if systemctl is-active --quiet postgresql; then
  runuser -u postgres -- psql -q -c "ALTER USER postgres PASSWORD 'postgres'"
fi

mkdir -p /testing
echo "Listo: $(. /etc/os-release; echo "$PRETTY_NAME"), uv $(uv --version | cut -d' ' -f2), Temurin $TEMURIN_VERSION en /opt/temurin-25."
