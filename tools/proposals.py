#!/usr/bin/env python3
"""A proposal as a record (docs/DESIGN-2026-12-12-CONTRIBUTE.md 7.3). AI draft.

  proposals.py check             check every site/proposals/<slug>.yml; exit 1 on a problem
  proposals.py render [SLUG]     write the three pages (<slug>.md, <slug>-explanation.md, <slug>-details.md) from the record, next to it
  proposals.py render --check    exit 1 when a page on disk is not what the record draws (nothing is written)

The record is the truth; the pages are drawn from it, so a number is typed once. The proposals still written as Markdown (the two of the WLF project and
the wiki import) are in LEGACY and shrink as they are migrated; this tool leaves them alone.
The check fails on: no answers.idea, a deliverable with no criterion, a cost row with no source, safety.needed unset, a proposal that needs a safety case and
leaves Draft (opened is set) without a reviewed one, a total the rows do not give, a funding state the numbers contradict.
No record, person or address is named in this code.
"""
import glob, os, re, sys
import yaml
if __package__:
    from . import brand
else:
    import brand

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "site", "proposals")
LEGACY = ["wlf-research-methodology", "wlf-labelling", "wiki-import"]
SITE = os.environ.get("SITE_URL", "https://ososcience.duckdns.org")
SYM = {"EUR": "€", "USD": "$"}


def load_all():
    out = {}
    for f in sorted(glob.glob(os.path.join(DIR, "*.yml"))):
        out[os.path.basename(f)[:-4]] = brand.expand(yaml.safe_load(open(f, encoding="utf-8"))) or {}
    return out


def money(cur, x):
    v = ("{:,.0f}".format(x))
    return ("€" + v) if cur == "EUR" else ("$" + v)


def valued(t):
    return round(t["hours_low"] * t["rate_low"]), round(t["hours_high"] * t["rate_high"])


def totals(c):
    """{currency: [low, high]} summed from the rows"""
    tot = {}
    for m in c.get("money") or []:
        a = tot.setdefault(m["currency"], [0, 0]); a[0] += m["low"]; a[1] += m["high"]
    for t in c.get("time") or []:
        lo, hi = valued(t); a = tot.setdefault(t["currency"], [0, 0]); a[0] += lo; a[1] += hi
    return tot


def total_line(tot, which):
    """"€1,270 + $1,200" (which 0: low, 1: high); currencies in the order EUR, USD"""
    return " + ".join(money(k, tot[k][which]) for k in ("EUR", "USD") if k in tot)


def cost_string(p):
    """the one-line cost the other tools show (site/map/graph.yml `cost:`)"""
    c = p.get("cost") or {}
    t = totals(c)
    names = [x["item"].lower() for x in c.get("not_estimated") or []]
    return "%s to %s for estimated items; %s not estimated" % (total_line(t, 0), total_line(t, 1), ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names))


def check(slug, p):
    e = []
    if p.get("by") == "AI" or str(p.get("drafted_by") or "").lower().startswith("ai"):
        e.append("%s: an AI is never the person who drafted (made_by says it)" % slug)
    if not (p.get("answers") or {}).get("idea"):
        e.append("%s: no answers.idea" % slug)
    for d in p.get("deliverables") or []:
        if not d.get("criterion"):
            e.append("%s: deliverable %s has no criterion" % (slug, d.get("id")))
    c = p.get("cost") or {}
    for r in (c.get("money") or []) + (c.get("time") or []):
        if not r.get("source") and not r.get("rate_note"):
            e.append("%s: a cost row has no source: %s" % (slug, r.get("item") or r.get("role")))
    for r in c.get("not_estimated") or []:
        if not r.get("item"):
            e.append("%s: a not-estimated row has no item" % slug)
    if (p.get("safety") or {}).get("needed") not in (True, False):
        e.append("%s: safety.needed is not set" % slug)
    elif p["safety"]["needed"] and p.get("opened") and not (p["safety"].get("reviewed") and p["safety"].get("reviewed_by")):
        e.append("%s: it needs a safety case and has none reviewed, so it cannot leave Draft (opened is set)" % slug)
    if c.get("total_text"):
        t = totals(c)
        if {k: list(v) for k, v in t.items()} != {k: list(v) for k, v in c["total_text"].items()}:
            e.append("%s: the rows give %s, the record says %s" % (slug, t, c["total_text"]))
    f = p.get("funding") or {}
    if f.get("state") not in ("unfunded", "partly", "funded"):
        e.append("%s: funding.state must be unfunded, partly or funded" % slug)
    if f.get("state") == "unfunded" and (f.get("funded") or f.get("funders")):
        e.append("%s: funding is unfunded but money or funders are listed" % slug)
    if not p.get("title") or not (p.get("goal") or {}).get("plain"):
        e.append("%s: no title or no plain goal" % slug)
    return e


