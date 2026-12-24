#!/usr/bin/env python3
"""OSOS public finances (docs/DESIGN.md section 10, docs/JOURNEY-WLF.md item 6).

  finances.py hours       estimate the author's hours per project per day from Git history -> site/finances/<slug>.hours.yml
  finances.py tokens      count AI tokens per day x model x (main session | subagent) from Claude Code transcripts -> site/finances/ai-usage.yml
  finances.py tasks       cost per task (ticket): author time, AI tokens, who paid -> site/finances/tasks.yml (run after tokens)
  finances.py check       validate settings.yml and every ledger (exit 1 on a problem)
  finances.py [DIST]      check, then write DIST/api/finances.json  (DIST default: site/_build/staging/html)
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
import csv, datetime, glob, json, os, subprocess, sys
import yaml
if __package__:
    from . import brand
else:
    import brand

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
        return brand.expand(yaml.safe_load(f)) or {}


def slugs():
    auxiliary = {"settings.yml", "ai-prices.yml", "ai-usage.yml", "task-map.yml", "tasks.yml", "visits.yml"}
    return sorted(f[:-4] for f in os.listdir(DIR) if f.endswith(".yml") and f not in auxiliary and not f.endswith(".hours.yml"))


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


def commit_list(repo):
    """[(short hash, commit time)] sorted by time. Only hash and time are read: no author, no message."""
    out = subprocess.run(["git", "-C", repo, "log", "--abbrev=7", "--format=%h %cI"], capture_output=True, text=True, timeout=60).stdout.split("\n")
    rows = [l.split(" ", 1) for l in out if l.strip()]
    return sorted((datetime.datetime.fromisoformat(t), h) for h, t in rows)


def work_sessions(slug, rate):
    """The work sessions of a project (same rule as sessions()): id, date, start, end, hours, amount (hours x rate, estimate) and
    the commits of each. Written to api/commit-costs.json and into the project's block of api/finances.json (docs/CONNECTIONS.md K5)."""
    repo = repo_of(slug)
    if not os.path.isdir(os.path.join(repo, ".git")):
        return []
    res, cur = [], []
    for t, h in commit_list(repo):
        if cur and t - cur[-1][0] >= GAP:
            res.append(cur); cur = []
        cur.append((t, h))
    if cur:
        res.append(cur)
    out, perday = [], {}
    for sess in res:
        hours = ((sess[-1][0] - sess[0][0]) + START).total_seconds() / 3600
        day = sess[0][0].date().isoformat()
        perday[day] = perday.get(day, 0) + 1
        out.append({"id": "%s-%s-%d" % (slug, day, perday[day]), "date": day, "start": sess[0][0].isoformat(), "end": sess[-1][0].isoformat(),
                    "hours": round(hours, 2), "amount": round(hours * rate, 2) if rate is not None else None,
                    "commits": [h for _, h in sess]})
    return out[::-1]    # newest first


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


# ---- AI token usage (privacy: only numbers are read from the transcripts) -------------------------------------------
TRANSCRIPTS = "/home/al/.claude/projects/-home-al-claude"
TKEYS = ("input", "cache_write_5m", "cache_write_1h", "cache_read", "output")


def request_cost(m, u):
    """API-equivalent USD of one request at list prices. m = model prices, u = token dict."""
    p = m
    lc = m.get("long_context")
    if lc and u["input"] + u["cache_write_5m"] + u["cache_write_1h"] + u["cache_read"] > lc["threshold"]:
        p = lc
    return sum(u[k] * p[k] for k in TKEYS) / 1e6


def billing_rules():
    """settings.yml ai_billing -> (default, rules). A rule: {billing: api, from: DATE, to: DATE, source: main|subagent, model: id}; every key but billing is optional;
    the last matching rule wins; usage that matches none is billed as the default (subscription)."""
    b = load(os.path.join(DIR, "settings.yml")).get("ai_billing") or {}
    return b.get("default") or "subscription", list(b.get("rules") or [])


def billing_of(day, model, source, cfg):
    default, rules = cfg
    out = default
    for r in rules:
        if r.get("from") and str(day) < str(r["from"]): continue
        if r.get("to") and str(day) > str(r["to"]): continue
        if r.get("source") and r["source"] != source: continue
        if r.get("model") and r["model"] != model: continue
        out = r["billing"]
    return out


def role_of(source, model):
    if source == "main":
        return "coordinator"
    return "reviewer" if "fable" in (model or "") else "builder"


