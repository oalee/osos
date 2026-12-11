"""Generic cards for the OSOS explainer series: one heading, one simple diagram or only words. Static slides, text and CSS only.
Visual idea syntax in the script: "flow: a > b > c" ("|" stacks boxes in one step), "chips: a | b | c",
"shot: <file in video/shots/>" (a real screenshot of a part of OSOS, shown large; the title is smaller on that card)."""
import base64, html, os
CSS = """
*{box-sizing:border-box;margin:0}
body{width:1280px;height:720px;overflow:hidden;font-family:'DejaVu Sans','Noto Sans',sans-serif;color:#1d2433;background:linear-gradient(135deg,#f7f4ee,#e9eef5);position:relative}
.tag{position:absolute;left:80px;top:34px;font-size:18px;letter-spacing:.12em;text-transform:uppercase;color:#6b7690}
.title{position:absolute;left:80px;right:80px;top:70px;font-size:54px;font-weight:700;line-height:1.1}
.stage{position:absolute;left:80px;right:80px;top:210px;bottom:200px;display:flex;align-items:center;justify-content:center;gap:22px;flex-wrap:wrap}
.foot{position:absolute;left:80px;right:80px;bottom:24px;font-size:14px;color:#7a8499}
.box{background:#fff;border:3px solid #2b5cab;border-radius:16px;padding:20px 26px;text-align:center;font-size:32px;font-weight:600;color:#2b5cab;line-height:1.25}
.box.s{display:flex;flex-direction:column;gap:12px;background:none;border:none;padding:0}
.box.s span{background:#fff;border:3px solid #2b5cab;border-radius:16px;padding:14px 26px}
.arrow{font-size:52px;color:#6b7690}
.chip{background:#fff;border:3px solid #2b5cab;color:#2b5cab;border-radius:40px;padding:14px 30px;font-size:34px;font-weight:600}
body.shot .title{top:56px;font-size:38px}
body.shot .stage{top:116px;bottom:175px}
.shotimg{max-width:100%;max-height:100%;border:3px solid #2b5cab;border-radius:10px;box-shadow:0 6px 24px rgba(30,40,70,.25);background:#fff}
"""
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shots")
def stage(v):
    kind, _, rest = v.partition(":"); rest = rest.strip()
    if kind == "flow":
        parts = []
        for step in rest.split(">"):
            items = [x.strip() for x in step.split("|")]
            parts.append('<div class="box s">' + "".join(f"<span>{html.escape(i)}</span>" for i in items) + "</div>" if len(items) > 1
                         else f'<div class="box">{html.escape(items[0])}</div>')
        return '<div class="arrow">&rarr;</div>'.join(parts)
    if kind == "chips":
        return "".join(f'<span class="chip">{html.escape(x.strip())}</span>' for x in rest.split("|"))
    if kind == "shot":
        data = base64.b64encode(open(os.path.join(SHOTS, os.path.basename(rest)), "rb").read()).decode()
        return f'<img class="shotimg" alt="" src="data:image/png;base64,{data}">'
    return ""
def scene_html(sc, dur, animated, total=None):
    cls = ' class="shot"' if sc["visual"].startswith("shot:") else ""
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body{cls}>'
            f'<div class="tag">OSOS</div><div class="title">{html.escape(sc["onscreen"])}</div><div class="stage">{stage(sc["visual"])}</div>'
            f'<div class="foot">AI draft, not yet listened to by a person</div></body></html>')

# ---- Farsi: the same cards right to left (dir=rtl, Vazirmatn embedded, arrows mirrored, Persian digits); texts come from the Farsi script ----
def scene_html_fa(sc, total):
    import fa_text, visuals
    D = fa_text.to_fa_digits
    css = CSS.replace("font-family:'DejaVu Sans','Noto Sans',sans-serif", "font-family:Vazirmatn,sans-serif;direction:rtl").replace("letter-spacing:.12em;text-transform:uppercase;", "").replace(".tag{position:absolute;left:80px", ".tag{position:absolute;right:80px").replace(".title{position:absolute;left:80px;right:80px;top:70px;font-size:54px;font-weight:700;line-height:1.1}", ".title{position:absolute;left:80px;right:80px;top:70px;font-size:50px;font-weight:700;line-height:1.5}")
    st = stage(sc["visual"]).replace("&rarr;", "&larr;")
    return (f'<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><style>{visuals._font(400, "Vazirmatn-Regular.woff2")}{visuals._font(700, "Vazirmatn-Bold.woff2")}{css}</style></head><body>'
            f'<div class="tag">OSOS \u00b7 {D(sc["n"])}/{D(total)}</div><div class="title">{html.escape(sc["onscreen"])}</div><div class="stage">{D(st)}</div>'
            f'<div class="foot">{fa_text.LABEL}</div></body></html>')