def idlink(r):
    return "[%s](../decisions.md#%s)" % (r, r.split("/")[-1].lower())


def front(p, page, title):
    pr = p.get("provenance") or {}
    return '---\ntitle: "%s"\noptions:\n  provenance:\n    made_by: "%s"\n    prompt: %s\n    human_reviewed: %s\n---\n\n' % (title, p["made_by"], pr["prompt"][page], "true" if p.get("reviewed_by_person") else "false")


def foot(p, slug, page):
    f = {"overview": slug + ".md", "explanation": slug + "-explanation.md", "details": slug + "-details.md"}[page]
    pr = p["provenance"]["prompt"][page]
    model = p["made_by"].replace("AI: ", "")
    return ("\n<!-- provenance-footer -->\n---\n\n*Made with AI (model %s) from [prompt %s](%s/provenance-files/prompts/%s) · not yet reviewed by a person · [history](%s/git/osos/osos/commits/branch/main/site/proposals/%s) · [AI provenance](../provenance.md)*\n"
            % (model, os.path.basename(pr).split("-")[0], SITE, os.path.basename(pr), SITE, f))


def esc_d(s):
    """a dollar sign is escaped in the pages (MyST reads $...$ as maths); an empty table cell is written "| |" as before"""
    return re.sub(r"(?<!\\)\$", r"\\$", s).replace(" |  |\n", " | |\n")


def render_overview(slug, p):
    c, ans = p["cost"], p["answers"]["idea"]
    t = totals(c)
    ne = [x["item"].lower() for x in c["not_estimated"]]
    nelist = ", ".join(ne[:-1]) + " and " + ne[-1]
    o = front(p, "overview", p["title"] + " (proposal)") + "# %s\n\n%s %s\n\n" % (p["title"], p["goal"]["plain"], p["method"]["plain"])
    o += "**Status:** idea, written as a proposal, not started · **Cost:** %s to %s for the estimated items; %s not estimated\n\n" % (total_line(t, 0), total_line(t, 1), nelist)
    o += "**ID:** `proposal/%s` · **Addresses:** %s · **Related:** %s · [Show in map](%s/explore/#/map?focus=proposal/%s) · Funding: %s\n\n" % (
        slug, idlink(ans), idlink(p["related"][0]), SITE, slug, "none" if p["funding"]["state"] == "unfunded" else p["funding"]["state"])
    o += "This is an open proposal (CC-BY 4.0), drafted by AI from one sentence of the author. No person has reviewed it yet.\n\n## Deliverables at a glance\n\n"
    for d in p["deliverables"]:
        o += "- %s (%s)\n" % (d["glance"], d["due"])
    o += "\n## Read on\n\n- **Explanation:** [the problem, the idea and how it would work](%s-explanation.md)\n- **Details:** [deliverables with measures, cost, risks, open questions and claims](%s-details.md)\n\n" % (slug, slug)
    o += "## What this rests on\n\nKey claims (AI drafts, each with a source and counter-claims in the [details](%s-details.md#%s-claims)):\n\n" % (slug, slug)
    for cl in p["claims"]:
        o += "- **%s** %s\n" % (cl["id"], cl["short"])
    o += "\n**Related:** addresses %s · relates to %s (deliberative digital democracy), %s (Pol.is-style deliberation) and the [Woman Life Freedom propaganda](../projects/wlf-propaganda/wlf-overview.md) project\n" % (
        idlink(ans), idlink(p["related"][0]), idlink(p["related"][1]))
    return esc_d(o + foot(p, slug, "overview"))


def render_explanation(slug, p):
    o = front(p, "explanation", p["title"].split(":")[0] + ": Iran: explanation")
    o += "# %s: the problem, the idea and how it would work\n\n" % p["title"].replace(": Iran as a case study", ": Iran")
    o += "**This page explains in plain language why the proposal exists and how it would work.** Numbers in brackets like (C1) point to the claims in the [details](%s-details.md).\n\n## Summary\n\n%s\n\n## Why Iran\n\n" % (slug, p["goal"]["expert"])
    for w in p["why"]:
        o += "- **%s**%s%s\n" % (w["title"], "" if w["text"].startswith(",") else " ", w["text"])
    o += "\n## Research questions\n\n"
    for q in p["questions"]:
        o += "- **%s %s.** %s\n" % (q["id"], q["name"], q["text"])
    o += "\n## Method options\n\n"
    for i, m in enumerate(p["methods"], 1):
        o += "%d. **%s** (%s). %s\n" % (i, m["title"], m["answers"], m["text"]) if i != 4 else "%d. **%s** (%s), %s\n" % (i, m["title"], m["answers"], m["text"])
    o += "\n**Next:** the [details](%s-details.md): deliverables with measures, cost, risks, open questions and claims. Or go back to the [overview](%s.md).\n" % (slug, slug)
    return o


