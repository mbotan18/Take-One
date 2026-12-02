#!/bin/sh
# Installs or updates Take One on a Mac from the latest GitHub release:
#   curl -fsSL https://raw.githubusercontent.com/mbotan18/Take-One/main/install-mac.sh | sh
# Files fetched with curl are not marked as downloaded from the internet, so macOS opens the app without asking.
# Your takes are kept in ~/Library/Application Support/Take One, so updating does not touch them.
set -eu
URL=https://github.com/mbotan18/Take-One/releases/latest/download/TakeOne-mac.zip

[ "$(uname -s)" = Darwin ] || { echo "This installer is for macOS."; exit 1; }
[ "$(uname -m)" = arm64 ] || { echo "Take One for Mac needs Apple Silicon (M1 or newer)."; exit 1; }

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
echo "Downloading Take One..."
curl -fL --progress-bar -o "$TMP/TakeOne-mac.zip" "$URL"
ditto -x -k "$TMP/TakeOne-mac.zip" "$TMP"

DEST=/Applications
[ -w "$DEST" ] || DEST="$HOME/Applications"
mkdir -p "$DEST"
pkill -f "Take One.app/Contents/MacOS/TakeOne" 2> /dev/null || true  # an older copy still running
rm -rf "$DEST/Take One.app"
mv "$TMP/Take One.app" "$DEST/"
echo "Installed in $DEST. Opening it now."
open "$DEST/Take One.app"
