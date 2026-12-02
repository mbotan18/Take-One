#!/bin/sh
# Builds "Take One.app" for the Mac it runs on: dist/TakeOne-mac-apple-silicon.zip on an M1 or newer, and
# dist/TakeOne-mac-intel.zip on an Intel Mac. Both need macOS 14 or later (numpy's Mac builds). Run it after ./start.sh has run once
# so the models and face tracking files are present. The release workflow runs it on GitHub's Mac runners.
# For the smallest download, put an int8 CTranslate2 conversion of whisper-base.en in models/whisper-base.en.
# Usage: ./build_mac.sh [python] [model folder]
set -eu
cd "$(dirname "$0")"
PY=${1:-.venv/bin/python}
MODEL=$(cd "${2:-models/whisper-base.en}" && pwd)
VERSION=$(tr -d '[:space:]' < VERSION)
APP="dist/Take One.app"
case $(uname -m) in arm64) ZIP=dist/TakeOne-mac-apple-silicon.zip ;; *) ZIP=dist/TakeOne-mac-intel.zip ;; esac

# The page as the desktop serves it: without the phone engine (static/vendor/engine) or test files.
rm -rf build/static build/TakeOne.iconset dist/TakeOne.app "$APP" "$ZIP"
mkdir -p build
rsync -a --exclude /vendor/engine --exclude /_t static/ build/static/

# The app icon, from the store icon.
mkdir build/TakeOne.iconset
for s in 16 32 128 256 512; do
  sips -z $s $s play/graphics/icon-512.png --out "build/TakeOne.iconset/icon_${s}x${s}.png" > /dev/null
  [ $s = 512 ] || sips -z $((s * 2)) $((s * 2)) play/graphics/icon-512.png --out "build/TakeOne.iconset/icon_${s}x${s}@2x.png" > /dev/null
done
iconutil -c icns build/TakeOne.iconset -o build/TakeOne.icns

"$PY" -m PyInstaller --noconfirm --clean --log-level ERROR --onedir --windowed --name TakeOne --specpath build \
  --osx-bundle-identifier app.takeone --icon "$PWD/build/TakeOne.icns" \
  --collect-all ctranslate2 --collect-data faster_whisper --hidden-import claude_tool \
  --exclude-module av --exclude-module huggingface_hub --exclude-module tkinter --exclude-module matplotlib --exclude-module PIL \
  --add-data "$PWD/build/static:static" --add-data "$MODEL:models/whisper-base.en" server.py
mv dist/TakeOne.app "$APP"

# No window and no Dock icon: opening the app starts Take One in the background and shows it in the browser.
PLIST="$APP/Contents/Info.plist"
plutil -replace CFBundleName -string "Take One" "$PLIST"
plutil -replace CFBundleDisplayName -string "Take One" "$PLIST"
plutil -replace CFBundleShortVersionString -string "$VERSION" "$PLIST"
plutil -replace CFBundleVersion -string "$VERSION" "$PLIST"
plutil -replace LSUIElement -bool true "$PLIST"
# The oldest macOS the app runs on is the newest that any of its binaries asks for. The README promises 14.
MINOS=$("$PY" - "$APP" <<'EOF'
import pathlib, subprocess, sys
found = []
MACHO = (bytes.fromhex("cffaedfe"), bytes.fromhex("cafebabe"))  # 64-bit Mach-O, universal binary
for f in pathlib.Path(sys.argv[1]).rglob("*"):
    if not f.is_file() or f.is_symlink():
        continue
    with f.open("rb") as h:
        if h.read(4) not in MACHO:
            continue
    cmd = None  # minos under LC_BUILD_VERSION, or version under LC_VERSION_MIN_MACOSX (not the linker's tool version)
    for line in subprocess.run(["vtool", "-show-build", str(f)], capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) >= 2 and p[0] == "cmd":
            cmd = p[1]
        elif len(p) >= 2 and (p[0], cmd) in (("minos", "LC_BUILD_VERSION"), ("version", "LC_VERSION_MIN_MACOSX")):
            found.append((tuple(map(int, p[1].split("."))), f.name))
v, name = max(found)
print(".".join(map(str, v)), name)
EOF
)
echo "Needs macOS $MINOS"
[ "$(echo "$MINOS" | cut -d. -f1)" -le 14 ] || { echo "A bundled binary needs a newer macOS than 14: $MINOS"; exit 1; }
plutil -replace LSMinimumSystemVersion -string "$(echo "$MINOS" | cut -d' ' -f1)" "$PLIST"
plutil -replace NSHumanReadableCopyright -string "MIT licence. Bundled parts keep their own licences, see THIRD_PARTY.md." "$PLIST"
cp README.md LICENSE THIRD_PARTY.md PRIVACY.md VERSION "$APP/Contents/Resources/"

# Not signed with an Apple Developer ID, so macOS asks once before the first open (see README). The ad-hoc signature
# is what Apple Silicon needs to run it at all.
codesign --force --sign - "$APP"
codesign --verify --deep --strict "$APP"

ditto -c -k --sequesterRsrc --keepParent "$APP" "$ZIP"
echo "Take One $VERSION, $ZIP: $(( $(stat -f %z "$ZIP") / 1048576 )) MB"
