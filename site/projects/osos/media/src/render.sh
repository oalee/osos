#!/bin/sh
# Regenerate everything from the media/ directory. Needs docker (run each docker call via sg docker -c if needed).
# Usage: sh src/render.sh [svg|png|frames|video]
M="$(cd "$(dirname "$0")/.." && pwd)"
D="docker run --rm --user 1000:1000 -v $M:/m -w /m"
RSVG="$D -e FONTCONFIG_FILE=/m/fonts/fonts.conf osos-rsvg"
step=${1:-all}
if [ "$step" = all ] || [ "$step" = svg ]; then
  sg docker -c "docker build -q -t osos-rsvg -f $M/src/Dockerfile.rsvg $M/src"
  sg docker -c "$D python:3.13-slim python src/build.py svg"
fi
if [ "$step" = all ] || [ "$step" = png ]; then
  for f in layers how-it-works decision-cycle; do for l in en fa; do
    sg docker -c "$RSVG --zoom 2 $f-$l.svg -o $f-$l.png"; done; done
  for c in what layers open-science; do for l in en fa; do
    sg docker -c "$RSVG card-$c-$l.svg -o card-$c-$l.png"
    sg docker -c "$RSVG card-$c-$l-wide.svg -o card-$c-$l-wide.png"; done; done
fi
if [ "$step" = all ] || [ "$step" = frames ]; then
  sg docker -c "$D python:3.13-slim python src/build.py frames"
  for l in en fa; do for i in 01 02 03 04 05 06 07; do
    sg docker -c "$RSVG src/frames/$l-$i.svg -o src/frames/$l-$i.png"; done; done
fi
if [ "$step" = all ] || [ "$step" = video ]; then
  DUR="10 12 8 13 16 15 9"; T=0.8
  for l in en fa; do
    IN=""; i=0; for d in $DUR; do i=$((i+1)); IN="$IN -loop 1 -framerate 25 -t $(echo "$d + $T" | bc) -i src/frames/$l-0$i.png"; done
    # xfade chain: offset_k = sum(d_0..d_{k-1}) - ... computed below
    F=""; prev="[0:v]"; acc=0; k=0
    for d in $DUR; do
      k=$((k+1)); [ $k -eq 1 ] && { acc=$d; continue; }
      cur="[v$k]"; F="$F$prev[$((k-1)):v]xfade=transition=fade:duration=$T:offset=$(echo "$acc" | bc)$cur;"; prev="$cur"; acc=$((acc+d))
    done
    F="${F%;}"
    sg docker -c "$D jrottenberg/ffmpeg:6.1-ubuntu -y $IN -filter_complex \"$F\" -map \"$prev\" -r 25 -c:v libx264 -pix_fmt yuv420p -crf 20 -preset slow -movflags +faststart -an osos-intro-$l.mp4"
  done
fi
