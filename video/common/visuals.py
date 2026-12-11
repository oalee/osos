"""HTML for each scene of the WLF video. One design, two modes:
static (P1 slides: final state, no motion) and animated (P2: CSS animation timed to the narration length).
Uses only text, inline SVG and CSS. No images, no photos of people."""
import html

CSS = """
*{box-sizing:border-box;margin:0}
body{width:1280px;height:720px;overflow:hidden;font-family:'DejaVu Sans','Noto Sans',sans-serif;color:#1d2433;
 background:linear-gradient(135deg,#f7f4ee,#e9eef5);position:relative}
.tag{position:absolute;left:48px;top:34px;font-size:20px;letter-spacing:.12em;text-transform:uppercase;color:#6b7690}
.title{position:absolute;left:48px;right:48px;top:80px;font-size:58px;font-weight:700;line-height:1.1}
.stage{position:absolute;left:48px;right:48px;top:210px;bottom:175px;display:flex;align-items:center;justify-content:center;gap:36px}
.foot{position:absolute;left:48px;right:48px;bottom:26px;font-size:15px;color:#7a8499;display:flex;justify-content:space-between}
.chip{background:#fff;border:3px solid #2b5cab;color:#2b5cab;border-radius:40px;padding:14px 30px;font-size:36px;font-weight:600}
.dot{width:34px;height:34px;border-radius:50%;background:#2b5cab}
.big{font-size:60px;font-weight:700;color:#2b5cab;white-space:nowrap}
.col{flex:1;background:#fff;border-radius:18px;padding:22px;border-top:10px solid var(--c);height:330px}
.col h3{font-size:30px;margin-bottom:14px;color:var(--c)}
.col li{list-style:none;font-size:24px;margin:9px 0;padding:6px 12px;background:#f0f3f8;border-radius:8px}
.fa{font-family:'Noto Naskh Arabic','Noto Sans Arabic',serif;font-size:76px;direction:rtl;color:#1d2433}
.q{font-size:70px;font-weight:700;text-align:center;line-height:1.15;color:#2b5cab}
.sub{font-size:26px;text-align:center;color:#6b7690;margin-top:22px}
.cl{position:relative;width:240px;height:200px;transform:scale(.85)}
.cl i{position:absolute;width:16px;height:16px;border-radius:50%;background:var(--c)}
.lab{text-align:center;font-size:26px;font-weight:600;margin-top:8px;color:var(--c)}
/* animation: every .a element fades and rises at a time that is a share of the scene length D */
.anim .a{opacity:0;transform:translateY(24px);animation:in .7s ease forwards;animation-delay:calc(var(--D) * var(--t))}
.anim .title,.anim .tag{opacity:0;animation:in .7s ease forwards}
.anim .grow{transform-origin:left;transform:scaleX(0);animation:gr calc(var(--D)*.5) ease-out forwards;animation-delay:calc(var(--D)*.1)}
@keyframes in{to{opacity:1;transform:none}}
@keyframes gr{to{transform:none}}
"""

def dots(cx, color, n=26):
    import random
    r = random.Random(cx)
    out = []
    for k in range(n):
        x, y = r.gauss(120, 38), r.gauss(120, 38)
        out.append(f'<i class="a" style="--t:{.3+k*.012:.3f};left:{x:.0f}px;top:{y:.0f}px;--c:{color}"></i>')
    return "".join(out)

def stage(n):
    if n == 1:
        return ('<svg class="a" style="--t:.02" width="170" height="130" viewBox="0 0 170 130"><path d="M10 45h40l80-38v116L50 85H10z" fill="#2b5cab"/>'
                '<rect x="30" y="85" width="28" height="38" rx="5" fill="#2b5cab"/></svg>'
                '<span class="chip a" style="--t:.15">on purpose</span><span class="chip a" style="--t:.35">one-sided</span>'
                '<span class="chip a" style="--t:.55">emotional</span>')
    if n == 2:
        pts = [("1922", "Lippmann", .12, "8%"), ("1928", "Bernays", .35, "38%"), ("today", "computers", .6, "78%")]
        s = '<div style="position:relative;width:100%;height:240px"><div class="grow" style="position:absolute;left:0;right:0;top:100px;height:8px;background:#2b5cab;border-radius:4px"></div>'
        for y, nm, t, left in pts:
            s += (f'<div class="a" style="--t:{t};position:absolute;left:{left};top:78px;text-align:center;width:200px;margin-left:-20px">'
                  f'<div class="dot" style="margin:0 auto"></div><div style="font-size:44px;font-weight:700;margin-top:18px">{y}</div>'
                  f'<div style="font-size:30px;color:#6b7690">{nm}</div></div>')
        return s + "</div>"
    if n == 3:
        return ('<div style="text-align:center"><div class="a" style="--t:.05;font-size:40px;color:#6b7690">September 2022</div>'
                '<div class="fa a" style="--t:.25;margin:14px 0">زن، زندگی، آزادی</div>'
                '<div class="a" style="--t:.45;font-size:44px;font-weight:700;color:#2b5cab">Woman, Life, Freedom</div></div>')
    if n == 4:
        cl = [("Islamic Republic", "#b3402f"), ("Monarchy", "#c18a12"), ("MEK", "#2f8f6a")]
        s = ('<div style="text-align:center;margin-right:30px"><div class="big a" style="--t:.02">465 thousand</div><div class="a" style="--t:.05;font-size:28px">users</div>'
             '<div class="big a" style="--t:.1;margin-top:18px">1 billion</div><div class="a" style="--t:.12;font-size:32px">tweets</div></div>')
        for i, (nm, c) in enumerate(cl):
            s += f'<div><div class="cl">{dots(i+3, c)}</div><div class="lab a" style="--t:.5;--c:{c}">{nm}</div></div>'
        return s
    if n == 5:
        cl = [("Islamic Republic", "#b3402f"), ("Monarchy", "#c18a12"), ("MEK", "#2f8f6a")]
        tech = ["slogans", "flag-waving", "loaded words", "name-calling"]
        s = ""
        for i, (nm, c) in enumerate(cl):
            s += f'<div class="col" style="--c:{c}"><h3>{nm}</h3><ul>' + "".join(
                f'<li class="a" style="--t:{.15+i*.08+j*.1:.2f}">{t}</li>' for j, t in enumerate(tech)) + "</ul></div>"
        return s
    if n == 6:
        return ('<div><div class="q a" style="--t:.05">Who wants me<br>to feel this?</div>'
                '<div class="sub a" style="--t:.5">Read the full study at the link</div></div>')
    return ""

