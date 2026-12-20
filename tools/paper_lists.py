"""Reader lists from the public build only. No private editor inputs."""
try:
    import credit_labels
except ImportError:
    from tools import credit_labels
from html import escape
import json
import re
import subprocess

import yaml
from contribution_door import context


def accepted(root, dist, slug, rec):
    history = dist / "en/papers" / slug / "history.json"
    if history.exists():
        events = json.loads(history.read_text())["events"]
        for n, event in reversed(list(enumerate(events, 1))):
            if event.get("proposals") and event.get("status", "accepted") == "accepted":
                yield n, event["day"], [p for p in event["people"] if not p.startswith(("TEST ", "Test account · "))], event.get("ai")
        return
    # Until paper_history is installed, use only accepted manuscript trailers
    # and credit names whose public profile permits attribution.
    if not rec.get("source"):
        return
    names = {}
    for file in (root / "site/people").glob("*.yml"):
        profile = yaml.safe_load(file.read_text())
        name = profile.get("display_name")
        if name and not credit_labels.is_test(profile) and profile.get("show", {}).get("commits", True):
            names[name.casefold()] = credit_labels.byline(profile)
    path = f"site/projects/{slug}/{rec['source']}"
    log = subprocess.check_output(["git", "log", "--format=%as%x00%(trailers:only)%x00",
                                   "HEAD", "--", path], cwd=root, text=True).split("\0")
    for day, trailers in zip(log[::2], log[1::2]):
        if not re.search(r"^Change: accept$", trailers, re.M) or "Change-request: " not in trailers:
            continue
        pens = re.findall(r"^Suggested-by: (.+)$", trailers, re.M)
        yield None, day.strip(), [names[p.casefold()] for p in pens if p.casefold() in names], "AI-help: yes" in trailers


def row(title, href, detail, closed):
    mark = "●" if closed else "○"
    return (f'<li><span aria-hidden="true">{mark}</span> <a href="{escape(href)}">{escape(title)}</a>'
            f'<small>{escape(detail)}</small></li>')


def build(root, dist, slug, rec, activity):
    changes = list(accepted(root, dist, slug, rec))
    activity["counts"]["changes"]["total"] = activity["life"]["carried"] = len(changes)
    activity["propose_url"] = "/edit/#paper=" + slug
    activity["report_url"] = None
    questions = yaml.safe_load((root / "site/reader-questions.yml").read_text())["papers"].get(slug, {})
    for lang in ("en", "fa"):
        def tr(en, fa):
            return fa if lang == "fa" else en

        base = f"/{lang}/papers/{slug}/"
        page = dist / base.strip("/") / "index.html"
        html = page.read_text()
        if 'id="paper-lists"' in html:
            continue
        panels = []
        for key, title in (("errors", tr("Errors", "خطاها")), ("questions", tr("Questions", "پرسش‌ها")),
                           ("changes", tr("Changes", "تغییرها"))):
            tag = "paper-" + key
            html = re.sub(fr'<a data-tab="{key}" [^>]+>.*?</a>',
                          f'<a data-tab="{key}" data-reviewed="yes" href="#{tag}">{title}</a>', html, count=1)
            rows = []
            if key == "questions":
                for q in questions.values():
                    rows.append(row(q[lang][0], f"/en/papers/{slug}/#{q['paragraph']}",
                                    tr("Draft answer · English paragraph", "پیش‌نویس پاسخ · بند انگلیسی"), False))
                link = base + "questions/"
                label = tr("Questions and answers", "پرسش و پاسخ")
            elif key == "changes":
                for n, day, names, ai in changes:
                    credit = ", ".join(credit_labels.human_readable(name) for name in names if re.fullmatch(r"[^/@\\<>\d:]{1,80}", name))
                    who = credit or tr("a reviewer", "یک بازبین")
                    detail = tr(f"Proposed by {who} · accepted by the author", f"پیشنهاد {who} · پذیرفته به دست نویسنده")
                    if ai:
                        detail += tr(" · Written with AI", " · با کمک هوش مصنوعی")
                    href = base + f"changes/{n}/" if n else f"/en/papers/{slug}/#revisions"
                    rows.append(row(tr("Accepted change", "تغییر پذیرفته‌شده") + " · " + day, href, detail, True))
                link = f"/{lang}/contribute/?paper={slug}#paper"
                label = tr("Make your copy · by invitation", "نسخهٔ خودتان را بسازید · با دعوت")
            else:
                link = escape(context("en", "error", f"/en/papers/{slug}/"))
                label = tr("Report an error", "گزارش خطا (به انگلیسی)")
            note = ""
            if key == "changes":
                note = f'<p>{tr("Accepted", "پذیرفته‌شده")} {len(rows)} <span id="paper-waiting"></span></p>'
            elif not rows:
                note = f'<p>{tr("Nothing published yet.", "هنوز چیزی منتشر نشده است.")}</p>'
            panels.append(f'<details id="{tag}"><summary>{title}</summary>{note}'
                          f'<ul>{"".join(rows)}</ul><a href="{link}">{label}</a></details>')
        slot = '<div id="paper-versions">'
        if slot not in html:
            raise ValueError("Missing paper tabs")
        page.write_text(html.replace(slot, '<div id="paper-lists">' + "".join(panels) + "</div>" + slot, 1))
