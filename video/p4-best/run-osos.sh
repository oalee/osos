#!/usr/bin/env bash
# P4 on the layman pilot script "What is OSOS and why": animated diagram scenes (common/visuals4_osos.py), Kokoro, Whisper word times,
# speech check. Captions are a WebVTT track only (no burned captions, plan 2026-12-11 section 3). AI draft, NOT published (not in publish.txt).
# ./run-osos.sh [kokoro-voice]  ->  video/out/osos-pilot-layman-en.mp4 (+ .vtt, .jpg poster)
. "$(dirname "$0")/../common/lib.sh"
V="${1:-af_heart}"; N=osos-pilot-layman-en
SRC="$REPO/$(python3 -c "import yaml;print(yaml.safe_load(open('$REPO/site/ladder.yml'))['scripts_dir'])")/$N.md"   # scripts folder from site/ladder.yml
need_models kokoro-v1.0.onnx voices-v1.0.bin
W="$VIDEO/out/work/en/$N"; mkdir -p "$W"; S=$(rel $W)
python3 "$VIDEO/common/script_parse.py" "$SRC" "$W/scenes.json"
tts_run tts.py $S/scenes.json $S/voice kokoro $V /work/common/pronounce.json
tts_run align_qa.py $S/scenes.json $S/voice en
dk "docker image inspect osos-pw >/dev/null 2>&1 || docker build -q -t osos-pw -f $VIDEO/docker/Dockerfile.pw $VIDEO/docker"
dk "docker run --rm --user $UIDGID -e HOME=/tmp -e VISUALS=visuals4_osos -v $VIDEO:/work osos-pw python3 /work/common/browser.py record $S/scenes.json $S/voice/durations.json $S/clips"
python3 "$VIDEO/common/assemble.py" $W/scenes.json $W/voice $W/clips webm "$VIDEO/out/$N.mp4" --words --no-burn
python3 - "$W/voice/words.json" "$W/voice/durations.json" "$W/scenes.json" <<'PY'
import json, sys
w = json.load(open(sys.argv[1])); d = json.load(open(sys.argv[2])); s = json.load(open(sys.argv[3]))
words = sum(len(x["narration"].split()) for x in s["scenes"]); sec = sum(d["durations"].values()) + 0.8 * len(s["scenes"])
print("RESULT: %d words, %.1f s, word error rate %.1f%%" % (words, sec, 100 * w["wer_total"]))
PY
