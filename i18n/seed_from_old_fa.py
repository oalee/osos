#!/usr/bin/env python3
"""One-off migration (already run): seed the Farsi PO files from the old hand-copied site-fa/ pages.

  python3 i18n/seed_from_old_fa.py /path/to/site-fa-old

Both the English page and the old Farsi page are cut into segments with the same
extractor. Segments are paired in order; a pair is accepted only when it has the same
kind of block and the same links, citations, math and URLs. Accepted pairs become msgstr
with the translator comment "AI draft: claude-sonnet-5-5" (the old pages were AI drafts, not
yet reviewed). Segments that do not pair stay untranslated and fall back to English.
"""
import os, re, subprocess, sys, tempfile
import polib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import i18n
from i18n_lib import pre, link_targets, is_trivial

OLD = sys.argv[1]
MAP = {"osos-overview-fa.md": "projects/osos/osos-overview.md", "osos-explainer-fa.md": "projects/osos/osos-explainer.md"}
PROMPT = "provenance/prompts/09-restructure-site-language-as-setting.md"
AI = "AI draft: claude-sonnet-5-5 (seeded from the earlier hand-copied Farsi page; not yet reviewed by a person)"


def segments(path, tmp):
    text = open(path, encoding="utf-8").read()
    pretext, _, _ = pre(text)
    mp = os.path.join(tmp, "m.md"); open(mp, "w", encoding="utf-8").write(pretext)
    pp = os.path.join(tmp, "m.po")
    if os.path.exists(pp): os.remove(pp)
    i18n.run(["po4a-updatepo", *i18n.PO4A_OPTS, "-m", mp, "-p", pp, "--porefs", "none"])
    out = []
    for e in polib.pofile(pp):
        if e.msgid:
            kind = re.sub(r"[^\w#:' -]", "", (e.comment or "")).strip()
            out.append((kind, e.msgid))
    return out


def sig(msgid):
    # URL-like items; absolute links to the old English mirror are normalised away
    return [x for x in link_targets(msgid) if "127.0.0.1" not in x]


OLD_ONLY = re.compile(r"127\.0\.0\.1:8091/translations|^<!--|^\*ساخته|^پیش‌نویس ماشینی|^وضعیت ترجمه|^در انتظار ترجمه|^ترجمه‌ی فارسی این صفحه")


def latin(m):
    return {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9.-]{2,}", re.sub(r"\]\([^)]*\)|https?://\S+", "", m))}


def confident(m1, m2, gap):
    """Pair looks like a faithful translation of exactly this English segment."""
    r = len(m2) / max(1, len(m1))
    a, b = latin(m1), latin(m2)
    acro = {w for w in a if w.isupper() or any(c.isdigit() for c in w)} | {w for w in a if w in ("git", "zenodo", "doi")}
    jac = 1.0 if (not b or len(b & a) / len(b) >= 0.7) and acro <= b else 0.0
    return (not gap and m1.count("|") == m2.count("|") and m1.count("**") == m2.count("**")
            and m1.count("](") == m2.count("](") and 0.5 <= r <= 2.2 and jac >= 0.6)


def retarget(msgid, msgstr):
    """Use the English page's own (relative) link targets inside the translation."""
    a, b = re.findall(r"\]\(([^)\s]+)", msgid), re.findall(r"\]\(([^)\s]+)", msgstr)
    if len(a) != len(b):
        return msgstr
    it = iter(a)
    return re.sub(r"\]\(([^)\s]+)", lambda m: "](" + next(it), msgstr)


import math


TERMS = [("ai", "هوش مصنوعی"), ("code", "کد"), ("decision", "تصمیم"), ("public", "عمومی"), ("review", "بازبین"),
         ("author", "نویسنده"), ("email", "ایمیل"), ("translat", "ترجم"), ("moderat", "نظارت"), ("explainer", "توضیح"),
         ("paper", "مقاله"), ("data", "داده"), ("project", "پروژه"), ("reader", "خوانند"), ("question", "پرسش|سؤال"),
         ("licen", "مجوز"), ("journal", "مجله"), ("account", "حساب"), ("history", "تاریخچه|سابقه"), ("research", "پژوهش"),
         ("money", "پول|مالی"), ("rules", "قواعد|قوانین"), ("design", "طراحی"), ("log", "گزارش")]


def term_score(m1, m2):
    """+ for each key term whose Farsi counterpart is present, - for each that is missing."""
    low, sc = m1.lower(), 0.0
    for en_t, fa_t in TERMS:
        if re.search(r"\b" + en_t, low):
            sc += 0.5 if re.search(fa_t, m2) else -0.5
    return sc