def agent_description(path):
    """The short task label the coordinator gave a subagent (meta.json `description`): a public label, nothing else is read."""
    try:
        with open(path[:-len(".jsonl")] + ".meta.json", encoding="utf-8") as f:
            d = json.load(f).get("description")
        return d if isinstance(d, str) else None
    except (OSError, ValueError):
        return None


def scan_transcripts(root=TRANSCRIPTS):
    """Reads ONLY timestamp, message.model, message.usage, requestId from each line; one count per requestId.
    Returns {requestId-or-None-key: (date, model, source, tokens)}. Never touches or keeps any text."""
    reqs, anon = {}, []
    for path in glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True):
        source = "subagent" if os.sep + "subagents" + os.sep in path else "main"
        desc = agent_description(path) if source == "subagent" else None
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                msg = o.get("message") if isinstance(o, dict) else None
                u = msg.get("usage") if isinstance(msg, dict) else None
                if not isinstance(u, dict) or not o.get("timestamp"):
                    continue
                model = msg.get("model")
                if not model or model.startswith("<"):
                    continue  # synthetic entries, no real request
                cc = u.get("cache_creation") or {}
                w5, w1 = cc.get("ephemeral_5m_input_tokens"), cc.get("ephemeral_1h_input_tokens")
                total_w = u.get("cache_creation_input_tokens") or 0
                if w5 is None and w1 is None:
                    w5, w1 = total_w, 0
                else:
                    w5, w1 = w5 or 0, w1 or 0
                t = {"input": u.get("input_tokens") or 0, "cache_write_5m": w5, "cache_write_1h": w1,
                     "cache_read": u.get("cache_read_input_tokens") or 0, "output": u.get("output_tokens") or 0}
                try:
                    ts = datetime.datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).astimezone()
                    day = ts.date().isoformat()
                except ValueError:
                    continue
                rid = o.get("requestId")
                rec = (day, model, source, t, ts, desc)
                if not rid:
                    anon.append(rec); continue
                old = reqs.get(rid)
                if old:  # streamed duplicates of one request: keep the largest count of each type
                    t = {k: max(t[k], old[3][k]) for k in TKEYS}
                    rec = (old[0], old[1], old[2], t, old[4], old[5])
                reqs[rid] = rec
    return list(reqs.values()) + anon


def write_tokens():
    prices = load(os.path.join(DIR, "ai-prices.yml"))
    rows, unpriced = {}, set()
    cfg = billing_rules()
    for day, model, source, t, *_ in scan_transcripts():
        r = rows.setdefault((day, model, source), {"requests": 0, **{k: 0 for k in TKEYS}, "cost_usd": 0.0})
        r["requests"] += 1
        for k in TKEYS: r[k] += t[k]
        mp = prices["models"].get(model)
        if mp: r["cost_usd"] += request_cost(mp, t)
        else: unpriced.add(model)
    out = []
    for (day, model, source) in sorted(rows):
        r = rows[(day, model, source)]
        out.append({"date": day, "model": model, "source": source, "role": role_of(source, model), "billing": billing_of(day, model, source, cfg), "requests": r["requests"],
                    **{k: r[k] for k in TKEYS}, "cost_usd": round(r["cost_usd"], 4) if model in prices["models"] else None})
    with open(os.path.join(DIR, "ai-usage.yml"), "w", encoding="utf-8") as f:
        f.write("# Written by tools/finances.py tokens. Do not edit by hand. Only numbers: no text, no file names, no session ids.\n")
        f.write("# Counted once per API request. cost_usd is API-equivalent at list prices (ai-prices.yml), an estimate.\n")
        f.write("# billing: subscription = covered by the flat fee, the list-price value is information and is never money spent; api = pay per token, the cost is money spent. Rules: settings.yml ai_billing.\n")
        f.write("project: osos\n")
        f.write("attribution: \"All of this work is counted for project osos unless clearly otherwise.\"\n")
        f.write("source: \"Claude Code session transcripts (main sessions and subagents), usage fields only\"\n")
        f.write("generated: \"%s\"\n" % datetime.date.today().isoformat())
        f.write("rows:\n")
        for e in out: f.write("  - " + json.dumps(e) + "\n")
    tot = sum(sum(e[k] for k in TKEYS) for e in out)
    print("finances: ai-usage.yml: %d rows, %d requests, %d tokens, API-equivalent %.2f USD%s" % (
        len(out), sum(e["requests"] for e in out), tot, sum(e["cost_usd"] or 0 for e in out),
        (", unpriced models: " + ", ".join(sorted(unpriced))) if unpriced else ""))


