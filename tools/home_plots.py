#!/usr/bin/env python3
"""Fill the three small plots on the home (rung 1) from real files, at build time. No numbers are typed here.
Usage: home_plots.py <built en/index.html> <api/finances.json>
  open science  : entries by kind in site/decisions.md (headings "### Q-001 · Question · open"; all dated 2026-12-09, so by kind, not over time)
  open source   : commits per day from `git log` of this repository
  OSOS          : money spent per project = tasks.projects[].total_eur_excl_server in finances.json (author's active time + subscription fee
                  + AI billed per token; AI covered by the fee is NOT added; Git-history hours are activity, never money)
Science has no real data on the platform, so it gets no plot. A missing source leaves its plot out."""
import html, json, re, subprocess, sys, collections, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
page, fin = sys.argv[1:3]

def days_bars(counts, label, unit, caption, aria_what):
    """Thin vertical bars on a baseline, one per day. Values labelled on top; the exact day is in each bar's title."""
    items = sorted(counts.items())
    if not items: return ""
    mx = max(v for _, v in items); total = sum(v for _, v in items)
    bw, gap, base, top = 22, 6, 42, 12
    x0 = 2; out = []
    for i, (d, v) in enumerate(items):
        h = max(2, (base - top) * v / mx); x = x0 + i * (bw + gap)
        out.append(f'<rect x="{x}" y="{base - h:.1f}" width="{bw}" height="{h:.1f}" rx="3" class="m"><title>{d}: {v} {unit}</title></rect>')
        out.append(f'<text x="{x + bw / 2}" y="{base - h - 3:.1f}" text-anchor="middle" class="v">{v}</text>')
        if i in (0, len(items) - 1):
            out.append(f'<text x="{x + bw / 2}" y="{base + 11}" text-anchor="{"start" if i == 0 else "end"}" class="t" dx="{-bw / 2 if i == 0 else bw / 2}">{d[5:].replace("-", "/")}</text>')
    xr = x0 + len(items) * (bw + gap) + 14
    out.append(f'<line x1="0" x2="{xr - 10}" y1="{base}" y2="{base}" class="ax"/>')
    out.append(f'<text x="{xr}" y="{base - 14}" class="big">{total}</text><text x="{xr}" y="{base - 2}" class="t">{label}</text>')
    aria = f'{aria_what}: ' + ", ".join(f"{d} {v}" for d, v in items) + f". Total {total}."
    return fig(aria, "".join(out), caption)

def fig(aria, body, caption, hgt=58):
    return (f'<figure class="plot"><svg viewBox="0 0 240 {hgt}" role="img" aria-label="{html.escape(aria)}">{body}</svg>'
            f'<figcaption>{html.escape(caption)}</figcaption></figure>')

def hbars(rows, unit_label, none_label):
    """Horizontal bars, one row per name, value written at the end of the bar. rows: (name, value). 0 -> none_label."""
    mx = max(v for _, v in rows) or 1; out = []; aria = []
    for i, (n, v) in enumerate(rows):
        y = 2 + i * 19
        out.append(f'<text x="0" y="{y + 11}" class="t2">{html.escape(n)}</text>')
        if v > 0:
            w = max(2, 96 * v / mx)
            out.append(f'<rect x="84" y="{y + 1}" width="{w:.1f}" height="12" rx="3" class="m"><title>{html.escape(n)}: {v:,.0f} {unit_label}</title></rect>')
            out.append(f'<text x="{84 + w + 5:.1f}" y="{y + 11}" class="v">{v:,.0f}</text>')
            aria.append(f"{n} {v:,.0f} {unit_label}".strip())
        else:
            out.append(f'<text x="86" y="{y + 11}" class="t">{none_label}</text>'); aria.append(f"{n} {none_label}")
    out.append(f'<line x1="84" x2="84" y1="0" y2="{2 + len(rows) * 19 - 4}" class="ax"/>')
    return "".join(out), aria

def decisions():
    t = open(os.path.join(ROOT, "site/decisions.md"), encoding="utf-8").read()
    c = collections.Counter(re.findall(r"^### [QPID]-\d+ · (\w+) · ", t, re.M))
    if not c: return ""
    rows = [("Decisions", c["Decision"]), ("Ideas", c["Idea"]), ("Questions", c["Question"]), ("Problems", c["Problem"] + c["Issue"])]
    body, aria = hbars(rows, "", "none")
    return fig(f"Entries in the public decisions log, {sum(c.values())} in all: " + ", ".join(aria), body,
               f"The public log holds {sum(c.values())} entries: every decision, idea and open question, with its history.", 2 + len(rows) * 19)

def commits():
    r = subprocess.run(["git", "-C", ROOT, "log", "--format=%ad", "--date=short"], capture_output=True, text=True)
    c = collections.Counter(r.stdout.split())
    return days_bars(c, "commits", "commits", "Commits per day in this repository, each one kept with who and why", "Commits per day")

def costs():
    try: d = json.load(open(fin, encoding="utf-8"))
    except Exception: return ""
    names = {"osos": "OSOS platform", "wlf-propaganda": "Propaganda study", "video-explanations": "Videos", "collaborative-editor": "Editor", "dev-dashboard": "AI workbench"}
    cur = d.get("settings", {}).get("currency", "EUR")
    rows = [(names.get(p["project"], p["title"]), p["total_eur_excl_server"]) for p in (d.get("tasks") or {}).get("projects", []) if p.get("total_eur_excl_server") is not None]
    if not rows: return ""
    rows.sort(key=lambda r: -r[1])
    body, aria = hbars(rows, cur, "not measured yet")
    return fig("Money spent so far per project: " + ", ".join(aria), body,
               f"Money spent so far per project, {cur}: the author's active time and the subscription fee. AI use covered by the fee is not added. Server: not given yet.", 2 + len(rows) * 19)

h = open(page, encoding="utf-8").read()
for key, fn in (("open-science", decisions), ("open-source", commits), ("osos", costs), ("infrastructure", commits), ("measurement", costs)):   # the first three: old home; the last two: the five-schools home
    try: svg = fn()
    except Exception as e: print("home_plots: skipped", key, e); svg = ""
    h = h.replace(f"<!--plot:{key}-->", svg)
open(page, "w", encoding="utf-8").write(h)
print("home_plots: done")
