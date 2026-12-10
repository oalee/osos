"""P4 scenes in Farsi: same diagrams as visuals4.py, right-to-left, Vazirmatn (OFL, embedded), Persian digits.
Texts are AI-draft translations (needs a native speaker's review). In strings, "_" is the ZWNJ (nim-fasele)."""
import html, base64, os
from fa_text import to_fa_digits as D
FD = os.path.join(os.path.dirname(__file__), "..", "fonts")
def font(w, f): return "@font-face{font-family:Vazirmatn;font-weight:%d;src:url(data:font/woff2;base64,%s) format('woff2')}" % (w, base64.b64encode(open(f"{FD}/{f}", "rb").read()).decode())
FONT = font(400, "Vazirmatn-Regular.woff2") + font(700, "Vazirmatn-Bold.woff2")
Z = lambda s: s.replace("_", "‌")
CSS = FONT + """
*{box-sizing:border-box;margin:0}
body{width:1280px;height:720px;overflow:hidden;font-family:Vazirmatn,sans-serif;color:#1d2433;direction:rtl;
 background:linear-gradient(225deg,#f7f4ee,#e9eef5);position:relative}
.tag{position:absolute;right:80px;top:30px;font-size:20px;color:#6b7690}
.title{position:absolute;left:80px;right:80px;top:60px;font-size:48px;font-weight:700;line-height:1.35;white-space:nowrap}
.stage{position:absolute;left:80px;right:80px;top:150px;bottom:195px;display:flex;align-items:center;justify-content:center}
.foot{position:absolute;left:80px;right:80px;bottom:24px;font-size:15px;color:#7a8499;display:flex;justify-content:space-between}
.row{display:flex;align-items:center;gap:22px;width:100%}
.box{background:#fff;border:3px solid #2b5cab;border-radius:16px;padding:14px 22px;text-align:center;font-size:28px;font-weight:700;color:#2b5cab;line-height:1.5}
.box small{display:block;font-size:20px;font-weight:400;color:#4a5570;margin-top:2px}
.arrow{font-size:46px;color:#6b7690}
.chip{background:#fff;border:2px solid #6b7690;color:#4a5570;border-radius:30px;padding:6px 20px;font-size:24px}
.fa{font-size:84px;font-weight:700;color:#1d2433;line-height:1.4}
.grp{display:flex;align-items:center;gap:16px;margin:10px 0;width:100%}
.grp .n{width:210px;font-size:26px;font-weight:700;color:var(--c)}
.grp .track{width:500px;height:34px;background:#dde2ec;border-radius:4px;position:relative;flex:0 0 500px;direction:rtl}
.grp .bar{height:34px;border-radius:4px;background:var(--c);width:calc(var(--w) * 5px);min-width:3px;transform-origin:right}
.axis{display:flex;justify-content:space-between;margin:2px 226px 0 0;width:500px;font-size:17px;color:#6b7690}
.grp .v{font-size:25px;color:#1d2433;white-space:nowrap;font-weight:700;direction:ltr}
.mx{border-collapse:collapse;font-size:24px}
.mx th{padding:6px 18px;font-size:24px;color:var(--c)}
.mx td{padding:5px 18px;border-top:1px solid #cfd6e4;text-align:center}
.mx td:first-child{text-align:right}
.ok{color:#2b5cab;font-weight:700;font-size:28px}
.q{font-size:58px;font-weight:700;line-height:1.5;color:#2b5cab}
.lim{background:#fff;border-right:8px solid #c18a12;border-radius:10px;padding:12px 22px;font-size:26px;margin:9px 0}
.tl{position:relative;width:100%;height:250px}
.tl .line{position:absolute;left:0;right:0;top:60px;height:8px;background:#2b5cab;border-radius:4px;transform-origin:right}
.tl .pt{position:absolute;top:44px;width:320px;margin-right:-160px;text-align:center}
.tl .pt i{display:block;width:40px;height:40px;border-radius:50%;background:#2b5cab;margin:0 auto 14px;border:6px solid #f7f4ee}
.tl .pt b{font-size:42px;display:block;line-height:1.3}
.tl .pt span{font-size:24px;color:#4a5570;display:block;margin-top:4px;line-height:1.6}
.anim .a{opacity:0;transform:translateY(20px);animation:in .7s ease forwards;animation-delay:calc(var(--D) * var(--t))}
.anim .title,.anim .tag{opacity:0;animation:in .7s ease forwards}
.anim .grow{transform:scaleX(0);animation:gr calc(var(--D)*.45) ease-out forwards;animation-delay:calc(var(--D)*.08)}
.anim .bar.a{transform:scaleX(0);opacity:1;animation:gr 1.2s ease-out forwards;animation-delay:calc(var(--D) * var(--t))}
@keyframes in{to{opacity:1;transform:none}}
@keyframes gr{to{transform:none}}
"""
IR, MO, MK = ("جمهوری اسلامی", "#b3402f"), ("سلطنت", "#c18a12"), ("MEK", "#2f8f6a")

