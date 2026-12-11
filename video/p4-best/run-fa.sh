#!/usr/bin/env bash
# P4 in Farsi: RTL diagram scenes (visuals4_fa, Vazirmatn), Piper Persian voice, Whisper-medium word times for captions,
# speech check (WER/CER). AI draft translation: a native speaker must review text and listen to the voice.
# ./run-fa.sh [piper-voice-stem] [speaker-id]   default fa_IR-ganji_adabi-medium (CC0). Output video/out/p4-best-fa.mp4 (+ .vtt)
. "$(dirname "$0")/../common/lib.sh"
VOICE="${1:-fa_IR-ganji_adabi-medium}"; SPK="${2:-}"
W="$VIDEO/out/work/fa/p4"; mkdir -p "$W"; S=$(rel $W)
python3 "$VIDEO/common/script_parse.py" "$VIDEO/scripts-fa/wlf-propaganda-fa.md" "$W/scenes.json"
# vowel marks for the voice only (pronounce-fa-v2.json) and a faster reading (length_scale 0.75: audio 175 s instead of 217 s, check CER 8.4% vs 6.8% on scenes 1-5)
TTS_ENV="-e PRON=${PRON:-pronounce-fa-v2.json} -e LS=${LS:-0.75}" tts_run tts_fa.py $S/scenes.json $S/voice $VOICE $SPK
tts_run align_fa.py $S/scenes.json $S/voice medium
dk "docker image inspect osos-pw >/dev/null 2>&1 || docker build -q -t osos-pw -f $VIDEO/docker/Dockerfile.pw $VIDEO/docker"
dk "docker run --rm --user $UIDGID -e HOME=/tmp -e VISUALS=visuals4_fa -v $VIDEO:/work osos-pw python3 /work/common/browser.py record $S/scenes.json $S/voice/durations.json $S/clips"
python3 "$VIDEO/common/assemble.py" $W/scenes.json $W/voice $W/clips webm "$VIDEO/out/p4-best-fa.mp4" --words
python3 - "$W/voice/words.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); print("speech check (Whisper %s): WER %.1f%%, CER %.1f%%" % (d["model"], 100 * d["wer_total"], 100 * d["cer_total"]))
PY
