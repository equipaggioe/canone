r"""Install or remove the runners of GitHub Actions of a Debian 13 machine, one per repository.

    sudo python3 runner.py install <owner> <repository>... [--prepare] [--jobs <n>] [--memory <cap>] < tokens
    sudo python3 runner.py prepare [--jobs <n>] [--memory <cap>]
    sudo python3 runner.py remove <owner> [<repository>...] [--uninstall] < tokens
    sudo python3 runner.py list
    sudo python3 runner.py status
    sudo python3 runner.py first <run>...

`tokens` has one line per repository, in the same order: its registration token for install, its
removal token for remove. GitHub gives them for an hour.

install registers in each repository a runner named <host>-linux, which runs as a service of the
account runner and updates itself, and touches nothing else of the machine: it has to be
prepared. A repository given that has a runner here gets it anew: its service and its folder go
first, so one that GitHub no longer has registers again. With --prepare it prepares the machine
first.

prepare installs what the machines of GitHub bring and the jobs use, creates the account runner,
without sudo, and sets the machine for its runners; it registers none. Each run brings the
machine up to date with this runner.py: the packages, --jobs, --memory and the environment of the
runners already here. The machine runs at most --jobs jobs at a time, 1 if it is not given: the
others wait. The runners share one cache of tools, and each job leaves its folder empty. A timer
deletes every week what the runners no longer use. Out of a container and of WSL, a machine
without swap gets a swap file. The runners and their jobs run in runner.slice, which takes at most
--memory, a size like 4G or a percentage of the memory like 50 %, 90 % if it is not given: a job
that wants more is killed, and the machine keeps answering. A new --memory holds at once, without
starting the runners again. In WSL, the disks of Windows are not mounted.

remove unregisters the runner of each repository and deletes its service and its folder. With
--uninstall it then takes off the machine what install left for the runners: the account runner
with its folder, the scripts of the jobs, the timer of the cleanup, runner.slice, the setting of
the memory and, in WSL, the disks of Windows unmounted. The runner here of a repository not given goes too, its
service and its folder, without unregistering it: the repositories given are every one that
GitHub still has. The packages and the swap stay: install does not know whether they were there
before.

list prints the repositories that have their runner here, one per line.

status prints how the machine is set, one fact per line: `jobs <n>`, the jobs it runs at a time;
`busy <n>`, the slots that jobs hold now; `waiting <n>`, the jobs that wait for one, and
`runner <repository> <state>` for each runner, with the state of its service (systemctl
is-active). Without install, it prints `jobs 0`.

first puts the jobs of those runs of GitHub, by their id, ahead of the others that wait for a slot,
in the order given and before those of an earlier first. The rest keep their turn, by arrival. A
run whose jobs did not arrive yet goes ahead when they do. It prints `waits <run>` for each job
that waits, the next one first.

From canone: plataformas/runner.md.
"""

