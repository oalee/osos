#!/usr/bin/env python3
"""Write the local review page of the OSOS layman pilot, English and Farsi: video/out/osos-pilot-review.html.
Numbers come from the check files and the work folders, so the page cannot drift from the renders. Each video has one button per scene
(segments the viewer starts, stops and repeats herself: D-026) and the before/after question of docs/PLAN-2026-12-11-VIDEO-QUALITY.md section 4.
Usage: osos-review.py   (after p4-best/run-osos.sh en and fa). Open it over http, e.g. http://127.0.0.1:8197/osos-pilot-review.html"""
import json, os, html
V = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PAD = float(os.environ.get("VIDEO_PAD", 1.6))
FA_NAMES = ["علم برای چیست", "چه چیزی بسته است", "علم باز", "یک: دانش برای همه", "دو: مردم هم شریک‌اند", "سه: کار با هم", "چهار: ابزار مشترک", "پنج: ارزش کار", "شفافیت", "OSOS چیست", "شما چه می‌توانید بکنید"]
fa_d = lambda s: str(s).translate({ord(str(i)): "۰۱۲۳۴۵۶۷۸۹"[i] for i in range(10)})
def block(L):
    N = f"osos-pilot-layman-{L}"; W = f"{V}/out/work/{L}/{N}"
    c = json.load(open(f"{V}/out/{N}.check.json", encoding="utf-8")); d = json.load(open(f"{W}/voice/durations.json"))["durations"]
    sc = json.load(open(f"{W}/scenes.json", encoding="utf-8"))["scenes"]; t, btn = 0.0, ""
    for i, s in enumerate(sc):
        name = FA_NAMES[i] if L == "fa" else s["name"]
        btn += f'<button onclick="go(\'{L}\',{t:.2f})">{fa_d(i + 1) if L == "fa" else i + 1}. {html.escape(name)}</button>'; t += d[str(s["n"])] + PAD
    mm = "%d:%02d" % (t // 60, t % 60)
    if L == "en":
        head = f"<h2>English, {mm}</h2><p class=s>Voice: {html.escape(c['voice'])} (machine voice). Speech check: a recogniser heard {100 - 100 * c['wer']:.1f}% of the words as written (word error rate {100 * c['wer']:.1f}%). No person has listened.</p>"
        tr = f'<track kind="captions" src="{N}.vtt" srclang="en" label="English" default>'
    else:
        head = (f"<h2 dir=rtl lang=fa>فارسی، {fa_d(mm)}</h2><p class=s>Farsi: AI translation, not checked by a native speaker. Voice: Piper {html.escape(c['voice'])} ({html.escape(c['licence'])}, a machine voice chosen by measurement, see video/fa-voice.yml). "
                f"Speech check: character error rate {100 * c['cer']:.1f}%, words heard differently {100 * c['wer']:.1f}% (many are spelling variants of the same sound; nobody has listened to tell).</p>"
                "<p dir=rtl lang=fa class=s>ترجمه و صدای ماشینی؛ هنوز هیچ فارسی‌زبانی آن را بازبینی نکرده است. زیرنویس را می‌توانید از خودِ پخش‌کننده روشن یا خاموش کنید.</p>")
        tr = f'<track kind="captions" src="{N}.vtt" srclang="fa" label="فارسی" default>'
    return (head + f'<video id="v-{L}" controls preload="metadata" poster="{N}.jpg"{" lang=fa" if L == "fa" else ""}><source src="{N}.mp4" type="video/mp4">{tr}</video>'
            f'<div class="seg"{" dir=rtl lang=fa" if L == "fa" else ""}>{btn}</div><p class=s><a href="{N}-sheet.jpg">Contact sheet: the last frame of every scene</a></p>')
page = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pilot: What is OSOS and why (review, AI draft)</title>
<style>body{font:17px/1.5 system-ui,sans-serif;max-width:46rem;margin:auto;padding:0 1rem 4rem;color:#1a1a1a;background:#faf8f3}
.b{background:#7a1f1f;color:#fff;padding:.7rem 1rem;margin:0 -1rem;font-weight:600}video{width:100%;background:#000;border-radius:8px;margin-top:.6rem}
h1{font-size:1.3rem}h2{font-size:1.1rem;margin-top:2rem}li{margin:.3rem 0}.s{color:#555;font-size:.9rem}.q{background:#fff;border-left:6px solid #c18a12;padding:.6rem 1rem;border-radius:6px}
.seg{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.seg button{font:inherit;font-size:.85rem;padding:.35rem .6rem;border:1px solid #2b5cab;border-radius:6px;background:#fff;color:#2b5cab;cursor:pointer}
video::cue{font-size:1.05em}video[lang=fa]::cue{direction:rtl;unicode-bidi:plaintext;font-family:Vazirmatn,Tahoma,sans-serif}</style>
<body><div class="b">REVIEW PAGE. AI draft: script, pictures, translation and voices are made by an AI and not yet watched or heard by a person.</div>
<h1>What is OSOS and why (layman pilot, 11 scenes)</h1>
<div class="q"><b>Before you watch</b>, write one sentence: "What do you think OSOS is for?" Then watch once, without help.
<div dir="rtl" lang="fa"><b>پیش از تماشا</b> یک جمله بنویسید: «فکر می‌کنید OSOS برای چیست؟» بعد یک بار، بدون کمک، تماشا کنید.</div></div>
__EN__
__FA__
<h2>After</h2><div class="q"><ol><li>In one sentence, what is OSOS for?</li><li>What could you do there?</li><li>What was unclear? Which scene?</li><li>The voice: tiring, fine or good? Too fast or too slow?</li><li>The pictures: did any of them confuse you?</li></ol>
<ol dir="rtl" lang="fa"><li>در یک جمله: OSOS برای چیست؟</li><li>آن‌جا چه کاری می‌توانید بکنید؟</li><li>کجا روشن نبود؟ کدام صحنه؟</li><li>صدا: خسته‌کننده، معمولی یا خوب؟ تند یا کند؟ کلمه‌ای را اشتباه گفت؟</li><li>تصویرها: کدام‌یک گیج‌کننده بود؟</li></ol></div>
<p class="s">Understood means: the answer after watching says, in the person's own words, (a) research is shown together with the work behind it, and (b) anyone can read and check it, not only experts (plan section 4).</p>
<h2>What nobody has checked</h2><ul class="s"><li>No person has listened to either voice. The speech check only says that a recogniser understood the words.</li><li>The Farsi text is an AI translation. A native speaker has not read it.</li><li>The pictures were looked at by the AI that drew them, frame by frame, not by a viewer.</li><li>Whether anyone learns from it: that is what the two questions are for.</li></ul>
<p class="s">Scripts (the text the videos are made from; rewrite and render again): site/projects/video-explanations/scripts/osos-pilot-layman-en.md and osos-pilot-layman-fa.md. Every example (basil, library, birds, cooks, roads, recipe) is an everyday illustration, not a reported fact. Source for the five meanings: Fecher and Friesike 2014, doi 10.1007/978-3-319-00026-8_2.</p>
<script>function go(l,t){var v=document.getElementById('v-'+l);v.currentTime=t;v.play()}</script></body></html>"""
open(f"{V}/out/osos-pilot-review.html", "w", encoding="utf-8").write(page.replace("__EN__", block("en")).replace("__FA__", block("fa")))
print("wrote", f"{V}/out/osos-pilot-review.html")
