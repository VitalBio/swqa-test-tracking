#!/usr/bin/env bash
# Build "Quest Log.app" into dist/.  Pass --install to also copy it to /Applications.
set -euo pipefail
cd "$(dirname "$0")/.."                 # the repo root

[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt pyinstaller

.venv/bin/pyinstaller --noconfirm --clean --log-level WARN \
    --windowed \
    --name "Quest Log" \
    --icon "$PWD/assets/icon.icns" \
    --osx-bundle-identifier com.vitalbio.test-tracker \
    --add-data "$PWD/CHANGELOG.md:." \
    --add-data "$PWD/assets/icon.png:assets" \
    --add-data "$PWD/assets/logo.png:assets" \
    --specpath build \
    src/test_tracker.py

# Stamp the version from src/app_info.py into the app (shown in Finder → Get Info),
# then re-sign, since editing Info.plist invalidates the signature.
VERSION="$(sed -n 's/^APP_VERSION *= *"\([^"]*\)".*/\1/p' src/app_info.py)"
PLIST="dist/Quest Log.app/Contents/Info.plist"
for key in CFBundleShortVersionString CFBundleVersion; do
    /usr/libexec/PlistBuddy -c "Set :$key $VERSION" "$PLIST" 2>/dev/null ||
        /usr/libexec/PlistBuddy -c "Add :$key string $VERSION" "$PLIST"
done
codesign --force --deep --sign - "dist/Quest Log.app" 2>/dev/null

echo "✓ Built dist/Quest Log.app (version $VERSION)"

if [ "${1:-}" = "--install" ]; then
    rm -rf "/Applications/Test Tracker.app" "/Applications/Quest Log.app"    # Test Tracker = its name before 2.8
    cp -R "dist/Quest Log.app" /Applications/
    echo "✓ Installed to /Applications — open it from Launchpad or Spotlight"
fi
