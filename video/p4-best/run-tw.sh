#!/usr/bin/env bash
# P4 on the Taiwan script (stream B's taiwan-en.md): same pipeline as run.sh, diagram scenes from common/visuals4_tw.py, speech check in the run.
# ./run-tw.sh [kokoro-voice]   -> video/out/p4-tw-en.mp4 (+ .vtt). AI draft, not checked by a person.
. "$(dirname "$0")/../common/lib.sh"
V="${1:-af_heart}"
SRC="$REPO/site/projects/video-explanations/scripts/taiwan-en.md"
need_models kokoro-v1.0.onnx voices-v1.0.bin
W="$VIDEO/out/work/en/p4-tw"; mkdir -p "$W"; S=$(rel $W)
python3 "$VIDEO/common/script_parse.py" "$SRC" "$W/scenes.json"
tts_run tts.py $S/scenes.json $S/voice kokoro $V /work/common/pronounce-tw.json
tts_run align_qa.py $S/scenes.json $S/voice en
dk "docker image inspect osos-pw >/dev/null 2>&1 || docker build -q -t osos-pw -f $VIDEO/docker/Dockerfile.pw $VIDEO/docker"
dk "docker run --rm --user $UIDGID -e HOME=/tmp -e VISUALS=visuals4_tw -v $VIDEO:/work osos-pw python3 /work/common/browser.py record $S/scenes.json $S/voice/durations.json $S/clips"
python3 "$VIDEO/common/assemble.py" $W/scenes.json $W/voice $W/clips webm "$VIDEO/out/p4-tw-en.mp4" --words
python3 - "$W/voice/words.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); print("speech check: word error rate %.1f%%" % (100 * d["wer_total"]))
PY
