#!/usr/bin/env python3
"""Render a mock OSOS item page with the discussion results card from an osos-discussion/1 JSON.
Usage: render_item_mock.py results/bug-manipulation/2026-12-10.json item-page-mock.html [item title] [item statement]
Static HTML, no scripts needed (a small dir toggle shows RTL layout). All text is escaped."""
import html, json, sys
d = json.load(open(sys.argv[1])); out = sys.argv[2]
title = sys.argv[3] if len(sys.argv) > 3 else "People can be manipulated: propaganda works"
stmt = sys.argv[4] if len(sys.argv) > 4 else ("Democracy assumes that citizens form their own views, but organised campaigns use propaganda, "
        "bots and coordinated accounts to manipulate public opinion.")
e = html.escape; by = {s["id"]: s for s in d["statements"]}
pct = lambda x: "-" if x is None else f"{round(x*100)}%"
def agree_li(s): return f'<li><span class="t">{e(s["text"])}</span><span class="n">{pct(s["agree_share"])} agree overall, lowest group {pct(s["min_group_agree"])}</span></li>'
def diff_li(s):
    bars = "".join(f'<span class="g"><b>{e(l.upper())}</b><span class="bar"><i style="width:{round((g["agree_share"] or 0)*100)}%"></i></span><em>{pct(g["agree_share"])}</em></span>' for l, g in s["groups"].items())
    return f'<li><span class="t">{e(s["text"])}</span><span class="bars">{bars}</span></li>'
ag = "".join(agree_li(by[i]) for i in d["common_ground"][:4]) or "<li>None yet.</li>"
df = "".join(diff_li(by[i]) for i in d["divides"][:4]) or "<li>None yet.</li>"
p = d["participants"]; gs = ", ".join(f'{g["id"].upper()}: {g["size"]}' for g in d["groups"])
sim = '<p class="sim"><strong>Simulated test data.</strong> These participants are scripts, not people. Nothing here is a real opinion.</p>' if d["simulated"] else ""
open(out, "w", encoding="utf-8").write(f'''<!doctype html>
<html lang="en" dir="ltr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} (mock item page)</title>
<style>
:root{{--ink:#1d2330;--mute:#556;--line:#d9dde5;--bg:#fafbfc;--acc:#1f5fbf;--ok:#1b7a4b;--dif:#a24b00}}
*{{box-sizing:border-box}}body{{margin:0;font:17px/1.55 system-ui,sans-serif;color:var(--ink);background:var(--bg)}}
header{{border-bottom:1px solid var(--line);padding:.7rem 1rem;display:flex;gap:1rem;flex-wrap:wrap;align-items:center;background:#fff}}
header b{{font-size:1.1rem}}nav a{{margin-inline-end:.9rem;color:var(--acc);text-decoration:none}}nav a.on{{font-weight:700;border-bottom:2px solid var(--acc)}}
main{{max-width:46rem;margin:0 auto;padding:1rem}}.kind{{color:var(--mute);font-size:.85rem;text-transform:uppercase;letter-spacing:.04em}}
h1{{font-size:1.6rem;line-height:1.25;margin:.2rem 0 .6rem}}h2{{font-size:1.15rem;margin:0 0 .4rem}}
.card{{background:#fff;border:1px solid var(--line);border-radius:8px;padding:1rem;margin:1rem 0}}
.sim{{background:#fff4d6;border:1px solid #e6c46a;padding:.5rem .7rem;border-radius:6px;margin:.2rem 0 .8rem;font-size:.95rem}}
ul{{list-style:none;padding:0;margin:0}}li{{padding:.55rem 0;border-top:1px solid var(--line)}}li:first-child{{border-top:0}}
.t{{display:block}}.n{{display:block;color:var(--mute);font-size:.85rem}}
.agree h2{{color:var(--ok)}}.differ h2{{color:var(--dif)}}
.bars{{display:flex;gap:.6rem;flex-wrap:wrap;margin-top:.25rem}}.g{{display:inline-flex;align-items:center;gap:.3rem;font-size:.85rem}}
.bar{{display:inline-block;width:4.5rem;height:.6rem;background:#e8ebf0;border-radius:3px;overflow:hidden}}.bar i{{display:block;height:100%;background:var(--dif)}}
.g{{--w:5rem}}.facts{{display:flex;gap:1.2rem;flex-wrap:wrap;color:var(--mute);font-size:.92rem;margin:.4rem 0 .8rem}}
.facts b{{color:var(--ink)}}a.btn{{display:inline-block;background:var(--acc);color:#fff;padding:.55rem .9rem;border-radius:6px;text-decoration:none;min-height:44px;line-height:1.9}}
.small{{font-size:.85rem;color:var(--mute)}}button{{font:inherit;padding:.3rem .6rem}}
@media(max-width:480px){{body{{font-size:16px}}main{{padding:.6rem}}h1{{font-size:1.35rem}}}}
</style></head><body>
<header><b>OSOS</b><nav><a href="#">Read</a><a href="#">History</a><a href="#">Map</a><a class="on" href="#discuss">Discuss</a></nav>
<button onclick="var h=document.documentElement;h.dir=h.dir==='rtl'?'ltr':'rtl'">Toggle RTL</button></header>
<main>
<div class="kind">Bug · bug/manipulation</div>
<h1>{e(title)}</h1>
<p>{e(stmt)}</p>
<section class="card" id="discuss" aria-labelledby="dh">
<h2 id="dh">Discuss: what people think</h2>
{sim}
<div class="facts"><span><b>{p["voters"]}</b> people took part</span><span><b>{p["statements"]}</b> statements</span><span>Opinion groups: {e(gs)}</span><span>Results of {e(d["exported"])}</span></div>
<div class="agree"><h2>Where people agree</h2><ul>{ag}</ul></div>
<div class="differ" style="margin-top:1rem"><h2>Where they differ</h2><ul>{df}</ul><p class="small">Bars: share of each opinion group (A, B, C) that agreed.</p></div>
<p style="margin-top:1rem"><a class="btn" href="{e(d["conversation"]["url"])}">Join the discussion (no account, pseudonymous)</a></p>
<p class="small">Statements are voted on one at a time: agree, disagree or pass. Numbers are open data: <code>results/{e(d["item"].replace("/","-"))}/{e(d["exported"])}.json</code> in Git. Pol.is conversation {e(d["conversation"]["id"])}.</p>
</section>
</main></body></html>''')
print("wrote", out)