import argparse
import configparser
import hashlib
import os
import platform
import pwd
import re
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
# runner.md, «Máquina»: Flutter looks for google-chrome, and without it the test never ends.
CHROMIUM = Path("/usr/bin/chromium-headless-shell")
# runner.md, «Disco»: the cache of tools of the setup-* actions, one for every runner.
TOOLS = HOME / "_tool"
# runner.md, «Jobs a la vez»: a lock file per job that can run at a time.
SLOTS = HOME / "_slots"
SWAP = Path("/swapfile")
SWAP_SIZE = "4G"
# runner.md, «Máquina»: what the jobs of the template use and the machines of GitHub bring.
PACKAGES = [
    # The runner, the steps and the actions; release.yml publishes with gh.
    "ca-certificates", "curl", "gh", "git", "jq", "unzip", "xz-utils", "zip", "libicu76",
    # sdkmanager, which installs platform-tools of Android.
    "openjdk-25-jre-headless",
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
    # flutter test --platform chrome: the machines of GitHub bring Chrome.
    "chromium-headless-shell",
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
LIB = Path("/usr/local/lib/runner")
CLEANUP = LIB / "cleanup"
STARTED = LIB / "job-started.sh"
COMPLETED = LIB / "job-completed.sh"
SLOT = LIB / "slot.py"
# runner.md, «Jobs a la vez»: the runs that go ahead. Out of _slots, where a job can write.
FIRST = LIB / "first"
FSTAB = Path("/etc/fstab")
UNITS = Path("/etc/systemd/system")
# runner.md, «Memoria»: the runners and their jobs, with a cap on their memory.
SLICE = "runner.slice"
SLICE_UNIT = """[Unit]
Description=The runners of GitHub Actions and their jobs

[Slice]
MemoryMax={memory}
"""
MEMORY = "90%"
# What systemctl set-property leaves, until the machine starts again.
SLICE_RUNTIME = Path("/run/systemd/system.control") / f"{SLICE}.d"
# The drop-in that puts the service of a runner in the slice.
CONFINE = f"""[Service]
Slice={SLICE}
"""
# runner.md, «Disco»: every week, each version of a tool that is not its newest and did not change
# in 30 days.
CLEANUP_SCRIPT = """#!/bin/sh
set -eu
for tool in /var/lib/runner/_tool/*/; do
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
# runner.md, «Jobs a la vez»: the runner runs it before each job.
STARTED_SCRIPT = """#!/bin/sh
exec python3 /usr/local/lib/runner/slot.py {jobs}
"""
# runner.md, «Disco»: the runner runs it after each job. The next job gets its commit again.
COMPLETED_SCRIPT = """#!/bin/sh
set -eu
if [ -d "${GITHUB_WORKSPACE:-}" ]; then
    chmod -R u+w "$GITHUB_WORKSPACE"
    find "$GITHUB_WORKSPACE" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
fi
"""
SLOT_SCRIPT = '''"""runner.md, «Jobs a la vez»: wait for a free slot of the machine and hold it for the job.

    python3 slot.py <jobs>                        job-started.sh, in the Runner.Worker of the job
    python3 slot.py hold <worker> <start>         the holder it leaves, with the lock open
    python3 slot.py queue                         prints the runs that wait, the next one first

The holder keeps the lock of the slot until the Runner.Worker of the job ends, finished or
killed. It runs without RUNNER_TRACKING_ID: the runner kills the processes that a job leaves,
and it would free the slot before the job ends.

A job that waits leaves a file with its run, and only the next one takes a slot: first the runs of
the file `first`, in its order, and then by arrival.
"""

import fcntl
import os
import subprocess
import sys
import time
from pathlib import Path

SLOTS = Path("/var/lib/runner/_slots")
FIRST = Path(__file__).with_name("first")


def stat(pid: int) -> list[str]:
    """Return the fields of /proc/<pid>/stat after the name: the state is the first."""
    return Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").rsplit(")", 1)[1].split()


def started(pid: int) -> str:
    return stat(pid)[19]


def worker() -> int:
    pid = os.getppid()
    while pid > 1:
        if Path(f"/proc/{pid}/comm").read_text(encoding="utf-8").strip() == "Runner.Worker":
            return pid
        pid = int(stat(pid)[1])
    raise SystemExit("slot.py runs in the job of a runner.")


def hold(pid: int, start: str) -> None:
    while True:
        try:
            if started(pid) != start:
                return
        except OSError:
            return
        time.sleep(2)


def queue() -> list[tuple[int, int, int, str]]:
    """Return the jobs that wait, the next one first: its rank in `first`, its arrival, pid and run."""
    first = FIRST.read_text(encoding="utf-8").split() if FIRST.is_file() else []
    waiting = []
    for path in SLOTS.glob("waiting-*"):
        pid = int(path.name.removeprefix("waiting-"))
        try:
            start, run = path.read_text(encoding="utf-8").split()
            alive = started(pid) == start
        except OSError:
            alive = False
        if alive:
            rank = first.index(run) if run in first else len(first)
            waiting.append((rank, int(start), pid, run))
        else:
            path.unlink(missing_ok=True)
    return sorted(waiting)


def wait(jobs: int) -> None:
    pid = worker()
    start = started(pid)
    mine = SLOTS / f"waiting-{pid}"
    # Whole from the start: another job may read it at any time.
    draft = SLOTS / f"draft-{pid}"
    draft.write_text(f"{start} {os.environ.get('GITHUB_RUN_ID', '0')}", encoding="utf-8")
    draft.replace(mine)
    try:
        take(jobs, pid, start)
    finally:
        mine.unlink(missing_ok=True)


def take(jobs: int, pid: int, start: str) -> None:
    told = False
    while True:
        waiting = [entry[2] for entry in queue()]
        if pid not in waiting:
            raise SystemExit("The job ended while it waited.")
        turn = waiting[0] == pid
        for slot in range(1, jobs + 1) if turn else ():
            fd = os.open(SLOTS / str(slot), os.O_RDWR | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                os.close(fd)
                continue
            env = {name: value for name, value in os.environ.items() if name != "RUNNER_TRACKING_ID"}
            subprocess.Popen(
                [sys.executable, __file__, "hold", str(pid), start],
                env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, pass_fds=(fd,), start_new_session=True,
            )
            print(f"The job takes the slot {slot} of {jobs} of the machine.")
            return
        if not told:
            print(f"The {jobs} slots of the machine are busy: the job waits for one.", flush=True)
            told = True
        time.sleep(5)


if __name__ == "__main__":
    if sys.argv[1] == "hold":
        hold(int(sys.argv[2]), sys.argv[3])
    elif sys.argv[1] == "queue":
        print("\\n".join(run for *_, run in queue()))
    else:
        wait(int(sys.argv[1]))
'''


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


def container() -> bool:
    return subprocess.run(["systemd-detect-virt", "--container", "--quiet"], check=False).returncode == 0


def swap() -> None:
    """runner.md, «Máquina»: a peak of memory of a job goes to swap and does not kill it.

    In a container and in WSL the swap is of the host.
    """
    if wsl() or container():
        return
    if subprocess.run(["swapon", "--show", "--noheadings"], check=True, capture_output=True, text=True).stdout:
        return
    run("fallocate", "--length", SWAP_SIZE, SWAP)
    SWAP.chmod(0o600)
    run("mkswap", SWAP)
    run("swapon", SWAP)
    entry = f"{SWAP} none swap sw 0 0"
    if entry not in FSTAB.read_text(encoding="utf-8").splitlines():
        with FSTAB.open("a", encoding="utf-8") as file:
            file.write(entry + "\n")


def memory_cap(value: str) -> str:
    """Return --memory as MemoryMax takes it: a size with K, M, G or T, or a percentage."""
    value = value.replace(" ", "").upper().removesuffix("B")
    if not re.fullmatch(r"[1-9]\d*(\.\d+)?[KMGT]|(100|[1-9]\d?)%", value):
        raise SystemExit(f"--memory is a size, like 4G or 512M, or a percentage, like 50%; not {value}.")
    return value


def base(jobs: int, memory: str = MEMORY) -> None:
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
    # runner.md, «Máquina»: without platform-tools, which the machines of GitHub bring, Flutter
    # finds no SDK; installing it leaves the licenses accepted.
    as_runner(SDK / "cmdline-tools/latest/bin/sdkmanager", "platform-tools", cwd=HOME)
    for folder in (TOOLS, SLOTS):
        folder.mkdir(exist_ok=True)
        run("chown", f"{ACCOUNT}:{ACCOUNT}", folder)
    LIB.mkdir(parents=True, exist_ok=True)
    scripts = {
        CLEANUP: CLEANUP_SCRIPT,
        STARTED: STARTED_SCRIPT.format(jobs=jobs),
        COMPLETED: COMPLETED_SCRIPT,
        SLOT: SLOT_SCRIPT,
    }
    for path, text in scripts.items():
        path.write_text(text, encoding="utf-8")
        path.chmod(0o755)
    swap()
    (UNITS / "runner-cleanup.service").write_text(CLEANUP_SERVICE, encoding="utf-8")
    (UNITS / "runner-cleanup.timer").write_text(CLEANUP_TIMER, encoding="utf-8")
    (UNITS / SLICE).write_text(SLICE_UNIT.format(memory=memory), encoding="utf-8")
    # A runner reads its .env and its slice when it starts: one already here takes this one's.
    changed = []
    for repository in here():
        # Both run: each writes its file.
        if environment(HOME / repository) | confine(HOME / repository):
            changed.append(repository)
    run("systemctl", "daemon-reload")
    # daemon-reload does not change the cap of the slice while it runs: this does, now.
    run("systemctl", "set-property", "--runtime", SLICE, f"MemoryMax={memory}")
    run("systemctl", "enable", "--now", "runner-cleanup.timer")
    for repository in changed:
        run("./svc.sh", "stop", cwd=HOME / repository)
        run("./svc.sh", "start", cwd=HOME / repository)


def environment(runner: Path) -> bool:
    """Write the .env of the runner, and return whether it changed: the runner reads it when it starts."""
    text = (
        f"LANG=C.UTF-8\nANDROID_HOME={SDK}\nCHROME_EXECUTABLE={CHROMIUM}\nRUNNER_TOOL_CACHE={TOOLS}\n"
        f"ACTIONS_RUNNER_HOOK_JOB_STARTED={STARTED}\nACTIONS_RUNNER_HOOK_JOB_COMPLETED={COMPLETED}\n"
    )
    path = runner / ".env"
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8")
    run("chown", f"{ACCOUNT}:{ACCOUNT}", path)
    return True


def service(runner: Path) -> str:
    """Return the name of the service of the runner, empty without one: svc.sh leaves it in .service."""
    path = runner / ".service"
    return path.read_text(encoding="utf-8").strip() if path.is_file() else ""


def confine(runner: Path) -> bool:
    """Put the service of the runner in runner.slice, and return whether it changed.

    The service takes it when it starts again.
    """
    name = service(runner)
    if not name:
        return False
    path = UNITS / f"{name}.d" / "runner.conf"
    if path.is_file() and path.read_text(encoding="utf-8") == CONFINE:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(CONFINE, encoding="utf-8")
    return True


def unconfine(name: str) -> None:
    """Delete the drop-in of a service of a runner that goes."""
    if name:
        shutil.rmtree(UNITS / f"{name}.d", ignore_errors=True)


def install(owner: str, repositories: list[str], jobs: int, prepare: bool, memory: str = MEMORY) -> None:
    machine = platform.machine()
    if machine not in CHECKSUMS:
        raise SystemExit(f"The runner {VERSION} has no archive for {machine}.")
    secrets = tokens(repositories)
    if prepare:
        base(jobs, memory)
    elif not STARTED.is_file():
        raise SystemExit("The machine is not prepared: run prepare, or install with --prepare.")
    architecture, checksum = CHECKSUMS[machine]
    name = f"actions-runner-linux-{architecture}-{VERSION}.tar.gz"
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder) / name
        download(f"{RELEASES}/v{VERSION}/{name}", checksum, archive)
        for repository, token in zip(repositories, secrets, strict=True):
            runner = HOME / repository
            if runner.exists():
                print(f"{repository} had a runner here: it registers anew.")
            drop(runner)
            runner.mkdir()
            with tarfile.open(archive) as tar:
                tar.extractall(runner, filter="tar")
            run("chown", "-R", f"{ACCOUNT}:{ACCOUNT}", runner)
            environment(runner)
            as_runner(
                "./config.sh", "--unattended", "--replace", "--url", f"https://github.com/{owner}/{repository}",
                "--token", token, "--name", f"{socket.gethostname()}-linux", "--work", "_work",
                cwd=runner,
            )
            run("./svc.sh", "install", ACCOUNT, cwd=runner)
            confine(runner)
            run("systemctl", "daemon-reload")
            run("./svc.sh", "start", cwd=runner)


def drop(runner: Path) -> None:
    """Take a runner off this machine, its service and its folder, without unregistering it.

    Its service may already be stopped, or gone with a folder half deleted: neither stops this.
    """
    name = service(runner)
    if name:
        subprocess.run(["./svc.sh", "stop"], check=False, cwd=runner)
        subprocess.run(["./svc.sh", "uninstall"], check=False, cwd=runner)
    unconfine(name)
    shutil.rmtree(runner, ignore_errors=True)


def here() -> list[str]:
    """Return the repositories that have their runner on this machine."""
    return sorted(path.parent.name for path in HOME.glob("*/.runner"))


def status() -> None:
    """Print the jobs at a time, the slots busy and waited for, and the state of each runner."""
    words = STARTED.read_text(encoding="utf-8").split() if STARTED.is_file() else []
    print(f"jobs {words[-1] if words and words[-1].isdigit() else 0}")
    # runner.md, «Jobs a la vez»: a job that holds a slot leaves `slot.py hold`, and one that waits
    # for one runs `slot.py <jobs>`.
    busy = waiting = 0
    for cmdline in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            command = cmdline.read_bytes().split(b"\0")
        except OSError:
            continue
        if len(command) > 2 and command[1] == str(SLOT).encode():
            if command[2] == b"hold":
                busy += 1
            elif command[2].isdigit():
                waiting += 1
    print(f"busy {busy}")
    print(f"waiting {waiting}")
    for repository in here():
        name = service(HOME / repository)
        state = "unknown"
        if name:
            answer = subprocess.run(["systemctl", "is-active", name], capture_output=True, text=True, check=False)
            state = answer.stdout.strip() or state
        print(f"runner {repository} {state}")


def first(runs: list[str]) -> None:
    """Put the jobs of those runs ahead of the others that wait, and print who waits."""
    if not runs or not all(run.isdigit() for run in runs):
        raise SystemExit("first needs the ids of the runs, which are numbers.")
    if not SLOT.is_file() or "def queue(" not in SLOT.read_text(encoding="utf-8"):
        raise SystemExit("The machine does not order its jobs: run prepare with this runner.py.")
    before = FIRST.read_text(encoding="utf-8").split() if FIRST.is_file() else []
    # The runs that ended stay in the file until a hundred newer ones take their place.
    order = list(dict.fromkeys([*runs, *before]))[:100]
    draft = FIRST.with_suffix(".new")
    draft.write_text("\n".join(order) + "\n", encoding="utf-8")
    draft.chmod(0o644)
    draft.replace(FIRST)
    waiting = subprocess.run([sys.executable, SLOT, "queue"], check=True, capture_output=True, text=True)
    for run_id in waiting.stdout.split():
        print(f"waits {run_id}")


def remove(repositories: list[str], uninstall: bool) -> None:
    secrets = tokens(repositories) if repositories else []
    for repository, token in zip(repositories, secrets, strict=True):
        runner = HOME / repository
        if not (runner / ".runner").exists():
            raise SystemExit(f"{repository} has no runner here.")
        name = service(runner)
        # uninstall stops the service, and a remove cut after taking it off is run again: stop alone
        # would fail without it.
        run("./svc.sh", "uninstall", cwd=runner)
        unconfine(name)
        as_runner("./config.sh", "remove", "--token", token, cwd=runner)
        shutil.rmtree(runner)
    if uninstall:
        # GitHub no longer has them: their machine was left while it did not answer.
        for repository in sorted(set(here()) - set(repositories)):
            print(f"{repository} is not given: its runner goes from here, not from GitHub.")
            drop(HOME / repository)
        machine()


def machine() -> None:
    """Take off what install left for the runners, but the packages and the swap."""
    subprocess.run(["systemctl", "disable", "--now", "runner-cleanup.timer"], check=False)
    for unit in ("runner-cleanup.service", "runner-cleanup.timer", SLICE):
        (UNITS / unit).unlink(missing_ok=True)
    shutil.rmtree(SLICE_RUNTIME, ignore_errors=True)
    run("systemctl", "daemon-reload")
    shutil.rmtree(LIB, ignore_errors=True)
    SYSCTL.unlink(missing_ok=True)
    try:
        pwd.getpwnam(ACCOUNT)
    except KeyError:
        pass
    else:
        # What a job left running, like the holder of a slot, would keep the account in use.
        subprocess.run(["pkill", "--uid", ACCOUNT], check=False)
        run("userdel", "--force", ACCOUNT)
    shutil.rmtree(HOME, ignore_errors=True)
    if wsl() and WSL.is_file():
        settings = configparser.ConfigParser()
        settings.read(WSL, encoding="utf-8")
        if settings.has_option("automount", "enabled"):
            settings.remove_option("automount", "enabled")
            with WSL.open("w", encoding="utf-8") as file:
                settings.write(file)
    print("The machine has no runner left. The packages and the swap stay.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["install", "prepare", "remove", "list", "status", "first"])
    parser.add_argument("owner", nargs="?")
    parser.add_argument("repositories", nargs="*")
    parser.add_argument("--jobs", type=int, default=1, help="jobs that the machine runs at a time")
    parser.add_argument("--memory", default=MEMORY, help="memory that the runners take at most, like 4G or 50%%")
    parser.add_argument("--uninstall", action="store_true", help="then take the runners off the machine")
    parser.add_argument("--prepare", action="store_true", help="prepare the machine before installing")
    args = parser.parse_args()
    if os.geteuid() != 0:
        raise SystemExit("runner.py runs as root.")
    if args.jobs < 1:
        raise SystemExit("--jobs is 1 or more.")
    memory = memory_cap(args.memory)
    if args.action == "list":
        print("\n".join(here()))
    elif args.action == "status":
        status()
    elif args.action == "first":
        # Its arguments are only runs: the first one falls in owner.
        first([args.owner, *args.repositories] if args.owner else [])
    elif args.action == "prepare":
        base(args.jobs, memory)
    elif args.owner is None or not (args.repositories or (args.action == "remove" and args.uninstall)):
        raise SystemExit(f"{args.action} needs the owner and the repositories.")
    elif args.action == "install":
        install(args.owner, args.repositories, args.jobs, args.prepare, memory)
    else:
        remove(args.repositories, args.uninstall)


if __name__ == "__main__":
    main()
