#!/usr/bin/env bash
# OSOS explainer series (docs/PLAN-2026-12-11-HOME.md 2.7): P1 slides + Kokoro af_heart + speech check.
# ./run-osos.sh osos-0-idea-en [osos-1-five-schools-en ...]   (script stems in site/projects/video-explanations/scripts/)
# Writes video/out/<stem>.mp4, .vtt (sentence captions, no karaoke), .jpg (poster). A video is served only if listed in video/publish.txt.
. "$(dirname "$0")/../common/lib.sh"
need_models kokoro-v1.0.onnx voices-v1.0.bin
for N in "$@"; do
  SRC="$REPO/site/projects/video-explanations/scripts/$N.md"; W="$VIDEO/out/work/en/$N"; mkdir -p "$W"
  python3 "$VIDEO/common/script_parse.py" "$SRC" "$W/scenes.json"; S=$(rel $W)
  tts_run tts.py $S/scenes.json $S/voice kokoro af_heart /work/common/pronounce.json
  tts_run align_qa.py $S/scenes.json $S/voice en
  dk "docker image inspect osos-pw >/dev/null 2>&1 || docker build -q -t osos-pw -f $VIDEO/docker/Dockerfile.pw $VIDEO/docker"
  dk "docker run --rm --user $UIDGID -e HOME=/tmp -e VISUALS=visuals_cards -v $VIDEO:/work osos-pw python3 /work/common/browser.py slides $S/scenes.json $S/voice/durations.json $S/slides"
  python3 "$VIDEO/common/assemble.py" $W/scenes.json $W/voice $W/slides png "$VIDEO/out/$N.mp4" --words
  ffmpeg -y -loglevel error -ss 1.5 -i "$VIDEO/out/$N.mp4" -frames:v 1 -vf scale=960:-1 "$VIDEO/out/$N.jpg"
  python3 - "$W/voice/words.json" "$W/voice/durations.json" "$W/scenes.json" "$N" <<'PY'
import json, sys
w = json.load(open(sys.argv[1])); d = json.load(open(sys.argv[2])); s = json.load(open(sys.argv[3]))
words = sum(len(x["narration"].split()) for x in s["scenes"]); sec = sum(d["durations"].values()) + 0.8 * len(s["scenes"])
print("RESULT %s: %d words, %.1f s, word error rate %.1f%%" % (sys.argv[4], words, sec, 100 * w["wer_total"]))
PY
done
