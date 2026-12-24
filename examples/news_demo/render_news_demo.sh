#!/bin/bash
# Burn a news kara-templater Hook onto a segment/final with FFmpeg libplacebo,
# then redraw the existing AI badge / item title / speaker nameplate overlays.
# Usage: render_news_demo.sh IN.mp4 HOOK OUT.mp4 [TITLE_TXT NAME_TXT]
# Env: CPU=1 -> Vulkan lavapipe (no GPU lock); default -> gpu-lock gpu 0
set -euo pipefail
IN="${1:?input}"; HOOK="${2:?hook}"; OUT="${3:?out}"; TITLE="${4:-}"; NAME="${5:-}"
D="$(cd "$(dirname "$0")" && pwd)"
FONT=/home/lin/.local/share/fonts/LXGWWenKai-Regular.ttf
VF="fps=24,format=rgba,hwupload,libplacebo=custom_shader_path=$HOOK:format=rgba,hwdownload,format=rgba,format=yuv420p"
VF+=",drawtext=fontfile=$FONT:textfile=$D/overlays/ai.txt:fontsize=30:fontcolor=white@0.85:box=1:boxcolor=black@0.35:boxborderw=10:x=40:y=32"
[ -n "$TITLE" ] && VF+=",drawtext=fontfile=$FONT:textfile=$TITLE:fontsize=38:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=14:x=60:y=h-108"
[ -n "$NAME" ] && VF+=",drawtext=fontfile=$FONT:textfile=$NAME:fontsize=30:fontcolor=white:box=1:boxcolor=0x0a2540@0.75:boxborderw=10:x=w-tw-60:y=h-70"
FF=(ffmpeg -y -v error -init_hw_device vulkan=vk -filter_hw_device vk -i "$IN" -vf "$VF"
    -map 0:v:0 -map 0:a:0 -c:v libx264 -preset medium -crf 16 -pix_fmt yuv420p -c:a copy -movflags +faststart "$OUT")
if [ "${CPU:-0}" = "1" ]; then
  VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json "${FF[@]}"
else
  gpu-lock run --gpu "${GPU:-0}" -- "${FF[@]}"
fi
echo "WROTE $OUT"
