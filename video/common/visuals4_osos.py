"""P4 scenes for the layman pilot "What is OSOS and why" (scripts/osos-pilot-layman-en.md and -fa.md), 11 scenes, English and Farsi.
Principles (docs/PLAN-2026-12-11-VIDEO-QUALITY.md, checked in dev/handoff/evidence-check-2026-12-11.md): one diagram per scene that shows a
relation or a process and builds in step with the voice; labels on the diagram only (7 words or fewer); no title and no sentence that repeats
the voice; captions are a separate WebVTT track. Signalling: scenes 4 to 8 carry a strip of five doors with the current one open.
Layout: everything that matters is drawn inside the central 720 x 720 square of the 1280 x 720 frame, so a vertical or square cut loses nothing.
Farsi: the same drawing mirrored (right to left), labels in Farsi with Persian digits, Vazirmatn. Every example is an everyday illustration
(basil, a library, birds, cooks, roads, a recipe); nothing here is about one of our own projects.
Timing: a part appears when its phrase is spoken. CUES names the phrase per language; the time comes from the Whisper word times
(voice/words.json next to durations.json). If the script is rewritten and a phrase is gone, the part falls back to a fixed share of the scene."""
import base64, json, os, sys, math, html
from fa_text import to_fa_digits, LABEL as FA_LABEL

INK, BLUE, GREEN, RED, AMBER, GREY, LIGHT, SOFT = "#1d2433", "#2b5cab", "#2f8f6a", "#b3402f", "#c18a12", "#6b7690", "#dde2ec", "#aab2c4"
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts")
def _font(w, f): return "@font-face{font-family:Vazirmatn;font-weight:%d;src:url(data:font/woff2;base64,%s) format('woff2')}" % (w, base64.b64encode(open(f"{FD}/{f}", "rb").read()).decode())
CSS = """
*{box-sizing:border-box;margin:0}
html{overflow:hidden}
body{width:1280px;height:720px;overflow:hidden;background:linear-gradient(135deg,#f7f4ee,#e9eef5)}
svg{display:block}
text{font-family:'DejaVu Sans','Noto Sans',sans-serif}
.fa text{font-family:Vazirmatn,'DejaVu Sans',sans-serif}
.a{opacity:0;animation:fi .6s ease forwards;animation-delay:var(--t)}
.o{animation:fo .5s ease forwards;animation-delay:var(--t)}
.mt{animation:mt var(--d) ease-in-out forwards;animation-delay:var(--t)}
.mf{transform:translate(var(--x),var(--y));animation:mf var(--d) ease-out forwards;animation-delay:var(--t)}
.r{animation:ro var(--d) ease-in-out forwards;animation-delay:var(--t)}
.d{stroke-dasharray:1;stroke-dashoffset:1;animation:dr var(--d) linear forwards;animation-delay:var(--t)}
.g{transform-box:fill-box;transform-origin:50% 100%;transform:scaleY(var(--s));animation:gw var(--d) ease-out forwards;animation-delay:var(--t)}
.bn{animation:bn 1.8s ease-in-out forwards;animation-delay:var(--t)}
.pu{transform-box:fill-box;transform-origin:50% 50%;animation:pu .7s ease-in-out 3;animation-delay:var(--t)}
@keyframes fi{to{opacity:1}}
@keyframes fo{to{opacity:0}}
@keyframes mt{to{transform:translate(var(--x),var(--y))}}
@keyframes mf{to{transform:none}}
@keyframes ro{to{transform:rotate(var(--r))}}
@keyframes dr{to{stroke-dashoffset:0}}
@keyframes gw{to{transform:none}}
@keyframes bn{45%{transform:translate(-92px,0)}55%{transform:translate(-92px,0)}100%{transform:none}}
@keyframes pu{50%{transform:scale(1.18)}}
.still *{animation-duration:.001s!important;animation-delay:0s!important}
"""
# labels on the diagrams: English key -> Farsi ("_" is the zero-width non-joiner). AI translation, not checked by a native speaker.
FA = {"claim": "ادعا", "test": "آزمایش", "measure": "اندازه_گیری", "result": "نتیجه", "data": "داده_ها", "paper": "مقاله", "experts": "متخصص_ها",
      "open science": "علم باز", "free": "رایگان", "plain words": "زبان ساده", "your count": "شمارش شما", "one big study": "یک تحقیق بزرگ",
      "hidden": "پنهان", "together": "با هم", "sooner": "زودتر", "time": "زمان", "tools": "ابزار", "text": "متن", "new": "تازه_وارد",
      "mentions": "نام بردن", "shared data": "دادهٔ مشترک", "found mistake": "اشتباهِ پیداشده", "a lesson": "درس",
      "the work": "خودِ کار", "changes": "تغییرها", "who and why": "چه کسی و چرا", "open source": "متن_باز", "Git": "گیت", "plain": "ساده", "full": "کامل",
      "read": "بخوانید", "ask": "بپرسید", "correct": "درست کنید", "propose": "پیشنهاد کنید", "early": "آغاز راه", "1 researcher + AI": "۱ محقق + هوش مصنوعی",
      "writing: by invitation": "نوشتن: با دعوت", "AI drafts are marked": "پیش_نویس_های هوش مصنوعی علامت دارند", "drafts are marked": "پیش_نویس_ها علامت دارند", "?": "؟",
      "AI draft, not checked by a person": FA_LABEL}
