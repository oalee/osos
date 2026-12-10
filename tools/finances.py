#!/usr/bin/env python3
"""OSOS public finances (docs/DESIGN.md section 10, docs/JOURNEY-WLF.md item 6).

  finances.py hours       estimate the author's hours per project per day from Git history -> site/finances/<slug>.hours.yml
  finances.py check       validate settings.yml and every ledger (exit 1 on a problem)
  finances.py [DIST]      check, then write DIST/api/finances.json  (DIST default: site/_build/html)
  finances.py --self-test

Data (all in Git, site/finances/): settings.yml (author_hourly_rate, currency; null = "not given yet"),
<slug>.yml (hand-written ledger, `entries`), <slug>.hours.yml (written by `hours`, never edit by hand).
One file per project, not one big file: each project's ledger has its own history and owner, a project that moves
to its own repository takes its file along, and a merge conflict stays inside one project.

Entry: date, kind (subscription|server|hours|other), item, amount (number or null), currency (or null = settings),
period (month|once), source (link or note, required), estimate (true|false); hours entries also hours, rate.
A monthly cost is one line per month. Unknown numbers are null and are published as null: money is never guessed.

Hours method: every commit time of a project's repository is sorted; commits less than 2 hours apart belong to one
session; a session counts (last commit - first commit) + 30 minutes for the work before the first commit; a session
belongs to the day it started (local time of the commit). Always `estimate: true`: it counts time AI agents and the
author spent in the repository, not hours the author worked. Repos: this repository (project osos) and
/home/al/claude/osos-projects/<slug> (other projects). Stdlib + PyYAML.
"""
import datetime, json, os, subprocess, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "site", "finances")
PROJECTS = "/home/al/claude/osos-projects"
KINDS = ("subscription", "server", "hours", "other")
GAP = datetime.timedelta(hours=2)
START = datetime.timedelta(minutes=30)
METHOD = ("Commits less than 2 hours apart form one session. A session counts the time from its first to its last commit "
          "plus 30 minutes for the work before the first commit, and belongs to the day it started. This counts time in the "
          "repository (the author and AI agents working for the author), not paid time. It is an estimate.")


def load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def slugs():
    return sorted(f[:-4] for f in os.listdir(DIR) if f.endswith(".yml") and f != "settings.yml" and not f.endswith(".hours.yml"))


def repo_of(slug):
    return ROOT if slug == "osos" else os.path.join(PROJECTS, slug)


def commit_times(repo):
    out = subprocess.run(["git", "-C", repo, "log", "--format=%cI"], capture_output=True, text=True, timeout=60).stdout.split()
    return sorted(datetime.datetime.fromisoformat(t) for t in out)


def sessions(times):
    res, cur = [], []
    for t in times:
        if cur and t - cur[-1] >= GAP:
            res.append(cur); cur = []
        cur.append(t)
    if cur:
        res.append(cur)
    return res


def day_hours(times):
    days = {}
    for s in sessions(times):
        h = ((s[-1] - s[0]) + START).total_seconds() / 3600
        d = s[0].date().isoformat()
        e = days.setdefault(d, {"hours": 0.0, "sessions": 0, "commits": 0})
        e["hours"] += h; e["sessions"] += 1; e["commits"] += len(s)
    return days


def write_hours():
    for slug in slugs():
        repo = repo_of(slug)
        if not os.path.isdir(os.path.join(repo, ".git")):
            print("finances: no repository for %s at %s, skipped" % (slug, repo)); continue
        days = day_hours(commit_times(repo))
        entries = [{"date": d, "project": slug, "kind": "hours", "item": "Author and AI-agent time in the repository",
                    "hours": round(v["hours"], 2), "rate": None, "amount": None, "currency": None, "period": "once",
                    "source": "Git history of the project repository: %d commits in %d sessions" % (v["commits"], v["sessions"]),
                    "estimate": True} for d, v in sorted(days.items())]
        with open(os.path.join(DIR, slug + ".hours.yml"), "w", encoding="utf-8") as f:
            f.write("# Written by tools/finances.py hours. Do not edit by hand. Method: " + METHOD + "\n")
            f.write("method: " + json.dumps(METHOD) + "\n")
            f.write("entries:\n")
            for e in entries:
                f.write("  - " + json.dumps(e) + "\n")
        print("finances: %s: %d days, %.1f hours (estimate)" % (slug, len(entries), sum(e["hours"] for e in entries)))


