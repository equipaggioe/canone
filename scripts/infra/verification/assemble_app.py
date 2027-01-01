"""Build the Flutter app of the product of assemble.py: one that verifies people, also in a call.

    python3 assemble_app.py <canone> <repository>

It takes what `flutter create` leaves in mobile/, over it plantilla/flutter/, and over it
plantilla/verification/flutter/ and plantilla/call/flutter/, as flutter.md, «Verificación» and
«Videollamada», tells a repository to do.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from assemble import NAMES, copy

PIECE = "mobile"
# What both add to pubspec.yaml: what the app uses, and what only its tests use.
USED = (
    "camera",
    "flutter_webrtc",
    "image",
    "package_info_plus",
    "path_provider",
    "url_launcher",
    "uuid",
    "wakelock_plus",
)
TESTED = {"camera_platform_interface": "any", "plugin_platform_interface": "any"}
PERMISSIONS = """
    <uses-permission android:name="android.permission.INTERNET"/>
    <!-- The video call; package:camera declares them too. -->
    <uses-permission android:name="android.permission.CAMERA"/>
    <uses-permission android:name="android.permission.RECORD_AUDIO"/>
    <uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS"/>
    <!-- package:camera asks for it, to write outside the app. -->
    <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" tools:node="remove"/>
"""


def main() -> None:
    """Build the app."""
    canone, repository = Path(sys.argv[1]), Path(sys.argv[2])
    template, app = canone / "plantilla", repository / PIECE
    create = ["flutter", "create", "--org", "example.sample", "--project-name", PIECE]
    subprocess.run([*create, "--platforms", "android,ios", str(app)], check=True)
    (app / "test/widget_test.dart").unlink()
    texts = {}
    for source in ("flutter", "verification/flutter", "call/flutter"):
        copy(template / source, app, NAMES | {"PIEZA": PIECE})
        texts |= json.loads((app / "lib/l10n/app_es.arb").read_text(encoding="utf-8"))
    (app / "lib/l10n/app_es.arb").write_text(json.dumps(texts, ensure_ascii=False), encoding="utf-8")
    wrapper = "gradle/wrapper/gradle-wrapper.properties"
    shutil.copy(template / "android" / wrapper, app / "android" / wrapper)
    shutil.copy(canone / "scripts/infra/verification/main.dart", app / "lib/main_test.dart")

    stack = (canone / "stack.md").read_text(encoding="utf-8")
    versions = dict(re.findall(r"^\| ([a-z_]+) \| ([\d.]+) \|", stack, re.M))
    pubspec = app / "pubspec.yaml"
    text = pubspec.read_text(encoding="utf-8")
    used = "".join(f"  {name}: {versions[name]}\n" for name in USED)
    tested = "".join(f"  {name}: {version}\n" for name, version in TESTED.items())
    text = text.replace("\ndev_dependencies:\n", f"{used}\ndev_dependencies:\n{tested}")
    pubspec.write_text(text, encoding="utf-8")

    manifest = app / "android/app/src/main/AndroidManifest.xml"
    root = '<manifest xmlns:android="http://schemas.android.com/apk/res/android"'
    text = manifest.read_text(encoding="utf-8")
    assert f"{root}>" in text
    tools = 'xmlns:tools="http://schemas.android.com/tools"'
    text = text.replace(f"{root}>", f"{root}\n    {tools}>{PERMISSIONS}")
    manifest.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
