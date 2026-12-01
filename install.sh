#!/bin/bash
# Installs or updates Quest Log (called Test Tracker before 2.8) on this Mac. Run in Terminal:
#   curl -fsSL https://raw.githubusercontent.com/VitalBio/swqa-test-tracking/main/install.sh | bash
set -euo pipefail

NAMES=("Quest Log.app" "Test Tracker.app")          # its name now, and before 2.8
LATEST="https://github.com/VitalBio/swqa-test-tracking/releases/latest/download"
DEST="${TRACKER_INSTALL_DIR:-/Applications}"

if [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" != "1" ]; then
    echo "Sorry, Quest Log needs a Mac with Apple Silicon (M1 or newer)."
    exit 1
fi
if [ ! -d "$DEST/${NAMES[0]}" ] && [ ! -d "$DEST/${NAMES[1]}" ] &&
   { [ -d "$HOME/Applications/${NAMES[0]}" ] || [ -d "$HOME/Applications/${NAMES[1]}" ]; }; then
    DEST="$HOME/Applications"             # update it where it was installed before
fi
if [ ! -w "$DEST" ]; then                 # not an admin: install just for this user
    DEST="$HOME/Applications"
    mkdir -p "$DEST"
fi

echo "Downloading Quest Log…"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
if [ -n "${TRACKER_ZIP_URL:-}" ]; then
    curl -fL --progress-bar "$TRACKER_ZIP_URL" -o "$TMP/app.zip"
else                                      # the zip's name before 2.8 is the fallback
    curl -fL --progress-bar "$LATEST/Quest-Log-mac.zip" -o "$TMP/app.zip" 2>/dev/null ||
        curl -fL --progress-bar "$LATEST/Test-Tracker-mac.zip" -o "$TMP/app.zip"
fi
mkdir "$TMP/x"
ditto -x -k "$TMP/app.zip" "$TMP/x"
APP="$(cd "$TMP/x" && ls -d *.app 2>/dev/null | head -1)"     # an older version is Test Tracker.app
if [ -z "$APP" ]; then
    echo "The download has no app in it."
    exit 1
fi

for n in "${NAMES[@]}"; do
    pkill -f "$n/Contents/MacOS" 2>/dev/null || true     # close it if it's running (update)
done
sleep 1
for n in "${NAMES[@]}"; do
    rm -rf "${DEST:?}/$n"                  # the old name goes too, so there's only one copy
done
mv "$TMP/x/$APP" "$DEST/"
xattr -dr com.apple.quarantine "$DEST/$APP" 2>/dev/null || true

echo "✓ Installed ${APP%.app} in $DEST. Opening it now…"
open "$DEST/$APP"
