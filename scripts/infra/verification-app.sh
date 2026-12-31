#!/bin/sh
# Builds a small Flutter app with plantilla/ alone (scripts/infra/verification/assemble_app.py) and
# runs on it what the job flutter of the CI runs: format, the client of the API that swagger_parser
# writes from the server of the template, dependency_validator, the analyzer and the tests.
#
#     sh verification-app.sh <canone>
#     sh verification-app.sh <canone> <origin> <session> <file.apk>
#
# The second builds the app to try it by hand on a phone, with what `verification.sh <canone> serve`
# says: the origin of its server and the session of its person. It needs the Flutter of stack.md in
# the PATH, and to build, the JDK and the Android SDK of plantilla/pruebas/setup.sh.
set -eu
canone=$(realpath "$1")
origin=${2:-}
session=${3:-}
apk=${4:-}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 130' INT TERM
step() { printf '\n== %s\n' "$*"; }

step "The app"
mkdir "$work/repo"
python3 "$canone/scripts/infra/verification/assemble.py" "$canone" "$work/repo" 4173 4174
python3 "$canone/scripts/infra/verification/assemble_app.py" "$canone" "$work/repo" > /dev/null
cd "$work/repo"
python3 scripts/tokens.py
cd mobile
flutter pub get > /dev/null
dart format --output=none --set-exit-if-changed lib test

step "What it generates"
dart run swagger_parser > "$work/log" || { cat "$work/log"; exit 1; }
dart run build_runner build > "$work/log" || { cat "$work/log"; exit 1; }
flutter gen-l10n > /dev/null

if [ -n "$apk" ]; then
    step "The APK"
    flutter build apk --target-platform android-arm64 --target lib/main_test.dart \
        --dart-define "API_BASE_URL=$origin" --dart-define "SESSION=$session"
    cp build/app/outputs/flutter-apk/app-release.apk "$apk"
    echo "$apk: adb reverse tcp:${origin##*:} tcp:${origin##*:}, and adb install"
    exit 0
fi

step "What the CI checks"
dart run dependency_validator
dart analyze --fatal-infos
flutter test --reporter failures-only
echo
echo "The app takes the photos and sends them."
