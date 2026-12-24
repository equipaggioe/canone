"""Bring into a Flutter PWA what it would otherwise load from a CDN.

    python scripts/pwa.py mobile-operations
    python scripts/pwa.py mobile-operations --families notosansjp

Copied from canone without edits: plataformas/flutter.md, «Web».
It runs after `flutter build web --no-web-resources-cdn`, which already
bundles CanvasKit and Roboto, and copies into <app>/build/web/:

- fonts/: the fallback fonts that web/flutter_bootstrap.js points
  fontFallbackBaseUrl to. The emoji and the symbols, and the family of
  each language given, at the paths that the engine in main.dart.js
  asks for, from Google Fonts.
- zxing-wasm/: if the app uses mobile_scanner, the zxing-wasm reader at
  the version mobile_scanner pins, from npm, with its .wasm next to it.
  The app passes zxing-wasm/reader.js to setBarcodeLibraryScriptUrl.
- maplibre-gl/: if the app uses maplibre_gl, maplibre-gl.mjs, its
  worker and its stylesheet at the version maplibre_gl_web pins, from
  npm. The app names them with MapLibreJsSource.urls.
"""

import argparse
import base64
import hashlib
import io
import json
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

FONTS = "https://fonts.gstatic.com/s/"
NPM = "https://registry.npmjs.org/"
# The families every app gets: a name or a note can carry an emoji or a
# symbol in any language.
FAMILIES = ("notocoloremoji", "notosanssymbols", "notosanssymbols2")
# zxing-wasm looks for its .wasm on jsDelivr; this points it next to
# the script, wherever the script is served from.
LOCATE = """
;(() => {
  const base = new URL(".", document.currentScript.src);
  ZXingWASM.setZXingModuleOverrides({
    locateFile: (path, prefix) =>
      path.endsWith(".wasm") ? new URL(path, base).href : prefix + path,
  });
})();
"""


def fetch(url: str) -> bytes:
    """Download a URL, failing on any status but 200."""
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310
        if response.status != 200:
            sys.exit(f"{url}: {response.status}")
        return response.read()


def copy_fonts(build: Path, families: list[str]) -> None:
    """Copy each file of the families that the engine asks for."""
    engine = (build / "main.dart.js").read_text(encoding="utf-8")
    for family in families:
        paths = sorted(set(re.findall(rf'"({family}/v\d+/[\w.-]+\.(?:woff2|ttf))"', engine)))
        if not paths:
            sys.exit(f"The engine of {build} asks for no font of the family {family}")
        for path in paths:
            target = build / "fonts" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(fetch(FONTS + path))


def pinned(app: Path, package: str, file: str, constant: str) -> str | None:
    """Return the version that a package pins, if the app uses it."""
    config = json.loads((app / ".dart_tool" / "package_config.json").read_text(encoding="utf-8"))
    roots = [p["rootUri"] for p in config["packages"] if p["name"] == package]
    if not roots:
        return None
    root = Path(urllib.request.url2pathname(roots[0].removeprefix("file:")))
    found = re.search(rf"{constant} = '([\d.]+)'", (root / file).read_text(encoding="utf-8"))
    if found is None:
        sys.exit(f"{root}: no {constant}")
    return found.group(1)


def npm_files(package: str, version: str, names: list[str]) -> list[bytes]:
    """Return files of dist/ of an npm package, checked by integrity."""
    dist = json.loads(fetch(f"{NPM}{package}/{version}"))["dist"]
    tarball = fetch(dist["tarball"])
    algorithm, digest = dist["integrity"].split("-", 1)
    if base64.b64encode(hashlib.new(algorithm, tarball).digest()).decode() != digest:
        sys.exit(f"{package} {version}: the tarball does not match its integrity")
    files = []
    with tarfile.open(fileobj=io.BytesIO(tarball)) as archive:
        for name in names:
            extracted = archive.extractfile(f"package/dist/{name}")
            if extracted is None:
                sys.exit(f"{package} {version}: no dist/{name}")
            files.append(extracted.read())
    return files


def copy_scanner(build: Path, version: str) -> None:
    """Copy the zxing-wasm reader, with its .wasm next to it."""
    script, wasm = npm_files(
        "zxing-wasm", version, ["iife/reader/index.js", "reader/zxing_reader.wasm"]
    )
    target = build / "zxing-wasm"
    target.mkdir(exist_ok=True)
    (target / "reader.js").write_text(script.decode() + LOCATE, encoding="utf-8")
    (target / "zxing_reader.wasm").write_bytes(wasm)


def copy_maplibre(build: Path, version: str) -> None:
    """Copy maplibre-gl, its worker and its stylesheet."""
    names = ["maplibre-gl.mjs", "maplibre-gl-worker.mjs", "maplibre-gl.css"]
    target = build / "maplibre-gl"
    target.mkdir(exist_ok=True)
    for name, body in zip(names, npm_files("maplibre-gl", version, names), strict=True):
        (target / name).write_bytes(body)


def main() -> None:
    """Copy the fonts and, if the app uses them, scanner and map."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("app", type=Path, help="the folder of the Flutter app")
    parser.add_argument(
        "--families",
        default="",
        help="the fallback families of the languages of the app, comma separated",
    )
    args = parser.parse_args()
    build = args.app / "build" / "web"
    if not (build / "main.dart.js").exists():
        sys.exit(f"{build}: run flutter build web first")
    extra = [family for family in args.families.split(",") if family]
    copy_fonts(build, [*FAMILIES, *extra])
    scanner = pinned(
        args.app,
        "mobile_scanner",
        "lib/src/web/web_library_versions.dart",
        "zxingWasmVersion",
    )
    if scanner is not None:
        copy_scanner(build, scanner)
    maplibre = pinned(args.app, "maplibre_gl_web", "lib/src/js_loader.dart", "kMapLibreJsVersion")
    if maplibre is not None:
        copy_maplibre(build, maplibre)


if __name__ == "__main__":
    main()
