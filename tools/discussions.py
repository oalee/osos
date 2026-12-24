#!/usr/bin/env python3
"""The discussion behind each idea, from public files only: site/map/discussions.yml (docs/PLAN-2026-12-11-DISCUSSIONS.md). AI draft.

  discussions.py            write site/map/discussions.yml
  discussions.py --check    build it in memory, run the privacy checks, compare with the file; exit 1 if it is stale or a check fails
  discussions.py --all      every record of site/decisions.md, not only the ideas
  discussions.py --report   print the coverage counts only
  discussions.py --json DIST   also write DIST/api/discussions.json (the same data), for a view to fetch, and DIST/provenance-files/direction.html
                               (the public log as a readable page; each message is a place a step links to); DIST is a built site

For each idea record the trail is a list of steps in time order, each with the stage it belongs to on the visual trail:
  said        a message of the author in the public instructions log (provenance/direction.md), a quote in the record, a prompt to an AI worker
  challenged  a question or problem raised on the idea, something tried and dropped, an approved comment from a reader
  decided     a line of the record's status history, a decision that answers or replaces the idea
  recorded    a Git commit named in the record or naming the record in its subject

What is read: site/decisions.md, site/map/graph.yml, site/map/ideas.yml, provenance/direction.md, site/map/contributions.yml,
site/messages/records/*.yml and `git log` of this repository. All of these are public already.
What is never read: the AI conversations on the author's machine. Where a record says its words came from the author's instructions
and the public log does not hold them, the trail gets one step `source: private-chat, consent: pending` with no words in it.
Words reach such a step only through the author's approval of one excerpt (plan, section 4); this tool cannot fill it.
No record, person or address is named in this code.
"""
if __package__:
    from . import brand
else:
    import brand
import difflib, glob, html, json, os, re, subprocess, sys
import yaml
from study_words import OLD_LABEL, public_subject

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "site/map/discussions.yml"
LOG = "provenance/direction.md"
OMITTED = "[private, omitted]"
NEAR, NEAR_GAP = 0.85, 0.2          # a corrected quote is tied to a log message only when one message holds it and no other comes close
STAGES = ("said", "challenged", "decided", "recorded")
STAGE_OF = {"message": "said", "quote": "said", "prompt": "said", "private": "said", "challenge": "challenged", "tried": "challenged",
            "comment": "challenged", "change": "decided", "decision": "decided", "commit": "recorded"}
ORDER = list(STAGE_OF)
TS = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d"
OPEN_KINDS = ("question", "problem", "issue")
HEAD = """# The discussion behind each idea: who said what, what was challenged, what changed. Written by tools/discussions.py; do not edit by hand.
# Format and reading rules for the views: docs/PLAN-2026-12-11-DISCUSSIONS.md, section 5. Everything here comes from files that are
# already public. A step with `consent: pending` has no words: it marks a private conversation the author has not released.
# `story` is assembled by the tool from the steps (state: generated); a person has not written or reviewed it.
"""