# the phrase that starts each part: scene -> key -> (English, Farsi, fallback share of the scene)
CUES = {
 1: {"pots": ("Three pots", "سه گلدان را صبح", .3), "eve": ("three in the evening", "سه گلدان را عصرها", .42), "month": ("measure them", "بعد از یک ماه", .5), "bel": ("You do not believe", "حرفی را فقط", .78), "check": ("You check it", "خودتان آن را", .9)},
 2: {"result": ("only the result", "فقط نتیجه", .15), "data": ("If the data", "اگر داده_ها", .3), "paper": ("If the paper", "اگر خواندن مقاله", .5), "exp": ("only for experts", "فقط برای متخصص_ها", .68), "trust": ("Then you can only", "آن_وقت فقط", .86)},
 3: {"open": ("open that building", "درِ آن ساختمان", .1), "see": ("see it", "ببینند", .38), "read": ("read it", "بخوانند", .44), "use": ("use it", "از آن استفاده", .5), "join": ("join in", "شریک شوند", .56), "five": ("five different", "پنج چیز", .72)},
 4: {"lib": ("public library", "کتابخانهٔ عمومی", .15), "free": ("you pay nothing", "پولی نمی_دهید", .32), "but": ("not enough", "کافی نیست", .45), "plain": ("free to read", "خواندنش رایگان", .72), "expl": ("explained so", "طوری توضیح", .82)},
 5: {"count": ("count the birds", "پرنده_های باغچهٔ", .18), "send": ("send in the numbers", "عددها را می_فرستند", .32), "many": ("Many small counts", "شمارش_های کوچکِ", .42), "ask": ("ask questions", "سؤال بپرسند", .8)},
 6: {"cooks": ("two cooks", "دو آشپز", .22), "hide": ("hides her recipe", "پنهان کند", .38), "share": ("If they share", "اگر موقع پختن", .58), "fast": ("gets better", "غذا بهتر", .85)},
 7: {"priv": ("private road", "جادهٔ خصوصی", .25), "road": ("We build roads", "جاده_هایی می_سازیم", .4), "open": ("open tools", "ابزار باز", .65), "any": ("things anyone", "چیزهایی که هر کسی", .8), "build": ("build on", "چیز تازه_ای", .9)},
 8: {"count": ("count how often", "بشماریم", .18), "not": ("does not show everything", "همه_چیز را نشان", .36), "i1": ("the data someone shared", "داده_هایش را", .5), "i2": ("the mistake someone found", "اشتباهی را پیدا", .6), "i3": ("the lesson that", "درسی به یک کلاس", .7)},
 9: {"work": ("The work itself", "خودِ کار را", .3), "change": ("Every change", "هر تغییری", .4), "who": ("who decided", "چه کسی چه تصمیمی", .5), "see": ("You see not only", "نه فقط غذا", .8)},
 10: {"name": ("The name means", "اسمش از دو", .12), "tool": ("already have a tool", "از قبل ابزاری", .28), "git": ("It is called Git", "اسم این ابزار", .42), "keep": ("OSOS keeps everything", "همه_چیز را آن_جا", .5),
      "wrong": ("Anyone can say", "هر کسی می_تواند", .68), "twice": ("explained twice", "دو بار توضیح", .84), "full": ("once in full", "یک بار کامل", .93)},
 11: {"read": ("Read, for free", "بخوانید، رایگان", .08), "ask": ("Ask a question", "سؤال بپرسید", .14), "corr": ("Say where", "بگویید کجا", .19), "prop": ("Propose a change", "تغییری پیشنهاد", .25), "video": ("words of this video", "همین ویدیو", .33),
      "note": ("One honest note", "یک نکته را", .5), "early": ("OSOS is early", "هنوز در آغاز", .56), "one": ("One researcher", "یک محقق", .62), "inv": ("by invitation", "فقط با دعوت", .74), "draft": ("AI draft until", "تا وقتی آدمی", .82)},
}
LANG = "en"
RTL = ' direction="rtl"'
Z = lambda s: s.replace("_", "‌")

def cues(sc, dur):
    """key -> seconds from the start of the scene"""
    n, text, ww = sc["n"], sc["narration"], None
    try: ww = json.load(open(os.path.join(os.path.dirname(sys.argv[3]), "words.json"), encoding="utf-8"))["scenes"][str(n)]["words"]
    except Exception: pass
    out, nw = {}, len(text.split())
    for k, (en, fa, frac) in CUES[n].items():
        i = text.find(Z(fa) if LANG == "fa" else en)
        if i < 0: print(f"visuals4_osos: scene {n}, cue '{k}': phrase not in the {LANG} script, using {frac:.0%} of the scene", file=sys.stderr)
        if i < 0 or not ww: out[k] = round(frac * dur, 2); continue
        j = min(len(ww) - 1, round(len(text[:i].split()) * (len(ww) - 1) / max(1, nw - 1)))
        out[k] = round(max(.2, ww[j]["s"] - .1), 2)
    return out

# ---- small SVG helpers (coordinates are inside the central square, 0 to 720 both ways)
def tx(x, y, s, size=24, fill=INK, w=700, op=1):
    s = str(s)
    if LANG == "fa": s = Z(FA.get(s, to_fa_digits(s) if s.isdigit() else s))
    tr = f"translate({x},{y})" + (" scale(-1,1)" if LANG == "fa" else "")
    return f'<text transform="{tr}" font-size="{size}" fill="{fill}" font-weight="{w}" text-anchor="middle" opacity="{op}"{RTL if LANG == "fa" else ""}>{html.escape(s)}</text>'
