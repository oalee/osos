#!/usr/bin/env bash
# P4 on the layman pilot "What is OSOS and why": animated diagram scenes (common/visuals4_osos.py, English and Farsi) drawn frame by frame
# at the exact time of each frame (browser.py frames, 1920x1080), Whisper word times,
# speech check. Captions are a WebVTT track only (no burned captions, plan 2026-12-11 section 3); the Farsi track is right-to-left.
# ./run-osos.sh [en|fa] [kokoro-voice]  ->  video/out/osos-pilot-layman-<lang>.mp4 (+ .vtt, .jpg poster, .check.json, -sheet.jpg contact sheet)
# en: Kokoro (default af_heart). Gate (our own threshold, not a standard): word error rate <= 5% in total, no scene above 10%.
# fa: the Piper voice and pace in video/fa-voice.yml `videos: osos-pilot-layman` (chosen by measurement, video/fa-voice-measure.sh);
#     gate of common/check_fa.py: character error rate <= 10% in total, no scene above 15%. A failed gate writes no video.
# AI draft: no person has listened. A stem goes into video/publish.txt only when its gate passed.
. "$(dirname "$0")/../common/lib.sh"
L="${1:-en}"; V="${2:-af_heart}"; export VIDEO_PAD="${VIDEO_PAD:-1.6}" SPEED="${SPEED:-0.88}" VIDEO_CRF="${VIDEO_CRF:-18}"   # pause after each scene; Kokoro speed; x264 quality
# REUSE_VOICE=1 keeps the voice and word times of the last run (only when the script text did not change): for picture-only changes.
 N=osos-pilot-layman-$L; T0=$(date +%s)
SRC="$REPO/$(python3 -c "import yaml;print(yaml.safe_load(open('$REPO/site/ladder.yml'))['scripts_dir'])")/$N.md"   # scripts folder from site/ladder.yml
W="$VIDEO/out/work/$L/$N"; mkdir -p "$W"; S=$(rel $W); OUT="$VIDEO/out/$N"
python3 "$VIDEO/common/script_parse.py" "$SRC" "$W/scenes.json"
if [ -n "${REUSE_VOICE:-}" ] && [ -f "$W/voice/words.json" ] && [ -f "$OUT.check.json" ] && [ "$W/voice/words.json" -nt "$SRC" ]; then echo "reusing the voice of the last run"
elif [ "$L" = fa ]; then
  eval "$(python3 - <<PY
import yaml, os
c = yaml.safe_load(open("$VIDEO/fa-voice.yml")); o = c["videos"]["osos-pilot-layman"]; p = os.environ.get("FA_PICK", o["pick"]); v = c["voices"][p]
print("VNAME=%s VOICE=%s SPK=%s LIC=%s LS=%s PRON=%s NS=%s NW=%s PAUSE=%s" % (p, v["piper"], v["speaker"] if v["speaker"] is not None else "", v["licence"], os.environ.get("FA_LS", o["length_scale"]), c["dictionary"], v.get("noise_scale") or "", v.get("noise_w") or "", v.get("pause") or 0))
PY
)"
  echo "voice $VNAME ($VOICE $SPK, $LIC), length_scale $LS"
  TTS_ENV="-e PRON=$PRON -e LS=$LS -e NS=$NS -e NW=$NW -e PAUSE=$PAUSE" tts_run tts_fa.py $S/scenes.json $S/voice $VOICE $SPK
  tts_run align_fa.py $S/scenes.json $S/voice medium
  python3 "$VIDEO/common/check_fa.py" $W/scenes.json $W/voice "$OUT.check.json" "$SRC" "$VNAME" "$LIC" $(( $(date +%s) - T0 )) || { echo "Gate failed: no video written."; exit 1; }
