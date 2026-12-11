#!/usr/bin/env bash
# Choose a Farsi voice by measurement: every voice that may be published reads the first N scenes of one script at each pace,
# Whisper medium listens, check_fa.py gives CER/WER. No person listens here: the numbers are a proxy, not a judgement of how it sounds.
# ./fa-voice-measure.sh <script-fa.md> [scenes=3] [paces="1.0 0.85"]  ->  out/work/fa/measure/<stem>/table.json (+ one check json per run)
# Candidates: the voices in fa-voice.yml (all allow commercial use) plus fa_IR-amir-medium (CC0). Never add a non-commercial voice here.
. "$(dirname "$0")/common/lib.sh"
SRC="${1:?usage: fa-voice-measure.sh <script-fa.md> [scenes] [paces]}"; N="${2:-3}"; PACES="${3:-1.0 0.85}"
STEM=$(basename "$SRC" .md); W="$VIDEO/out/work/fa/measure/$STEM"; mkdir -p "$W"; S=$(rel $W)
python3 "$VIDEO/common/script_parse.py" "$SRC" "$W/all.json"
python3 - "$W/all.json" "$W/scenes.json" "$N" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8")); d["scenes"] = d["scenes"][:int(sys.argv[3])]
json.dump(d, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
PY
CANDS=$(python3 - <<PY
import yaml
c = yaml.safe_load(open("$VIDEO/fa-voice.yml"))
for k, v in c["voices"].items(): print(k, v["piper"], v["speaker"] if v["speaker"] is not None else "-", v["licence"])
if "amir" not in c["voices"]: print("amir fa_IR-amir-medium - CC0")
PY
)
while read -r NAME PIPER SPK LIC; do
  [ "$SPK" = "-" ] && SPK=""
  for LS in $PACES; do
    R="$NAME-ls$LS"
    TTS_ENV="-e PRON=pronounce-fa.json -e LS=$LS" tts_run tts_fa.py $S/scenes.json $S/$R $PIPER $SPK </dev/null
    tts_run align_fa.py $S/scenes.json $S/$R medium </dev/null
    python3 "$VIDEO/common/check_fa.py" "$W/scenes.json" "$W/$R" "$W/$R.check.json" "$SRC" "$NAME" "$LIC" 0 </dev/null || true
  done
done <<< "$CANDS"
python3 - "$W" <<'PY'
import json, sys, glob, os
rows = []
for f in sorted(glob.glob(sys.argv[1] + "/*.check.json")):
    d = json.load(open(f, encoding="utf-8")); r = os.path.basename(f)[:-11]
    a = json.load(open(sys.argv[1] + "/" + r + "/durations.json"))
    rows.append({"run": r, "voice": d["voice"], "licence": d["licence"], "pace": float(r.rsplit("-ls", 1)[1]), "cer": d["cer"], "wer": d["wer"],
                 "worst_scene_cer": max(x["cer"] for x in d["scenes"]), "audio_seconds": round(sum(a["durations"].values()), 1), "pass": d["pass"]})
rows.sort(key=lambda x: x["cer"]); json.dump(rows, open(sys.argv[1] + "/table.json", "w"), indent=1)
for x in rows: print("%-22s %-10s CER %5.1f%%  WER %5.1f%%  worst scene %5.1f%%  %6.1f s  %s" % (x["run"], x["licence"], 100 * x["cer"], 100 * x["wer"], 100 * x["worst_scene_cer"], x["audio_seconds"], "pass" if x["pass"] else "FAIL"))
PY
