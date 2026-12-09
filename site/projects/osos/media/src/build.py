#!/usr/bin/env python3
"""Generates the OSOS media SVGs (diagrams, share cards) and the video frame SVGs.
Usage: python src/build.py svg      -> diagrams + cards (*.svg)
       python src/build.py frames   -> src/frames/*.svg (needs the diagram/card PNGs)
All content comes from osos-project-0.md. Farsi pages are mirrored (right-to-left)."""
import sys, base64, html, os

INK = "#1B1F24"; MUTED = "#5B6470"; LINE = "#BFC5CE"; GRAY = "#EEF0F3"
BG = "#FAFAF8"; ACC = "#0F766E"; ACC_T = "#E1F0EE"; WHITE = "#FFFFFF"
FD = "ABCDEFGHIJ"
def pn(n, fa): return str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")) if fa else str(n)

class Svg:
    def __init__(s, W, H, lang, bg=BG):
        s.W, s.H, s.lang, s.fa, s.o, s.bg = W, H, lang, lang == "fa", [], bg
    def X(s, x): return s.W - x if s.fa else x
    def rect(s, x, y, w, h, fill="none", stroke=None, rx=0, sw=2, dash=None):
        x0 = s.W - x - w if s.fa else x
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        da = f' stroke-dasharray="{dash}"' if dash else ""
        s.o.append(f'<rect x="{x0}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{st}{da}/>')
    def circle(s, cx, cy, r, fill, stroke=None, sw=2):
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        s.o.append(f'<circle cx="{s.X(cx)}" cy="{cy}" r="{r}" fill="{fill}"{st}/>')
    def path(s, pts, color=INK, sw=2.5, dash=None, arrow=True):
        d = " ".join(("M" if i == 0 else "L") + f"{s.X(x)},{y}" for i, (x, y) in enumerate(pts))
        da = f' stroke-dasharray="{dash}"' if dash else ""
        mk = f' marker-end="url(#a{color[1:]})"' if arrow else ""
        s.o.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linejoin="round"{da}{mk}/>')
    def text(s, x, y, lines, size, weight=400, fill=INK, anchor="middle", lh=None, font=None):
        if isinstance(lines, str): lines = [lines]
        lh = lh or round(size * 1.3)
        fam = font or ("Vazirmatn" if s.fa else "Inter")
        d = ' direction="rtl"' if s.fa else ""
        for i, ln in enumerate(lines):
            s.o.append(f'<text x="{s.X(x)}" y="{y + i * lh}" font-family="{fam}" font-size="{size}" '
                       f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{d}>{html.escape(ln)}</text>')
    def raw(s, t): s.o.append(t)
    def render(s):
        mk = "".join(f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in (INK, ACC, MUTED))
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{s.W}" height="{s.H}" '
                f'viewBox="0 0 {s.W} {s.H}" lang="{s.lang}"><defs>{mk}</defs><rect width="{s.W}" height="{s.H}" fill="{s.bg}"/>')
        return head + "\n".join(s.o) + "</svg>\n"

def head(s, title, sub, size=38):
    s.text(40, 62, title, size, 700, INK, "start")
    s.rect(40, 80, 70, 5, ACC)
    s.text(40, 118, sub, 19, 400, MUTED, "start")

# ---------------------------------------------------------------- LAYERS
LAYERS = {
 "en": dict(title="The six layers of an idea",
   sub="Each layer links to the next, so anyone can go as deep as they want.",
   rows=[("One-liner", ["The claim in a sentence"]),
         ("Explainer", ["Plain language with visuals.", "This is the education site."]),
         ("Full paper", ["Written in the workspace editor,", "exported to the journal's LaTeX template"]),
         ("Method and experiments", ["Interactive results, parameter choices,", "sensitivity checks, reproducible runs"]),
         ("Data and code", ["Open where possible; for private data,", "outsiders send code that runs on it"]),
         ("Process log", ["Every suggestion, comment, problem, fix", "and decision, with who made it and when"])],
   pub=["The public", "mostly reads", "layers 1 and 2"], res=["Researchers work", "mainly in", "layers 3 to 6"], deeper="Deeper"),
 "fa": dict(title="شش لایه یک ایده",
   sub="هر لایه به لایه بعدی پیوند دارد؛ هر کس تا هر عمقی که بخواهد می‌تواند پیش برود.",
   rows=[("یک‌جمله", ["ادعا در یک جمله"]),
         ("توضیح‌نامه", ["زبان ساده با تصویر.", "این همان سایت آموزشی است."]),
         ("مقاله کامل", ["نوشته‌شده در ویرایشگر فضای کار،", "با خروجی به قالب LaTeX مجله"]),
         ("روش و آزمایش‌ها", ["نتایج تعاملی، انتخاب پارامترها،", "بررسی حساسیت و اجراهای بازتولیدپذیر"]),
         ("داده و کد", ["تا جای ممکن باز؛ برای داده خصوصی،", "افراد بیرونی کدی می‌فرستند که روی آن اجرا شود"]),
         ("گزارش فرایند", ["هر پیشنهاد، نظر، مشکل، اصلاح", "و تصمیم، با نام سازنده و زمان"])],
   pub=["عموم بیشتر", "لایه‌های ۱ و ۲", "را می‌خوانند"], res=["پژوهشگران بیشتر", "در لایه‌های", "۳ تا ۶ کار می‌کنند"], deeper="عمیق‌تر"),
}
def layers(lang):
    T = LAYERS[lang]; fa = lang == "fa"; s = Svg(1200, 700, lang)
    head(s, T["title"], T["sub"])
    for i, (t, d) in enumerate(T["rows"]):
        y = 140 + i * 88; top = i < 2
        s.rect(40, y, 840, 78, ACC_T if top else GRAY, ACC if top else LINE, 10, 2)
        s.circle(79, y + 39, 24, ACC if top else INK)
        s.text(79, y + 47, pn(i + 1, fa), 22, 700, WHITE)
        s.text(120, y + 47, t, 22, 700, INK, "start")
        if len(d) == 1: s.text(420, y + 46, d, 17, 400, MUTED, "start")
        else: s.text(420, y + 34, d, 17, 400, MUTED, "start", lh=22)
    s.path([(898, 140), (912, 140), (912, 306), (898, 306)], ACC, 3, arrow=False)
    s.path([(898, 316), (912, 316), (912, 658), (898, 658)], INK, 3, arrow=False)
    s.text(1030, 215, T["pub"], 19, 700, ACC, lh=26)
    s.text(1030, 462, T["res"], 19, 700, INK, lh=26)
    s.path([(1145, 150), (1145, 640)], MUTED, 2.5)
    s.text(1145, 676, T["deeper"], 16, 600, MUTED)
    return s.render()

