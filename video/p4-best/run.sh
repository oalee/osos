#!/usr/bin/env bash
# P4 Best of P2 + P3: animated diagram scenes (visuals4), Kokoro voice with respelled names (TTS input only),
# captions timed by Whisper word times, and a speech check (word error rate, names). ./run.sh [kokoro-voice] (default af_heart)
. "$(dirname "$0")/../common/lib.sh"
V="${1:-af_heart}"
need_models kokoro-v1.0.onnx voices-v1.0.bin
prep p4; S=$(rel $W)
tts_run tts.py $S/scenes.json $S/voice kokoro $V /work/common/pronounce.json
tts_run align_qa.py $S/scenes.json $S/voice en        # word times + WER + name check
dk "docker image inspect osos-pw >/dev/null 2>&1 || docker build -q -t osos-pw -f $VIDEO/docker/Dockerfile.pw $VIDEO/docker"
dk "docker run --rm --user $UIDGID -e HOME=/tmp -e VISUALS=visuals4 -v $VIDEO:/work osos-pw python3 /work/common/browser.py record $S/scenes.json $S/voice/durations.json $S/clips"
python3 "$VIDEO/common/assemble.py" $W/scenes.json $W/voice $W/clips webm "$VIDEO/out/p4-best-en.mp4" --words
python3 - "$W/voice/words.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); print("speech check: word error rate %.1f%%" % (100 * d["wer_total"]))
print("names heard:", {k: v for k, v in d.get("names", {}).items()})
PY