def check_entry(e, where, errs, hours_file=False):
    def bad(m): errs.append("%s: %s" % (where, m))
    if not isinstance(e, dict):
        return bad("entry is not a mapping")
    try:
        datetime.date.fromisoformat(str(e.get("date")))
    except ValueError:
        bad("date must be YYYY-MM-DD")
    if e.get("kind") not in KINDS: bad("kind must be one of %s" % ", ".join(KINDS))
    if not e.get("item"): bad("item is required")
    if e.get("period") not in ("month", "once"): bad("period must be month or once")
    if not e.get("source"): bad("source (link or note) is required")
    if not isinstance(e.get("estimate"), bool): bad("estimate must be true or false")
    for k in ("amount", "hours", "rate"):
        v = e.get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
            bad("%s must be a number >= 0 or null" % k)
    if e.get("kind") == "hours" and e.get("hours") is None: bad("an hours entry needs hours")
    if e.get("amount") is not None and e.get("currency") is None and settings_currency is None:
        bad("amount given but no currency (set currency on the entry or in settings.yml)")
    if e.get("amount") is not None and e.get("estimate") is False and not e.get("source"): bad("evidence needed")


settings_currency = None


def collect():
    """Returns (settings, {slug: (meta, entries)}, errors)."""
    global settings_currency
    errs = []
    st = load(os.path.join(DIR, "settings.yml"))
    rate, cur = st.get("author_hourly_rate"), st.get("currency")
    settings_currency = cur
    calc = None
    cm, ch = st.get("contract_monthly"), st.get("contract_hours_per_week")
    if rate is None and cm is not None and ch:
        hpm = ch * 52 / 12
        rate = round(cm / hpm, 2)
        calc = {"contract_monthly": cm, "hours_per_week": ch, "hours_per_month": round(hpm, 2), "rate": rate}
    if rate is not None and (isinstance(rate, bool) or not isinstance(rate, (int, float)) or rate < 0): errs.append("settings: author_hourly_rate must be a number or null")
    if rate is not None and not cur: errs.append("settings: a rate needs a currency")
    projects = {}
    for slug in slugs():
        d = load(os.path.join(DIR, slug + ".yml"))
        if d.get("project") != slug: errs.append("%s.yml: project must be %s" % (slug, slug))
        ents = list(d.get("entries") or [])
        for i, e in enumerate(ents): check_entry(e, "%s.yml entry %d" % (slug, i + 1), errs)
        hp = os.path.join(DIR, slug + ".hours.yml")
        hents = list(load(hp).get("entries") or []) if os.path.exists(hp) else []
        for i, e in enumerate(hents): check_entry(e, "%s.hours.yml entry %d" % (slug, i + 1), errs)
        for e in ents + hents:
            if isinstance(e, dict) and e.get("project", slug) != slug: errs.append("%s: entry in the wrong project ledger" % slug)
        projects[slug] = (d, ents, hents)
    return {"author_hourly_rate": rate, "currency": cur, "currency_note": st.get("currency_note"), "role": st.get("role"),
            "calculation": calc}, projects, errs


def r2(x): return round(x + 1e-9, 2)


