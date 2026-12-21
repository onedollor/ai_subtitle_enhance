#!/bin/bash
# Render a kara-templater Hook over a video with FFmpeg libplacebo.
# Usage: bash tools/render_hook.sh video.mp4 song.hook out.mp4
# Env: GPU=0 (gpu-lock card), CPU=1 (force CPU Vulkan/lavapipe, no GPU lock)
set -euo pipefail
IN="${1:?input video}"; HOOK="${2:?hook file}"; OUT="${3:?output mp4}"
mkdir -p "$(dirname "$OUT")"
VK_ARGS=(-init_hw_device vulkan=vk -filter_hw_device vk)
VF="fps=24,format=rgba,hwupload,libplacebo=custom_shader_path=$HOOK:format=rgba,hwdownload,format=rgba,format=yuv420p"
FF=(ffmpeg -y -v error "${VK_ARGS[@]}" -i "$IN" -vf "$VF" -map 0:v:0 -map 0:a:0 -c:v libx264 -crf 16 -preset medium -c:a copy -movflags +faststart "$OUT")
if [ "${CPU:-0}" = "1" ]; then
  VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json "${FF[@]}"
elif command -v gpu-lock >/dev/null 2>&1; then
  gpu-lock run --gpu "${GPU:-0}" --force -- "${FF[@]}"
else
  "${FF[@]}"
fi
echo "WROTE $OUT"
