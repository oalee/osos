#!/usr/bin/env python3
"""Writes index.html, the listening page, from voices.yml and the measurements (work/<id>/check.json and meta.json, copied to measured.json,
which is used when work/ is absent). ./build_page.py"""
import yaml, json, os, html
A = os.path.dirname(os.path.abspath(__file__)); e = html.escape
V = yaml.safe_load(open(A + "/voices.yml", encoding="utf-8"))
M = json.load(open(A + "/measured.json", encoding="utf-8")) if os.path.exists(A + "/measured.json") else {"text": "", "voices": {}}   # kept in git; work/ is not
text = open(A + "/work/text.txt", encoding="utf-8").read().strip() if os.path.exists(A + "/work/text.txt") else M["text"]
link = lambda u, t=None: f'<a href="{e(u)}">{e(t or u.split("//")[1])}</a>' if u else ""
rows = []
for v in V["local"]:
    if not os.path.exists(f"{A}/{v['id']}.mp3"): continue
    c = json.load(open(f"{A}/work/{v['id']}/check.json", encoding="utf-8")) if os.path.exists(f"{A}/work/{v['id']}/check.json") else M["voices"][v["id"]]
    m = json.load(open(f"{A}/work/{v['id']}/meta.json")) if os.path.exists(f"{A}/work/{v['id']}/meta.json") else M["voices"][v["id"]]
    v["measured"] = {"cer": c["cer"], "wer": c["wer"], "pass": c["pass"], "audio_s": m.get("audio_s")}
    ok = c["pass"]
    rows.append(f'''<article class="v"><h3>{e(v["name"])}</h3>
<audio controls preload="none" src="{e(v["id"])}.mp3"></audio>
<dl><dt>Runs</dt><dd>on our own computer (local)</dd><dt>Cost</dt><dd>{e(v["cost"])}</dd><dt>Licence</dt><dd>{e(v["licence"])}</dd>
<dt>Source</dt><dd>{link(v["source"])}</dd>
<dt>Clarity floor</dt><dd><span class="{'ok' if ok else 'bad'}">{'passes' if ok else 'FAILS'}</span>: the recogniser got {100*c["cer"]:.1f}% of the letters wrong (CER; the gate is 10%), {100*c["wer"]:.0f}% of the words; {m.get("audio_s","?")} s long</dd>
<dt>Note</dt><dd>{e(v["note"])}</dd></dl></article>''')
paid = []
for p in V["paid"]:
    demo = (f'<p class="demo">{link(p["demo"], "Open the vendor demo")} <span class="tag">{e(p["demo_note"])}</span></p>' if p["demo"] else f'<p class="demo"><span class="tag">{e(p["demo_note"])}</span></p>')
    paid.append(f'''<article class="v"><h3>{e(p["name"])}</h3><p class="none">No sample of our text: it needs an account{"" if p["where"] == "cloud" else " of a different kind: a person"}. Not tested by us.</p>{demo}
<dl><dt>Runs</dt><dd>{"in the vendor's cloud; the script text is sent to them (it is public anyway)" if p["where"] == "cloud" else "a person, at home"}</dd><dt>Price</dt><dd>{e(p["price"])}</dd><dt>Free tier</dt><dd>{e(p["free"])}</dd>
<dt>May we publish?</dt><dd>{e(p["terms"])}</dd><dt>To start</dt><dd>{e(p["key"])}</dd>{"<dt>Source</dt><dd>" + link(p["source"]) + "</dd>" if p["source"] else ""}</dl></article>''')
page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Farsi voice audition, 2026-12-12</title>
<style>
:root{{color-scheme:light dark;--bg:#fbfaf7;--fg:#1d1d1b;--mut:#5d5d58;--line:#d9d6cd;--card:#fff;--ok:#1d6b3a;--bad:#a3261d;--acc:#7a4b00}}
@media (prefers-color-scheme:dark){{:root{{--bg:#171715;--fg:#ecebe6;--mut:#a9a79f;--line:#3a3934;--card:#201f1d;--ok:#7ed39b;--bad:#ff9d94;--acc:#f0c070}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:17px/1.55 system-ui,sans-serif}}main{{max-width:46rem;margin:0 auto;padding:1.2rem 1rem 4rem}}
h1{{font-size:1.6rem;line-height:1.2;margin:.4rem 0}}h2{{font-size:1.2rem;margin:2.2rem 0 .6rem;border-top:1px solid var(--line);padding-top:1.2rem}}h3{{font-size:1.02rem;margin:0 0 .5rem}}
.how{{border:2px solid var(--acc);border-radius:10px;padding:.8rem 1rem;background:var(--card)}}.how p{{margin:.3rem 0}}
.fa{{direction:rtl;font-size:1.15rem;line-height:1.9;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:.7rem 1rem}}
.v{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:.9rem 1rem;margin:.8rem 0}}audio{{width:100%;margin:.2rem 0 .5rem}}
dl{{display:grid;grid-template-columns:7.5rem 1fr;gap:.25rem .8rem;margin:0;font-size:.9rem}}dt{{color:var(--mut)}}dd{{margin:0;overflow-wrap:anywhere}}
@media (max-width:30rem){{dl{{grid-template-columns:1fr}}dt{{margin-top:.35rem}}}}
.ok{{color:var(--ok);font-weight:600}}.bad{{color:var(--bad);font-weight:700}}.none,.small{{color:var(--mut);font-size:.9rem;margin:.2rem 0}}.tag{{font-size:.85rem;color:var(--mut)}}.demo{{margin:.3rem 0 .6rem}}a{{color:inherit}}
</style></head><body><main>
<p class="small">OSOS, internal page, {e(str(V["checked"]))}. AI draft, not reviewed by a person. No person has listened to any of these samples.</p>
<h1>Which Farsi voice? Please choose by ear</h1>
<div class="how"><p><strong>The author, or a native Farsi listener, chooses by listening.</strong> Play each one and ask: does it sound natural, warm and awake? Would someone at home, with no background in the subject, listen to three minutes of it?</p>
<p>The percentage on each card is <strong>only a floor for clarity</strong>: a speech recogniser listened and we counted the letters it got wrong (CER). It says whether the words can be made out. It cannot hear tone, warmth or boredom, and on a 20 second sample one misheard word moves it by 2 to 3 points. A voice that fails the floor is out; among those that pass, the number does not rank them.</p></div>
<h2>The text every voice reads</h2>
<p class="fa" lang="fa">{e(text)}</p>
<p class="small">The first three sentences of scene 1 and the opening question of scene 2 of <code>osos-pilot-layman-fa.md</code>. All samples are set to the same loudness.</p>
<h2>Voices we can use today (free, on our own computer)</h2>
{"".join(rows)}
<h2>Voices that need an account or a person (not tested)</h2>
<p class="small">The author said on 2026-12-12 that paid voices may be tried. Nothing was bought and no account was made for this page. Prices are per minute of narration at about 720 characters a minute (measured on this text). The demo links play the vendor's own examples, not our script.</p>
{"".join(paid)}
<h2>After listening</h2>
<p>Tell the coordinator the name on the card. What each choice needs (code change, cost) is in <code>docs/VOICE-FA-2026-12-12.md</code>.</p>
</main></body></html>'''
open(A + "/index.html", "w", encoding="utf-8").write(page)
json.dump({"text": text, "voices": {v["id"]: v["measured"] for v in V["local"] if "measured" in v}}, open(A + "/measured.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(rows), "local rows,", len(paid), "paid rows")
