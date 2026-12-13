r"""Install or remove the runners of GitHub Actions of a Debian 13 machine, one per repository.

    sudo python3 runner.py install <owner> <repository>... < tokens
    sudo python3 runner.py remove <owner> <repository>... < tokens

`tokens` has one line per repository, in the same order: its registration token for install, its
removal token for remove. GitHub gives them for an hour.

install installs what the machines of GitHub bring and the jobs use, creates the account runner,
without sudo, and registers in each repository a runner named <host>-linux, which runs as a
service of that account and updates itself. Run again, it registers only the repositories that
have no runner here. A timer deletes every week what the runners no longer use. In WSL, the
disks of Windows are not mounted.

remove unregisters the runner of each repository and deletes its service and its folder.

From canone: plataformas/runner.md.
"""

import argparse
import configparser
import hashlib
import os
import platform
import pwd
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

# runner.md, «Runner»: the version that registers; it updates itself after.
VERSION = "2.339.0"
# The SHA-256 of the archive of each processor, from the release of that version.
CHECKSUMS = {
    "x86_64": ("x64", "f0838d46be1acab720e7d01fdb60ff7b3b5b6c763c3de9d045aadfcbbb4a1599"),
    "aarch64": ("arm64", "e129f0ffb318df105d5bfe077981e1e064fda500be5e9f115574f490d0e21429"),
}
RELEASES = "https://github.com/actions/runner/releases/download"
# runner.md, «Máquina»: the command-line tools of Android, the version of stack.md.
ANDROID = (
    "https://dl.google.com/android/repository/commandlinetools-linux-16111833_latest.zip",
    "0877a1d048fe4a24efe2eff536ca4223f7adeb58648bb81909d33c446918cfa8",
)
ACCOUNT = "runner"
HOME = Path("/var/lib/runner")
SDK = HOME / "android-sdk"
# runner.md, «Máquina»: what the jobs of the template use and the machines of GitHub bring.
PACKAGES = [
    # The runner, the steps and the actions.
    "ca-certificates", "curl", "git", "jq", "unzip", "xz-utils", "zip", "libicu76",
    # python.md, «Proyecto»: uv uses only the Python of the system; Nuitka compiles with its headers.
    "python3", "python3-dev",
    # services.py.
    "postgresql", "postgresql-17-postgis-3", "valkey-server",
    # The job desktop: Qt loads libEGL.
    "libegl1",
    # playwright install-deps chromium, of Playwright 1.65.1 for debian13-x64.
    "xvfb", "xauth", "fonts-noto-color-emoji", "fonts-unifont", "libfontconfig1", "libfreetype6",
    "xfonts-scalable", "fonts-liberation", "fonts-ipafont-gothic", "fonts-wqy-zenhei",
    "fonts-tlwg-loma-otf", "fonts-freefont-ttf", "libasound2t64", "libatk-bridge2.0-0t64",
    "libatk1.0-0t64", "libatspi2.0-0t64", "libcairo2", "libcups2t64", "libdbus-1-3", "libdrm2",
    "libgbm1", "libglib2.0-0t64", "libnspr4", "libnss3", "libpango-1.0-0", "libx11-6", "libxcb1",
    "libxcomposite1", "libxdamage1", "libxext6", "libxfixes3", "libxkbcommon0", "libxrandr2",
    # The linux_dependencies of `flet --version --json`, of Flet 1.1.3.
    "binutils", "clang", "cmake", "lld", "llvm", "ninja-build", "pkg-config", "libgtk-3-dev",
    "libunwind-dev", "libsecret-1-0", "libsecret-1-dev", "libasound2-dev", "libmpv-dev", "mpv",
    "libgstreamer1.0-dev", "libgstreamer-plugins-base1.0-dev", "libgstreamer-plugins-bad1.0-dev",
    "gstreamer1.0-alsa", "gstreamer1.0-gl", "gstreamer1.0-gtk3", "gstreamer1.0-libav",
    "gstreamer1.0-plugins-bad", "gstreamer1.0-plugins-base", "gstreamer1.0-plugins-good",
    "gstreamer1.0-plugins-ugly", "gstreamer1.0-pulseaudio", "gstreamer1.0-qt5", "gstreamer1.0-tools",
    "gstreamer1.0-x",
]
# Each job starts its own: the instances of the packages stay off.
SERVICES = ["postgresql.service", "valkey-server.service"]
SYSCTL = Path("/etc/sysctl.d/runner.conf")
WSL = Path("/etc/wsl.conf")
CLEANUP = Path("/usr/local/lib/runner/cleanup")
UNITS = Path("/etc/systemd/system")
# runner.md, «Disco»: every week, each version of a tool that is not its newest and did not change
# in 30 days.
CLEANUP_SCRIPT = """#!/bin/sh
set -eu
for tool in /var/lib/runner/*/_work/_tool/*/; do
    [ -d "$tool" ] || continue
    ls -dt "$tool"*/ | tail -n +2 | while read -r old; do
        if [ -n "$(find "$old" -maxdepth 0 -mtime +30)" ]; then rm -rf "$old"; fi
    done
done
"""
CLEANUP_SERVICE = """[Unit]
Description=Delete what the runners of GitHub Actions no longer use

[Service]
Type=oneshot
User=runner
ExecStart=/usr/local/lib/runner/cleanup
"""
CLEANUP_TIMER = """[Unit]
Description=Delete every week what the runners of GitHub Actions no longer use

[Timer]
OnCalendar=weekly
Persistent=true

[Install]
WantedBy=timers.target
"""


def run(*command: str | Path, cwd: Path | None = None) -> None:
    subprocess.run([str(part) for part in command], check=True, cwd=cwd)