def pair_score(en_seg, fa_seg, r0):
    """Similarity of an English segment and an old Farsi segment; None = cannot be a pair."""
    (k1, m1), (k2, m2) = en_seg, fa_seg
    if k1 != k2 or sig(m1) != sig(m2):
        return None
    r = len(m2) / max(1, len(m1))
    s = 1.5 - 2.5 * abs(math.log(r / r0))
    if m1.count("|") == m2.count("|") and m1.count("**") == m2.count("**"):
        s += 0.4
    else:
        s -= 1.0
    d1 = re.findall(r"\d+", m1)
    d2 = [x.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")) for x in re.findall(r"[\d۰-۹]+", m2)]
    s += 0.5 if d1 == d2 else -0.3
    a, b = latin(m1), latin(m2)
    acro = {w for w in a if w.isupper() or any(c.isdigit() for c in w)}
    if b and len(b & a) / len(b) < 0.7:
        s -= 1.0
    if not acro <= b:
        s -= 0.5
    return s + max(-2.0, min(2.0, term_score(m1, m2)))


def align(en, fa):
    """Global (Needleman-Wunsch) alignment on pair_score; returns [(en_index, fa_index, score)]."""
    ratios = [len(f[1]) / max(1, len(e[1])) for e in en for f in fa[:0]] or [0.95]
    tot_e, tot_f = sum(len(e[1]) for e in en) or 1, sum(len(f[1]) for f in fa) or 1
    r0 = tot_f / tot_e
    n, m, GAP = len(en), len(fa), -0.4
    S = [[pair_score(en[i], fa[j], r0) for j in range(m)] for i in range(n)]
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = i * GAP
    for j in range(1, m + 1):
        D[0][j] = j * GAP
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            best = max(D[i - 1][j] + GAP, D[i][j - 1] + GAP)
            if S[i - 1][j - 1] is not None and S[i - 1][j - 1] > 0.2:
                best = max(best, D[i - 1][j - 1] + S[i - 1][j - 1])
            D[i][j] = best
    i, j, out = n, m, []
    while i > 0 and j > 0:
        sc = S[i - 1][j - 1]
        if sc is not None and sc > 0.2 and abs(D[i][j] - (D[i - 1][j - 1] + sc)) < 1e-9:
            out.append((i - 1, j - 1, sc)); i -= 1; j -= 1
        elif abs(D[i][j] - (D[i - 1][j] + GAP)) < 1e-9:
            i -= 1
        else:
            j -= 1
    return out[::-1]


OLD_ONLY = re.compile(r"127\.0\.0\.1:8091/translations|^<!--|^\*ساخته|^پیش‌نویس ماشینی|^وضعیت ترجمه|^در انتظار ترجمه|^ترجمه‌ی فارسی این صفحه")
SEEDED = "AI draft: claude-sonnet-5-5 (seeded"


def main():
    tmp = tempfile.mkdtemp()
    stats = {}
    for fa_name in sorted(os.listdir(OLD)):
        if not fa_name.endswith(".md"):
            continue
        en_page = MAP.get(fa_name, fa_name)
        pp = i18n.po_path("fa", en_page)
        old = open(os.path.join(OLD, fa_name), encoding="utf-8").read()
        stub = "status: pending" in old
        en = segments(os.path.join(i18n.SITE, en_page), tmp)
        fa = [x for x in segments(os.path.join(OLD, fa_name), tmp) if not OLD_ONLY.search(x[1])]
        po = polib.pofile(pp)
        for e in po:                       # start clean: drop an earlier seeding of this page
            if (e.tcomment or "").startswith(SEEDED):
                e.msgstr, e.tcomment = "", ""
                if "fuzzy" in e.flags:
                    e.flags.remove("fuzzy")
        by = {e.msgid: e for e in po}
        en = [x for x in en if not is_trivial(x[1])]
        fa = [x for x in fa if not is_trivial(x[1])]
        if stub:
            en = [x for x in en if x[0] == "type: Title #"]
            fa = [x for x in fa if x[0] == "type: Title #"]
        used = fz = 0
        for i, j, sc in align(en, fa):
            e = by.get(en[i][1])
            if e is None or e.msgstr:
                continue
            e.msgstr = retarget(en[i][1], fa[j][1])
            e.tcomment = AI
            if sc < 2.0 or not confident(en[i][1], e.msgstr, False):
                e.flags.append("fuzzy"); fz += 1
            used += 1
        if any("AI draft" in (e.tcomment or "") for e in po):
            po.metadata["X-OSOS-AI-Prompt"] = PROMPT
        po.save(pp)
        stats[en_page] = (used, len(en), len(fa), stub, fz)
    for p, (u, t, f, st, z) in stats.items():
        print("%-45s seeded %3d / %3d (of which %d fuzzy; old fa segments %d)%s" % (p, u, t, z, f, "  stub" if st else ""))


main()
