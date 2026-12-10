"""P4 scenes: each visual is a small diagram that carries the point. Safe margin 80 px on all sides.
Facts only from wlf-explainer.md / propaganda.yml (see the script)."""
import html

CSS = """
*{box-sizing:border-box;margin:0}
body{width:1280px;height:720px;overflow:hidden;font-family:'DejaVu Sans','Noto Sans',sans-serif;color:#1d2433;
 background:linear-gradient(135deg,#f7f4ee,#e9eef5);position:relative}
.tag{position:absolute;left:80px;top:34px;font-size:18px;letter-spacing:.12em;text-transform:uppercase;color:#6b7690}
.title{position:absolute;left:80px;right:80px;top:66px;font-size:50px;font-weight:700;line-height:1.1;white-space:nowrap}
.stage{position:absolute;left:80px;right:80px;top:150px;bottom:195px;display:flex;align-items:center;justify-content:center}
.foot{position:absolute;left:80px;right:80px;bottom:24px;font-size:14px;color:#7a8499;display:flex;justify-content:space-between}
.row{display:flex;align-items:center;gap:22px;width:100%}
.box{background:#fff;border:3px solid #2b5cab;border-radius:16px;padding:18px 22px;text-align:center;font-size:28px;font-weight:600;color:#2b5cab;line-height:1.25}
.box small{display:block;font-size:20px;font-weight:400;color:#4a5570;margin-top:6px}
.arrow{font-size:46px;color:#6b7690}
.chip{background:#fff;border:2px solid #6b7690;color:#4a5570;border-radius:30px;padding:8px 20px;font-size:24px}
.fa{font-family:'Noto Naskh Arabic','Noto Sans Arabic',serif;font-size:64px;direction:rtl}
.grp{display:flex;align-items:center;gap:16px;margin:10px 0;width:100%}
.grp .n{width:200px;font-size:26px;font-weight:700;color:var(--c)}
.grp .track{width:500px;height:34px;background:#dde2ec;border-radius:4px;position:relative;flex:0 0 500px}
.grp .bar{height:34px;border-radius:4px;background:var(--c);width:calc(var(--w) * 5px);min-width:3px;transform-origin:left}
.axis{display:flex;justify-content:space-between;margin:2px 0 0 216px;width:500px;font-size:16px;color:#6b7690}
.grp .v{font-size:24px;color:#1d2433;white-space:nowrap;font-weight:700}
.mx{border-collapse:collapse;font-size:23px}
.mx th{padding:6px 18px;font-size:23px;color:var(--c)}
.mx td{padding:7px 18px;border-top:1px solid #cfd6e4;text-align:center}
.mx td:first-child{text-align:left}
.ok{color:#2b5cab;font-weight:700;font-size:28px}
.q{font-size:60px;font-weight:700;line-height:1.15;color:#2b5cab}
.lim{background:#fff;border-left:8px solid #c18a12;border-radius:10px;padding:16px 22px;font-size:26px;margin:9px 0}
.tl{position:relative;width:100%;height:250px}
.tl .line{position:absolute;left:0;right:0;top:60px;height:8px;background:#2b5cab;border-radius:4px;transform-origin:left}
.tl .pt{position:absolute;top:44px;width:300px;margin-left:-150px;text-align:center}
.tl .pt i{display:block;width:40px;height:40px;border-radius:50%;background:#2b5cab;margin:0 auto 14px;border:6px solid #f7f4ee}
.tl .pt b{font-size:42px;display:block}
.tl .pt span{font-size:24px;color:#4a5570;display:block;margin-top:6px;line-height:1.25}
.anim .a{opacity:0;transform:translateY(20px);animation:in .7s ease forwards;animation-delay:calc(var(--D) * var(--t))}
.anim .title,.anim .tag{opacity:0;animation:in .7s ease forwards}
.anim .grow{transform:scaleX(0);animation:gr calc(var(--D)*.45) ease-out forwards;animation-delay:calc(var(--D)*.08)}
.anim .bar.a{transform:scaleX(0);opacity:1;animation:gr 1.2s ease-out forwards;animation-delay:calc(var(--D) * var(--t))}
@keyframes in{to{opacity:1;transform:none}}
@keyframes gr{to{transform:none}}
"""
IR, MO, MK = ("Islamic Republic", "#b3402f"), ("Monarchy", "#c18a12"), ("MEK", "#2f8f6a")

