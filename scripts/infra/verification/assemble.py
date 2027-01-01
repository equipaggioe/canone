"""Build a small repository with plantilla/ alone: a server, a web and a panel that verify people.

    python3 assemble.py <canone> <repository> <port of the web> <port of the panel>

Each web takes plantilla/sveltekit/, over it the both/ of plantilla/call/ and plantilla/verification/,
and over them its own folder of each one, as sveltekit.md, «Verificación» and «Videollamada», tells a
repository to do.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

NAMES = {"PRODUCTO": "sample", "producto": "sample", "DOMINIO": "sample.example"}
SKIPPED = shutil.ignore_patterns(
    ".venv", "node_modules", "__pycache__", ".svelte-kit", "build", ".*_cache", "*.mo"
)


def copy(source: Path, target: Path, names: dict[str, str]) -> None:
    """Copy a folder over another, with the names of the product; its messages are added."""
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        if any(part in SKIPPED(".", relative.parts) for part in relative.parts) or path.is_dir():
            continue
        text = path.read_text(encoding="utf-8")
        for word, value in names.items():
            text = text.replace(word, value)
        copied = target / relative
        copied.parent.mkdir(parents=True, exist_ok=True)
        if relative.parts[0] == "messages" and copied.exists():
            text = json.dumps(json.loads(copied.read_text()) | json.loads(text), ensure_ascii=False)
        copied.write_text(text, encoding="utf-8")


def piece(canone: Path, repository: Path, name: str, port: str, fetch: str) -> None:
    """Put together a web: its path, its port for Playwright and openapi-fetch."""
    template, folder = canone / "plantilla", repository / name
    modules = ("call", "verification")
    for source in ("sveltekit", *(f"{module}/{part}" for part in ("both", name) for module in modules)):
        copy(template / source, folder, NAMES | {"PIEZA": name})
    package = json.loads((folder / "package.json").read_text())
    package["dependencies"] = {"openapi-fetch": fetch}
    (folder / "package.json").write_text(json.dumps(package))
    vite = folder / "vite.config.ts"
    paths = f"paths: {{ base: '/{name}', relative: false }}"
    text = vite.read_text().replace("paths: { relative: false }", paths)
    # The browser opens the room of a call in Equipaggio.
    own = "'default-src': ['self'],"
    assert own in text
    rooms = "\n\t\t\t\t\t'connect-src': ['self', 'wss://equipaggio.net'],"
    vite.write_text(text.replace(own, own + rooms))
    playwright = folder / "playwright.config.ts"
    # verification.sh builds it before the tests.
    text = playwright.read_text().replace("4173", port).replace("pnpm build && ", "")
    playwright.write_text(text.replace("vite preview", f"vite preview --port {port}"))


def main() -> None:
    """Build the repository."""
    canone, repository = Path(sys.argv[1]), Path(sys.argv[2])
    stack = (canone / "stack.md").read_text(encoding="utf-8")
    fetch = re.search(r"^\| `openapi-fetch` \| ([\d.]+) \|", stack, re.M)
    assert fetch is not None
    copy(canone / "plantilla/server", repository / "server", NAMES)
    copy(canone / "plantilla/brand", repository / "brand", {})
    (repository / "scripts").mkdir()
    shutil.copy(canone / "plantilla/scripts/tokens.py", repository / "scripts")
    for name, port in zip(("web", "panel"), sys.argv[3:5], strict=True):
        piece(canone, repository, name, port, fetch[1])
    # The colors of the web, the panel and the server come from brand/tokens/.
    subprocess.run([sys.executable, "scripts/tokens.py"], cwd=repository, check=True)


if __name__ == "__main__":
    main()
