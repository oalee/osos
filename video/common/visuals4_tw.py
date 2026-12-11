"""P4 scenes for the Taiwan video (stream E task 6): same look as visuals4 (CSS reused), diagrams for scripts/taiwan-en.md.
Every number on screen is from the script: 5,000 signatures, 262 petitions, 38.5% (taiwan-join.md), 134 apps, 447 people, 85%."""
import html
from visuals4 import CSS as BASE
CSS = BASE + """
.sq{display:grid;grid-template-columns:repeat(38,1fr);gap:3px;width:900px}
.sq i{display:block;aspect-ratio:1;background:#dde2ec;border-radius:2px}.sq i.f{background:#2b5cab}
.map{position:relative;width:520px;height:250px;background:#fff;border:3px solid #6b7690;border-radius:14px;overflow:hidden}
.pin{position:absolute;width:20px;height:20px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);background:#b3402f;margin:-10px 0 0 -10px}
.cnt{font-size:96px;font-weight:700;color:#2b5cab;line-height:1}
.phone{width:200px;height:290px;border:5px solid #1d2433;border-radius:30px;background:#fff;padding:26px 14px;font-size:20px;text-align:left;line-height:1.3}
.dots{display:grid;grid-template-columns:repeat(11,1fr);gap:8px;width:400px}.dots i{display:block;width:26px;height:26px;border-radius:50%;background:#2b5cab}
.cbox{background:#fff;border:3px solid #6b7690;border-radius:12px;padding:16px 20px;font-size:26px;width:560px;text-align:left}
"""
PINS = [(60,50),(150,120),(240,70),(330,160),(420,90),(100,190),(210,200),(300,40),(460,200),(380,40),(40,140),(180,30)]

def stage(n):
    if n == 1:
        return ('<div style="width:100%;display:flex;flex-direction:column;align-items:center;gap:26px"><div class="cbox a" style="--t:.05">&ldquo;I think the park needs a bench.&rdquo; <b style="color:#2b5cab">Send</b></div>'
                '<div class="a" style="--t:.45;font-size:34px;color:#7a8499;letter-spacing:.3em">. . . . . . . . . .</div>'
                '<div class="chip a" style="--t:.7">no answer</div></div>')
    if n == 2:
        st = ["Proposal", "Opinion", "Reflection", "Legislation"]
        s = '<div style="width:100%"><div class="row" style="justify-content:center">'
        for i, x in enumerate(st):
            s += f'<div class="box a" style="--t:{.08 + i * .17}">{i + 1}<small>{x}</small></div>' + ('<div class="arrow a" style="--t:%s">&rarr;</div>' % (.15 + i * .17) if i < 3 else "")
        return s + '</div><div class="a" style="--t:.8;text-align:center;font-size:24px;color:#4a5570;margin-top:30px">2014: citizens occupy parliament &rarr; g0v volunteers build it in the open &rarr; vTaiwan</div></div>'
    if n == 3:
        sq = "".join('<i class="f a" style="--t:%.3f"></i>' % (.1 + .5 * i / 101) if i < 101 else '<i></i>' for i in range(262))
        return ('<div style="width:100%;text-align:center"><div class="row" style="justify-content:center;margin-bottom:22px"><div class="box a" style="--t:.02">5,000 signatures<small>a ministry must answer in public</small></div></div>'
                f'<div class="sq" style="margin:0 auto">{sq}</div>'
                '<div class="a" style="--t:.72;font-size:26px;margin-top:18px">262 petitions: <b style="color:#2b5cab">38.5%</b> led to a change in policy</div></div>')
    if n == 4:
        pins = "".join(f'<div class="pin a" style="--t:{.1 + i * .05};left:{x}px;top:{y}px"></div>' for i, (x, y) in enumerate(PINS))
        return ('<div class="row" style="gap:50px;justify-content:center"><div><div class="map">' + pins + '</div>'
                '<div class="a" style="--t:.1;font-size:20px;color:#4a5570;margin-top:8px">stock of each pharmacy, updated every 3 minutes</div></div>'
                '<div class="a" style="--t:.55;text-align:center"><div class="cnt">134</div><div style="font-size:26px;color:#4a5570">apps and maps by mid-March 2020</div></div></div>')
    if n == 5:
        dots = "".join(f'<i class="a" style="--t:{.35 + (i % 44) * .01}"></i>' for i in range(44))
        return ('<div class="row" style="gap:50px;justify-content:center"><div class="phone a" style="--t:.05">Message<br><br>You are invited to an online talk on AI and false information.</div>'
                '<div class="a" style="--t:.3;text-align:center"><div class="dots">' + dots + '</div><div style="font-size:30px;margin-top:16px"><b style="color:#2b5cab">447</b> people, small groups</div>'
                '<div style="font-size:24px;color:#4a5570;margin-top:6px">85% said big platforms should do more themselves</div></div></div>')
    if n == 6:
        return ('<div class="row" style="gap:50px"><div class="q a" style="--t:.05;flex:1">Who answers?<br>Tell us.</div>'
                '<div style="flex:1.1"><div class="a" style="--t:.3;font-size:22px;color:#6b7690;letter-spacing:.08em;text-transform:uppercase">Be careful</div>'
                '<div class="lim a" style="--t:.32">AI draft, nobody has checked it yet</div><div class="lim a" style="--t:.4">Relied on one minister&rsquo;s office</div><div class="lim a" style="--t:.48">vTaiwan was never binding</div>'
                '<div class="a" style="--t:.7;font-size:22px;color:#4a5570;margin-top:10px">Take: a problem in plain words, a named person who answers by a date</div></div></div>')
    return ""

def scene_html(sc, dur, animated, total=6):
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body class="{"anim" if animated else ""}" style="--D:{dur:.2f}s"><div class="tag">Scene {sc["n"]} of {total}</div>'
            f'<div class="title">{html.escape(sc["onscreen"])}</div><div class="stage">{stage(sc["n"])}</div>'
            f'<div class="foot"><span>AI draft, not checked by a person</span><span>Source: {html.escape(sc["source"].split(";")[0])}</span></div></body></html>')