# ---------------------------------------------------------------- HOW IT WORKS
HOW = {
 "en": dict(title="How OSOS works", sub="Editor, then public record, then public site. Experiments and archive plug into the record.",
   people=(["Authors, co-authors,", "reviewers"], ["Account needed,", "never GitHub"]),
   editor=(["Workspace editor", "(Fidus Writer)"], ["Co-writing, comments,", "suggestions", "Sign in: email or ORCID"]),
   git=(["Public record", "(Git repository)"], ["Every version, comment", "and decision"]),
   site=(["Public education site"], ["Built with MyST or Quarto", "Explainer, paper,", "experiments, log"]),
   learn=(["Public learners"], ["No account needed", "to read"]),
   exp=(["Experiment runs"], ["Notebooks rerun", "automatically (CI)", "Code-to-data for", "private datasets"]),
   zen=(["Zenodo archive"], ["A DOI for each", "released version"]),
   l1=["write,", "comment,", "suggest"], l2=["export on", "publish"], l3=["rebuild", "site"], l4=["read, ask", "questions"], l5=["results"], l6=["release"],
   banner="Readers need no account"),
 "fa": dict(title="OSOS چگونه کار می‌کند", sub="ویرایشگر، سپس سابقه عمومی، سپس سایت عمومی. آزمایش‌ها و آرشیو به سابقه متصل‌اند.",
   people=(["نویسنده‌ها، هم‌نویسنده‌ها", "و داوران"], ["حساب کاربری لازم است،", "نه گیت‌هاب"]),
   editor=(["ویرایشگر فضای کار", "(Fidus Writer)"], ["نگارش همزمان، نظرها،", "پیشنهادها", "ورود با ایمیل یا ORCID"]),
   git=(["سابقه عمومی", "(مخزن Git)"], ["هر نسخه، نظر", "و تصمیم"]),
   site=(["سایت آموزشی عمومی"], ["ساخته‌شده با MyST یا Quarto", "توضیح‌نامه، مقاله،", "آزمایش‌ها، گزارش"]),
   learn=(["یادگیرندگان عمومی"], ["برای خواندن", "حساب لازم نیست"]),
   exp=(["اجرای آزمایش‌ها"], ["نوت‌بوک‌ها خودکار", "دوباره اجرا می‌شوند (CI)", "کد-به-داده برای", "داده‌های خصوصی"]),
   zen=(["آرشیو Zenodo"], ["یک DOI برای هر", "نسخه منتشرشده"]),
   l1=["نوشتن، نظر،", "پیشنهاد"], l2=["خروجی", "هنگام", "انتشار"], l3=["بازسازی", "سایت"], l4=["خواندن،", "پرسیدن"], l5=["نتایج"], l6=["انتشار"],
   banner="برای خواندن سایت عمومی حساب کاربری لازم نیست"),
}
def how(lang):
    T = HOW[lang]; s = Svg(1200, 740, lang)
    head(s, T["title"], T["sub"])
    w, h = 225, 135; xs = [30, 335, 640, 945]; ys = [150, 330, 520]
    def box(col, row, key, kind="n"):
        x, y = xs[col], ys[row]; t, d = T[key]
        fill, stroke, tc, dc = {"n": (GRAY, LINE, INK, MUTED), "a": (ACC, ACC, WHITE, "#D6ECE9"), "p": (WHITE, INK, INK, MUTED)}[kind]
        s.rect(x, y, w, h, fill, stroke, 12, 2)
        cx = x + w / 2; ty = y + 30
        s.text(cx, ty, t, 18, 700, tc, lh=23)
        dy = ty + 23 * len(t) + 4
        s.text(cx, dy, d, 15, 400, dc, lh=19)
    box(0, 1, "people", "p"); box(1, 1, "editor"); box(2, 1, "git", "a"); box(3, 1, "site")
    box(2, 0, "zen"); box(2, 2, "exp"); box(3, 2, "learn", "p")
    ym = ys[1] + h / 2
    for c, key in ((0, "l1"), (1, "l2"), (2, "l3")):
        x1 = xs[c] + w + 6; x2 = xs[c + 1] - 6
        s.path([(x1, ym), (x2, ym)], INK, 2.5)
        n = len(T[key]); s.text((x1 + x2) / 2, ym - 12 - (n - 1) * 17, T[key], 15, 600, MUTED, lh=17)
    gx = xs[2] + w / 2
    s.path([(gx, ys[1] - 6), (gx, ys[0] + h + 6)], INK, 2.5); s.text(gx + 14, 308, T["l6"], 15, 600, MUTED, "start")
    s.path([(gx, ys[2] - 6), (gx, ys[1] + h + 6)], INK, 2.5); s.text(gx + 14, 489, T["l5"], 15, 600, MUTED, "start")
    sx = xs[3] + w / 2
    s.path([(sx, ys[1] + h + 6), (sx, ys[2] - 6)], INK, 2.5); s.text(sx + 14, 485, T["l4"], 15, 600, MUTED, "start", lh=17)
    s.rect(300, 686, 600, 44, WHITE, ACC, 22, 2.5)
    s.text(600, 716, T["banner"], 20, 700, ACC)
    return s.render()

