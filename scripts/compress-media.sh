#!/usr/bin/env bash
# Re-encode large MP4s for web (max 1280px, H.264 CRF 27, faststart). Compress poster JPG + WebP.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
CRF=27

encode_mp4() {
  local f="$1"
  [[ -f "$f" ]] || { echo "skip missing $f"; return; }
  local tmp="${f%.mp4}.web.mp4"
  echo "==> video: $f"
  ffmpeg -hide_banner -loglevel error -y -i "$f" -an \
    -vf "scale='min(1280,iw)':-2:flags=lanczos" \
    -c:v libx264 -preset medium -crf "$CRF" -pix_fmt yuv420p \
    -movflags +faststart "$tmp"
  old=$(stat -f%z "$f")
  new=$(stat -f%z "$tmp")
  if [[ "$new" -lt "$old" ]]; then
    mv "$f" "${f%.mp4}.precompress.bak"
    mv "$tmp" "$f"
    echo "    $(numfmt --to=iec "$old" 2>/dev/null || echo "$old") -> $(numfmt --to=iec "$new" 2>/dev/null || echo "$new")"
  else
    rm -f "$tmp"
    echo "    kept original (reencode not smaller)"
  fi
}

compress_poster() {
  local jpg="$1"
  [[ -f "$jpg" ]] || return
  local webp="${jpg%.jpg}.webp"
  local tmp="${jpg%.jpg}.opt.jpg"
  echo "==> poster: $jpg"
  ffmpeg -hide_banner -loglevel error -y -i "$jpg" -q:v 5 "$tmp"
  mv "$tmp" "$jpg"
  ffmpeg -hide_banner -loglevel error -y -i "$jpg" -quality 82 -compression_level 6 "$webp"
}

LARGE=(
  videos/vine_fromscratch.mp4
  videos/real_world/phone_assembly.mp4
  videos/insertion.mp4
  videos/real_world/VID_20260818_154320.mp4
  videos/screw_insertion.mp4
  videos/real_world/VID20260810171452.mp4
  videos/real_world/chip_placement_eval.mp4
)

for f in "${LARGE[@]}"; do encode_mp4 "$f"; done

for jpg in images/real_world/*.jpg; do
  [[ -f "$jpg" ]] || continue
  compress_poster "$jpg"
done

echo "Done."