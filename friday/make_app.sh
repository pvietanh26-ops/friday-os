#!/bin/bash
# ============================================================================
# FRIDAY OS - dung app "FRIDAY OS.app" cho may Mac (bieu tuong logo FRIDAY).
#
#   bash friday/make_app.sh            # dung va cai vao /Applications (hoac ~/Applications)
#
# App chi la loi tat: bam vao thi chay bin/javis-start.sh cua THU MUC NAY (bat may chu neu
# chua chay, roi mo FRIDAY thanh cua so rieng). Doi cho thu muc FRIDAY OS thi chay lai script.
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${ROOT}/friday/brand/app-icon-mac.png"
DEST="/Applications"
[ -w "$DEST" ] || { DEST="${HOME}/Applications"; mkdir -p "$DEST"; }
APP="${DEST}/FRIDAY OS.app"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# 1. Bieu tuong .icns tu logo FRIDAY (sips + iconutil co san tren macOS).
ICONSET="${TMP}/friday.iconset"
mkdir -p "$ICONSET"
for s in 16 32 128 256 512; do
  sips -z $s $s "$SRC" --out "${ICONSET}/icon_${s}x${s}.png" >/dev/null
  d=$((s * 2))
  sips -z $d $d "$SRC" --out "${ICONSET}/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "${TMP}/friday.icns"

# 2. Bo app.
B="${TMP}/FRIDAY OS.app"
mkdir -p "${B}/Contents/MacOS" "${B}/Contents/Resources"
cp "${TMP}/friday.icns" "${B}/Contents/Resources/friday.icns"
cat > "${B}/Contents/MacOS/friday" <<EOF
#!/bin/bash
# FRIDAY OS: bat may chu (neu chua chay) va mo FRIDAY thanh cua so rieng.
exec "${ROOT}/bin/javis-start.sh"
EOF
chmod +x "${B}/Contents/MacOS/friday"
cat > "${B}/Contents/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>FRIDAY OS</string>
    <key>CFBundleDisplayName</key><string>FRIDAY OS</string>
    <key>CFBundleIdentifier</key><string>com.vietanhmentor.friday-os</string>
    <key>CFBundleVersion</key><string>1.0</string>
    <key>CFBundleShortVersionString</key><string>1.0</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleExecutable</key><string>friday</string>
    <key>CFBundleIconFile</key><string>friday</string>
    <key>LSMinimumSystemVersion</key><string>11.0</string>
    <key>LSUIElement</key><true/>
    <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
EOF

# 3. Cai dat (thay ban cu neu co) va bao Finder lam moi bieu tuong.
rm -rf "$APP"
cp -R "$B" "$APP"
touch "$APP"
echo "OK Da cai ${APP}"