# ---------------------------------------------------------------- DECISION CYCLE
DEC = {
 "en": dict(title="The decision cycle", sub="Long-term vision: every decision follows this cycle, adapted from vTaiwan.",
   steps=[(["Frame problem"], ["neutral wording"]), (["Map opinion"], ["Pol.is,", "common ground"]),
          (["Propose"], ["forkable ideas,", "evidence"]), (["Deliberate"], ["argument maps,", "bridging"]),
          (["Decide"], ["adopt what all", "groups support"]), (["Act"], ["funded proposal,", "money by milestone"]),
          (["Review"], ["publish results,", "failures included"])],
   loop=["No broad agreement: reasons are", "published, back to proposals"], lessons=["Lessons feed the next round"],
   banner="Every step leaves a public record"),
 "fa": dict(title="چرخه تصمیم‌گیری", sub="چشم‌انداز بلندمدت: هر تصمیم از این چرخه می‌گذرد؛ برگرفته از vTaiwan.",
   steps=[(["تعریف مسئله"], ["عبارت‌بندی بی‌طرف"]), (["نقشه نظرها"], ["Pol.is،", "نقاط مشترک"]),
          (["پیشنهاد"], ["ایده‌های قابل انشعاب،", "شواهد"]), (["گفت‌وگوی سنجیده"], ["نقشه‌های استدلال،", "پل‌زنی"]),
          (["تصمیم"], ["پذیرفتن آنچه همه", "گروه‌ها حمایت می‌کنند"]), (["اجرا"], ["پیشنهاد تأمین‌مالی‌شده،", "پرداخت مرحله‌به‌مرحله"]),
          (["مرور"], ["انتشار نتایج،", "از جمله شکست‌ها"])],
   loop=["توافق گسترده‌ای حاصل نشد:", "دلایل منتشر می‌شود و به پیشنهادها برمی‌گردیم"], lessons=["درس‌ها به دور بعدی می‌رسد"],
   banner="هر گام سابقه‌ای عمومی بر جا می‌گذارد"),
}
def decision(lang):
    T = DEC[lang]; fa = lang == "fa"; s = Svg(1200, 700, lang)
    head(s, T["title"], T["sub"])
    w, h = 200, 135; xs = [30 + i * 235 for i in range(5)]; y1, y2 = 235, 450
    pos = [(xs[i], y1) for i in range(5)] + [(xs[4], y2), (xs[3], y2)]
    for i, ((x, y), (t, d)) in enumerate(zip(pos, T["steps"])):
        dec = i == 4
        s.rect(x, y, w, h, ACC if dec else GRAY, ACC if dec else LINE, 12, 2)
        s.circle(x + w / 2, y + 28, 16, WHITE if dec else INK)
        s.text(x + w / 2, y + 34, pn(i + 1, fa), 17, 700, ACC if dec else WHITE)
        s.text(x + w / 2, y + 74, t, 20, 700, WHITE if dec else INK)
        s.text(x + w / 2, y + 98, d, 15, 400, "#D6ECE9" if dec else MUTED, lh=19)
    for i in range(4):
        s.path([(xs[i] + w + 4, y1 + h / 2), (xs[i + 1] - 4, y1 + h / 2)], INK, 2.5)
    s.path([(xs[4] + w / 2, y1 + h + 4), (xs[4] + w / 2, y2 - 4)], INK, 2.5)
    s.path([(xs[4] - 4, y2 + h / 2), (xs[3] + w + 4, y2 + h / 2)], INK, 2.5)
    # no broad agreement: Decide -> Propose (dashed, accent)
    s.path([(xs[4] + w / 2, y1 - 4), (xs[4] + w / 2, 200), (xs[2] + w / 2, 200), (xs[2] + w / 2, y1 - 4)], ACC, 2.5, "8 6")
    s.text((xs[2] + xs[4] + w) / 2, 170, T["loop"], 16, 600, ACC, lh=21)
    # lessons: Review -> Frame problem
    s.path([(xs[3] - 4, y2 + h / 2), (xs[0] + w / 2, y2 + h / 2), (xs[0] + w / 2, y1 + h + 4)], INK, 2.5)
    s.text((xs[0] + xs[3]) / 2, y2 + h / 2 - 14, T["lessons"], 17, 600, INK)
    s.rect(300, 630, 600, 44, WHITE, ACC, 22, 2.5)
    s.text(600, 660, T["banner"], 20, 700, ACC)
    return s.render()

# ---------------------------------------------------------------- CARDS
def accent_bar(s, m, y, w=110): s.rect(m, y, w, 10, ACC)

WHAT = {"en": dict(kicker="Open Source Open Science platform", big="OSOS",
          line=["Research is written, reviewed,", "explained and reproduced", "in the open."],
          foot=["A collaborative workspace for researchers.", "A public education site for everyone."]),
        "fa": dict(kicker="پلتفرم علم باز و متن‌باز", big="OSOS",
          line=["پژوهش در فضایی باز نوشته،", "داوری، توضیح داده و", "بازتولید می‌شود."],
          foot=["فضای کار مشترک برای پژوهشگران.", "سایت آموزشی عمومی برای همه."])}
def card_what(lang, W, H):
    T = WHAT[lang]; s = Svg(W, H, lang); sq = W == H; m = 92 if sq else 100
    if sq:
        accent_bar(s, m, 96); s.text(m, 180, T["kicker"], 34, 600, MUTED, "start")
        s.text(m, 410, T["big"], 210, 700, ACC, "start", font="Inter")
        s.text(m, 570, T["line"], 62, 700, INK, "start", lh=82)
        s.rect(m, 830, W - 2 * m, 3, LINE)
        s.text(m, 900, T["foot"], 34, 400, MUTED, "start", lh=48)
    else:
        accent_bar(s, m, 54, 90); s.text(m, 125, T["kicker"], 27, 600, MUTED, "start")
        s.text(m, 275, T["big"], 140, 700, ACC, "start", font="Inter")
        s.text(m, 350, T["line"], 44, 700, INK, "start", lh=58)
        s.text(m, 560, T["foot"], 26, 400, MUTED, "start", lh=38)
    return s.render()

