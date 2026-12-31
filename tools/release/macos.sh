#!/bin/sh
# Builds "Blood Engine.app" and a zip of it: tools/release/macos.sh VERSION OUT [BINARY]
# Needs assets/human (tools/human/build.sh). Give BINARY to pack one that tools/build has already made.
set -eu
cd "$(dirname "$0")/../.."
version=$1; out=$2; binary=${3:-}
app="$out/Blood Engine.app"
[ -f assets/human/body.behuman ] || { echo "Run tools/human/build.sh first" >&2; exit 1; }
[ ! -e "$app" ] || { echo "$app is there already" >&2; exit 1; }
if [ -z "$binary" ]; then
    built=$(mktemp -d); trap 'rm -rf "$built"' EXIT
    tools/build "$built/town"
    binary=$built/town
else
    python3 tools/lto.py "$binary"
fi
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp "$binary" "$app/Contents/MacOS/town"
# What the town reads, without the sources that the human files were made from.
rsync -a --exclude '*.npz' --exclude '*.obj' --exclude '.DS_Store' assets "$app/Contents/Resources/"
cp -R licenses LICENSE docs/project/RELEASES.md "$app/Contents/Resources/"
sed -n '/^## Licence/,$p' README.md > "$app/Contents/Resources/CREDITS.md"
cat > "$app/Contents/MacOS/start" <<'S'
#!/bin/sh
# Starts where the last visit ended.
here=$(cd "$(dirname "$0")" && pwd)
keep="$HOME/Library/Application Support/Blood Engine"
mkdir -p "$keep"
cd "$here/../Resources"
exec "$here/town" --keep "$keep/town.txt" "$@"
S
chmod +x "$app/Contents/MacOS/start"
least=$(otool -l "$app/Contents/MacOS/town" | awk '/LC_BUILD_VERSION/ { b = 1 } b && /minos/ { print $2; exit }')
cat > "$app/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Blood Engine</string>
<key>CFBundleIdentifier</key><string>io.github.4cecoder.bloodengine</string>
<key>CFBundleExecutable</key><string>start</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>$version</string>
<key>CFBundleVersion</key><string>$version</string>
<key>LSMinimumSystemVersion</key><string>$least</string>
<key>LSArchitecturePriority</key><array><string>arm64</string></array>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
P
codesign --force --sign - "$app/Contents/MacOS/town"
codesign --force --sign - "$app"
codesign --verify --strict "$app"
ditto -c -k --keepParent "$app" "$out/Blood-Engine-$version-mac-arm64.zip"
(cd "$out" && shasum -a 256 "Blood-Engine-$version-mac-arm64.zip" | tee "Blood-Engine-$version-mac-arm64.zip.sha256")
