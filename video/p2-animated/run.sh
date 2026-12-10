#!/usr/bin/env bash
# P2 Animated scenes (CSS animation recorded by Playwright) + Kokoro voice. ./run.sh [kokoro-voice]  (default af_heart)
. "$(dirname "$0")/../common/lib.sh"
V="${1:-af_heart}"
need_models kokoro-v1.0.onnx voices-v1.0.bin
prep p2; S=$(rel $W)
tts_run tts.py $S/scenes.json $S/voice kokoro $V
pw_run record $S/scenes.json $S/voice/durations.json $S/clips
python3 "$VIDEO/common/assemble.py" $W/scenes.json $W/voice $W/clips webm "$VIDEO/out/p2-animated-en.mp4"
