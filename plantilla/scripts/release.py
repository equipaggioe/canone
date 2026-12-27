"""Write what a version declares for the machine that runs it.

    python scripts/release.py --variables "$VARIABLES" dist/release.json

Copied from canone without edits: plataformas/despliegue.md, «Versiones».
release.yml writes it at the root of the artifact, and deploy.py applies
it when the version goes live. It reads the repository, and imports
nothing of the app:

- tasks, browsers, workers and sweep: TIMERS, BROWSER_TIMERS, WORKERS
  and TASKS of server/src/app/tasks.py.
- upload: UPLOAD_MB of server/src/app/config.py.
- permissions: each line of permissions.
- java: each folder with dependencies.txt.
- pieces: landing/, panel/ and web/.
- pwas and installers: the pieces that the RELEASE_ variables of the
  repository publish. The route of a PWA is the scope of its manifest.
"""

import argparse
import ast
import json
import sys
from pathlib import Path

TASKS = "server/src/app/tasks.py"
CONFIG = "server/src/app/config.py"
PIECES = ("landing", "panel", "web")
# despliegue.md, «Caddy»: the megabytes of a server without UPLOAD_MB.
UPLOAD = 10
DESKTOP = {
    "LINUX": "desktop-linux.bin",
    "MACOS": "desktop-macos.dmg",
    "WINDOWS": "desktop-windows.exe",
}


class ReleaseError(Exception):
    """The repository declares something this script cannot read."""


def constant(path: Path, name: str) -> ast.expr | None:
    """Return the value of a constant of the module, or None."""
    if not path.is_file():
        raise ReleaseError(f"{path} does not exist")
    for node in ast.parse(path.read_text(encoding="utf-8"), filename=str(path)).body:
        if isinstance(node, ast.AnnAssign):
            targets: list[ast.expr] = [node.target]
        elif isinstance(node, ast.Assign):
            targets = node.targets
        else:
            continue
        if any(isinstance(target, ast.Name) and target.id == name for target in targets):
            return node.value
    return None


def literal(path: Path, name: str, default: object) -> object:
    """Return the constant of the module, which is a literal."""
    value = constant(path, name)
    if value is None:
        return default
    try:
        return ast.literal_eval(value)
    except ValueError as error:
        raise ReleaseError(f"{name} of {path} is not a literal") from error


def tasks(path: Path) -> list[str]:
    """Return the names of TASKS, whose values are functions."""
    value = constant(path, "TASKS")
    if not isinstance(value, ast.Dict):
        raise ReleaseError(f"{path} does not declare the dictionary TASKS")
    return [
        key.value
        for key in value.keys
        if isinstance(key, ast.Constant) and isinstance(key.value, str)
    ]


def named(path: Path, name: str, known: list[str]) -> dict[str, object]:
    """Return the dictionary of the module, whose keys are in TASKS."""
    value = literal(path, name, {})
    if not isinstance(value, dict):
        raise ReleaseError(f"{name} of {path} is not a dictionary")
    for task in value:
        if task not in known:
            raise ReleaseError(f"{task!r} is in {name} of {path}, and not in TASKS")
    return value


def scope(app: Path) -> str:
    """Return the route of a PWA, without its slashes."""
    path = app / "web/manifest.json"
    if not path.is_file():
        raise ReleaseError(f"{path} does not exist")
    return str(json.loads(path.read_text(encoding="utf-8")).get("scope", "")).strip("/")


def declare(root: Path, variables: dict[str, str]) -> dict[str, object]:
    """Return what the repository at root declares."""
    path = root / TASKS
    known = tasks(path)
    permissions = root / "permissions"
    folders = sorted(folder for folder in root.iterdir() if folder.is_dir())
    apps = [folder for folder in folders if folder.name.split("-")[0] == "mobile"]

    def published(piece: str, platform: str) -> bool:
        name = f"RELEASE_{piece.upper().replace('-', '_')}_{platform}"
        return variables.get(name) == "true"

    return {
        "tasks": named(path, "TIMERS", known),
        "browsers": named(path, "BROWSER_TIMERS", known),
        "workers": list(named(path, "WORKERS", known)),
        "java": [folder.name for folder in folders if (folder / "dependencies.txt").is_file()],
        "permissions": permissions.read_text(encoding="utf-8").splitlines()
        if permissions.is_file()
        else [],
        "upload": literal(root / CONFIG, "UPLOAD_MB", UPLOAD),
        "pwas": {app.name: scope(app) for app in apps if published(app.name, "WEB")},
        "installers": [file for system, file in DESKTOP.items() if published("desktop", system)]
        + [f"{app.name}.apk" for app in apps if published(app.name, "ANDROID")],
        "pieces": [piece for piece in PIECES if (root / piece).is_dir()],
        "sweep": "sweep" in known,
    }


def main() -> None:
    """Write the file, and the folder it goes in."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("target", type=Path, help="like dist/release.json")
    parser.add_argument("--variables", required=True, help="toJSON(vars) of GitHub Actions")
    arguments = parser.parse_args()
    try:
        declared = declare(Path(), json.loads(arguments.variables))
    except ReleaseError as error:
        sys.exit(str(error))
    arguments.target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(declared, indent=2, ensure_ascii=False)
    arguments.target.write_text(f"{text}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