# ---- Farsi switch: when the scenes file says lang=fa the same scene ids are drawn right to left (dir=rtl, Vazirmatn embedded, mirrored,
# Persian digits, texts from the Farsi script). Words-only card: the stage of the English slides holds English words, so it is not reused.
import base64, os
def _font(w, f):
    return "@font-face{font-family:Vazirmatn;font-weight:%d;src:url(data:font/woff2;base64,%s) format('woff2')}" % (
        w, base64.b64encode(open(os.path.join(os.path.dirname(__file__), "..", "fonts", f), "rb").read()).decode())
CSS_FA = """
*{box-sizing:border-box;margin:0}
body{width:1280px;height:720px;overflow:hidden;font-family:Vazirmatn,sans-serif;color:#1d2433;direction:rtl;background:linear-gradient(225deg,#f7f4ee,#e9eef5);position:relative}
.tag{position:absolute;right:64px;top:30px;font-size:20px;color:#6b7690}
.dots{position:absolute;left:64px;top:38px;display:flex;gap:10px;direction:rtl}.dots i{width:14px;height:14px;border-radius:50%;background:#c9d1e0}.dots i.on{background:#2b5cab}
.card{position:absolute;left:80px;right:80px;top:120px;bottom:200px;display:flex;align-items:center;justify-content:center;text-align:center;
 font-size:78px;font-weight:700;line-height:1.55;color:#2b5cab}
.foot{position:absolute;left:64px;right:64px;bottom:24px;font-size:15px;color:#7a8499;display:flex;justify-content:space-between}
.anim .card{opacity:0;transform:translateY(24px);animation:in .8s ease .15s forwards}
.anim .tag,.anim .dots{opacity:0;animation:in .7s ease forwards}
@keyframes in{to{opacity:1;transform:none}}
"""
def scene_html_fa(sc, dur, animated, total):
    import fa_text
    if sc.get("visual", "").split(":")[0] in ("flow", "chips"):   # the generic cards of the OSOS series (visuals_cards), same diagrams mirrored
        import visuals_cards; return visuals_cards.scene_html_fa(sc, total)
    D = fa_text.to_fa_digits
    dots = "".join('<i class="%s"></i>' % ("on" if k == sc["n"] else "") for k in range(1, total + 1))
    return (f'<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><style>{_font(400, "Vazirmatn-Regular.woff2")}{_font(700, "Vazirmatn-Bold.woff2")}{CSS_FA}</style></head>'
            f'<body class="{"anim" if animated else ""}" style="--D:{dur:.2f}s"><div class="tag">صحنهٔ {D(sc["n"])} از {D(total)}</div><div class="dots">{dots}</div>'
            f'<div class="card">{html.escape(sc["onscreen"] or sc["name"])}</div>'
            f'<div class="foot"><span>{fa_text.LABEL}</span></div></body></html>')

def scene_html(sc, dur, animated, total=6):
    if sc.get("lang") == "fa":
        return scene_html_fa(sc, dur, animated, sc.get("total", total))
    cls = "anim" if animated else ""
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body class="{cls}" style="--D:{dur:.2f}s"><div class="tag">Scene {sc["n"]} of {total}</div>'
            f'<div class="title">{html.escape(sc["onscreen"])}</div><div class="stage">{stage(sc["n"])}</div>'
            f'<div class="foot"><span>AI draft, not checked by a person</span><span>Source: {html.escape(sc["source"].split(";")[0])}</span></div></body></html>')
