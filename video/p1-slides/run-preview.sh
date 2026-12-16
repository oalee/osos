#!/usr/bin/env bash
# A listening preview of a script whose real pictures are not drawn yet: the voice, the speech check, and one plain card per scene.
# ./run-preview.sh propaganda-a-unconscious-en [...]   (script stems in site/projects/video-explanations/scripts/)
# The card of a scene is its "Preview card" line (flow: a > b > c, or chips: a | b; common/visuals_cards.py), not its "Visual idea" line,
# which describes the diagram the video should get. Voice and pace as the layman pilot (Kokoro af_heart, speed 0.88, pause 1.6 s).
# Writes video/out/<stem>-preview.mp4, .vtt, .jpg and .check.json (gate as p4-best/run-osos.sh: word error rate <= 5% in total,
# no scene above 10%; our own threshold). A preview may be listed in video/publish.txt as a labelled placeholder (the author, 2026-12-16).
. "$(dirname "$0")/../common/lib.sh"
need_models kokoro-v1.0.onnx voices-v1.0.bin
export VIDEO_PAD="${VIDEO_PAD:-1.6}" SPEED="${SPEED:-0.88}"
for N in "$@"; do
  SRC="$REPO/site/projects/video-explanations/scripts/$N.md"; W="$VIDEO/out/work/en/$N-preview"; mkdir -p "$W"; OUT="$VIDEO/out/$N-preview"
  python3 "$VIDEO/common/script_parse.py" "$SRC" "$W/scenes.json"; S=$(rel $W)
  python3 - "$SRC" "$W/scenes.json" <<'PY'
import json, re, sys
t = open(sys.argv[1], encoding="utf-8").read(); d = json.load(open(sys.argv[2], encoding="utf-8"))
for sc, blk in zip(d["scenes"], re.split(r"^## Scene ", t, flags=re.M)[1:]):
    m = re.search(r"^- \*\*Preview card:\*\*\s*(.+)$", blk, re.M)
    sc["visual"] = m.group(1).strip() if m else ""
json.dump(d, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
PY
  TTS_ENV="-e SPEED=$SPEED" tts_run tts.py $S/scenes.json $S/voice kokoro af_heart /work/common/pronounce.json
  tts_run align_qa.py $S/scenes.json $S/voice en
  dk "docker image inspect osos-pw >/dev/null 2>&1 || docker build -q -t osos-pw -f $VIDEO/docker/Dockerfile.pw $VIDEO/docker"
  dk "docker run --rm --user $UIDGID -e HOME=/tmp -e VISUALS=visuals_cards -v $VIDEO:/work osos-pw python3 /work/common/browser.py slides $S/scenes.json $S/voice/durations.json $S/slides"
  python3 "$VIDEO/common/assemble.py" $W/scenes.json $W/voice $W/slides png "$OUT.mp4" --words --no-burn
  ffmpeg -y -loglevel error -ss 1.5 -i "$OUT.mp4" -frames:v 1 -vf scale=960:-1 "$OUT.jpg"
  python3 - "$W/voice/words.json" "$W/voice/durations.json" "$W/scenes.json" "$N-preview" "$OUT.check.json" <<'PY'
import json, sys, os, datetime
w = json.load(open(sys.argv[1])); d = json.load(open(sys.argv[2])); s = json.load(open(sys.argv[3], encoding="utf-8"))
rows = [{"scene": int(k), "wer": v["wer"]} for k, v in w["scenes"].items()]
ok = w["wer_total"] <= .05 and all(r["wer"] <= .10 for r in rows)
sec = sum(d["durations"].values()) + float(os.environ["VIDEO_PAD"]) * len(s["scenes"])
json.dump({"stem": sys.argv[4], "pass": ok, "wer": w["wer_total"], "scenes": rows, "model": "faster-whisper small int8",
           "gate": "total WER <= 5% and every scene WER <= 10% (our own threshold)", "voice": "Kokoro af_heart", "licence": "Apache-2.0",
           "date": datetime.date.today().isoformat(), "status": "ai-draft", "reviewed_by": None, "preview": True,
           "video_seconds": round(sec, 1), "words": sum(len(x["narration"].split()) for x in s["scenes"])}, open(sys.argv[5], "w"), indent=1)
print("RESULT %s: %d words, %.1f s (%d:%02d), WER %.1f%%, scenes %s -> %s" % (sys.argv[4], sum(len(x["narration"].split()) for x in s["scenes"]), sec, sec // 60, sec % 60, 100 * w["wer_total"], [round(100 * r["wer"], 1) for r in rows], "PASS" if ok else "FAIL"))
PY
done