def read(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def load(rel):
    return yaml.safe_load(read(rel) or "{}") or {}


def norm(s):
    return re.sub(r"[^a-z0-9 ]+", "", re.sub(r"\s+", " ", s.lower())).strip()


def plain(s):
    """markdown to plain words: a link keeps its text"""
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    return re.sub(r"\s+", " ", s.replace("**", "").replace("`", "")).strip()


def log_messages():
    """{timestamp: verbatim message} from the public instructions log"""
    out = {}
    for m in re.finditer(r"^\*\*(%s)\*\*\n\n((?:>.*\n?)+)" % TS, read(LOG), re.M):
        said = "\n".join(l[1:].strip() for l in m.group(2).strip().split("\n")).strip()
        if said == OMITTED:                                # left out of the public log: no words, the step stays locked
            continue
        out[m.group(1)] = (out[m.group(1)] + "\n" + said) if m.group(1) in out else said        # two messages in one second
    return out


def match(quote, text):
    """how a quote in a record relates to the log message: exact (same words), edited (spelling corrected or words cut), differs"""
    t = norm(text)
    parts = [norm(p) for p in re.split(r"\.\.\.|…", quote) if norm(p)]
    if not parts:
        return "differs"
    if all(p in t for p in parts):
        return "exact"
    return "edited" if kept(quote, text) >= 0.75 else "differs"


def anchor(ts):
    """the id of a message on the readable log page"""
    return "t-" + ts.replace(":", "-")


def public_log():
    """Omit whole messages, preserving their timestamps and the source log."""
    def message(match):
        if OLD_LABEL.search(match[2]):
            return match[1] + "> [message omitted]\n"
        return match[0]
    return re.sub(r"^(\*\*%s\*\*\n\n)((?:>.*\n?)+)" % TS, message, read(LOG), flags=re.M)


def public_trail(data):
    """Filter the JSON export only, leaving the quoted record intact."""
    import copy
    result = copy.deepcopy(data)
    for discussion in result["discussions"]:
        for step in discussion["steps"]:
            for key in ("quote", "said_in_full"):
                if OLD_LABEL.search(step.get(key, "")):
                    del step[key]
            if step["type"] == "commit" and "text" in step:
                step["text"] = public_subject(step["text"])
    return result


def log_page():
    """the public log as one readable page, retaining anchors for omitted messages"""
    rows = []
    seen = {}
    for m in re.finditer(r"^\*\*(%s)\*\*\n\n((?:>.*\n?)+)" % TS, public_log(), re.M):
        said = "\n".join(l[1:].strip() for l in m.group(2).strip().split("\n")).strip()
        key = anchor(m.group(1))
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1:
            key += "-" + str(seen[key])
        rows.append('<article id="%s"%s><time>%s</time><p>%s</p></article>' % (key, ' class="omitted"' if said == OMITTED else "", m.group(1).replace("T", " "),
                                                                             "Left out: private." if said == OMITTED else html.escape(said).replace("\n", "<br>")))
    return LOG_PAGE.replace("ROWS", "\n".join(rows))


LOG_PAGE = """<!doctype html>
<html lang="en" dir="ltr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>The author's instructions, word for word · """ + html.escape(brand.EN) + """</title>
<style>
:root{color-scheme:light dark;--bg:#fafafb;--s:#fff;--t:#1c2230;--m:#596273;--b:#e1e4ea;--a:#0b6e6e;--as:#e3f3f2}
[data-theme=dark]{--bg:#0f1218;--s:#171b23;--t:#e6e8ec;--m:#9aa3b2;--b:#272d38;--a:#5cc8c8;--as:#14302f}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0f1218;--s:#171b23;--t:#e6e8ec;--m:#9aa3b2;--b:#272d38;--a:#5cc8c8;--as:#14302f}}
body{margin:0;background:var(--bg);color:var(--t);font:16px/1.5 system-ui,sans-serif}main{max-width:44rem;margin:0 auto;padding:1rem 1rem 4rem}
h1{font-size:1.4rem;line-height:1.2}a{color:var(--a)}.lead{color:var(--m)}
article{background:var(--s);border:1px solid var(--b);border-radius:12px;padding:.6rem .8rem;margin:.6rem 0;scroll-margin-top:5rem}
article:target{border-color:var(--a);background:var(--as);box-shadow:0 0 0 2px var(--a)}
time{display:block;font-size:.78rem;color:var(--m)}p{margin:.2rem 0 0;overflow-wrap:anywhere}.omitted p{color:var(--m);font-style:italic}
</style></head><body><main>
<h1>The author's instructions, word for word</h1>
<p class="lead">The author’s instructions in order, with spelling preserved. Omitted messages are marked. <a href="direction.md">The same text as a file</a></p>
ROWS
</main></body></html>
"""


def kept(quote, text):
    """share of the quote's letters found in the message, in runs of three or more"""
    t = norm(text)
    parts = [norm(p) for p in re.split(r"\.\.\.|…", quote) if norm(p)]
    n = sum(sum(b.size for p in parts for b in difflib.SequenceMatcher(None, p, t, autojunk=False).get_matching_blocks() if b.size >= 3) for _ in (0,))
    return n / max(1, sum(len(p) for p in parts))


def sections():
    """{id: section text} and the order of ids, from site/decisions.md"""
    out = {}
    for sec in re.split(r"\n(?=### [A-Z]{1,2}-\d+ · )", read("site/decisions.md"))[1:]:
        out.setdefault(re.match(r"### ([A-Z]{1,2}-\d+)", sec).group(1), sec)
    return out


def git_commits(ids):
    """({record id: [(hash, date, subject)]}, {hash: (date, subject)}) for commits whose subject names a record; empty outside a Git checkout"""
    out, info = {}, {}
    try:
        log = subprocess.run(["git", "-C", ROOT, "log", "--format=%h%x09%as%x09%s"], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return out, info
    for h, d, s in (l.split("\t", 2) for l in log.splitlines() if l.count("\t") >= 2):
        info[h[:7]] = (d, s)
        named = set(re.findall(r"\b[A-Z]{1,2}-\d{3}\b", s))
        for a, lo, hi in re.findall(r"\b([A-Z]{1,2})-(\d{3}) to (?:[A-Z]{1,2}-)?(\d{3})\b", s):          # "I-032 to I-041"
            named |= {"%s-%03d" % (a, n) for n in range(int(lo), int(hi) + 1)}
        for i in named & ids:
            out.setdefault(i, []).append((h[:7], d, s))
    return out, info


class Trail:
    def __init__(self, everything=False):
        self.secs = sections()
        self.log = log_messages()
        self.graph = load("site/map/graph.yml")
        self.bank = load("site/map/ideas.yml")
        self.records = {r["id"]: r for r in self.graph.get("records") or [] if isinstance(r, dict) and "id" in r}
        self.heads = {}
        for i, sec in self.secs.items():
            m = re.match(r"### \S+ · (\w+) · ([^\n(]+?) \((\d{4}-\d\d-\d\d)\)", sec)
            t = re.search(r"^\*\*(.+)\*\*$", sec, re.M)
            self.heads[i] = {"kind": m.group(1).lower() if m else "", "state": m.group(2) if m else "", "date": m.group(3) if m else "", "title": t.group(1) if t else i}
        hidden = set(self.bank.get("hidden") or [])
        wanted = [i for i in self.secs if everything or self.heads[i]["kind"] == "idea" or i in (self.bank.get("ideas") or {})]
        for f in sorted(glob.glob(os.path.join(ROOT, "site", "people", "*.yml"))):
            for lead in (load(os.path.relpath(f, ROOT)).get("lead") or []):
                if str(lead).split("/")[-1] in self.secs and str(lead).split("/")[-1] not in wanted:
                    wanted.append(str(lead).split("/")[-1])
        self.ids = [i for i in wanted if i not in hidden]
        self.hidden = hidden
        self.by_subject, self.commit_info = git_commits(set(self.secs))
        contrib = load("site/map/contributions.yml")
        self.comments = contrib.get("comments") or []
        self.reader_records = contrib.get("records") or []

    def scope(self, i):
        m = re.search(r"`([\w-]+)/%s`" % re.escape(i), self.secs[i])
        return m.group(1) if m else (self.records.get(i) or {}).get("scope", "")

    def title(self, i):
        w = (self.bank.get("ideas") or {}).get(i) or {}
        return w.get("title") or re.sub(r"^\S+ [A-Z]\d+: ", "", self.heads.get(i, {}).get("title") or i)

    def steps(self, i):
        sec, steps, seen_ts = self.secs[i], [], set()
        ref = "%s/%s" % (self.scope(i), i)
        head = self.heads[i]

        # said: quotes tied to a time in the public log
        for m in re.finditer(r"\"([^\"]+)\"[^\"\n]{0,12}\(\[[^\]]*\]\(/%s\)\s*\((%s)\)" % (re.escape(LOG), TS), sec):
            quote, ts = m.group(1), m.group(2)
            if ts in seen_ts:
                continue
            seen_ts.add(ts)
            full = self.log.get(ts)
            st = {"type": "message", "at": ts, "by": "author", "quote": quote, "source": {"kind": "log", "file": LOG, "at": ts, "anchor": anchor(ts)}}
            if full:
                st["said_in_full"] = full
                st["quote_matches_log"] = match(quote, full)
            else:
                st["quote_matches_log"] = "time not in log"
            steps.append(st)
        for ts in re.findall(r"/%s\)\s*\((%s)\)" % (re.escape(LOG), TS), sec):                     # a time cited without a quote
            if ts not in seen_ts and ts in self.log:
                seen_ts.add(ts)
                steps.append({"type": "message", "at": ts, "by": "author", "said_in_full": self.log[ts], "source": {"kind": "log", "file": LOG, "at": ts, "anchor": anchor(ts)}})

        # said: the author's words quoted in the record with no time in the log (already public as part of the record)
        quoted = {norm(s.get("quote", "")) for s in steps}
        for m in re.finditer(r"[Tt]he author[^\"\n]{0,80}\"([^\"\n]{12,})\"(?!\s*\(\[)", sec):
            q = m.group(1)
            if norm(q) in quoted:
                continue
            quoted.add(norm(q))
            hit, how = next((ts for ts, full in self.log.items() if match(q, full) == "exact"), None), "exact"
            if not hit:                                    # the record corrected the spelling: the one message that clearly holds these words
                near = sorted(((kept(q, full), ts) for ts, full in self.log.items()), reverse=True)[:2]
                if near and near[0][0] >= NEAR and (len(near) < 2 or near[0][0] - near[1][0] >= NEAR_GAP):
                    hit, how = near[0][1], "edited"
            if hit and hit in seen_ts:
                continue
            st = {"type": "message" if hit else "quote", "at": hit or head["date"], "by": "author", "quote": q,
                  "source": {"kind": "log", "file": LOG, "at": hit, "anchor": anchor(hit)} if hit else {"kind": "record", "file": "site/decisions.md", "record": ref}}
            if hit:
                seen_ts.add(hit); st["said_in_full"] = self.log[hit]; st["quote_matches_log"] = how; st["found_by"] = "search of the log (the record gives no time)"
            else:
                st["quote_matches_log"] = "not in log"
            steps.append(st)

        # said: prompts given to AI workers (public files)
        for p in dict.fromkeys(re.findall(r"/(provenance/prompts/[\w.-]+\.md)", sec)):
            if os.path.exists(os.path.join(ROOT, p)):
                steps.append({"type": "prompt", "at": head["date"], "by": "ai-coordinator", "text": "Instruction written for an AI worker", "source": {"kind": "prompt", "file": p}})

        # said, but private: the record names instructions that the public log does not hold
        private_days = set(re.findall(r"author's instructions of (\d{4}-\d\d-\d\d)", sec))
        log_days = {ts[:10] for ts in self.log}
        for day in sorted(private_days):
            if day not in log_days or not any(s["type"] == "message" and s["at"][:10] == day for s in steps):
                steps.append({"type": "private", "at": day, "by": "author", "source": {"kind": "private-chat"}, "consent": "pending",
                              "note": "The record rests on the author's instructions of this day. Their words are not in the public log. Nothing is shown until the author releases an excerpt."})

        # decided: the dated status history of the record
        hist = re.search(r"- \*\*Status history:\*\*\n((?:  - .*\n?)+)", sec)
        for l in (hist.group(1).splitlines() if hist else []):
            m = re.match(r"  - (%s|\d{4}-\d\d-\d\d) (.*)" % TS, l)
            if m:
                st = {"type": "change", "at": m.group(1), "text": plain(m.group(2)), "source": {"kind": "record", "file": "site/decisions.md", "record": ref}}
                refs = [r for r in dict.fromkeys(re.findall(r"\[([A-Z]{1,2}-\d+)\]\(#", m.group(2))) if r != i and r not in self.hidden]
                if refs:
                    st["records"] = ["%s/%s" % (self.scope(r) if r in self.secs else self.scope(i), r) for r in refs]
                steps.append(st)

        # challenged and decided: other records linked to this one in the graph
        seen_rec = set()
        for l in self.graph.get("links") or []:
            a, b, t = str(l.get("from")), str(l.get("to")), l.get("type")
            if ref not in (a, b) or a == b:
                continue
            other = b if a == ref else a
            oid = other.split("/")[-1]
            if oid not in self.secs or oid in self.hidden or other in seen_rec:
                continue
            ok, incoming = self.heads[oid]["kind"], b == ref
            if ok in OPEN_KINDS and (incoming or t in ("contradicts",)) and self.heads[oid]["date"] >= head["date"]:
                seen_rec.add(other)
                steps.append({"type": "challenge", "at": self.heads[oid]["date"], "text": self.title(oid), "record": other, "state": self.heads[oid]["state"],
                              "source": {"kind": "graph", "file": "site/map/graph.yml", "link": t}})
            elif ok == "decision" and (t in ("supersedes", "answers", "implements") and incoming or t == "led-to"):
                seen_rec.add(other)
                steps.append({"type": "decision", "at": self.heads[oid]["date"], "text": self.title(oid), "record": other, "state": self.heads[oid]["state"],
                              "source": {"kind": "graph", "file": "site/map/graph.yml", "link": t}})
        for m in re.finditer(r"### ([A-Z]{1,2}-\d+) · (?:Question|Problem)[^\n]*\n(?:(?!\n### ).)*?raised as an open problem of \[%s\]" % re.escape(i), "\n".join(self.secs.values()), re.S):
            oid = m.group(1)
            other = "%s/%s" % (self.scope(oid), oid)
            if other not in seen_rec and oid not in self.hidden:
                seen_rec.add(other)
                steps.append({"type": "challenge", "at": self.heads[oid]["date"], "text": self.title(oid), "record": other, "state": self.heads[oid]["state"],
                              "source": {"kind": "record", "file": "site/decisions.md", "record": other}})

        # challenged: something tried on it, with the reason it was dropped or changed
        for x in self.graph.get("explorations") or []:
            if ref in (x.get("tested") or []) or ref in (x.get("led_to") or []):
                st = {"type": "tried", "at": str(x.get("decided") or x.get("started") or head["date"]), "text": x.get("title", ""), "outcome": x.get("outcome"),
                      "record": "%s/%s" % (x.get("scope", ""), x.get("id")), "source": {"kind": "graph", "file": "site/map/graph.yml"}}
                if x.get("because"):
                    st["because"] = x["because"]
                steps.append(st)

        # challenged: approved writing from readers, and approved replies of invited guests
        for c in self.comments:
            if str(c.get("parent", "")).split("/")[-1] == i:
                steps.append({"type": "challenge" if c.get("challenge") else "comment", "at": str(c.get("date") or ""), "by": "reader", "by_name": c.get("by", ""), "quote": c.get("text", ""),
                              "source": {"kind": "contribution", "file": "site/map/contributions.yml", "id": c.get("id")}})
        for r in self.reader_records:
            if str(r.get("parent", "")).split("/")[-1] == i:
                steps.append({"type": "comment", "at": str(r.get("date") or ""), "by": "reader", "by_name": r.get("by", ""), "text": r.get("title", ""), "quote": r.get("text", ""),
                              "became": r.get("kind"), "source": {"kind": "contribution", "file": "site/map/contributions.yml", "id": r.get("id")}})
        rp = "site/messages/records/%s-%s.yml" % (self.scope(i), i.lower())
        for r in (yaml.safe_load(read(rp) or "[]") or []):
            if isinstance(r, dict) and r.get("text"):
                steps.append({"type": "comment", "at": str(r.get("date") or r.get("time") or "")[:10], "by": "guest", "by_name": r.get("by") or r.get("pseudonym") or "",
                              "quote": r["text"], "source": {"kind": "reply", "file": rp}})

        # recorded: commits named in the record, and commits whose subject names the record
        commits = {}
        for h in re.findall(r"/commit/([0-9a-f]{7,40})", sec):
            commits.setdefault(h[:7], "named in the record")
        for h, d, s in self.by_subject.get(i, []):
            commits.setdefault(h[:7], "names the record")
        for h, why in commits.items():
            d, s = self.commit_info.get(h, ("", ""))
            st = {"type": "commit", "at": d or head["date"], "commit": h, "repo": self.scope(i) and (next((p.get("repo") for p in self.graph.get("projects") or [] if p.get("slug") == self.scope(i)), None)),
                  "source": {"kind": "git", "why": why}}
            if s:
                st["text"] = s
            steps.append(st)

        steps = [s for s in steps if s.get("at")]
        steps.sort(key=lambda s: (s["at"][:10], s["at"][10:] or "~", ORDER.index(s["type"])))
        first = {}
        for n, s in enumerate(steps, 1):
            s["stage"] = STAGE_OF[s["type"]]
            s.setdefault("consent", "public")
            first.setdefault(s["stage"], n)
        for n, s in enumerate(steps, 1):                    # a turning point: the first step of a stage, every challenge or drop, every decision
            s["turning"] = n == first[s["stage"]] and s["type"] != "commit" or s["type"] in ("challenge", "tried", "decision", "comment")
            steps[n - 1] = {"n": n, **s}
        return steps

    def story(self, i, steps):
        """three short lines put together from the steps, with no counts and no record numbers; never a summary of a private conversation"""
        by = lambda *t: [s for s in steps if s["type"] in t]
        said, hidden = by("message", "quote"), by("private")
        if said:
            a = "The author, %s." % said[0]["at"][:10] + (" Part of the talk is not public." if hidden else "")
        elif hidden:
            a = "The author, %s, in a conversation that is not public." % hidden[0]["at"][:10]
        else:
            a = "Not on record."
        ch = by("challenge", "tried", "comment")
        if ch:
            c0 = ch[0]
            lead = {"challenge": "An open question", "tried": "Something tried", "comment": "A reader"}[c0["type"]]
            b = "%s: %s%s" % (lead, (c0.get("text") or c0.get("quote") or "").rstrip(".?") + ("?" if (c0.get("text") or "").endswith("?") else "."), " More below." if len(ch) > 1 else "")
        else:
            b = "Nothing on record yet."
        dec = by("change", "decision")
        c = ("%s: %s." % (dec[-1]["at"][:10], re.sub(r"\s*\((?:commit [0-9a-f]{7,40}|the author's instructions of [\d-]+)\)", "", dec[-1]["text"]).rstrip("."))) if dec else "No change is recorded."
        return {"said": a, "challenged": b, "changed": c, "state": "generated"}

    def build(self):
        out, cov = [], {"ideas": 0, "steps": 0, "in_log": 0, "quote_exact": 0, "quote_edited": 0, "quote_not_in_log": 0, "private_pending": 0,
                        "challenged": 0, "with_commits": 0, "comments": 0, "no_author_words": 0}
        for i in self.ids:
            steps = self.steps(i)
            counts = {st: sum(1 for s in steps if s["stage"] == st) for st in STAGES}
            out.append({"id": "%s/%s" % (self.scope(i), i), "title": self.title(i), "kind": self.heads[i]["kind"], "state": self.heads[i]["state"],
                        "story": self.story(i, steps), "stages": counts, "pending": sum(1 for s in steps if s["consent"] == "pending"), "steps": steps})
            cov["ideas"] += 1; cov["steps"] += len(steps)
            cov["in_log"] += any(s["type"] == "message" for s in steps)
            cov["quote_exact"] += sum(1 for s in steps if s.get("quote_matches_log") == "exact")
            cov["quote_edited"] += sum(1 for s in steps if s.get("quote_matches_log") in ("edited", "differs"))
            cov["quote_not_in_log"] += sum(1 for s in steps if s.get("quote_matches_log") in ("not in log", "time not in log"))
            cov["private_pending"] += any(s["type"] == "private" for s in steps)
            cov["challenged"] += counts["challenged"] > 0
            cov["with_commits"] += counts["recorded"] > 0
            cov["comments"] += sum(1 for s in steps if s["type"] == "comment")
            cov["no_author_words"] += not any(s["type"] in ("message", "quote") for s in steps)
        days = sorted({ts[:10] for ts in self.log})
        return {"version": 1, "log": {"file": LOG, "page": "/provenance-files/direction.html", "times": len(self.log), "first_day": days[0] if days else None, "last_day": days[-1] if days else None},
                "stages": list(STAGES), "coverage": cov, "discussions": out}


def check(data):
    """privacy: a pending step carries no words; every other quote is found in a public file of this repository"""
    errors = []
    public = norm(read("site/decisions.md") + read(LOG) + read("site/map/contributions.yml") + "".join(read(os.path.relpath(f, ROOT)) for f in glob.glob(os.path.join(ROOT, "site/messages/records/*.yml"))))
    for d in data["discussions"]:
        for s in d["steps"]:
            if s["consent"] != "public":
                if any(k in s for k in ("quote", "text", "said_in_full")):
                    errors.append("%s step %d: a step that is not public carries words" % (d["id"], s["n"]))
            else:
                for k in ("quote", "said_in_full"):
                    if s.get(k) and norm(s[k]) not in public:
                        errors.append("%s step %d: %s is not found in a public file" % (d["id"], s["n"], k))
    return errors


def dump(data):
    return HEAD + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=200)


def main(argv):
    data = Trail(everything="--all" in argv).build()
    errors = check(data)
    for e in errors:
        print("discussions: " + e, file=sys.stderr)
    cov = data["coverage"]
    line = ("discussions: %(ideas)d records, %(steps)d steps; %(in_log)d with a message in the public log, %(private_pending)d with a private conversation pending, "
            "%(no_author_words)d with no words of the author; quotes: %(quote_exact)d as in the log, %(quote_edited)d edited, %(quote_not_in_log)d not in the log; "
            "%(challenged)d challenged, %(with_commits)d with commits, %(comments)d comments") % cov
    if "--report" in argv:
        print(line); sys.exit(1 if errors else 0)
    text = dump(data)
    if "--check" in argv:
        if read(OUT) != text:
            errors.append("stale")
            print("discussions: %s is not up to date; run tools/discussions.py" % OUT, file=sys.stderr)
        sys.exit(1 if errors else 0)
    if errors:
        sys.exit(1)
    with open(os.path.join(ROOT, OUT), "w", encoding="utf-8") as f:
        f.write(text)
    if "--json" in argv:
        dist = argv[argv.index("--json") + 1]
        os.makedirs(os.path.join(dist, "api"), exist_ok=True)
        with open(os.path.join(dist, "api", "discussions.json"), "w", encoding="utf-8") as f:
            json.dump(public_trail(data), f, ensure_ascii=False, separators=(",", ":"))
        os.makedirs(os.path.join(dist, "provenance-files"), exist_ok=True)
        with open(os.path.join(dist, "provenance-files", "direction.md"), "w", encoding="utf-8") as f:
            f.write(public_log())
        with open(os.path.join(dist, "provenance-files", "direction.html"), "w", encoding="utf-8") as f:      # the page the steps link to
            f.write(log_page())
    print(line + " -> " + OUT)


if __name__ == "__main__":
    main(sys.argv[1:])