CLAY = {"en": dict(title="The six layers of an idea", foot=["The public reads the top.", "Researchers go deeper."],
          rows=["One-liner", "Explainer", "Full paper", "Method and experiments", "Data and code", "Process log"]),
        "fa": dict(title="شش لایه یک ایده", foot=["عموم لایه‌های بالا را می‌خوانند.", "پژوهشگران عمیق‌تر می‌روند."],
          rows=["یک‌جمله", "توضیح‌نامه", "مقاله کامل", "روش و آزمایش‌ها", "داده و کد", "گزارش فرایند"])}
def card_layers(lang, W, H):
    T = CLAY[lang]; fa = lang == "fa"; s = Svg(W, H, lang); sq = W == H; m = 92 if sq else 100
    if sq:
        accent_bar(s, m, 96); s.text(m, 200, T["title"], 62, 700, INK, "start")
        for i, r in enumerate(T["rows"]):
            y = 290 + i * 100; top = i < 2
            s.circle(m + 34, y + 34, 34, ACC if top else INK); s.text(m + 34, y + 47, pn(i + 1, fa), 36, 700, WHITE)
            s.text(m + 100, y + 48, r, 46, 600, INK, "start")
        s.text(m, 955, T["foot"], 32, 400, MUTED, "start", lh=44)
    else:
        accent_bar(s, m, 70, 90); s.text(m, 170, T["title"] if not fa else T["title"], 48, 700, INK, "start")
        s.text(m, 480, T["foot"], 26, 400, MUTED, "start", lh=38)
        for i, r in enumerate(T["rows"]):
            y = 70 + i * 90; top = i < 2; x0 = 640
            s.circle(x0 + 28, y + 28, 28, ACC if top else INK); s.text(x0 + 28, y + 40, pn(i + 1, fa), 30, 700, WHITE)
            s.text(x0 + 80, y + 40, r, 36, 600, INK, "start")
    return s.render()

COPEN = {"en": dict(title="OSOS is open science", items=[
            ("Free to read", ["No paywall. Papers, explainers, code and data", "are free to read and reuse under open licences."]),
            ("See how it was made", ["See who reviewed it, which problems were", "found, and how they were fixed."]),
            ("Anyone can contribute", ["From a comment to co-authorship.", "Every contribution is credited."])]),
         "fa": dict(title="OSOS یعنی علم باز", items=[
            ("خواندن رایگان", ["بدون دیوار پرداخت. مقاله، توضیح‌نامه، کد و داده", "با مجوزهای باز برای خواندن و استفاده مجدد آزادند."]),
            ("ببینید چطور ساخته شد", ["ببینید چه کسی داوری کرده، چه مشکل‌هایی پیدا شده", "و چگونه اصلاح شده‌اند."]),
            ("هر کس می‌تواند مشارکت کند", ["از یک نظر تا هم‌نویسندگی.", "هر مشارکتی اعتبار می‌گیرد."])])}
def card_open(lang, W, H):
    T = COPEN[lang]; fa = lang == "fa"; s = Svg(W, H, lang); sq = W == H; m = 92 if sq else 100
    if sq:
        accent_bar(s, m, 96); s.text(m, 205, T["title"], 66, 700, INK, "start")
        for i, (hd, b) in enumerate(T["items"]):
            y = 330 + i * 235
            s.rect(m, y - 6, 10, 190, ACC)
            s.text(m + 40, y + 50, hd, 50, 700, INK, "start")
            s.text(m + 40, y + 112, b, 29, 400, MUTED, "start", lh=42)
        s.text(m, 1030, "OSOS", 28, 700, ACC, "start", font="Inter")
    else:
        accent_bar(s, m, 50, 90); s.text(m, 135, T["title"], 48, 700, INK, "start")
        for i, (hd, b) in enumerate(T["items"]):
            y = 195 + i * 140
            s.rect(m, y - 6, 8, 120, ACC)
            s.text(m + 32, y + 38, hd, 40, 700, INK, "start")
            s.text(m + 32, y + 82, b, 27, 400, MUTED, "start", lh=34)
    return s.render()


# ---------------------------------------------------------------- GRID (levels x artifacts) AND PILLARS CARD
# Content: site/how-it-works.md (grid) and site/index.md (four pillars).
GRID = {"en": dict(title="An idea is a grid", sub="Pick how deep (level of knowledge) and in what form (artifact).",
          levels=[["No", "background"], ["Child"], ["Curious", "teen"], ["Informed", "adult"], ["Expert"], ["Researcher"]],
          arts=["Summary", "Explainer", "Image", "Video", "Interactive", "Paper", "Method", "Data", "Code", "Reviews"],
          lv="Level of knowledge", ar="Artifact",
          lang="Language is a setting: Farsi, English, more later.",
          tr="Transparency is on every artifact: its history, who or which AI made it, the prompt and its review status."),
        "fa": dict(title="یک ایده یک جدول است", sub="انتخاب کنید تا چه عمقی (سطح دانش) و به چه شکلی (مصنوع).",
          levels=[["بدون", "پیش‌زمینه"], ["کودک"], ["نوجوان", "کنجکاو"], ["بزرگسال", "مطلع"], ["متخصص"], ["پژوهشگر"]],
          arts=["خلاصه", "توضیح", "تصویر", "ویدیو", "تعاملی", "مقاله", "روش", "داده", "کد", "بازبینی‌ها"],
          lv="سطح دانش", ar="مصنوع",
          lang="زبان یک تنظیم است: فارسی، انگلیسی، و بعداً بیشتر.",
          tr="شفافیت روی هر مصنوع است: تاریخچه، سازنده (آدم یا هوش مصنوعی)، دستور و وضعیت بازبینی.")}