def ai_block():
    """The `ai` part of finances.json: rows, prices, totals, comparison with the subscription."""
    up, pp = os.path.join(DIR, "ai-usage.yml"), os.path.join(DIR, "ai-prices.yml")
    if not (os.path.exists(up) and os.path.exists(pp)):
        return None
    u, p = load(up), load(pp)
    fx = p["fx"]["usd_per_eur"]
    rows = []
    for r in u.get("rows") or []:
        r = dict(r); r["cost_eur"] = round(r["cost_usd"] / fx, 4) if r.get("cost_usd") is not None else None
        r["tokens"] = sum(r[k] for k in TKEYS)
        rows.append(r)
    def agg(keyf):
        d = {}
        for r in rows:
            a = d.setdefault(keyf(r), {"requests": 0, "tokens": 0, "cost_usd": 0.0, **{k: 0 for k in TKEYS}})
            a["requests"] += r["requests"]; a["tokens"] += r["tokens"]; a["cost_usd"] += r["cost_usd"] or 0
            for k in TKEYS: a[k] += r[k]
        for a in d.values():
            a["cost_usd"] = round(a["cost_usd"], 2); a["cost_eur"] = round(a["cost_usd"] / fx, 2)
        return d
    def split(bill):
        v = round(sum(r["cost_usd"] or 0 for r in rows if r.get("billing", "subscription") == bill), 2)
        return v, round(v / fx, 2)
    api_usd, api_eur = split("api"); cov_usd, cov_eur = split("subscription")
    return {"project": u.get("project"), "attribution": u.get("attribution"), "source": u.get("source"), "generated": u.get("generated"),
            "prices": p, "rows": rows, "total": ({**agg(lambda r: "all")["all"], "api_usd": api_usd, "api_eur": api_eur, "covered_usd": cov_usd, "covered_eur": cov_eur,
                      "note": "cost_usd/cost_eur are list-price values. Only api_* is money spent; covered_* is covered by the flat subscription and is information only."} if rows else None),
            "by_day": [{"date": k, **v} for k, v in sorted(agg(lambda r: r["date"]).items())],
            "by_model": [{"model": k, "name": (p["models"].get(k) or {}).get("name", k), **v} for k, v in sorted(agg(lambda r: r["model"]).items(), key=lambda kv: -kv[1]["cost_usd"])],
            "by_role": [{"role": k, **v} for k, v in sorted(agg(lambda r: r["role"]).items())],
            "by_day_role": [{"date": k[0], "role": k[1], **v} for k, v in sorted(agg(lambda r: (r["date"], r["role"])).items())]}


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
    pb = e.get("paid_by")
    if pb is not None:
        if not (isinstance(pb, list) and pb and all(isinstance(x, dict) and x.get("payer") and isinstance(x.get("share"), (int, float)) for x in pb)) or abs(sum(x["share"] for x in pb) - 1) > 1e-6:
            bad("paid_by must be a list of {payer, share} with shares adding up to 1")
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
    if st.get("rate_basis") not in (None, "placeholder", "method"): errs.append("settings: rate_basis must be placeholder or method")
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
    return {"author_hourly_rate": rate, "currency": cur, "currency_note": st.get("currency_note"), "rate_basis": st.get("rate_basis"), "rate_idea": st.get("rate_idea"), "role": st.get("role"), "payers": st.get("payers"),
            "calculation": calc}, projects, errs


def r2(x): return round(x + 1e-9, 2)


def pay_default(st, kind):
    p = st.get("payers") or {}
    key = {"hours": "time", "subscription": "ai", "server": "server"}.get(kind)
    return p.get(key) or [{"payer": "the author", "share": 1}]


