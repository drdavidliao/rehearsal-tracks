#!/bin/zsh
# Builds "build/Carol Slides.app" here. It runs ../serve.py with the python3 found now.
set -e
cd "$(dirname "$0")"
swift build -c release 2>&1 | grep -v "built for newer 'macOS'"
APP="build/Carol Slides.app"
rm -rf "$APP"; mkdir -p "$APP/Contents/MacOS"
cp .build/release/CarolSlides "$APP/Contents/MacOS/Carol Slides"
mkdir -p "$APP/Contents/Resources"; cp AppIcon.icns "$APP/Contents/Resources/"
CAROLS="$(cd .. && pwd)"; PY="$(command -v python3)"
cat > "$APP/Contents/Info.plist" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Carol Slides</string>
<key>CFBundleExecutable</key><string>Carol Slides</string>
<key>CFBundleIdentifier</key><string>local.rehearsal.carolslides</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleIconFile</key><string>AppIcon</string>
<key>CFBundleShortVersionString</key><string>0.1</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>NSHighResolutionCapable</key><true/>
<key>CarolsDir</key><string>$CAROLS</string>
<key>Python</key><string>$PY</string>
</dict></plist>
PL
codesign --force --sign - "$APP"
echo "built $PWD/$APP"