def stage(n):
    if n == 1:
        return ('<div style="width:100%"><div class="row" style="justify-content:center">'
                '<div class="box a" style="--t:.06">A goal<small>chosen in advance</small></div><div class="arrow a" style="--t:.14">&rarr;</div>'
                '<div class="box a" style="--t:.2">A message<small>pushes you toward it</small></div><div class="arrow a" style="--t:.3">&rarr;</div>'
                '<div class="box a" style="--t:.34">Many people<small>who feel first</small></div></div>'
                '<div class="row" style="justify-content:center;margin-top:34px">'
                '<span class="chip a" style="--t:.5">on purpose</span><span class="chip a" style="--t:.62">only the facts that help</span>'
                '<span class="chip a" style="--t:.74">loaded words</span></div></div>')
    if n == 2:
        def pt(l, y, tt, d, t): return f'<div class="pt a" style="--t:{t};left:{l}"><i></i><b>{y}</b><span><strong>{tt}</strong><br>{d}</span></div>'
        return ('<div class="tl"><div class="line grow"></div>' + pt("14%", "1922", "Lippmann", "we know the world through pictures in our heads", .1)
                + pt("50%", "1928", "Bernays", "experts do shape public opinion", .4) + '<div class="a" style="--t:.6;position:absolute;left:68%;top:26px;margin-left:-90px;width:180px;white-space:nowrap;text-align:center;font-size:18px;color:#6b7690">about 100 years</div>' + pt("86%", "Today", "Computers", "fake accounts and automation spread a message fast", .7) + '</div>')
    if n == 3:
        return ('<div style="width:100%;text-align:center"><div class="fa a" style="--t:.03">زن، زندگی، آزادی</div>'
                '<div class="a" style="--t:.05;font-size:28px;color:#2b5cab;font-weight:700;margin:2px 0 26px">Woman, Life, Freedom</div>'
                '<div class="row" style="justify-content:center">'
                '<div class="box a" style="--t:.12">September 2022<small>Mahsa Amini dies after arrest</small></div><div class="arrow a" style="--t:.3">&rarr;</div>'
                '<div class="box a" style="--t:.38">Protests<small>become a movement</small></div><div class="arrow a" style="--t:.52">&rarr;</div>'
                '<div class="box a" style="--t:.62">Twitter<small>media in Iran is tightly controlled</small></div></div></div>')
    if n == 4:
        def g(nm_c, v, t, lab=None):
            return (f'<div class="grp a" style="--c:{nm_c[1]};--t:{t}"><div class="n">{nm_c[0]}</div>'
                    f'<div class="track"><div class="bar a" style="--w:{v};--t:{t}"></div></div><div class="v">{v}%</div></div>')
        return ('<div class="row" style="gap:30px"><div style="flex:0 0 230px"><div class="box a" style="--t:.02">465 thousand users<small>1 billion tweets</small></div>'
                '<div class="a" style="--t:.3;font-size:19px;color:#6b7690;margin-top:10px;text-align:center">grouped by the hashtags they use</div></div>'
                '<div style="flex:1"><div class="a" style="--t:.4;font-size:20px;color:#4a5570;margin-bottom:4px">Share of all users (scale 0 to 100%)</div>'
                + g(IR, 4.1, .5) + g(MO, 3.5, .56) + g(MK, 0.2, .62) + g(("Not in any group", "#7a8499"), 92.2, .74)
                + '<div class="axis"><span>0%</span><span>50%</span><span>100%</span></div></div></div>')
    if n == 5:
        rows = [("Slogans", 1, 1, 1), ("Flag-waving", 1, 1, 1), ("Loaded words", 1, 1, 1), ("Name-calling", 1, 1, 1), ("Look-alike spellings of the Mahsa Amini hashtag", 1, 0, 0)]
        s = ('<div style="width:100%"><div class="a" style="--t:.05;text-align:center;font-size:24px;margin-bottom:10px;color:#4a5570">After Mahsa Amini&rsquo;s death all three groups: <b>more active, harsher hashtags</b></div>'
             '<table class="mx" style="margin:0 auto"><tr><th></th>' + "".join(f'<th style="--c:{c}">{n_}</th>' for n_, c in (IR, MO, MK)) + '</tr>')
        for i, (lab, *v) in enumerate(rows):
            t = .2 + i * .09 if i < 4 else .68
            s += f'<tr class="a" style="--t:{t}"><td>{lab}</td>' + "".join(f'<td class="ok">{"&#10003;" if x else "<span style=\'color:#aab\'>&ndash;</span>"}</td>' for x in v) + '</tr>'
        return s + '</table></div>'
    if n == 6:
        return ('<div class="row" style="gap:50px"><div class="q a" style="--t:.05;flex:1">Who wants me<br>to feel this?</div>'
                '<div style="flex:1.1"><div class="a" style="--t:.3;font-size:22px;color:#6b7690;letter-spacing:.08em;text-transform:uppercase">Be careful</div>'
                '<div class="lim a" style="--t:.32">One platform: Twitter</div><div class="lim a" style="--t:.4">One method</div><div class="lim a" style="--t:.48">Data ends April 2023</div>'
                '<div class="a" style="--t:.7;font-size:22px;color:#4a5570;margin-top:10px">Tricks to spot: slogans, repetition, us against them</div></div></div>')
    return ""

def scene_html(sc, dur, animated, total=6):
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body class="{"anim" if animated else ""}" style="--D:{dur:.2f}s"><div class="tag">Scene {sc["n"]} of {total}</div>'
            f'<div class="title">{html.escape(sc["onscreen"])}</div><div class="stage">{stage(sc["n"])}</div>'
            f'<div class="foot"><span>AI draft, not checked by a person</span><span>Source: {html.escape(sc["source"].split(";")[0])}</span></div></body></html>')
