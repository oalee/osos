"""P4 scenes for the layman pilot "What is OSOS and why" (scripts/osos-pilot-layman-en.md). Same look as visuals4 (CSS reused).
Principles (docs/PLAN-2026-12-11-VIDEO-QUALITY.md): one diagram per scene showing a relation or process, built in step with the voice;
labels only, 7 words or fewer; no title and no scene counter repeating the voice; captions are a separate WebVTT track.
The one number (8%) is from the script: 4.1 + 3.5 + 0.2 = about 8 percent (wlf-explainer.md)."""
import html
from visuals4 import CSS as BASE
CSS = BASE + """
.stage{top:70px;bottom:90px}
.foot{bottom:28px}
.person{display:flex;flex-direction:column;align-items:center;gap:6px}
.person .h{width:70px;height:70px;border-radius:50%;background:#6b7690}
.person .b{width:120px;height:80px;border-radius:60px 60px 10px 10px;background:#6b7690}
.person span{font-size:24px;color:#4a5570;margin-top:6px}
.claim{width:330px;height:230px;border:6px solid #1d2433;border-radius:20px;background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;position:relative}
.claim b{font-size:84px;color:#2b5cab;line-height:1}.claim small{font-size:24px;color:#4a5570;margin-top:8px}
.claim.open{border-style:dashed;border-color:#2f8f6a}
.q{font-size:36px;font-weight:700;color:#b3402f}
.hid{display:flex;flex-direction:column;gap:14px}
.hid .h1{width:210px;padding:14px 18px;border:3px dashed #aab2c4;border-radius:12px;color:#aab2c4;font-size:26px;display:flex;justify-content:space-between}
.path{display:flex;align-items:center;gap:12px}
.path .n{background:#fff;border:3px solid #2f8f6a;color:#1f6b4d;border-radius:14px;padding:14px 18px;font-size:26px;font-weight:600;text-align:center}
.path .ar{font-size:36px;color:#6b7690}
.path.sm .n{font-size:18px;padding:8px 12px;border-width:2px}.path.sm .ar{font-size:24px}
.door{width:200px;height:260px;border:5px solid #2b5cab;border-radius:100px 100px 8px 8px;background:#dfe8f6;position:relative;overflow:hidden;display:flex;align-items:flex-end;justify-content:center}
.door .leaf{position:absolute;inset:0;background:#2b5cab;transform-origin:left;animation:opn 1s ease forwards;animation-delay:calc(var(--D) * var(--t))}
.door .in{font-size:60px;color:#2f8f6a;padding-bottom:70px}
@keyframes opn{to{transform:scaleX(0)}}
html{overflow:hidden}
.dl{font-size:32px;font-weight:700;color:#2b5cab;text-align:center;margin-top:16px}
.step{background:#fff;border:3px solid #2b5cab;border-radius:16px;padding:20px 26px;font-size:34px;font-weight:700;color:#2b5cab;text-align:center;min-width:240px}
.step small{display:block;font-size:20px;font-weight:400;color:#4a5570;margin-top:6px}
.note{background:#fff;border-left:8px solid #c18a12;border-radius:10px;padding:16px 24px;font-size:28px}
.hl{animation:hl 1s ease forwards;animation-delay:calc(var(--D) * var(--h))}
@keyframes hl{to{background:#fff3d6;border-color:#c18a12}}
.fade{animation:fd .8s ease forwards;animation-delay:calc(var(--D) * var(--f))}
@keyframes fd{to{opacity:.0}}
.anim .tag,.anim .title{display:none}
"""
def person(t): return f'<div class="person a" style="--t:{t}"><div class="h"></div><div class="b"></div><span>you</span></div>'
def path(items, ts, cls=""):
    s = f'<div class="path {cls}">'
    for i, (x, t) in enumerate(zip(items, ts)):
        s += f'<div class="n a" style="--t:{t}">{x}</div>' + (f'<div class="ar a" style="--t:{t + .03}">&rarr;</div>' if i < len(items) - 1 else "")
    return s + "</div>"

def stage(n):
    if n == 1:
        hid = "".join(f'<div class="h1 a" style="--t:{.55 + i * .08}"><span>{x}</span><span>?</span></div>' for i, x in enumerate(("data", "method", "changes")))
        return ('<div class="row" style="justify-content:center;gap:34px">' + person(.02) +
                '<div class="a" style="--t:.28;text-align:center"><div class="q">How do you know?</div><div class="arrow">&rarr;</div></div>'
                '<div class="claim a" style="--t:.1"><b>8%</b><small>in a camp</small></div>'
                '<div class="a" style="--t:.5;font-size:40px;color:#aab2c4">&#8942;</div>'
                f'<div class="hid">{hid}</div></div>')
    if n == 2:
        return ('<div class="row" style="justify-content:center;gap:30px;flex-direction:column">'
                '<div class="claim open a" style="--t:.02;width:280px;height:150px;flex-direction:row;gap:16px"><b style="font-size:60px">8%</b><small>in a camp</small></div>'
                '<div class="a" style="--t:.1;font-size:40px;color:#2f8f6a">&darr;</div>'
                + path(["question", "data", "method", "result", "changes"], [.2, .34, .48, .62, .76]) + '</div>')
    if n == 3:
        door = lambda lab, t, ic: (f'<div class="a" style="--t:{t - .05}"><div class="door"><div class="in">{ic}</div><div class="leaf" style="--t:{t}"></div></div><div class="dl">{lab}</div></div>')
        return ('<div style="width:100%;display:flex;flex-direction:column;align-items:center;gap:26px">'
                '<div class="a" style="--t:.02;display:flex;align-items:center;gap:20px"><span class="chip">Persian Twitter study</span>'
                + path(["question", "data", "method", "result", "changes"], [.04] * 5, "sm") + '</div>'
                '<div class="row" style="justify-content:center;gap:60px">' + door("read", .3, "&#9776;") + door("check", .5, "&#10003;") + door("take part", .7, "+") + '</div></div>')
    if n == 4:
        st = lambda a, b, t: f'<div class="step a" style="--t:{t}">{a}<small>{b}</small></div>'
        return ('<div style="width:100%;display:flex;flex-direction:column;align-items:center;gap:40px">'
                '<div class="row" style="justify-content:center;gap:18px">' + st("Read", "one study, 5 minutes", .08) + '<div class="arrow a" style="--t:.12">&rarr;</div>'
                + st("Ask", "a question", .2) + '<div class="arrow a" style="--t:.24">&rarr;</div>' + st("Correct", "say where it is wrong", .32) + '</div>'
                '<div class="note a" style="--t:.55">Early: one person with AI.<br>Unchecked pages say so.</div></div>')
    return ""

def scene_html(sc, dur, animated, total=4):
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body class="{"anim" if animated else ""}" style="--D:{dur:.2f}s"><div class="stage">{stage(sc["n"])}</div>'
            f'<div class="foot"><span>AI draft, not checked by a person</span><span>Pilot: not published</span></div></body></html>')