def tasks_block():
    path = os.path.join(DIR, "tasks.yml")
    return load(path) if os.path.exists(path) else None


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
                          "source": e["source"], "estimate": e["estimate"], "days": None,
                          "paid_by": e.get("paid_by") or pay_default(st, e["kind"])})
        months = {}
        for e in hents:
            m = months.setdefault(str(e["date"])[:7], {"hours": 0.0, "days": 0, "source": set()})
            m["hours"] += e["hours"]; m["days"] += 1
        for m, v in sorted(months.items()):
            rate = st["author_hourly_rate"]
            lines.append({"date": m, "month": m, "kind": "hours", "item": "Author and AI-agent time in the repository (%d active days)" % v["days"],
                          "amount": r2(v["hours"] * rate) if rate is not None else None, "currency": st["currency"], "period": "month",
                          "hours": r2(v["hours"]), "rate": rate, "days": v["days"], "estimate": True,
                          "source": "Git history of the project repository, method above (daily estimates in site/finances/%s.hours.yml)" % slug,
                          "paid_by": pay_default(st, "hours")})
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
        out.append({"slug": slug, "title": meta.get("title") or slug, "page": meta.get("page"), "lines": lines, "months": mlist, "total": tot,
                    "repo": "osos/" + slug, "sessions": work_sessions(slug, st["author_hourly_rate"])})
    return {"note": "Public finances per project (docs/DESIGN.md section 10). amount null means not given yet; money is never guessed. Hours are estimates from Git history.",
            "settings": st, "method": METHOD, "kinds": list(KINDS), "projects": out}


# ---- Cost per task (ticket) ---------------------------------------------------------------------------------------
MIN_GAP = datetime.timedelta(minutes=20)
LEAD = datetime.timedelta(minutes=3)
HOUR = datetime.timedelta(hours=1)
TASKS_METHOD = (
    "Author time: only the timestamps of the author's own typed messages in the coordinator sessions are used (no text). Messages less than "
    "20 minutes apart belong to one session and the whole gap counts as active time; a message that starts a session counts 3 minutes of "
    "reading and writing before it. AI tokens: every API request of a subagent is counted for the ticket its task label maps to "
    "(site/finances/task-map.yml, hand-editable; guess: true marks an uncertain match). Coordinator requests and the author's active time "
    "cannot be tied to one ticket, so each hour is split equally among the tickets that had an agent or log entry running in that hour; "
    "an hour with none goes to 'coordination (general)'. All such splits are estimates. AI usage is of two kinds: "
    "covered by the flat subscription (its list-price value is shown as information and is never added to money spent; only the monthly fee counts) "
    "or billed per token by the API (that cost is money spent). The rule is in settings.yml ai_billing. The server cost is not given yet and is never guessed.")
GENERAL = "general"
UNASSIGNED = "unassigned"


def hour_floor(t):
    return t.replace(minute=0, second=0, microsecond=0)


def author_intervals(root=TRANSCRIPTS):
    """Active intervals of the author. Reads ONLY type, origin.kind, isMeta, isCompactSummary and timestamp of main-session lines."""
    ts = set()
    for path in glob.glob(os.path.join(root, "*.jsonl")):
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if '"user"' not in line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(o, dict) or o.get("type") != "user" or o.get("isMeta") or o.get("isCompactSummary"):
                    continue
                org = o.get("origin")
                if not (isinstance(org, dict) and org.get("kind") == "human"):
                    continue
                try:
                    ts.add(datetime.datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).astimezone())
                except (KeyError, ValueError):
                    continue
    ts = sorted(ts)
    iv = []
    for i, t in enumerate(ts):
        iv.append((ts[i - 1], t) if i and t - ts[i - 1] < MIN_GAP else (t - LEAD, t))
    return ts, iv


def minutes_per_hour(iv):
    out = {}
    for a, b in iv:
        h = hour_floor(a)
        while h < b:
            lo, hi = max(a, h), min(b, h + HOUR)
            if hi > lo:
                out[h] = out.get(h, 0.0) + (hi - lo).total_seconds() / 60
            h += HOUR
    return out


