#!/usr/bin/env bash
# P1 Slides + voice. One command: ./run.sh [piper-voice]   (default en_US-lessac-medium)
. "$(dirname "$0")/../common/lib.sh"
V="${1:-en_US-lessac-medium}"
need_models "$V.onnx" "$V.onnx.json"
prep p1; S=$(rel $W)
tts_run tts.py $S/scenes.json $S/voice piper $V
pw_run slides $S/scenes.json $S/voice/durations.json $S/slides
python3 "$VIDEO/common/assemble.py" $W/scenes.json $W/voice $W/slides png "$VIDEO/out/p1-slides-en.mp4"