def stage(n):
    if n == 1:
        return ('<div style="width:100%"><div class="row" style="justify-content:center">'
                '<div class="box a" style="--t:.06">یک هدف<small>از پیش انتخاب‌شده</small></div><div class="arrow a" style="--t:.14">&larr;</div>'
                '<div class="box a" style="--t:.2">یک پیام<small>شما را به سوی آن می_راند</small></div><div class="arrow a" style="--t:.3">&larr;</div>'
                '<div class="box a" style="--t:.34">آدم_های بسیار<small>که اول احساس می_کنند</small></div></div>'
                '<div class="row" style="justify-content:center;margin-top:34px">'
                '<span class="chip a" style="--t:.5">آگاهانه</span><span class="chip a" style="--t:.62">فقط واقعیت_های به سود خود</span>'
                '<span class="chip a" style="--t:.74">واژه_های احساسی</span></div></div>')
    if n == 2:
        def pt(r, y, tt, d, t): return f'<div class="pt a" style="--t:{t};right:{r}"><i></i><b>{y}</b><span><strong>{tt}</strong><br>{d}</span></div>'
        return ('<div class="tl"><div class="line grow"></div>' + pt("14%", D(1922), "والتر لیپمن", "جهان را از راه تصویرهای ذهن می_شناسیم", .1)
                + pt("50%", D(1928), "ادوارد برنیز", "کارشناسان افکار عمومی را شکل می_دهند", .4)
                + '<div class="a" style="--t:.6;position:absolute;right:68%;top:20px;margin-right:-90px;width:180px;white-space:nowrap;text-align:center;font-size:19px;color:#6b7690">حدود ' + D(100) + ' سال</div>'
                + pt("86%", "امروز", "رایانه_ها", "حساب_های جعلی و خودکارسازی؛ پیام سریع پخش می_شود", .7) + '</div>')
    if n == 3:
        return ('<div style="width:100%;text-align:center"><div class="fa a" style="--t:.03">زن، زندگی، آزادی</div>'
                '<div class="row" style="justify-content:center;margin-top:22px">'
                f'<div class="box a" style="--t:.12">سپتامبر {D(2022)}<small>مرگ مهسا امینی پس از بازداشت</small></div><div class="arrow a" style="--t:.3">&larr;</div>'
                '<div class="box a" style="--t:.38">اعتراض_ها<small>به جنبش تبدیل شد</small></div><div class="arrow a" style="--t:.52">&larr;</div>'
                '<div class="box a" style="--t:.62">توییتر<small>رسانه_ها در ایران به_شدت کنترل می_شوند</small></div></div></div>')
    if n == 4:
        def g(nm_c, v, t):
            return (f'<div class="grp a" style="--c:{nm_c[1]};--t:{t}"><div class="n">{nm_c[0]}</div>'
                    f'<div class="track"><div class="bar a" style="--w:{v};--t:{t}"></div></div><div class="v">{D(v)}٪</div></div>')
        return ('<div class="row" style="gap:30px"><div style="flex:0 0 250px"><div class="box a" style="--t:.02">' + D(465) + ' هزار کاربر<small>یک میلیارد توییت</small></div>'
                '<div class="a" style="--t:.3;font-size:19px;color:#6b7690;margin-top:10px;text-align:center">گروه_بندی بر پایهٔ هشتگ_ها</div></div>'
                '<div style="flex:1"><div class="a" style="--t:.4;font-size:20px;color:#4a5570;margin-bottom:4px">سهم از همهٔ کاربران (مقیاس ' + D(0) + ' تا ' + D(100) + '٪)</div>'
                + g(IR, 4.1, .5) + g(MO, 3.5, .56) + g(MK, 0.2, .62) + g(("بدون گروه", "#7a8499"), 92.2, .74)
                + f'<div class="axis"><span>{D(0)}٪</span><span>{D(50)}٪</span><span>{D(100)}٪</span></div></div></div>')
    if n == 5:
        rows = [("شعار", 1, 1, 1), ("پرچم_تکانی", 1, 1, 1), ("واژه_های احساسی", 1, 1, 1), ("برچسب_زنی", 1, 1, 1), ("املاهای شبیه به هشتگ مهسا امینی", 1, 0, 0)]
        s = ('<div style="width:100%"><div class="a" style="--t:.05;text-align:center;font-size:24px;margin-bottom:8px;color:#4a5570">پس از مرگ مهسا امینی هر سه گروه: <b>فعال_تر، با هشتگ_های تندتر</b></div>'
             '<table class="mx" style="margin:0 auto"><tr><th></th>' + "".join(f'<th style="--c:{c}">{n_}</th>' for n_, c in (IR, MO, MK)) + '</tr>')
        for i, (lab, *v) in enumerate(rows):
            t = .2 + i * .09 if i < 4 else .68
            s += f'<tr class="a" style="--t:{t}"><td>{lab}</td>' + "".join(f'<td class="ok">{"&#10003;" if x else "<span style=\'color:#aab\'>&ndash;</span>"}</td>' for x in v) + '</tr>'
        return s + '</table></div>'
    if n == 6:
        return ('<div class="row" style="gap:50px"><div class="q a" style="--t:.05;flex:1">چه کسی می_خواهد<br>من این را احساس کنم؟</div>'
                '<div style="flex:1.1"><div class="a" style="--t:.3;font-size:23px;color:#6b7690">احتیاط کنید</div>'
                '<div class="lim a" style="--t:.32">یک پلتفرم: توییتر</div><div class="lim a" style="--t:.4">یک روش</div>'
                f'<div class="lim a" style="--t:.48">داده_ها در آوریل {D(2023)} پایان می_یابند</div>'
                '<div class="a" style="--t:.7;font-size:23px;color:#4a5570;margin-top:10px">ترفندها: شعار، تکرار، ما در برابر آن_ها</div></div></div>')
    return ""

def scene_html(sc, dur, animated, total=6):
    return (f'<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body class="{"anim" if animated else ""}" style="--D:{dur:.2f}s">'
            + Z(f'<div class="tag">صحنهٔ {D(sc["n"])} از {D(total)}</div>'
                f'<div class="title">{html.escape(sc["onscreen"])}</div><div class="stage">{stage(sc["n"])}</div>'
                f'<div class="foot"><span>پیش_نویس هوش مصنوعی؛ نیازمند بازبینی فارسی_زبان</span><span>منبع: <bdi dir="ltr">{html.escape(sc["source"].split(";")[0])}</bdi></span></div>')
            + '</body></html>')