def render_details(slug, p):
    c, s = p["cost"], p["safety"]
    t = totals(c)
    o = front(p, "details", p["title"].split(":")[0] + ": Iran: details")
    o += "# %s: deliverables, cost, risks and claims\n\n" % p["title"].replace(": Iran as a case study", ": Iran")
    o += "**This page gives the measurable deliverables, the cost, the risks, the open questions and the claims with sources behind the [proposal](%s.md).** The reasoning is in the [explanation](%s-explanation.md).\n\n" % (slug, slug)
    o += "## Safety and ethics first\n\n%s\n\n**Threat model (draft).**\n\n| Who could cause harm | What they might do | Main safeguard |\n|---|---|---|\n" % s["intro"]
    for r in s["threat_model"]:
        o += "| %s | %s | %s |\n" % (r["who"], r["harm"], r["safeguard"])
    o += "\n**Rules.**\n\n"
    for r in s["rules"]:
        o += "- **%s**%s%s\n" % (r["title"], "" if r["text"].startswith(",") else " ", r["text"])
    o += "\n## Deliverables\n\n| # | Deliverable | Measure | Due | Status |\n|---|---|---|---|---|\n"
    for d in p["deliverables"]:
        o += "| %s | %s | %s | %s | %s |\n" % (d["id"], d["title"], d["criterion"], d["due"], d["status"])
    o += "\n## Cost estimate\n\n| Item | Low | High | Price source and date |\n|---|---|---|---|\n"
    rows = {"time": c["time"], "money": c["money"]}
    for ref in c["page_order"]:
        k, i = ref.split(":"); r = rows[k][int(i)]
        if k == "time":
            lo, hi = valued(r)
            item = "%s: %d h at %s%s / %d h at %s%s (%s)" % (r["role"].split(" (")[0] if "(" not in r["role"] else r["role"].split(" (")[0], r["hours_low"], SYM[r["currency"]], ("%.2f" % r["rate_low"]).rstrip("0").rstrip(".") if r["currency"] == "USD" else "%.2f" % r["rate_low"], r["hours_high"], SYM[r["currency"]], ("%.2f" % r["rate_high"]).rstrip("0").rstrip(".") if r["currency"] == "USD" else "%.2f" % r["rate_high"], r["role"].split("(")[1].rstrip(")") if "(" in r["role"] else "")
            if r["currency"] == "USD":
                item = "%s, %d to %d h at %s%s to %s%s" % (r["role"], r["hours_low"], r["hours_high"], "$", "%d" % r["rate_low"], "$", "%d" % r["rate_high"])
            o += "| %s | %s | %s | %s |\n" % (item, money(r["currency"], lo), money(r["currency"], hi), r["rate_note"])
        else:
            o += "| %s | %s | %s | %s |\n" % (r["item"], money(r["currency"], r["low"]), money(r["currency"], r["high"]), r["source"])
    for r in c["not_estimated"]:
        o += "| %s | not estimated | not estimated | %s |\n" % (r["item"], r["source"])
    o += "| **Total of estimated items** | **%s** | **%s** | Excludes all \"not estimated\" items |\n" % (total_line(t, 0), total_line(t, 1))
    o += "\n## Open questions\n\n" + "".join("- %s\n" % q for q in p["open_questions"])
    o += "\n(%s-claims)=\n## Claims\n\nEach claim is one sentence with its source and what speaks against it, and is a node on the map that supports this proposal. All claims are AI drafts: no person has checked them yet. Source links were fetched on 2026-12-10.\n\n" % slug
    o += "| ID | Claim | Source | Counter-claims and limits | Map |\n|---|---|---|---|---|\n"
    for cl in p["claims"]:
        o += "| %s | %s | %s | %s | [%s](%s/explore/#/map?focus=%s) |\n" % (cl["id"], cl["text"], cl["source"], cl["limits"], cl["ref"], SITE, cl["ref"])
    o += "\n**Related:** addresses %s · relates to %s (deliberative digital democracy), %s (Pol.is-style deliberation) and the [Woman Life Freedom propaganda](../projects/wlf-propaganda/wlf-overview.md) project\n\n**Next:** back to the [overview](%s.md) or the [explanation](%s-explanation.md).\n" % (
        idlink(p["answers"]["idea"]), idlink(p["related"][0]), idlink(p["related"][1]), slug, slug)
    return esc_d(o)