def grid(lang):
    T = GRID[lang]; s = Svg(1200, 820, lang)
    head(s, T["title"], T["sub"])
    x0, cw, y0, rh = 250, 150, 190, 44
    s.text(x0 + 3 * cw, 160, T["lv"], 17, 700, ACC)
    for j, lv in enumerate(T["levels"]):
        cx = x0 + j * cw + cw / 2
        s.text(cx, y0 + (14 if len(lv) == 2 else 26) - 0, lv, 17, 700, INK, lh=20)
    s.text(40, y0 + 22 + 0, T["ar"], 17, 700, ACC, "start")
    ytop = y0 + 50
    for i, a in enumerate(T["arts"]):
        y = ytop + i * rh
        s.rect(40, y, 1160 - 40 - 0, rh - 6, GRAY if i % 2 == 0 else WHITE, None, 6)
        s.text(60, y + 27, a, 19, 600, INK, "start")
        for j in range(6):
            s.circle(x0 + j * cw + cw / 2, y + (rh - 6) / 2, 6, WHITE, ACC, 2)
    yb = ytop + 10 * rh + 8
    s.rect(40, yb, 1120, 44, ACC_T, ACC, 8, 2); s.text(600, yb + 28, T["lang"], 18, 600, INK)
    s.rect(40, yb + 54, 1120, 44, WHITE, LINE, 8, 2); s.text(600, yb + 82, T["tr"], 16, 400, MUTED)
    return s.render()

PIL = {"en": dict(kicker="OSOS is built on open science", title="Four pillars",
         items=[("Transparent", ["The whole process is visible"]), ("Accessible", ["Free to read, easy to understand"]),
                ("Shared", ["Knowledge, code and data can be reused"]), ("Collaborative", ["Developed together"])],
         foot="Transparent and accessible knowledge that is shared and developed through collaborative networks."),
       "fa": dict(kicker="اوسوس بر پایه‌ی علم باز ساخته شده است", title="چهار رکن",
         items=[("شفاف", ["کل روند دیده می‌شود"]), ("در دسترس", ["رایگان و آسان برای فهمیدن"]),
                ("اشتراکی", ["دانش، کد و داده قابل استفاده‌ی دوباره"]), ("همکارانه", ["دانش با هم ساخته می‌شود"])],
         foot="دانشی شفاف و در دسترس که از راه شبکه‌های همکاری به اشتراک گذاشته و پرورانده می‌شود.")}
def card_pillars(lang, W, H):
    T = PIL[lang]; s = Svg(W, H, lang); sq = W == H; m = 92 if sq else 100
    if sq:
        accent_bar(s, m, 96); s.text(m, 180, T["kicker"], 32, 600, MUTED, "start")
        s.text(m, 300, T["title"], 80, 700, INK, "start")
        for i, (hd, b) in enumerate(T["items"]):
            y = 390 + i * 135
            s.rect(m, y, 10, 100, ACC)
            s.text(m + 40, y + 48, hd, 52, 700, INK, "start")
            s.text(m + 40, y + 90, b, 28, 400, MUTED, "start")
        s.text(m, 990, T["foot"], 22, 400, MUTED, "start") if False else None
    else:
        accent_bar(s, m, 40, 90); s.text(m, 105, T["kicker"], 26, 600, MUTED, "start")
        s.text(m, 180, T["title"], 54, 700, INK, "start")
        for i, (hd, b) in enumerate(T["items"]):
            col, row = i % 2, i // 2
            x = m + col * 560; y = 250 + row * 170
            s.rect(x, y, 8, 130, ACC)
            s.text(x + 30, y + 52, hd, 42, 700, INK, "start")
            s.text(x + 30, y + 100, b, 24, 400, MUTED, "start")
    return s.render()