def A(t, s, cls="a", origin=None, **k):
    st = f"--t:{t:.2f}s;" + "".join(f"--{a}:{b};" for a, b in k.items()) + (f"transform-origin:{origin[0]}px {origin[1]}px;" if origin else "")
    return f'<g class="{cls}" style="{st}">{s}</g>'
def IN(t, s): return A(t, s)
def OUT(t, s): return A(t, s, "o")
def MOVE(t, s, x, y, d=1.2): return A(t, s, "mt", x=f"{x}px", y=f"{y}px", d=f"{d}s")          # from its place to an offset
def FROM(t, s, x, y, d=.8): return A(t, s, "mf", x=f"{x}px", y=f"{y}px", d=f"{d}s")           # from an offset to its place
def ROT(t, s, deg, ox, oy, d=.9): return A(t, s, "r", origin=(ox, oy), r=f"{deg}deg", d=f"{d}s")
def line(d, col=GREY, w=5, t=None, dur=1.0, dash="", cap="round", op=1):
    an = f' class="d" pathLength="1" style="--t:{t:.2f}s;--d:{dur:.2f}s"' if t is not None else ""
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="{"butt" if t is not None else cap}" opacity="{op}"' + (f' stroke-dasharray="{dash}"' if dash else "") + an + "/>"
def arrow(d, col=GREY, w=5, dash=""):
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" marker-end="url(#ah)"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>"
def at(x, y, s, k=1): return f'<g transform="translate({x},{y}) scale({k})">{s}</g>'
def person(x, y, col=GREY, k=1, hat=False):
    h = f'<rect x="-13" y="-82" width="26" height="18" rx="5" fill="#fff" stroke="{col}" stroke-width="3"/>' if hat else ""
    return at(x, y, f'<circle cy="-50" r="17" fill="{col}"/><path d="M-26,0q0,-30 26,-30q26,0 26,30z" fill="{col}"/>{h}', k)
def plant(x, y, h, t=None, s0=.4, d=2.5, k=1):
    leaf = lambda yy, sx: f'<ellipse cx="{sx * 9}" cy="{yy:.0f}" rx="10" ry="5" fill="{GREEN}" transform="rotate({-sx * 25} {sx * 9} {yy:.0f})"/>'
    pl = f'<path d="M0,0V{-h}" stroke="{GREEN}" stroke-width="4"/>' + "".join(leaf(-h * f, sx) for f, sx in ((.45, 1), (.7, -1), (.97, 1)))
    if t is not None: pl = f'<g class="g" style="--t:{t:.2f}s;--s:{s0};--d:{d}s">{pl}</g>'
    return at(x, y, pl + '<path d="M-17,0h34l-5,26h-24z" fill="#b0703c"/>', k)
def sun(x, y, k=1):
    rays = "".join(f'<path d="M0,-21V-29" stroke="{AMBER}" stroke-width="4" stroke-linecap="round" transform="rotate({a})"/>' for a in range(0, 360, 45))
    return at(x, y, f'<circle r="15" fill="{AMBER}"/>{rays}', k)
def moon(x, y, k=1): return at(x, y, f'<path d="M6,-19a19,19 0 1,0 13,28a15,15 0 0,1 -13,-28z" fill="{GREY}"/>', k)
def bubble(x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="#fff" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M{x + 30},{y + h - 2}l-12,24l32,-24" fill="#fff" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
def page(x, y, w, h, n=5, col=SOFT, lw=5):
    gap = (h - 24) / n
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#fff" stroke="{INK}" stroke-width="3"/>'
            + "".join(f'<path d="M{x + 10},{y + 14 + gap * i:.0f}H{x + w - (10 if i < n - 1 else w * .4)}" stroke="{col}" stroke-width="{lw}" stroke-linecap="round"/>' for i in range(n)))
def house(x, y, col=BLUE, k=1):
    return at(x, y, f'<path d="M-32,0V-32L0,-60L32,-32V0z" fill="#fff" stroke="{col}" stroke-width="4" stroke-linejoin="round"/><rect x="-8" y="-22" width="16" height="22" fill="{col}"/>', k)
def lock(x, y, k=1):
    return at(x, y, f'<path d="M-11,-2v-10a11,11 0 0,1 22,0v10" fill="none" stroke="{INK}" stroke-width="6"/><rect x="-19" y="-3" width="38" height="30" rx="5" fill="{INK}"/><circle cy="11" r="5" fill="#fff"/>', k)
def coin(x, y, r=15): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{AMBER}"/><circle cx="{x}" cy="{y}" r="{r * .6:.0f}" fill="none" stroke="#fff" stroke-width="2.5"/>'
def tag(x, y, k=1): return at(x, y, f'<path d="M-26,-15h34l15,15l-15,15h-34z" fill="#fff" stroke="{AMBER}" stroke-width="4" stroke-linejoin="round"/>' + coin(-8, 0, 9) + f'<circle cx="13" r="3" fill="{AMBER}"/>', k)
def scribble(x, y, w, col=SOFT, lw=4): return f'<path d="M{x},{y}q5,-11 10,0' + "t10,0" * (int(w / 10) - 1) + f'" fill="none" stroke="{col}" stroke-width="{lw}" stroke-linecap="round"/>'
def cylinder(x, y, col=BLUE, k=1): return at(x, y, f'<path d="M-18,-14v26a18,7 0 0,0 36,0v-26z" fill="{col}"/><ellipse cy="-14" rx="18" ry="7" fill="#8fb0e3" stroke="{col}" stroke-width="2"/>', k)
def book(x, y, col=GREEN, k=1): return at(x, y, f'<path d="M0,-14q-16,-10 -30,-2v30q14,-8 30,2q16,-10 30,-2v-30q-14,-8 -30,2z" fill="#fff" stroke="{col}" stroke-width="4" stroke-linejoin="round"/><path d="M0,-14v30" stroke="{col}" stroke-width="3"/>', k)
def magnifier(x, y, k=1): return at(x, y, f'<path d="M10,10L22,22" stroke="{RED}" stroke-width="6" stroke-linecap="round"/><circle r="14" fill="#fff" stroke="{RED}" stroke-width="4"/><path d="M-6,-6L6,6M6,-6L-6,6" stroke="{RED}" stroke-width="3.5" stroke-linecap="round"/>', k)
def bird(x, y, k=1): return at(x, y, '<ellipse rx="12" ry="8" fill="#4a5570"/><circle cx="10" cy="-8" r="6" fill="#4a5570"/><path d="M15,-9l9,2l-9,3z" fill="#c18a12"/><path d="M-10,-3l-13,-6l3,11z" fill="#4a5570"/>', k)
def dish(x, y, k=1): return at(x, y, f'<path d="M-22,0a22,17 0 0,0 44,0z" fill="{AMBER}"/><path d="M-26,0h52" stroke="{INK}" stroke-width="3" stroke-linecap="round"/><path d="M-7,-8q-4,-6 0,-12M7,-8q-4,-6 0,-12" fill="none" stroke="{SOFT}" stroke-width="3" stroke-linecap="round"/>', k)
def cross(x, y, r=10, col=RED, w=5): return f'<path d="M{x - r},{y - r}L{x + r},{y + r}M{x + r},{y - r}L{x - r},{y + r}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>'
def door(x, y, w, h, fill, stroke, sw=3): return f'<path d="M{x},{y}V{y - h + w / 2}a{w / 2},{w / 2} 0 0,1 {w},0V{y}z" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def strip(cur):
    """signalling: five small doors at the top, the current one open (white, green); earlier ones pale"""
    s = ""
    for i in range(1, 6):
        x, on, done = 243 + (i - 1) * 50, i == cur, i < cur
        s += door(x, 78, 34, 52, "#fff" if on else (LIGHT if done else BLUE), GREEN if on else BLUE, 4 if on else 2) + tx(x + 17, 70, i, 19, GREEN if on else ("#8a94a8" if done else "#fff"))
    return IN(.1, s)

# ---- the building of scenes 2 and 3: the chain of scene 1 (claim, test, measure) sits inside it
def building():
    return (f'<path d="M40,215L270,110L500,215z" fill="#cfd8ea" stroke="{BLUE}" stroke-width="4" stroke-linejoin="round"/>'
            f'<rect x="60" y="215" width="420" height="390" fill="#eef2f9" stroke="{BLUE}" stroke-width="4"/>'
            f'<rect x="472" y="262" width="16" height="58" fill="#fff" stroke="{BLUE}" stroke-width="2"/>')
def chain():
    return (bubble(88, 262, 84, 50) + tx(130, 299, "?", 28) + arrow("M186,290h24") + plant(244, 300, 36, k=.75) + plant(274, 300, 22, k=.75) + plant(304, 300, 36, k=.75)
            + arrow("M330,290h24") + f'<rect x="374" y="250" width="18" height="78" fill="#f4e3b5" stroke="{AMBER}" stroke-width="2"/>'
            + "".join(f'<path d="M374,{y}h8" stroke="{AMBER}" stroke-width="2"/>' for y in range(260, 328, 10)) + arrow("M406,290h24"))
VEIL = '<rect x="66" y="236" width="400" height="112" fill="#eef2f9" opacity=".9"/>' + "".join(f'<path d="M{x},348l40,-112" stroke="#cfd8ea" stroke-width="6"/>' for x in range(70, 420, 34))
def card(x, y): return f'<rect x="{x - 32}" y="{y - 24}" width="64" height="48" rx="6" fill="#fff" stroke="{INK}" stroke-width="3"/>' + tx(x, y + 11, "✓", 30, GREEN)
def barrier(i):
    x = (75, 207, 339)[i]; c = x + 62
    pic = (cylinder(c - 6, 452) + lock(c + 16, 462, .8), page(c - 28, 418, 50, 66, 4) + tag(c + 14, 480, .8),
           f'<rect x="{c - 34}" y="416" width="68" height="74" fill="#fff" stroke="{INK}" stroke-width="3"/>' + "".join(f'<path d="M{c - 28},{y}h56" stroke="{GREY}" stroke-width="2.5"/>' for y in range(424, 488, 6)))[i]
    return f'<rect x="{x}" y="396" width="124" height="160" rx="8" fill="#fff" stroke="{INK}" stroke-width="3"/>' + pic + tx(c, 538, ("data", "paper", "experts")[i], 27, INK)

def stage(n, t, D):
    if n == 1:   # a process: claim -> test (two rows of pots) -> measure -> back to the claim
        o = IN(.3, person(78, 195) + bubble(130, 48, 310, 132) + plant(200, 132, 44) + sun(262, 104) + tx(285, 220, "claim", 30, GREY))
        o += OUT(t["check"], IN(.3, tx(385, 132, "?", 50, INK))) + IN(t["check"] + .4, tx(385, 132, "✓", 54, GREEN))
        g = t["month"] + .4
        o += IN(t["pots"], sun(110, 335, 1.2) + "".join(plant(x, 385, 104, g, .3, 3) for x in (240, 350, 460)))
        o += IN(t["eve"], moon(110, 530, 1.2) + "".join(plant(x, 580, 62, g, .5, 3) for x in (240, 350, 460)))
        o += IN(t["pots"], tx(110, 444, "test", 30, GREY))
        o += IN(t["month"], f'<rect x="556" y="262" width="30" height="346" fill="#f4e3b5" stroke="{AMBER}" stroke-width="3"/>'
                + "".join(f'<path d="M556,{y}h{14 if (y - 276) % 44 == 0 else 8}" stroke="{AMBER}" stroke-width="2.5"/>' for y in range(276, 606, 11)) + tx(580, 246, "measure", 30, GREY))
        o += IN(g + 3, line("M222,281H556", GREEN, 3, dash="8 7") + line("M222,518H556", GREEN, 3, dash="8 7")
                + f'<path d="M606,287V512" stroke="{BLUE}" stroke-width="5" marker-end="url(#ah)" marker-start="url(#ah)" fill="none"/>')
        o += IN(t["bel"], arrow("M622,400C700,400 700,114 456,114", BLUE, 5))
        return o
    if n == 2:   # the same chain inside a building: only the result comes out; three barriers; your question bounces back
        o = IN(.3, building() + chain() + person(626, 470) )
        o += IN(max(.9, t["result"] - 1.2), VEIL)
        o += IN(t["result"], MOVE(t["result"] + .3, card(446, 290), 166, 0, 1.4)) + IN(t["result"] + 1.6, tx(612, 246, "result", 30, GREY))
        for i, k in enumerate(("data", "paper", "exp")): o += IN(t[k], FROM(t[k], barrier(i), 0, -46, .7))
        o += IN(t["trust"], A(t["trust"] + .4, tx(590, 392, "?", 46, RED), "bn"))
        return o
    if n == 3:   # the barriers lift, the chain becomes visible from outside, then five doors
        o = building() + chain() + person(626, 470) + OUT(t["open"] + .3, VEIL)
        for i, k in enumerate(("see", "read", "use")): o += OUT(t[k] + .2, MOVE(t[k], barrier(i), 0, -70, .8))
        o += IN(t["see"], line("M604,412L470,318", GREEN, 4, dash="3 9"))
        o += IN(t["join"], person(566, 590, GREEN, .8) + person(676, 590, GREEN, .8) + arrow("M560,500H500", GREEN, 5))
        for i in range(5): o += IN(t["five"] + .25 * i, door(86 + i * 78, 603, 58, 96, BLUE, INK) + tx(115 + i * 78, 586, i + 1, 28, "#fff"))
        return o + IN(.3, tx(270, 84, "open science", 36, BLUE))
    if n == 4:   # two gates between you and the book: free lifts the first, plain words the second; access alone stops halfway
        o = strip(1) + IN(.3, line("M30,566H690", LIGHT, 5) + book(630, 536, BLUE, 1.25))
        o += IN(.3, MOVE(t["free"] + .5, MOVE(t["expl"] + .5, person(80, 560), 190, 0, 1.1), 255, 0, 1.4))
        gate = lambda x: f'<rect x="{x - 5}" y="468" width="10" height="98" fill="{INK}"/>'
        arm = lambda x: f'<rect x="{x}" y="498" width="96" height="12" rx="3" fill="{RED}"/>'
        o += IN(t["lib"], gate(225) + ROT(t["free"], arm(225), -78, 225, 504) + gate(425) + ROT(t["expl"], arm(425), -78, 425, 504))
        o += OUT(t["free"], IN(t["lib"], coin(273, 444, 17))) + IN(t["free"] + .4, tx(250, 608, "free", 30, GREEN))
        o += OUT(t["expl"], IN(t["lib"], scribble(440, 448, 70, GREY, 5))) + IN(t["expl"] + .4, tx(455, 608, "plain words", 30, GREEN))
        pg = f'<rect x="250" y="112" width="220" height="270" rx="8" fill="#fff" stroke="{INK}" stroke-width="4"/>'
        o += IN(t["but"], line("M604,512L470,382M604,512L250,382", SOFT, 2) + pg)
        o += OUT(t["expl"], IN(t["but"] + .2, "".join(scribble(270, 150 + i * 32, 180 if i < 6 else 100) for i in range(7))))
        o += IN(t["expl"] + .5, plant(300, 190, 40) + sun(352, 152) + "".join(line(f"M272,{y}H{448 if y < 340 else 380}", INK, 6) for y in (250, 280, 310, 340)))
        o += IN(t["expl"] + 1.7, arrow("M466,386C505,400 522,440 524,484", GREEN, 5))
        return o
    if n == 5:   # many small counts flow into one study; one question flows back
        o = strip(2)
        H = [(100, 200), (620, 200), (70, 390), (650, 390), (130, 600), (590, 600)]; N = [3, 7, 2, 5, 4, 6]
        o += IN(.3, f'<rect x="280" y="300" width="160" height="130" rx="6" fill="#fff" stroke="{BLUE}" stroke-width="4"/>' + person(360, 290, BLUE, .8))
        for i, (x, y) in enumerate(H):
            left = x < 360
            o += IN(t["count"] + .3 * i, house(x, y) + bird(x + 6, y - 68))
            o += IN(t["send"] + .2 * i, tx(x + (-50 if left else 50), y - 12, N[i], 34, BLUE))
            o += line(f"M{x + (40 if left else -40)},{y - 26}L{278 if left else 442},{335 + (i // 2) * 30}", BLUE, 3, t["send"] + .4 + .2 * i, 1.0, op=.6)
        for i, h in enumerate((30, 56, 44, 84, 66)):
            o += f'<rect class="g" style="--t:{t["many"] + .25 * i:.2f}s;--s:0;--d:1.2s" x="{296 + i * 27}" y="{422 - h}" width="19" height="{h}" fill="{BLUE}"/>'
        o += IN(t["send"], tx(88, 432, "your count", 28, GREY)) + IN(t["many"] + .6, tx(360, 470, "one big study", 30, BLUE))
        o += IN(t["ask"] - .2, MOVE(t["ask"] + .3, tx(168, 530, "?", 44, AMBER), 150, -262, 1.8)) + IN(t["ask"] + .2, arrow("M190,500L312,278", AMBER, 3, "3 9"))
        return o
    if n == 6:   # two timelines, the same speed: hidden = the same mistake twice; shared = one short mistake, done sooner
        V = 130.0   # pixels per second: a longer line is a later finish
        def run(t0, y, segs, col=BLUE):
            s, u = "", t0
            for x1, x2, c in segs:
                d = (x2 - x1) / V; s += line(f"M{x1},{y}H{x2}", c, 9, u, d); u += d
            return s, u
        o = strip(3)
        top = person(90, 208, GREY, .7, True) + person(90, 312, GREY, .7, True) + tx(96, 130, "hidden", 30, RED)
        o += IN(.3, top.replace(tx(96, 130, "hidden", 30, RED), "")) + IN(t["cooks"], tx(96, 130, "hidden", 30, RED)) + IN(t["hide"], f'<rect x="36" y="232" width="648" height="14" rx="3" fill="{INK}"/>')
        for y in (186, 290):
            s, u = run(t["hide"] + .3, y, [(140, 300, BLUE), (300, 440, RED), (440, 590, BLUE)])
            o += s + IN(t["hide"] + .3 + 160 / V, cross(300, y, 11)) + IN(u, dish(620, y + 4))
        o += IN(t["share"], person(90, 470, GREY, .7, True) + person(90, 574, GREY, .7, True) + tx(104, 394, "together", 30, GREEN))
        ts = t["share"] + .3
        s1, u1 = run(ts, 448, [(140, 300, BLUE), (300, 350, RED), (350, 450, BLUE)]); s2, _ = run(ts, 552, [(140, 450, BLUE)])
        o += s1 + s2 + IN(ts + 160 / V, cross(300, 448, 11)) + IN(ts + 160 / V + .2, arrow("M322,540V466", GREEN, 5)) + IN(u1, dish(480, 452) + dish(480, 556))
        o += IN(max(t["fast"], u1), line("M590,160V612M450,420V612", GREY, 2, dash="6 6")
                + f'<path d="M462,612H578" stroke="{GREEN}" stroke-width="5" marker-end="url(#ah)" marker-start="url(#ah)" fill="none"/>' + tx(520, 598, "sooner", 28, GREEN))
        o += IN(.3, arrow("M140,648H660", SOFT, 3) + tx(400, 680, "time", 24, GREY, 400))
        return o
    if n == 7:   # private dead-end paths, then one shared road: parcels travel, a newcomer connects in one step
        o = strip(4); X = (140, 360, 580)
        o += IN(.3, "".join(house(x, 240, c, 1.15) for x, c in zip(X, (BLUE, GREEN, AMBER))))
        o += IN(t["priv"], "".join(line(f"M{x},246V306", GREY, 12, cap="butt") for x in X)) + OUT(t["road"] + 1.0, IN(t["priv"] + .3, "".join(line(f"M{x - 16},308h32", RED, 7) for x in X)))
        o += line("M40,404H680", GREY, 34, t["road"], 1.2) + IN(t["road"] + 1.2, line("M50,404H675", "#fff", 3, dash="16 14", cap="butt"))
        o += "".join(line(f"M{x},304V388", GREY, 12, t["road"] + 1.0, .5) for x in X)
        def parcel(x, lab): return f'<rect x="{x - 52}" y="381" width="104" height="46" rx="8" fill="#fff" stroke="{BLUE}" stroke-width="3"/>' + tx(x, 414, lab, 27, BLUE)
        o += IN(t["open"], MOVE(t["open"] + .2, parcel(140, "data"), 220, 0, 1.6)) + IN(t["open"] + .5, MOVE(t["open"] + .7, parcel(360, "tools"), 220, 0, 1.6))
        o += IN(t["open"] + 2.2, MOVE(t["open"] + 2.4, parcel(580, "text"), -440, 0, 2.2))
        o += IN(t["any"], house(360, 612, INK, 1.15) + tx(470, 596, "new", 30, INK)) + line("M360,540V422", GREY, 12, t["any"] + .5, .6) + IN(t["build"], A(t["build"], house(360, 612, GREEN, 1.15), "pu"))
        return o
    if n == 8:   # scales: one counter on one pan; three kinds of work gain weight one by one and the scales move
        o = strip(5) + IN(.3, line("M360,232V604", INK, 9, cap="butt") + f'<rect x="296" y="600" width="128" height="14" rx="4" fill="{INK}"/>')
        T = (t["i1"], t["i2"], t["i3"]); P = ((452, 128), (566, 112), (664, 168))
        ic = (lambda x, y: cylinder(x, y), lambda x, y: magnifier(x - 3, y - 3), lambda x, y: book(x, y, GREEN, .62))
        beam = (line("M150,232H570", INK, 9) + f'<circle cx="360" cy="232" r="11" fill="{INK}"/>' + line("M150,232L98,330M150,232L202,330M570,232L516,330M570,232L624,330", GREY, 2.5)
                + line("M84,332H216M502,332H638", INK, 7) + f'<rect x="102" y="270" width="96" height="58" rx="6" fill="#fff" stroke="{BLUE}" stroke-width="4"/>')
        for i, v in enumerate((12, 13, 14)):
            num = IN(t["count"] + 1.3 * i, tx(150, 311, v, 32, BLUE)); beam += OUT(t["count"] + 1.3 * (i + 1) - .3, num) if i < 2 else num
        for i in range(3): beam += IN(T[i] + .3, ic[i]((528, 570, 613)[i], (310, 310, 314)[i]))
        g = beam
        for i in (2, 1, 0): g = ROT(T[i] + .5, g, 6, 360, 232, 1.0)
        o += IN(.3, f'<g transform="rotate(-9 360 232)">{g}</g>') + IN(t["count"], tx(150, 456, "mentions", 28, BLUE))
        for i in range(3):
            o += OUT(T[i], IN(t["not"] + .3 * i, f'<circle cx="{P[i][0]}" cy="{P[i][1]}" r="32" fill="#fff" fill-opacity=".6" stroke="{SOFT}" stroke-width="3" stroke-dasharray="5 6"/>' + ic[i](*P[i])))
            o += IN(T[i] + .3, tx(566, 456 + 40 * i, ("shared data", "found mistake", "a lesson")[i], 28, (BLUE, RED, GREEN)[i]))
        return o
    if n == 9:   # three layers of one recipe card: the work, every change, who decided and why; a timeline moves between versions
        cardr = lambda dx, dy: f'<rect x="{240 + dx}" y="{72 + dy}" width="240" height="330" rx="8" fill="#fff" stroke="{INK}" stroke-width="4"/>'
        o = IN(t["change"], FROM(t["change"], cardr(76, 46), -76, -46, .9)) + IN(t["change"], FROM(t["change"], cardr(38, 23), -38, -23, .9))
        o += IN(t["work"], cardr(0, 0) + dish(360, 124, 1.2) + "".join(line(f"M264,{y}H{456 if y != 340 else 390}", SOFT, 6) for y in (166, 196, 226, 286, 316, 346)))
        o += IN(t["work"], tx(112, 152, "the work", 28, INK) + line("M182,143H236", SOFT, 3))
        o += line("M258,226H462", RED, 4, t["change"] + .6, .6) + IN(t["change"] + 1.2, line("M264,256H430", GREEN, 6))
        o += IN(t["change"], tx(112, 250, "changes", 28, RED) + line("M182,241H236", SOFT, 3))
        for i, y in enumerate((178, 290)):
            o += IN(t["who"] + .5 * i, f'<circle cx="596" cy="{y}" r="13" fill="{GREY}"/><rect x="616" y="{y - 24}" width="84" height="48" rx="10" fill="#fff" stroke="{GREY}" stroke-width="3"/>'
                    + line(f"M628,{y - 8}h60M628,{y + 8}h38", SOFT, 4) + line(f"M{(558, 520)[i]},{y}H580", SOFT, 3))
        o += IN(t["who"], tx(616, 104, "who and why", 28, AMBER))
        o += IN(t["work"], line("M150,560H570", SOFT, 5)) + IN(t["work"], page(498, 468, 44, 58, 3) + f'<circle cx="520" cy="560" r="12" fill="{BLUE}"/>')
        o += "".join(IN(t["change"] + .3 * i, page(x - 22, 468, 44, 58, 3) + f'<circle cx="{x}" cy="560" r="10" fill="#8fb0e3"/>') for i, x in enumerate((360, 200)))
        o += IN(t["see"], MOVE(t["see"] + .3, f'<circle cx="200" cy="560" r="20" fill="none" stroke="{AMBER}" stroke-width="5"/>', 320, 0, 2.6))
        return o
    if n == 10:  # two streams meet in one page: a history rail, a second person's correction becomes a new version, a plain/full switch
        o = IN(.3, f'<rect x="220" y="250" width="280" height="392" rx="8" fill="#fff" stroke="{INK}" stroke-width="4"/><path d="M222,298H498" stroke="{LIGHT}" stroke-width="3"/>'
               + f'<text x="360" y="284" font-size="26" font-weight="700" fill="{BLUE}" text-anchor="middle"' + (' transform="translate(720,0) scale(-1,1)"' if LANG == "fa" else "") + '>OSOS</text>'
               + "".join(line(f"M246,{y}H{474 if y < 470 else 400}", SOFT, 9) for y in (366, 400, 434, 468) if y != 434))
        o += OUT(t["wrong"] + 1.4, IN(.3, line("M246,434H474", SOFT, 9)))
        o += IN(t["name"], tx(142, 76, "open source", 28, INK) + tx(578, 76, "open science", 28, INK)
                + at(519, 70, building() + "".join(door(86 + i * 78, 603, 58, 96, BLUE, INK) for i in range(5)), .23))
        o += line("M50,128H230", BLUE, 4, t["tool"], .9) + "".join(IN(t["tool"] + .25 * i, f'<circle cx="{50 + 60 * i}" cy="128" r="10" fill="{BLUE}"/><circle cx="{50 + 60 * i}" cy="104" r="6" fill="{GREY}"/>') for i in range(4))
        o += IN(t["git"], tx(140, 182, "Git", 32, BLUE))
        o += IN(t["keep"], arrow("M236,140C300,140 322,190 330,238", BLUE, 5) + arrow("M512,186C450,190 402,206 392,238", BLUE, 5))
        o += line("M170,318V628", GREY, 4, t["keep"] + .3, 1.2)
        o += "".join(IN(t["keep"] + .5 + .5 * i, f'<circle cx="170" cy="{y}" r="10" fill="{BLUE}"/>' + line(f"M182,{y}H218", SOFT, 3)) for i, y in enumerate((330, 410, 490)))
        o += IN(t["wrong"], person(640, 500, AMBER, .8) + bubble(540, 340, 156, 72) + cross(572, 376, 9, RED, 4) + arrow("M592,376h28", GREY, 4) + line("M640,376h40", GREEN, 7))
        o += line("M240,434H480", RED, 4, t["wrong"] + .8, .5) + IN(t["wrong"] + 1.7, line("M246,434H474", GREEN, 9))
        o += IN(t["wrong"] + 2.0, f'<circle cx="170" cy="570" r="11" fill="{GREEN}"/>' + line("M182,570H218", SOFT, 3))
        o += IN(t["twice"], f'<rect x="262" y="304" width="196" height="42" rx="21" fill="{LIGHT}"/>'
                + MOVE(t["full"], f'<rect x="266" y="308" width="94" height="34" rx="17" fill="#fff" stroke="{BLUE}" stroke-width="3"/>', 94, 0, .6) + tx(313, 333, "plain", 27, INK) + tx(407, 333, "full", 27, INK))
        o += "".join(IN(t["full"] + .5 + .08 * i, line(f"M246,{y}H{474 if i % 4 != 3 else 380}", SOFT, 4)) for i, y in enumerate(range(500, 626, 14)))
        return o
    if n == 11:  # a loop, not a list: read -> ask -> correct -> propose -> a new version to read; then the honest note
        cx, cy, R = 360, 292, 150
        P = lambda a: (cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a)))
        def arc(a1): (x1, y1), (x2, y2) = P(a1 + 19), P(a1 + 90 - 21); return arrow(f"M{x1:.0f},{y1:.0f}A{R},{R} 0 0,1 {x2:.0f},{y2:.0f}", GREY, 5)
        node = lambda x, y, col: f'<circle cx="{x}" cy="{y}" r="42" fill="#fff" stroke="{col}" stroke-width="4"/>'
        o = IN(.3, person(360, 326, GREY, 1.0))
        o += IN(t["read"], node(360, 142, BLUE) + page(340, 115, 40, 54, 4, BLUE, 4) + tx(360, 84, "read", 28, BLUE))
        o += IN(t["ask"], arc(-90) + node(510, 292, AMBER) + tx(510, 309, "?", 48, AMBER) + tx(628, 302, "ask", 28, AMBER))
        o += IN(t["corr"], arc(0) + node(360, 442, RED) + tx(360, 459, "✎", 46, RED) + tx(360, 522, "correct", 28, RED))
        o += IN(t["prop"], arc(90) + node(210, 292, GREEN) + tx(210, 310, "+", 54, GREEN) + tx(84, 302, "propose", 28, GREEN)) + IN(t["prop"] + .8, arc(180))
        o += IN(t["video"], A(t["video"] + .3, f'<circle cx="402" cy="108" r="17" fill="{RED}"/>' + tx(403, 115, "▶", 18, "#fff"), "pu"))
        o += IN(t["note"], f'<rect x="40" y="556" width="640" height="112" rx="8" fill="#fff3d6"/><rect x="40" y="556" width="9" height="112" fill="{AMBER}"/>')
        for k, x, y, lab in (("early", 150, 604, "early"), ("one", 480, 604, "1 researcher + AI"), ("draft", 360, 650, "AI drafts are marked")):
            o += IN(t[k], tx(x, y, lab, 30, INK, 600))
        return o
    return ""

def scene_html(sc, dur, animated, total=11):
    global LANG
    LANG = sc.get("lang", "en"); fa = LANG == "fa"
    t = cues(sc, dur)
    defs = '<defs><marker id="ah" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4.5" markerHeight="4.5" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="context-stroke"/></marker></defs>'
    sq = f'<g transform="{"translate(1000,0) scale(-1,1)" if fa else "translate(280,0)"}">{stage(sc["n"], t, dur)}</g>'
    foot = (f'<text x="640" y="708" font-size="18" fill="#5d667c" text-anchor="middle"{RTL if fa else ""}>'
            + html.escape(FA["AI draft, not checked by a person"] if fa else "AI draft, not checked by a person") + '</text>')
    return (f'<!doctype html><html lang="{LANG}"><head><meta charset="utf-8"><style>{(_font(400, "Vazirmatn-Regular.woff2") + _font(700, "Vazirmatn-Bold.woff2")) if fa else ""}{CSS}</style></head>'
            f'<body class="{"fa " if fa else ""}{"" if animated else "still"}"><svg width="1280" height="720" viewBox="0 0 1280 720">{defs}{sq}{foot}</svg></body></html>')
