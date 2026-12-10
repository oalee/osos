#!/usr/bin/env bash
# frames.sh <video.mp4> <pipeline-name> : 3 frames (at 15%, 50%, 85%) to dev/shots/video-<name>-<n>.png
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"); out="$(dirname "$0")/../../dev/shots"
i=1; for f in 0.15 0.5 0.85; do ffmpeg -y -loglevel error -ss $(python3 -c "print($d*$f)") -i "$1" -frames:v 1 -vf scale=1280:-1 "$out/video-$2-$i.png"; i=$((i+1)); done
