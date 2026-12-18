#!/bin/bash
set -eu
cd "$(dirname "$0")"
app="Classroom Sync.app/Contents"
mkdir -p "$app/MacOS"
cat > "$app/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>Campus</string>
<key>CFBundleIdentifier</key><string>edu.classroomsync.desktop</string>
<key>CFBundleName</key><string>Classroom Sync</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1</string>
<key>NSDesktopFolderUsageDescription</key><string>Read project settings, local deadlines and selected assignments.</string>
</dict></plist>
PLIST
swiftc -parse-as-library -module-cache-path "${TMPDIR:-/tmp}/classroom-swift-cache" macos/Campus.swift -o "$app/MacOS/Campus"
codesign --force --sign - "Classroom Sync.app"
