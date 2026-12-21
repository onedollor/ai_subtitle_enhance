#!/bin/bash
# Fetch SIL OFL 1.1 Chinese fonts used by the kara-templater subtitle pipeline.
# Usage: bash tools/google_fetch_open_fonts_v1.sh [dest_dir]
set -euo pipefail
DEST="${1:-assets/fonts/open_zh}"
mkdir -p "$DEST/licenses" "$DEST/smiley" "$DEST/lxgw_marker" "$DEST/qiji"

curl -fsSL -o "$DEST/smiley.zip" https://github.com/atelier-anchor/smiley-sans/releases/download/v2.0.1/smiley-sans-v2.0.1.zip
curl -fsSL -o "$DEST/lxgw_marker.zip" https://github.com/lxgw/LxgwMarkerGothic/releases/download/v1.016/LxgwMarkerGothic-v1.016.zip
curl -fsSL -o "$DEST/qiji-combo.ttf" https://github.com/LingDong-/qiji-font/releases/download/0.0.4/qiji-combo.ttf
curl -fsSL -o "$DEST/MaShanZheng-Regular.ttf" https://github.com/google/fonts/raw/main/ofl/mashanzheng/MaShanZheng-Regular.ttf
unzip -qo "$DEST/smiley.zip" -d "$DEST/smiley"
unzip -qo "$DEST/lxgw_marker.zip" -d "$DEST/lxgw_marker"

curl -fsSL -o "$DEST/licenses/SmileySans-OFL.txt" https://raw.githubusercontent.com/atelier-anchor/smiley-sans/main/LICENSE
curl -fsSL -o "$DEST/licenses/QIJI-OFL.txt" https://raw.githubusercontent.com/LingDong-/qiji-font/master/LICENSE
curl -fsSL -o "$DEST/licenses/MaShanZheng-OFL.txt" https://raw.githubusercontent.com/google/fonts/main/ofl/mashanzheng/OFL.txt
cp "$DEST/lxgw_marker/LxgwMarkerGothic-v1.016/OFL.txt" "$DEST/licenses/LxgwMarkerGothic-OFL.txt"

echo "Fonts downloaded to $DEST"
echo "Licenses in $DEST/licenses"