def ticket_titles():
    t = {}
    with open(os.path.join(ROOT, "dashboard", "plan.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            t[r["id"]] = r["step"]
    op = os.path.join(ROOT, "dev", "options.yml")
    if os.path.exists(op):
        for o in (load(op) if isinstance(load(op), list) else (load(op).get("options") or [])):
            if isinstance(o, dict) and o.get("id") and o.get("title"):
                t.setdefault(o["id"], o["title"])
    ap = os.path.join(ROOT, "dev", "activity.json")
    if os.path.exists(ap):
        for e in sorted(json.load(open(ap, encoding="utf-8")), key=lambda e: e["time"], reverse=True):
            if e.get("ticket") and e["ticket"] not in t:
                t[e["ticket"]] = e["what"]
    return t


def split_payers(spec, default):
    """spec: list of {payer, share} -> normalised list; default used when absent."""
    spec = spec or default
    tot = sum(x["share"] for x in spec) or 1
    return [{"payer": x["payer"], "share": x["share"] / tot} for x in spec]


def write_tasks():
    st, _, errs = collect()
    rate = st["author_hourly_rate"]
    if rate is None:
        sys.exit("finances tasks: no hourly rate in settings.yml")
    prices = load(os.path.join(DIR, "ai-prices.yml"))
    fx = prices["fx"]["usd_per_eur"]
    tmap = load(os.path.join(DIR, "task-map.yml")).get("tasks") or []
    bydesc = {m["description"]: m for m in tmap}
    titles = ticket_titles()
    projects = {p["slug"]: p for p in load(os.path.join(ROOT, "site", "map", "graph.yml")).get("projects", [])}
    payers = st.get("payers") or {}
    # 1. requests -> (ticket or None for coordinator, hour)
    reqs = scan_transcripts()
    cfg = billing_rules()
    tick = {}   # ticket -> accumulators
    def T(tid):
        return tick.setdefault(tid, {"tok": {k: 0 for k in TKEYS}, "requests": 0, "usd": 0.0, "usd_direct": 0.0, "usd_coord": 0.0, "agents": set(),
                                     "models": set(), "days": set(), "minutes": 0.0, "hours_main": 0.0, "api": 0.0})
    agent_hours, agent_win, unmapped = {}, {}, set()
    coord = []
    for day, model, source, t, ts, desc in reqs:
        mp = prices["models"].get(model)
        usd = request_cost(mp, t) if mp else 0.0
        if source == "subagent":
            m = bydesc.get(desc)
            tid = m["ticket"] if m else UNASSIGNED
            if not m: unmapped.add(desc)
            a = T(tid)
            a["agents"].add(desc); a["usd_direct"] += usd
            if billing_of(day, model, source, cfg) == "api": a["api"] += usd
            agent_hours.setdefault(tid, set()).add(hour_floor(ts))
            w = agent_win.setdefault(tid, [ts, ts]); w[0] = min(w[0], ts); w[1] = max(w[1], ts)
            for k in TKEYS: a["tok"][k] += t[k]
            a["requests"] += 1; a["usd"] += usd; a["models"].add(model); a["days"].add(day)
        else:
            coord.append((ts, model, t, usd, billing_of(day, model, source, cfg) == "api"))
    # activity log entries also mark a ticket as active
    act_hours = {}
    ap = os.path.join(ROOT, "dev", "activity.json")
    for e in json.load(open(ap, encoding="utf-8")) if os.path.exists(ap) else []:
        if e.get("ticket"):
            a = datetime.datetime.fromisoformat(e["time"]).astimezone()
            b = datetime.datetime.fromisoformat(e["ended"]).astimezone() if e.get("ended") else a
            h = hour_floor(a)
            while h <= b:
                act_hours.setdefault(e["ticket"], set()).add(h); h += HOUR
            T(e["ticket"])["days"].add(a.date().isoformat())
    active = {}
    for tid, hs in list(agent_hours.items()) + list(act_hours.items()):
        if tid == UNASSIGNED: continue
        for h in hs: active.setdefault(h, set()).add(tid)
    def share(h):
        s = sorted(active.get(h) or [])
        return s or [GENERAL]
    # 2. coordinator requests, split per hour
    for ts, model, t, usd, is_api in coord:
        s = share(hour_floor(ts))
        for tid in s:
            a = T(tid); n = len(s)
            for k in TKEYS: a["tok"][k] += t[k] / n
            a["requests"] += 1 / n; a["usd"] += usd / n; a["usd_coord"] += usd / n; a["models"].add(model)
            if is_api: a["api"] += usd / n
            a["days"].add(ts.date().isoformat()); a["hours_main"] += 1 / n
    # 3. author time
    msgs, iv = author_intervals()
    mph = minutes_per_hour(iv)
    for h, mins in mph.items():
        s = share(h)
        for tid in s:
            a = T(tid); a["minutes"] += mins / len(s); a["days"].add(h.date().isoformat())
    # 4. rows
    pmap = {}
    for m in tmap:
        pmap.setdefault(m["ticket"], m)
    pay_time = payers.get("time") or [{"payer": "the author (own time, unpaid)", "share": 1}]
    pay_ai = payers.get("ai") or [{"payer": "the author (Claude subscription)", "share": 1}]
    pay_srv = payers.get("server") or [{"payer": "the author", "share": 1}]
    rows = []
    for tid, a in tick.items():
        m = pmap.get(tid) or {}
        project = m.get("project") or "osos"
        if project not in projects: project = "osos"
        title = {GENERAL: "Coordination (general): hours with no specific task", UNASSIGNED: "Unassigned agents (task label not in task-map.yml)"}.get(tid) or titles.get(tid) or tid
        eur_t = a["minutes"] / 60 * rate
        eur_api = a["api"] / fx                       # money spent: API-billed usage only
        eur_cov = (a["usd"] - a["api"]) / fx          # list-price value covered by the subscription: information
        ov = m.get("paid_by")
        paid = {}
        for kind, eur, dflt in (("time", eur_t, pay_time), ("ai", eur_api, pay_ai)):
            for x in split_payers(ov, dflt):
                paid.setdefault(x["payer"], {"time_eur": 0.0, "ai_eur": 0.0, "server_eur": None})
                paid[x["payer"]][kind + "_eur"] += eur * x["share"]
        days = sorted(a["days"])
        rows.append({
            "ticket": tid, "title": title, "project": project, "proposal": m.get("proposal"),
            "author_minutes": round(a["minutes"], 1), "author_eur": round(eur_t, 2),
            "tokens": {k: int(round(a["tok"][k])) for k in TKEYS}, "tokens_total": int(round(sum(a["tok"].values()))),
            "requests": round(a["requests"], 1),
            "ai_api_usd": round(a["api"], 4), "ai_api_eur": round(eur_api, 4),
            "ai_covered_usd": round(a["usd"] - a["api"], 4), "ai_covered_eur": round(eur_cov, 4),
            "list_usd_direct": round(a["usd_direct"], 4), "list_usd_coordinator_estimate": round(a["usd_coord"], 4),
            "server_eur": None, "agents": len(a["agents"]), "models": sorted(a["models"]),
            "first": days[0] if days else None, "last": days[-1] if days else None,
            "paid_by": [{"payer": k, **{kk: (round(vv, 4) if vv is not None else None) for kk, vv in v.items()}} for k, v in sorted(paid.items())],
            "estimate": True})
    rows.sort(key=lambda r: -(r["author_eur"] + r["ai_api_eur"]))
    # 5. rollups. Money spent = author time + subscription fee (ledger) + AI billed by the API + server (not given).
    _, ledgers, _ = collect()
    fee = {slug: sum(e["amount"] for e in ents if e["kind"] == "subscription" and e.get("amount") is not None) for slug, (_, ents, _) in ledgers.items()}
    def roll(keyf, with_fee=False):
        d = {}
        for r in rows:
            k = keyf(r)
            if k is None: continue
            x = d.setdefault(k, {"tickets": 0, "author_minutes": 0.0, "author_eur": 0.0, "tokens_total": 0, "requests": 0.0, "api_usd": 0.0, "api_eur": 0.0, "cov_usd": 0.0, "cov_eur": 0.0, "paid": {}})
            x["tickets"] += 1; x["author_minutes"] += r["author_minutes"]; x["author_eur"] += r["author_eur"]
            x["tokens_total"] += r["tokens_total"]; x["requests"] += r["requests"]; x["api_usd"] += r["ai_api_usd"]; x["api_eur"] += r["ai_api_eur"]; x["cov_usd"] += r["ai_covered_usd"]; x["cov_eur"] += r["ai_covered_eur"]
            for p in r["paid_by"]:
                q = x["paid"].setdefault(p["payer"], {"time_eur": 0.0, "ai_eur": 0.0, "server_eur": None})
                q["time_eur"] += p["time_eur"]; q["ai_eur"] += p["ai_eur"]
        out = []
        if with_fee:
            for k in fee:
                if fee[k]: d.setdefault(k, {"tickets": 0, "author_minutes": 0.0, "author_eur": 0.0, "tokens_total": 0, "requests": 0.0, "api_usd": 0.0, "api_eur": 0.0, "cov_usd": 0.0, "cov_eur": 0.0, "paid": {}})
        for k, x in sorted(d.items(), key=lambda kv: -(kv[1]["author_eur"] + kv[1]["api_eur"] + (fee.get(kv[0], 0) if with_fee else 0))):
            f = fee.get(k, 0.0) if with_fee else 0.0
            out.append({"key": k, "tickets": x["tickets"], "author_minutes": round(x["author_minutes"], 1), "author_eur": round(x["author_eur"], 2),
                        "tokens_total": x["tokens_total"], "requests": round(x["requests"], 1),
                        "subscription_eur": round(f, 2), "ai_api_usd": round(x["api_usd"], 2), "ai_api_eur": round(x["api_eur"], 2),
                        "ai_covered_usd": round(x["cov_usd"], 2), "ai_covered_eur": round(x["cov_eur"], 2),
                        "server_eur": None, "total_eur_excl_server": round(x["author_eur"] + f + x["api_eur"], 2),
                        "paid_by": [{"payer": p, "time_eur": round(v["time_eur"], 2), "ai_eur": round(v["ai_eur"], 2), "server_eur": None} for p, v in sorted(x["paid"].items())]})
        return out
    by_project = roll(lambda r: r["project"], with_fee=True)
    for x in by_project:
        x["project"] = x.pop("key"); x["title"] = (projects.get(x["project"]) or {}).get("title", x["project"])
    by_proposal = roll(lambda r: r["proposal"])
    for x in by_proposal: x["proposal"] = x.pop("key")
    # 6. reconciliation with ai-usage.yml
    u = load(os.path.join(DIR, "ai-usage.yml")).get("rows") or []
    ref = {"requests": sum(r["requests"] for r in u), "tokens": sum(sum(r[k] for k in TKEYS) for r in u), "cost_usd": round(sum(r["cost_usd"] or 0 for r in u), 2),
           "api_usd": round(sum(r["cost_usd"] or 0 for r in u if r.get("billing") == "api"), 2),
           "covered_usd": round(sum(r["cost_usd"] or 0 for r in u if r.get("billing", "subscription") != "api"), 2)}
    got = {"requests": round(sum(r["requests"] for r in rows)), "tokens": sum(r["tokens_total"] for r in rows),
           "cost_usd": round(sum(r["ai_api_usd"] + r["ai_covered_usd"] for r in rows), 2),
           "api_usd": round(sum(r["ai_api_usd"] for r in rows), 2), "covered_usd": round(sum(r["ai_covered_usd"] for r in rows), 2)}
    tot_min = sum(r["author_minutes"] for r in rows)
    ok = abs(ref["requests"] - got["requests"]) <= max(2, ref["requests"] * 0.002) and abs(ref["tokens"] - got["tokens"]) <= max(50, ref["tokens"] * 0.002) and abs(ref["cost_usd"] - got["cost_usd"]) <= max(0.05, ref["cost_usd"] * 0.002) and abs(ref["api_usd"] - got["api_usd"]) <= max(0.05, ref["cost_usd"] * 0.002)
    recon = {"ai_usage_yml": ref, "tasks_yml": got, "match": bool(ok),
             "note": "ai-usage.yml is written by `tokens`; a difference means the transcripts grew between the two runs. Run `tokens` then `tasks` together.",
             "author_minutes_total": round(tot_min, 1), "author_minutes_from_timestamps": round(sum((b - a).total_seconds() for a, b in iv) / 60, 1),
             "project_sums_match_total": abs(sum(x["author_eur"] for x in by_project) - sum(r["author_eur"] for r in rows)) < 0.05 and abs(sum(x["ai_api_usd"] + x["ai_covered_usd"] for x in by_project) - got["cost_usd"]) < 0.1 and abs(sum(x["total_eur_excl_server"] for x in by_project) - (sum(r["author_eur"] for r in rows) + sum(fee.values()) + sum(r["ai_api_eur"] for r in rows))) < 0.1}
    if unmapped: recon["unmapped_task_labels"] = sorted(x for x in unmapped if x)
    sessions_n = 1 + sum(1 for i in range(1, len(msgs)) if msgs[i] - msgs[i - 1] >= MIN_GAP) if msgs else 0
    data = {"generated": datetime.date.today().isoformat(), "method": TASKS_METHOD, "estimate": True,
            "rate_eur_per_hour": rate, "fx_usd_per_eur": fx,
            "author": {"typed_messages": len(msgs), "sessions": sessions_n, "active_minutes": round(tot_min, 1), "active_hours": round(tot_min / 60, 1), "cost_eur": round(tot_min / 60 * rate, 2)},
            "total": {"author_eur": round(tot_min / 60 * rate, 2), "subscription_eur": round(sum(fee.values()), 2),
                      "ai_api_usd": got["api_usd"], "ai_api_eur": round(got["api_usd"] / fx, 2),
                      "ai_covered_usd": got["covered_usd"], "ai_covered_eur": round(got["covered_usd"] / fx, 2),
                      "money_spent_eur_excl_server": round(tot_min / 60 * rate + sum(fee.values()) + got["api_usd"] / fx, 2),
                      "tokens": got["tokens"], "requests": got["requests"], "server_eur": None},
            "reconciliation": recon, "projects": by_project, "proposals": by_proposal, "tasks": rows}
    with open(os.path.join(DIR, "tasks.yml"), "w", encoding="utf-8") as f:
        f.write("# Written by tools/finances.py tasks. Do not edit by hand (edit task-map.yml). Only numbers and public ticket titles. Every split is an estimate.\n")
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True, width=140)
    print("finances: tasks.yml: %d tasks, author %.1f h = %.2f EUR (estimate), AI list-price value %.2f USD (covered %.2f, API-billed %.2f), subscription fee %.2f EUR" % (len(rows), tot_min / 60, tot_min / 60 * rate, got["cost_usd"], got["covered_usd"], got["api_usd"], sum(fee.values())))
    print("finances: reconcile ai-usage.yml: requests %s vs %s, tokens %s vs %s, USD %s vs %s -> %s" % (ref["requests"], got["requests"], ref["tokens"], got["tokens"], ref["cost_usd"], got["cost_usd"], "OK" if ok else "MISMATCH"))
    print("finances: reconcile projects sum to total: %s; unmapped labels: %s" % (recon["project_sums_match_total"], len(unmapped)))
    for r in rows[:5]: print("  top: %-8s %7.2f EUR time + %7.2f EUR API-billed AI (+%7.2f covered)  %s" % (r["ticket"], r["author_eur"], r["ai_api_eur"], r["ai_covered_eur"], r["title"][:50]))


def write_commit_costs(dist, data):
    """api/commit-costs.json: commit -> its work session, hours and estimated cost (docs/CONNECTIONS.md K5). Estimate: the cost of a session
    is its hours at the author's rate, shared by every commit of the session in the list, not a price per commit."""
    projects, commits = {}, {}
    st = data["settings"]
    for p in data["projects"]:
        projects[p["slug"]] = {"repo": p["repo"], "sessions": p["sessions"]}
        for se in p["sessions"]:
            for h in se["commits"]:
                commits[h] = {"project": p["slug"], "session": se["id"], "date": se["date"], "hours": se["hours"], "amount": se["amount"],
                              "commits_in_session": len(se["commits"]), "url": "/en/finances/#c-" + h}
    out = {"generated_at": data["generated_at"], "estimate": True, "currency": st.get("currency"), "rate": st.get("author_hourly_rate"),
           "note": "Work sessions of each project and the commits in them; hours and amount belong to the whole session (estimate, method in api/finances.json). Only hashes and times are used: no author and no message.",
           "method": METHOD, "projects": projects, "commits": commits}
    with open(os.path.join(dist, "api", "commit-costs.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print("finances: wrote %s/api/commit-costs.json (%d commits in %d sessions)" % (dist, len(commits), sum(len(v["sessions"]) for v in projects.values())))


def main(argv):
    if argv and argv[0] == "hours":
        return write_hours()
    if argv and argv[0] == "tokens":
        return write_tokens()
    if argv and argv[0] == "tasks":
        return write_tasks()
    if argv and argv[0] == "check":
        _, _, errs = collect()
        print("\n".join(errs) or "finances: ledger ok"); sys.exit(1 if errs else 0)
    if argv and argv[0] == "--self-test":
        t = [datetime.datetime(2026, 1, 1, 10, 0) + datetime.timedelta(minutes=m) for m in (0, 60, 300)]
        d = day_hours(t)["2026-01-01"]
        assert d["sessions"] == 2 and abs(d["hours"] - (1 + 0.5 + 0.5)) < 1e-9, d
        errs = []; check_entry({"date": "2026-01-01", "kind": "x"}, "t", errs); assert len(errs) >= 4
        print("finances: self-test ok"); return
    dist = argv[0] if argv else os.path.join(ROOT, "site", "_build", "staging", "html")
    data = build_json()
    data["ai"] = ai_block()
    data["tasks"] = tasks_block()
    try:
        commit = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip() or None
    except Exception:
        commit = None
    data = {"generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "commit": commit, **data}
    os.makedirs(os.path.join(dist, "api"), exist_ok=True)
    with open(os.path.join(dist, "api", "finances.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    write_commit_costs(dist, data)
    print("finances: wrote %s/api/finances.json (%d projects)" % (dist, len(data["projects"])))


if __name__ == "__main__":
    main(sys.argv[1:])
