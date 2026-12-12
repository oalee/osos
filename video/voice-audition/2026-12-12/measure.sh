#!/usr/bin/env bash
# For every work/<id>/scene1.wav: Whisper medium listens (video/common/align_fa.py in the osos-tts image), video/common/check_fa.py gives
# CER and WER against the audition text, and ffmpeg writes <id>.mp3 (mono, 64 kbit/s, all samples at the same loudness).
# ./measure.sh [id ...]   The CER of a 20 second sample is rough: one misheard word moves it by 2 to 3 points.
set -euo pipefail
A="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$A/../../.." && pwd)"; CACHE="${OSOS_VIDEO_CACHE:-$HOME/claude/osos-video-cache}"
SRC="$REPO/site/projects/video-explanations/scripts/osos-pilot-layman-fa.md"
IDS="${*:-$(cd "$A/work" && ls -d */ | tr -d /)}"
for id in $IDS; do
  [ -s "$A/work/$id/scene1.wav" ] || continue
  if [ ! -s "$A/work/$id/words.json" ] || [ "$A/work/$id/scene1.wav" -nt "$A/work/$id/words.json" ]; then
    docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$REPO/video:/work:ro" -v "$A:/aud" -v "$CACHE:/cache" osos-tts \
      python /work/common/align_fa.py /aud/work/scenes.json /aud/work/$id medium </dev/null 2>&1 | grep -v -i "warn" || true
  fi
  python3 "$REPO/video/common/check_fa.py" "$A/work/scenes.json" "$A/work/$id" "$A/work/$id/check.json" "$SRC" "$id" "-" 0 </dev/null | head -1 || true
  ffmpeg -y -loglevel error -i "$A/work/$id/scene1.wav" -af "loudnorm=I=-18:TP=-2:LRA=11" -ac 1 -ar 24000 -b:a 64k "$A/$id.mp3"
done
ls -l "$A"/*.mp3 | awk '{s+=$5} END {printf "mp3 total %.2f MB\n", s/1e6}'
