r"""Install GoatCounter at /usr/local/bin/goatcounter, the version that counts the landing.

    sudo python3 goatcounter.py

Debian 13 has no GoatCounter. It runs before install.py on a machine with a landing, and again
when the version changes; install.py restarts its units.

From canone: plataformas/despliegue.md, «Máquina» and «Estadísticas».
"""

import gzip
import hashlib
import platform
import shutil
import tempfile
import urllib.request
from pathlib import Path

# stack.md, «Despliegue»: the version of GoatCounter.
VERSION = "2.7.0"
# despliegue.md, «Máquina»: the SHA-256 of the archive of each processor, from the release of that
# version.
CHECKSUMS = {
    "x86_64": ("amd64", "98d221cb9c8ef2bf76d8daa9cca647839f8d8b0bb5bc7400ff9337c5da834511"),
    "aarch64": ("arm64", "ff5b2670b858bbe48802dfdc74130b6dcde2de9f5c1229b838eb9132769307dd"),
}
RELEASES = "https://github.com/arp242/goatcounter/releases/download"
TARGET = Path("/usr/local/bin/goatcounter")


def download(name: str, expected: str, folder: Path) -> Path:
    """Download the archive name of VERSION into folder, and fail unless it has its SHA-256."""
    archive = folder / name
    with urllib.request.urlopen(f"{RELEASES}/v{VERSION}/{name}") as response:
        with archive.open("wb") as file:
            shutil.copyfileobj(response, file)
    with archive.open("rb") as file:
        actual = hashlib.file_digest(file, "sha256").hexdigest()
    if actual != expected:
        raise SystemExit(f"{name} does not match its SHA-256, and nothing was installed.")
    return archive


def main() -> None:
    """Install the GoatCounter of VERSION, in place of the one there is."""
    machine = platform.machine()
    if machine not in CHECKSUMS:
        raise SystemExit(f"GoatCounter {VERSION} has no archive for {machine}.")
    processor, checksum = CHECKSUMS[machine]
    name = f"goatcounter-v{VERSION}-linux-{processor}.gz"
    # Next to the target, so the rename replaces it at once.
    new = TARGET.with_name("goatcounter.new")
    with tempfile.TemporaryDirectory() as folder:
        archive = download(name, checksum, Path(folder))
        # Read before the target opens: a bad archive leaves no goatcounter.new.
        binary = gzip.decompress(archive.read_bytes())
    new.write_bytes(binary)
    new.chmod(0o755)
    new.replace(TARGET)


if __name__ == "__main__":
    main()
