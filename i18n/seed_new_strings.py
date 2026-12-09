#!/usr/bin/env python3
"""AI drafts (claude-sonnet-5-5) for strings added on 2026-12-09, after the first seeding. Run once, after `i18n.py update`."""
import os, sys
import polib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import i18n

AI = "AI draft: claude-sonnet-5-5 (not yet reviewed by a person)"
SITE = {
    "Testing phase": "مرحله‌ی آزمایشی",
    "OSOS is in its testing phase. We are trying out tools and building in the open; ways to contribute will open soon.":
        "اوسوس در مرحله‌ی آزمایشی است. ما ابزارها را می‌آزماییم و در برابر چشم همه می‌سازیم؛ راه‌های مشارکت به‌زودی باز می‌شود.",
    "Source code": "کد منبع",
}
PAGES = {
    "index.md": {"Read [our vision](vision.md) for what we want to make possible.":
                 "برای دانستن آنچه می‌خواهیم ممکن کنیم، [چشم‌انداز ما](vision.md) را بخوانید."},
}


def fill(pp, table):
    po = polib.pofile(pp)
    for e in po:
        if e.msgid in table and not e.msgstr:
            e.msgstr, e.tcomment = table[e.msgid], AI
    po.save(pp)


fill(os.path.join(i18n.LOCALES, "fa", "LC_MESSAGES", "_site.po"), SITE)
for page, table in PAGES.items():
    fill(i18n.po_path("fa", page), table)