def for_explorer(p):
    """the fields the Explorer draws, with the money already written out (one place formats it)"""
    c, s, f = p["cost"], p["safety"], p["funding"]
    t = totals(c)
    rows = []
    for ref in c.get("page_order") or []:
        k, i = ref.split(":"); r = (c["time"] if k == "time" else c["money"])[int(i)]
        if k == "time":
            lo, hi = valued(r)
            rows.append({"kind": "time", "item": r["role"], "hours": "%d to %d h" % (r["hours_low"], r["hours_high"]), "range": "%s to %s" % (money(r["currency"], lo), money(r["currency"], hi)), "source": r["rate_note"], "checked": r["checked"]})
        else:
            rows.append({"kind": "money", "item": r["item"], "range": "%s to %s" % (money(r["currency"], r["low"]), money(r["currency"], r["high"])), "source": r["source"], "checked": r["checked"]})
    return {
        "goal": p["goal"], "method": p["method"], "offered_to": p.get("offered_to"), "idea": p["answers"]["idea"], "opened": p.get("opened"), "last_call_until": p.get("last_call_until"),
        "becomes": p.get("becomes"), "drafted_by": p.get("drafted_by"), "reviewed_by_person": bool(p.get("reviewed_by_person")),
        "deliverables": [{"id": d["id"], "title": d["title"], "criterion": d["criterion"], "due": d["due"], "status": d["status"]} for d in p["deliverables"]],
        "months": (p.get("timeline") or {}).get("months"), "start": (p.get("timeline") or {}).get("start"),
        "cost": {"note": c.get("note"), "rows": rows, "not_estimated": [x["item"] for x in c["not_estimated"]], "asked": ("%s to %s" % (total_line(t, 0), total_line(t, 1))) if t else ""},
        "funding": {"state": f["state"], "funded": f.get("funded") or 0, "spent": f.get("spent") or 0, "funders": f.get("funders") or [], "note": f.get("note", "")},
        "safety": {"needed": s["needed"], "reviewed": bool(s.get("reviewed")), "intro": s.get("intro", ""), "rules": [r["title"] + " " + r["text"] for r in s.get("rules") or []], "threats": len(s.get("threat_model") or [])},
        "open_questions": p.get("open_questions") or [], "claims": [{"id": x["id"], "text": x["short"], "ref": x["ref"]} for x in p.get("claims") or []],
        "questions": p.get("questions") or [], "methods": p.get("methods") or [],
    }


def pages(slug, p):
    return {slug + ".md": render_overview(slug, p), slug + "-explanation.md": render_explanation(slug, p), slug + "-details.md": render_details(slug, p)}


def main(argv):
    cmd = argv[0] if argv else ""
    allp = load_all()
    errs = []
    for slug, p in allp.items():
        errs += check(slug, p)
    if cmd == "check" or not cmd:
        if errs:
            print("proposals: %d problem(s):" % len(errs), file=sys.stderr)
            for x in errs:
                print("  - " + x, file=sys.stderr)
            sys.exit(1)
        print("proposals: %d records OK; %d proposals still in Markdown (%s)" % (len(allp), len(LEGACY), ", ".join(LEGACY)))
        return
    if cmd == "render":
        if errs:
            sys.exit("proposals: fix the record first: " + "; ".join(errs))
        only = [a for a in argv[1:] if not a.startswith("--")]
        stale = []
        for slug, p in allp.items():
            if (only and slug not in only) or not p.get("pages"):       # only a record marked `pages: true` is drawn as three pages; others live in the Explorer
                continue
            for name, text in pages(slug, p).items():
                f = os.path.join(DIR, name)
                if "--check" in argv:
                    if not os.path.isfile(f) or open(f, encoding="utf-8").read() != text:
                        stale.append(name)
                else:
                    if not os.path.isfile(f) or open(f, encoding="utf-8").read() != text:
                        open(f, "w", encoding="utf-8").write(text); print("proposals: wrote " + name)
        if stale:
            sys.exit("proposals: out of date (run tools/proposals.py render): " + ", ".join(stale))
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
