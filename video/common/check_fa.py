#!/usr/bin/env python3
"""Speech check gate for a Farsi video. check_fa.py <scenes.json> <voicedir> <out check.json> <script.md> <voice-name> <licence> <render-seconds>
Reads words.json (Whisper medium output of align_fa.py). WER counts only words heard wrongly: ZWNJ/space differences are forgiven, and
spelling variants (ی/ي, ک/ك, marks, digits as words) are normalised by fa_text.norm. Gate: total CER <= 10%, no scene > 15%; else exit 1."""
import json, sys, os, re, difflib, datetime
sys.path.insert(0, os.path.dirname(__file__))
import fa_text, yaml
from fa_text import norm, ed
sc, vd, out, script, voice, lic, secs = sys.argv[1:8]
pron = json.load(open(os.path.join(os.path.dirname(__file__), "pronounce-fa.json"), encoding="utf-8"))
scenes = json.load(open(sc, encoding="utf-8"))["scenes"]; W = json.load(open(vd + "/words.json"))["scenes"]
rows, ew, nw, ec, nc, wrong = [], 0, 0, 0, 0, []
for s in scenes:
    R, H = norm(fa_text.speech(s["narration"], pron)), norm(W[str(s["n"])]["heard"])
    bad = 0
    rm = {}                                   # forgive spacing: a heard run of words whose letters equal 1 to 3 consecutive script words counts as those words
    for i in range(len(R)):
        for k in (1, 2, 3):
            if i + k <= len(R): rm.setdefault("".join(R[i:i + k]), R[i:i + k])
    H2, j = [], 0
    while j < len(H):
        for k in (3, 2, 1):
            c = "".join(H[j:j + k])
            if j + k <= len(H) and c in rm: H2 += rm[c]; j += k; break
        else: H2.append(H[j]); j += 1
    H = H2
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, R, H, autojunk=False).get_opcodes():
        if tag == "equal": continue
        if "".join(R[i1:i2]) == "".join(H[j1:j2]): continue          # only spacing differs
        bad += max(i2 - i1, j2 - j1)
        if tag != "insert": wrong.append((s["n"], " ".join(R[i1:i2]), " ".join(H[j1:j2])))
    rc, hc = list("".join(R)), list("".join(H)); c = ed(rc, hc)
    rows.append({"scene": s["n"], "wer": round(bad / max(1, len(R)), 3), "cer": round(c / max(1, len(rc)), 3)}); ew += bad; nw += len(R); ec += c; nc += len(rc)
cer, wer = ec / nc, ew / nw
ok = cer <= .10 and all(r["cer"] <= .15 for r in rows)
t = open(script, encoding="utf-8").read(); fm = yaml.safe_load(re.match(r"---\n(.*?)\n---\n", t, re.S).group(1))
res = {"stem": os.path.basename(script)[:-3], "pass": ok, "cer": round(cer, 3), "wer": round(wer, 3), "scenes": rows, "model": "faster-whisper medium int8",
       "gate": "total CER <= 10% and every scene CER <= 15%", "voice": voice, "licence": lic, "render_seconds": int(float(secs)),
       "date": datetime.date.today().isoformat(), "status": fm.get("status"), "reviewed_by": fm.get("reviewed_by"), "made_by": fm.get("made_by"),
       "source": fm.get("source"), "source_commit": fm.get("source_commit"), "open_questions": fm.get("questions", []),
       "words_heard_wrongly": [{"scene": a, "script": b, "heard": c_} for a, b, c_ in wrong]}
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("speech check: CER %.1f%%, WER %.1f%% (words heard wrongly), scenes CER %s -> %s" % (100 * cer, 100 * wer, [round(100 * r["cer"], 1) for r in rows], "PASS" if ok else "FAIL"))
if not ok:
    print("words heard wrongly (candidates for common/pronounce-fa.json):"); [print("  scene %s: %s  ->  heard: %s" % w) for w in wrong]; sys.exit(1)
