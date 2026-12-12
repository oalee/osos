#!/usr/bin/env bash
# One command renders a ladder video in Farsi: video/run-fa.sh <stem>   e.g. osos-0-idea
# Reads video/scripts-fa/<stem>-fa.md; writes video/out/<stem>-fa.mp4 .vtt .jpg (poster) and <stem>-fa.check.json.
# Voice, pace and dictionary: video/fa-voice.yml (its `pick` follows the author's choice in dashboard option O-017). Scenes: common/visuals.py in Farsi mode
# (same scene ids and order as the English script, else the run stops). Speech check gate: total CER <= 10%, no scene > 15%.
# ALLOW_NO_EN=1 skips the "same scenes as English" check when the English script is not written yet (trial runs only).
. "$(dirname "$0")/common/lib.sh"
STEM="${1:?usage: video/run-fa.sh <stem>, e.g. osos-0-idea}"; T0=$(date +%s)
SRC="$VIDEO/scripts-fa/$STEM-fa.md"; [ -f "$SRC" ] || { echo "No Farsi script: $SRC"; exit 2; }
EN="$REPO/site/projects/video-explanations/scripts/$STEM-en.md"
python3 "$VIDEO/fa-voice-pick.py"
eval "$(python3 - <<PY
import yaml, os
c = yaml.safe_load(open("$VIDEO/fa-voice.yml")); p = os.environ.get("FA_PICK", c["pick"]); v = c["voices"][p]
print("VNAME=%s VOICE=%s SPK=%s LIC=%s LS=%s PRON=%s NS=%s NW=%s PAUSE=%s" % (p, v["piper"], v["speaker"] or "", v["licence"], os.environ.get("FA_LS", c["length_scale"]), c["dictionary"], v.get("noise_scale") or "", v.get("noise_w") or "", v.get("pause") or 0))
PY
)"
W="$VIDEO/out/work/fa/$STEM"; mkdir -p "$W"; S=$(rel $W)
python3 "$VIDEO/common/script_parse.py" "$SRC" "$W/scenes.json"
if [ -f "$EN" ]; then
  python3 - "$EN" "$SRC" <<'PY' || exit 3
import re, sys
ids = lambda p: re.findall(r"^## Scene (\d+):\s*(.+)$", open(p, encoding="utf-8").read(), re.M)
a, b = ids(sys.argv[1]), ids(sys.argv[2])
if a != b: sys.exit("Scene ids or order differ.\n  English: %s\n  Farsi:   %s\nThe Farsi script must have the same scenes, in the same order, with the same headings." % (a, b))
PY
elif [ -z "${ALLOW_NO_EN:-}" ]; then echo "English script not found: $EN (set ALLOW_NO_EN=1 for a trial run)"; exit 4; fi
echo "voice $VNAME ($VOICE $SPK, $LIC), length_scale $LS"
TTS_ENV="-e PRON=$PRON -e LS=$LS -e NS=$NS -e NW=$NW -e PAUSE=$PAUSE" tts_run tts_fa.py $S/scenes.json $S/voice $VOICE $SPK
tts_run align_fa.py $S/scenes.json $S/voice medium
OUT="$VIDEO/out/$STEM-fa"
python3 "$VIDEO/common/check_fa.py" $W/scenes.json $W/voice "$OUT.check.json" "$SRC" "$VNAME" "$LIC" $(( $(date +%s) - T0 )) || { echo "Gate failed: no video written."; exit 1; }
pw_run slides $S/scenes.json $S/voice/durations.json $S/slides
python3 "$VIDEO/common/assemble.py" $W/scenes.json $W/voice $W/slides png "$OUT.mp4" --words
ffmpeg -y -loglevel error -ss 2 -i "$OUT.mp4" -frames:v 1 -q:v 3 "$OUT.jpg"
python3 - "$OUT.check.json" $(( $(date +%s) - T0 )) <<'PY'
import json, sys; d = json.load(open(sys.argv[1])); d["render_seconds"] = int(sys.argv[2]); json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
PY
echo "done in $(( $(date +%s) - T0 )) s: $OUT.mp4"