def as_runner(*command: str | Path, cwd: Path) -> None:
    run("runuser", "-u", ACCOUNT, "--", *command, cwd=cwd)


def download(url: str, expected: str, target: Path) -> None:
    """Download url into target, and fail unless it has its SHA-256."""
    with urllib.request.urlopen(url) as response, target.open("wb") as file:
        shutil.copyfileobj(response, file)
    with target.open("rb") as file:
        actual = hashlib.file_digest(file, "sha256").hexdigest()
    if actual != expected:
        target.unlink()
        raise SystemExit(f"{url} does not match its SHA-256, and nothing was installed.")


def tokens(repositories: list[str]) -> list[str]:
    lines = sys.stdin.read().split()
    if len(lines) != len(repositories):
        raise SystemExit(f"stdin has {len(lines)} tokens for {len(repositories)} repositories.")
    return lines


def wsl() -> bool:
    return "microsoft" in Path("/proc/version").read_text(encoding="utf-8").lower()


def base() -> None:
    """Install the packages, the account and the settings that every runner of the machine uses."""
    env = {**os.environ, "DEBIAN_FRONTEND": "noninteractive"}
    subprocess.run(["apt-get", "update"], check=True, env=env)
    subprocess.run(["apt-get", "install", "--yes", "--no-install-recommends", *PACKAGES], check=True, env=env)
    run("systemctl", "disable", "--now", *SERVICES)
    # despliegue.md, «Valkey»: as in production, Valkey can fork to save with little memory free.
    SYSCTL.write_text("vm.overcommit_memory = 1\n", encoding="utf-8")
    run("sysctl", "--quiet", "--load", SYSCTL)
    if wsl():
        # runner.md, «WSL»: a job cannot read or change the files of Windows.
        settings = configparser.ConfigParser()
        settings.read(WSL, encoding="utf-8")
        settings.setdefault("boot", {})["systemd"] = "true"
        settings.setdefault("automount", {})["enabled"] = "false"
        with WSL.open("w", encoding="utf-8") as file:
            settings.write(file)
    try:
        pwd.getpwnam(ACCOUNT)
    except KeyError:
        run("useradd", "--system", "--create-home", "--home-dir", HOME, "--shell", "/bin/bash", ACCOUNT)
    if not (SDK / "cmdline-tools/latest/bin").is_dir():
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / "tools.zip"
            download(*ANDROID, archive)
            with zipfile.ZipFile(archive) as tools:
                tools.extractall(folder)
            (SDK / "cmdline-tools").mkdir(parents=True, exist_ok=True)
            shutil.move(Path(folder) / "cmdline-tools", SDK / "cmdline-tools/latest")
        for binary in (SDK / "cmdline-tools/latest/bin").iterdir():
            binary.chmod(0o755)
        run("chown", "-R", f"{ACCOUNT}:{ACCOUNT}", SDK)
    CLEANUP.parent.mkdir(parents=True, exist_ok=True)
    CLEANUP.write_text(CLEANUP_SCRIPT, encoding="utf-8")
    CLEANUP.chmod(0o755)
    (UNITS / "runner-cleanup.service").write_text(CLEANUP_SERVICE, encoding="utf-8")
    (UNITS / "runner-cleanup.timer").write_text(CLEANUP_TIMER, encoding="utf-8")
    run("systemctl", "daemon-reload")
    run("systemctl", "enable", "--now", "runner-cleanup.timer")


def install(owner: str, repositories: list[str]) -> None:
    machine = platform.machine()
    if machine not in CHECKSUMS:
        raise SystemExit(f"The runner {VERSION} has no archive for {machine}.")
    secrets = tokens(repositories)
    base()
    architecture, checksum = CHECKSUMS[machine]
    name = f"actions-runner-linux-{architecture}-{VERSION}.tar.gz"
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder) / name
        download(f"{RELEASES}/v{VERSION}/{name}", checksum, archive)
        for repository, token in zip(repositories, secrets, strict=True):
            runner = HOME / repository
            if (runner / ".runner").exists():
                print(f"{repository} already has its runner here.")
                continue
            shutil.rmtree(runner, ignore_errors=True)
            runner.mkdir()
            with tarfile.open(archive) as tar:
                tar.extractall(runner, filter="tar")
            (runner / ".env").write_text(f"LANG=C.UTF-8\nANDROID_HOME={SDK}\n", encoding="utf-8")
            run("chown", "-R", f"{ACCOUNT}:{ACCOUNT}", runner)
            as_runner(
                "./config.sh", "--unattended", "--replace", "--url", f"https://github.com/{owner}/{repository}",
                "--token", token, "--name", f"{socket.gethostname()}-linux", "--work", "_work",
                cwd=runner,
            )
            run("./svc.sh", "install", ACCOUNT, cwd=runner)
            run("./svc.sh", "start", cwd=runner)


def remove(repositories: list[str]) -> None:
    secrets = tokens(repositories)
    for repository, token in zip(repositories, secrets, strict=True):
        runner = HOME / repository
        if not (runner / ".runner").exists():
            raise SystemExit(f"{repository} has no runner here.")
        run("./svc.sh", "stop", cwd=runner)
        run("./svc.sh", "uninstall", cwd=runner)
        as_runner("./config.sh", "remove", "--token", token, cwd=runner)
        shutil.rmtree(runner)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["install", "remove"])
    parser.add_argument("owner")
    parser.add_argument("repositories", nargs="+")
    args = parser.parse_args()
    if os.geteuid() != 0:
        raise SystemExit("runner.py runs as root.")
    if args.action == "install":
        install(args.owner, args.repositories)
    else:
        remove(args.repositories)


if __name__ == "__main__":
    main()