def build_json():
    st, projects, errs = collect()
    if errs:
        sys.exit("finances: ledger problems:\n  " + "\n  ".join(errs))
    out = []
    for slug, (meta, ents, hents) in projects.items():
        lines = []
        for e in ents:
            lines.append({"date": str(e["date"]), "month": str(e["date"])[:7], "kind": e["kind"], "item": e["item"], "amount": e.get("amount"),
                          "currency": e.get("currency") or st["currency"], "period": e["period"], "hours": e.get("hours"), "rate": e.get("rate"),
                          "source": e["source"], "estimate": e["estimate"], "days": None})
        months = {}
        for e in hents:
            m = months.setdefault(str(e["date"])[:7], {"hours": 0.0, "days": 0, "source": set()})
            m["hours"] += e["hours"]; m["days"] += 1
        for m, v in sorted(months.items()):
            rate = st["author_hourly_rate"]
            lines.append({"date": m, "month": m, "kind": "hours", "item": "Author and AI-agent time in the repository (%d active days)" % v["days"],
                          "amount": r2(v["hours"] * rate) if rate is not None else None, "currency": st["currency"], "period": "month",
                          "hours": r2(v["hours"]), "rate": rate, "days": v["days"], "estimate": True,
                          "source": "Git history of the project repository, method above (daily estimates in site/finances/%s.hours.yml)" % slug})
        lines.sort(key=lambda l: (l["month"], l["kind"], l["item"]))
        ms = {}
        for l in lines:
            m = ms.setdefault(l["month"], {"month": l["month"], "hours": 0.0, "by_kind": {k: {"amount": 0.0, "unknown": 0} for k in KINDS}, "currencies": set()})
            if l["hours"] is not None: m["hours"] += l["hours"]
            b = m["by_kind"][l["kind"]]
            if l["amount"] is None: b["unknown"] += 1
            else: b["amount"] += l["amount"]; m["currencies"].add(l["currency"])
        mlist, tot = [], {"hours": 0.0, "amount": 0.0, "unknown": 0, "by_kind": {k: {"amount": 0.0, "unknown": 0} for k in KINDS}}
        for k in sorted(ms):
            m = ms[k]
            amount = sum(b["amount"] for b in m["by_kind"].values()); unk = sum(b["unknown"] for b in m["by_kind"].values())
            mlist.append({"month": k, "hours": r2(m["hours"]), "amount": r2(amount), "unknown": unk,
                          "by_kind": {kk: {"amount": r2(b["amount"]), "unknown": b["unknown"]} for kk, b in m["by_kind"].items()}})
            tot["hours"] += m["hours"]; tot["amount"] += amount; tot["unknown"] += unk
            for kk, b in m["by_kind"].items(): tot["by_kind"][kk]["amount"] += b["amount"]; tot["by_kind"][kk]["unknown"] += b["unknown"]
        tot["hours"] = r2(tot["hours"]); tot["amount"] = r2(tot["amount"])
        for b in tot["by_kind"].values(): b["amount"] = r2(b["amount"])
        out.append({"slug": slug, "title": meta.get("title") or slug, "page": meta.get("page"), "lines": lines, "months": mlist, "total": tot})
    return {"note": "Public finances per project (docs/DESIGN.md section 10). amount null means not given yet; money is never guessed. Hours are estimates from Git history.",
            "settings": st, "method": METHOD, "kinds": list(KINDS), "projects": out}


def main(argv):
    if argv and argv[0] == "hours":
        return write_hours()
    if argv and argv[0] == "check":
        _, _, errs = collect()
        print("\n".join(errs) or "finances: ledger ok"); sys.exit(1 if errs else 0)
    if argv and argv[0] == "--self-test":
        t = [datetime.datetime(2026, 1, 1, 10, 0) + datetime.timedelta(minutes=m) for m in (0, 60, 300)]
        d = day_hours(t)["2026-01-01"]
        assert d["sessions"] == 2 and abs(d["hours"] - (1 + 0.5 + 0.5)) < 1e-9, d
        errs = []; check_entry({"date": "2026-01-01", "kind": "x"}, "t", errs); assert len(errs) >= 4
        print("finances: self-test ok"); return
    dist = argv[0] if argv else os.path.join(ROOT, "site", "_build", "html")
    data = build_json()
    try:
        commit = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip() or None
    except Exception:
        commit = None
    data = {"generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "commit": commit, **data}
    os.makedirs(os.path.join(dist, "api"), exist_ok=True)
    with open(os.path.join(dist, "api", "finances.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    print("finances: wrote %s/api/finances.json (%d projects)" % (dist, len(data["projects"])))


if __name__ == "__main__":
    main(sys.argv[1:])