else
  need_models kokoro-v1.0.onnx voices-v1.0.bin
  TTS_ENV="-e SPEED=$SPEED" tts_run tts.py $S/scenes.json $S/voice kokoro $V /work/common/pronounce.json
  tts_run align_qa.py $S/scenes.json $S/voice en
  python3 - "$W/voice/words.json" "$OUT.check.json" "$V" <<'PY' || { echo "Gate failed: no video written."; exit 1; }
import json, sys, datetime
w = json.load(open(sys.argv[1])); rows = [{"scene": int(k), "wer": v["wer"]} for k, v in w["scenes"].items()]
ok = w["wer_total"] <= .05 and all(r["wer"] <= .10 for r in rows)
json.dump({"stem": "osos-pilot-layman-en", "pass": ok, "wer": w["wer_total"], "scenes": rows, "model": "faster-whisper small int8",
           "gate": "total WER <= 5% and every scene WER <= 10% (our own threshold)", "voice": "Kokoro " + sys.argv[3], "licence": "Apache-2.0",
           "date": datetime.date.today().isoformat(), "status": "ai-draft", "reviewed_by": None}, open(sys.argv[2], "w"), indent=1)
print("speech check: WER %.1f%%, scenes %s -> %s" % (100 * w["wer_total"], [round(100 * r["wer"], 1) for r in rows], "PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
PY
fi
dk "docker image inspect osos-pw >/dev/null 2>&1 || docker build -q -t osos-pw -f $VIDEO/docker/Dockerfile.pw $VIDEO/docker"
dk "docker run --rm --user $UIDGID -e HOME=/tmp -e VIDEO_PAD=$VIDEO_PAD -e VISUALS=visuals4_osos -v $VIDEO:/work osos-pw python3 /work/common/browser.py frames $S/scenes.json $S/voice/durations.json $S/clips"
for d in "$W"/clips/clip*/; do ffmpeg -y -loglevel error -framerate 25 -i "$d%05d.jpg" -c:v libx264 -preset fast -crf 12 -pix_fmt yuv420p "${d%/}.mp4"; rm -rf "$d"; done
python3 "$VIDEO/common/assemble.py" $W/scenes.json $W/voice $W/clips mp4 "$OUT.mp4" --words --no-burn
# poster = the finished diagram of scene 10 (what OSOS is); contact sheet = the last frame of every scene
python3 - "$W/voice/durations.json" "$W/scenes.json" "$OUT" <<'PY'
import json, sys, subprocess
d = json.load(open(sys.argv[1]))["durations"]; s = json.load(open(sys.argv[2], encoding="utf-8")); out = sys.argv[3]
ends, t = [], 0.0
import os
PAD = float(os.environ["VIDEO_PAD"])
for x in s["scenes"]: t += d[str(x["n"])] + PAD; ends.append(t - 0.12)
ff = lambda *a: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)
ff("-ss", "%.2f" % ends[9], "-i", out + ".mp4", "-frames:v", "1", "-q:v", "3", out + ".jpg")
ins = []
for e in ends: ins += ["-ss", "%.2f" % e, "-i", out + ".mp4"]
n = len(ends); ff(*ins, "-filter_complex", "".join("[%d:v]scale=640:360[v%d];" % (i, i) for i in range(n)) + "".join("[v%d]" % i for i in range(n)) + "xstack=inputs=%d:layout=%s:fill=white" % (n, "|".join("%d_%d" % (640 * (i % 4), 360 * (i // 4)) for i in range(n))), "-frames:v", "1", "-q:v", "4", out + "-sheet.jpg")
c = json.load(open(out + ".check.json", encoding="utf-8")); c["video_seconds"] = round(t, 1); c["words"] = sum(len(x["narration"].split()) for x in s["scenes"])
json.dump(c, open(out + ".check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RESULT %s: %d words, %.1f s (%d:%02d), check %s" % (s["lang"], c["words"], t, t // 60, t % 60, {k: c[k] for k in ("wer", "cer", "pass") if k in c}))
PY
echo "done in $(( $(date +%s) - T0 )) s: $OUT.mp4"