# ---------------------------------------------------------------- ROADMAP
# Content: site/roadmap.md, dashboard/plan.csv (status), site/vision.md. No dates: none exist in the sources.
# Status: done / half (in progress) / plan (planned) / vision (direction, not a promise).
RM_LANES = ["platform", "research", "community", "gov"]
RM_CELLS = {  # (lane, column 0=now 1=next 2=later) -> [(key, status)]
 ("platform", 0): [("site", "done"), ("langs", "done"), ("git", "done"), ("prov", "done"), ("editor", "half"), ("loc", "half")],
 ("platform", 1): [("gitlink", "plan"), ("host", "plan"), ("doi", "plan"), ("open", "plan")],
 ("platform", 2): [("graph", "vision"), ("history", "vision")],
 ("research", 0): [("p0", "half"), ("p1", "half")],
 ("research", 1): [("revs", "plan"), ("outside", "plan")],
 ("research", 2): [("more", "vision")],
 ("community", 0): [("expl", "half"), ("learn", "half"), ("imgs", "half")],
 ("community", 1): [("nontech", "plan"), ("transl", "plan")],
 ("community", 2): [("manylang", "vision")],
 ("gov", 0): [("coc", "done"), ("contrib", "half")],
 ("gov", 1): [("author", "plan")],
 ("gov", 2): [("ideas", "vision"), ("delib", "vision"), ("fund", "vision")],
}
RM = {
 "en": dict(title="OSOS roadmap", sub="Built in the open. The last column is a direction, not a promise.",
   cols=["NOW: testing, MVP", "NEXT", "LATER: vision"], here="You are here",
   lanes=dict(platform=["Platform"], research=["Research", "projects"], community=["Community", "and reach"], gov=["Governance", "and funding"]),
   lanes1=dict(platform="Platform", research="Research projects", community="Community and reach", gov="Governance and funding"),
   legend=dict(done="Done", half="In progress", plan="Planned", vision="Direction (vision)"),
   items=dict(site="Public site (live)", langs="Farsi and English", git="Git record per project", prov="AI provenance", editor="Choosing the editor", loc="Proper localization",
     gitlink="Editor linked to Git", host="Hosted editor", repo="Repo per project", doi="DOI per release", open="Open contribution", pub="Public at ososcience",
     graph="Linked knowledge", history="History of what we know",
     p0="Project #0: the platform", p1="Project #1: thesis to paper", revs="Paper revisions in the open", outside="First outside reviewers", more="More projects",
     expl="Explainers at 5 levels", learn="Phone-first Learn view", imgs="Images and diagrams", nontech="Test with a lay reader", transl="Translators", manylang="Many languages",
     coc="Code of conduct draft", contrib="How-to-contribute page", author="Authorship rule decided", ideas="Idea bank, open proposals", delib="Deliberation (Pol.is-style)", fund="Transparent funding"),
   phases=["NOW", "NEXT", "LATER"], psub=["testing, MVP", "first projects in the open", "vision"]),
 "fa": dict(title="نقشه راه OSOS", sub="در فضایی باز ساخته می‌شود. ستون آخر یک جهت است، نه یک وعده.",
   cols=["اکنون: آزمون و MVP", "بعد", "بعداً: چشم‌انداز"], here="شما اینجا هستید",
   lanes=dict(platform=["پلتفرم"], research=["پروژه‌های", "پژوهشی"], community=["جامعه", "و دسترسی"], gov=["حکمرانی", "و تأمین مالی"]),
   lanes1=dict(platform="پلتفرم", research="پروژه‌های پژوهشی", community="جامعه و دسترسی", gov="حکمرانی و تأمین مالی"),
   legend=dict(done="انجام‌شده", half="در حال انجام", plan="برنامه‌ریزی‌شده", vision="جهت (چشم‌انداز)"),
   items=dict(site="سایت عمومی (فعال)", langs="فارسی و انگلیسی", git="سابقه Git هر پروژه", prov="منشأ هوش مصنوعی", editor="انتخاب ویرایشگر", loc="بومی‌سازی درست",
     gitlink="اتصال ویرایشگر به Git", host="ویرایشگر میزبانی‌شده", repo="مخزن برای هر پروژه", doi="DOI برای هر نسخه", open="مشارکت باز", pub="میزبانی عمومی",
     graph="دانش پیوندخورده", history="تاریخچه‌ی آنچه می‌دانیم",
     p0="پروژه ۰ – خود پلتفرم", p1="پروژه ۱ – از پایان‌نامه تا مقاله", revs="بازنگری مقاله در فضای باز", outside="نخستین داوران بیرونی", more="پروژه‌های بیشتر",
     expl="توضیح‌نامه در ۵ سطح", learn="نمای یادگیری موبایلی", imgs="تصویر و نمودار", nontech="آزمون با خواننده غیرفنی", transl="مترجمان", manylang="زبان‌های بیشتر",
     coc="پیش‌نویس منشور رفتار", contrib="صفحه‌ی چگونه مشارکت کنیم", author="تصمیم درباره‌ی حق نویسندگی", ideas="بانک ایده و پیشنهادهای باز", delib="گفت‌وگوی سنجیده (Pol.is)", fund="تأمین مالی شفاف"),
   phases=["اکنون", "بعد", "بعداً"], psub=["آزمون و MVP", "نخستین پروژه‌ها در فضای باز", "چشم‌انداز"]),
}
NOWT = "#EAF4F2"
def marker(s, cx, cy, st, r=9):
    if st == "done":
        s.circle(cx, cy, r, ACC)
        s.path([(cx - 4.5, cy), (cx - 1, cy + 3.5), (cx + 5, cy - 4)], WHITE, 2.2, arrow=False)
    elif st == "half":
        s.circle(cx, cy, r, WHITE, ACC, 2.2)
        x = s.X(cx); sw = 1 if s.fa else 0
        s.raw(f'<path d="M{x},{cy - r} A{r},{r} 0 0 {sw} {x},{cy + r} Z" fill="{ACC}"/>')
    elif st == "plan":
        s.circle(cx, cy, r, WHITE, INK, 2.2)
    else:
        s.raw(f'<circle cx="{s.X(cx)}" cy="{cy}" r="{r}" fill="{WHITE}" stroke="{MUTED}" stroke-width="2.2" stroke-dasharray="3.5 3"/>')
def pill(s, x, y, w, h, label, st, size, ind=None):
    fill, stroke, dash, tc = {"done": (ACC_T, ACC, None, INK), "half": (WHITE, ACC, None, INK),
                              "plan": (WHITE, INK, None, INK), "vision": (WHITE, MUTED, "6 4", MUTED)}[st]
    s.rect(x, y, w, h, fill, stroke, h / 2, 2, dash)
    ind = ind or h / 2
    marker(s, x + h / 2 + 2, y + h / 2, st)
    s.text(x + h / 2 + 2 + 9 + 11, y + h / 2 + size * 0.35, label, size, 600, tc, "start")

def roadmap(lang):
    T = RM[lang]; fa = lang == "fa"; W, H = 1600, 900; s = Svg(W, H, lang)
    s.text(40, 56, T["title"], 36, 700, INK, "start")
    s.rect(40, 70, 70, 5, ACC)
    s.text(1560, 56, T["sub"], 18, 400, MUTED, "end")
    LX, LW = 40, 170
    cw = [520, 440, 380]; cx = [220, 740, 1180]
    hy, hh = 134, 48
    # lane geometry
    ph, ps, pg = 38, 48, 14
    rows = {"platform": 3, "research": 2, "community": 2, "gov": 3}
    y = hy + hh + 14; lane_y = {}
    top = y
    for ln in RM_LANES:
        hgt = 2 * pg + (rows[ln] - 1) * ps + ph; lane_y[ln] = (y, hgt); y += hgt + 10
    bottom = y - 10
    # now column tint and "you are here"
    s.rect(cx[0] - 6, hy - 8, cw[0] + 4, bottom - hy + 16, NOWT, ACC, 14, 2, "7 5")
    # lane backgrounds
    for ln in RM_LANES:
        ly, lh = lane_y[ln]
        s.rect(LX, ly, 1520, lh, "none", LINE, 12, 1.5)
        s.rect(LX, ly, LW, lh, GRAY, LINE, 12, 1.5)
        s.text(LX + LW / 2, ly + lh / 2 - (len(T["lanes"][ln]) - 1) * 12 + 7, T["lanes"][ln], 20, 700, INK, lh=25)
    # column chevrons (time axis)
    n = 22; fills = [ACC, INK, MUTED]
    for i in range(3):
        w = cw[i] + (n - 8 if i < 2 else 0); x = cx[i]
        pts = [(x, hy), (x + w - n, hy), (x + w, hy + hh / 2), (x + w - n, hy + hh), (x, hy + hh), (x + n, hy + hh / 2)] if i else \
              [(x, hy), (x + w - n, hy), (x + w, hy + hh / 2), (x + w - n, hy + hh), (x, hy + hh)]
        s.raw(f'<polygon points="{" ".join(f"{s.X(a)},{b}" for a, b in pts)}" fill="{fills[i]}"/>')
        s.text(x + (w + (n if i else 0)) / 2 - (n / 2 if i == 0 else 0) + (0 if i else 0), hy + 32, T["cols"][i], 21, 700, WHITE)
    # you are here pin
    px = cx[0] + 18; pw = 170
    s.rect(px, 84, pw, 32, WHITE, ACC, 16, 2.5)
    s.raw(f'<polygon points="{s.X(px + 28)},{116} {s.X(px + 48)},{116} {s.X(px + 38)},{128}" fill="{ACC}"/>')
    s.circle(px + 20, 100, 6, ACC)
    s.text(px + 34, 106, T["here"], 17, 700, ACC, "start")
    # pills
    for (ln, c), its in RM_CELLS.items():
        ly, lh = lane_y[ln]; ncol = 2 if len(its) > 3 or (len(its) > 2 and c < 2 and ln != "gov") else 1
        if ln == "gov" and c == 2: ncol = 1
        if c == 2: ncol = 1
        inner = cw[c] - 26; gap = 10
        w = (inner - gap * (ncol - 1)) / ncol
        if ncol == 1 and len(its) <= 2 and c < 2 and ln in ("research",): pass
        for k, (key, st) in enumerate(its):
            r, col = (k % 2, k // 2) if False else (k // ncol, k % ncol)
            # fill column-major for 2-col cells so done items stay on the left, rows read top-down
            if ncol == 2:
                per = -(-len(its) // 2); col, r = k // per, k % per
            px_ = cx[c] + 8 + col * (w + gap) + (4 if c == 0 else 0)
            pill(s, px_, ly + pg + r * ps, w, ph, T["items"][key], st, 16)
    # legend
    ly = bottom + 38
    s.rect(40, ly - 26, 1520, 52, WHITE, LINE, 12, 1.5)
    x = 70
    for st in ("done", "half", "plan", "vision"):
        marker(s, x + 9, ly, st); s.text(x + 26, ly + 6, T["legend"][st], 17, 600, INK, "start")
        x += 130 + len(T["legend"][st]) * 8.5 + 40
    s.text(1530, ly + 6, ("زمان ←" if False else ""), 15, 400, MUTED, "end")
    return s.render()

def roadmap_mobile(lang):
    T = RM[lang]; fa = lang == "fa"; W = 900
    pw, ph, gap = 730, 52, 10; px0 = 130
    # height computation
    H = 130
    for c in range(3):
        H += 96
        for ln in RM_LANES:
            its = RM_CELLS[(ln, c)]
            if its: H += 46 + len(its) * (ph + gap) + 12
        H += 24
    H += 150
    s = Svg(W, H, lang)
    s.text(40, 56, T["title"], 40, 700, INK, "start")
    s.rect(40, 74, 80, 5, ACC)
    s.text(40, 112, T["sub"], 21, 400, MUTED, "start")
    y = 150; spine = 70
    s.raw("")  # placeholder for the spine, inserted first below
    spine_idx = len(s.o) - 1
    fills = [ACC, INK, MUTED]
    for c in range(3):
        # phase header chevron-down banner
        s.rect(100, y, 760, 66, fills[c], None, 14)
        s.circle(spine, y + 33, 20, WHITE, fills[c], 6)
        s.text(130, y + 43, T["phases"][c], 30, 700, WHITE, "start")
        s.text(860 - 24, y + 42, T["psub"][c], 22, 400, WHITE, "end") if False else None
        s.text(130 + (0 if fa else 0) + (len(T["phases"][c]) * (24 if not fa else 20)) + 24, y + 42, "· " + T["psub"][c], 22, 400, "#E6ECEB", "start") if not fa else s.text(130 + len(T["phases"][c]) * 20 + 24, y + 42, "· " + T["psub"][c], 22, 400, "#E6ECEB", "start")
        y += 96
        for ln in RM_LANES:
            its = RM_CELLS[(ln, c)]
            if not its: continue
            s.text(px0, y + 20, T["lanes1"][ln], 22, 700, MUTED, "start")
            y += 46
            for key, st in its:
                pill(s, px0, y, pw, ph, T["items"][key], st, 24)
                y += ph + gap
            y += 12
        y += 24
    s.o[spine_idx] = f'<rect x="{s.X(spine) - 3 if not fa else s.X(spine) - 3}" y="170" width="6" height="{y - 190 - 24}" fill="{LINE}"/>'
    # legend
    s.rect(40, y, 820, 112, WHITE, LINE, 12, 1.5)
    pos = [(70, y + 36), (460, y + 36), (70, y + 84), (460, y + 84)]
    for (st, (lx, lyy)) in zip(("done", "half", "plan", "vision"), pos):
        marker(s, lx + 10, lyy, st, 10); s.text(lx + 32, lyy + 7, T["legend"][st], 21, 600, INK, "start")
    return s.render()

# ---------------------------------------------------------------- VIDEO FRAMES
SCENES = [  # image, duration (s)
 ("card-what", 10), ("card-open-science", 12), ("card-layers", 8), ("layers", 13),
 ("how-it-works", 16), ("decision-cycle", 15), ("card-what", 9)]
CAP = {
 "en": [["OSOS: an open-science platform", "Research written, reviewed, explained and reproduced in the open"],
        ["Free to read. See how it was made. Anyone can contribute."],
        ["Every project is published as six layers"],
        ["The public mostly reads layers 1 and 2.", "Researchers work mainly in layers 3 to 6."],
        ["Editor, public record, public site. Experiments and Zenodo feed the record.", "Readers need no account."],
        ["Long-term vision: every decision follows one open cycle", "No broad agreement: back to proposals. Lessons feed the next round."],
        ["Project #0 is the platform itself:", "its design, decisions and code are open"]],
 "fa": [["OSOS: یک پلتفرم علم باز", "پژوهش در فضایی باز نوشته، داوری، توضیح داده و بازتولید می‌شود"],
        ["خواندن رایگان. دیدن روند ساخت. مشارکت برای همه."],
        ["هر پروژه در شش لایه منتشر می‌شود"],
        ["عموم بیشتر لایه‌های ۱ و ۲ را می‌خوانند.", "پژوهشگران بیشتر در لایه‌های ۳ تا ۶ کار می‌کنند."],
        ["ویرایشگر، سابقه عمومی، سایت عمومی. آزمایش‌ها و Zenodo به سابقه می‌رسند.", "برای خواندن حساب کاربری لازم نیست."],
        ["چشم‌انداز بلندمدت: هر تصمیم از یک چرخه باز می‌گذرد", "توافق گسترده‌ای نبود: بازگشت به پیشنهادها. درس‌ها به دور بعدی می‌رسد."],
        ["پروژه صفر خود پلتفرم است:", "طراحی، تصمیم‌ها و کد آن باز است"]]}
IMGSIZE = {"card-what": (1280, 640), "card-open-science": (1280, 640), "card-layers": (1280, 640),
           "layers": (1200, 700), "how-it-works": (1200, 740), "decision-cycle": (1200, 700)}
def frame(lang, idx):
    img, _ = SCENES[idx]; iw, ih = IMGSIZE[img]
    suffix = "-wide" if img.startswith("card") else ""
    fn = f"{img}-{lang}{suffix}.png"
    b64 = base64.b64encode(open(f"/m/{fn}", "rb").read()).decode()
    crop = 0 if img.startswith("card") else 130   # diagrams: drop title block, the caption carries it
    ch = ih - crop; sc = min(1280 / iw, 620 / ch); w, h = iw * sc, ch * sc
    s = Svg(1280, 720, lang, bg=BG)
    s.raw(f'<svg x="{(1280 - w) / 2:.1f}" y="{(620 - h) / 2:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="0 {crop} {iw} {ch}">'
          f'<image width="{iw}" height="{ih}" href="data:image/png;base64,{b64}"/></svg>')
    s.raw(f'<rect y="620" width="1280" height="100" fill="{INK}"/><rect y="620" width="1280" height="4" fill="{ACC}"/>')
    lines = CAP[lang][idx]; n = len(lines); y0 = 620 + 46
    fam = "Vazirmatn" if lang == "fa" else "Inter"; d = ' direction="rtl"' if lang == "fa" else ""
    for i, ln in enumerate(lines):
        wt = 700 if i == 0 else 400; sz = 30 if (i == 0 or n == 1) else 26
        yy = (y0 + i * 40) if n == 2 else y0 + 12
        s.raw(f'<text x="640" y="{yy}" font-family="{fam}" font-size="{sz}" font-weight="{wt}" fill="#FFFFFF" text-anchor="middle"{d}>{html.escape(ln)}</text>')
    return s.render()

if __name__ == "__main__":
    mode = sys.argv[1]; out = lambda f, t: open(f, "w", encoding="utf-8").write(t)
    if mode == "svg":
        for l in ("en", "fa"):
            out(f"/m/layers-{l}.svg", layers(l)); out(f"/m/how-it-works-{l}.svg", how(l)); out(f"/m/decision-cycle-{l}.svg", decision(l))
            for nm, fn in (("what", card_what), ("layers", card_layers), ("open-science", card_open)):
                out(f"/m/card-{nm}-{l}.svg", fn(l, 1080, 1080)); out(f"/m/card-{nm}-{l}-wide.svg", fn(l, 1280, 640))
            out(f"/m/grid-{l}.svg", grid(l))
            out(f"/m/roadmap-{l}.svg", roadmap(l)); out(f"/m/roadmap-mobile-{l}.svg", roadmap_mobile(l))
            out(f"/m/card-pillars-{l}.svg", card_pillars(l, 1080, 1080)); out(f"/m/card-pillars-{l}-wide.svg", card_pillars(l, 1280, 640))
    elif mode == "roadmap":
        for l in ("en", "fa"):
            out(f"/m/roadmap-{l}.svg", roadmap(l)); out(f"/m/roadmap-mobile-{l}.svg", roadmap_mobile(l))
    else:
        os.makedirs("/m/src/frames", exist_ok=True)
        for l in ("en", "fa"):
            for i in range(len(SCENES)): out(f"/m/src/frames/{l}-{i + 1:02d}.svg", frame(l, i))
