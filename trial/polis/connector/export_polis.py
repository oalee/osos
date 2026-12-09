#!/usr/bin/env python3
"""Export a Pol.is conversation's results into Git-friendly files (stdlib only).

Reads the report export CSVs (summary, comments, comment-groups, participant-votes) and writes
  results/<item-slug>/<YYYY-MM-DD>.json   versioned record, schema osos-discussion/1
  results/<item-slug>/<YYYY-MM-DD>.md     short plain-language summary
Only aggregates are stored. Per-participant vote rows are NOT written to Git (privacy), only group sizes.

Usage: export_polis.py --base http://127.0.0.1:8103 --report REPORT_ID --conversation CONV_ID \
                       --item bug/manipulation [--seeds seeds.json] [--out results] [--date YYYY-MM-DD]
"""
import argparse, csv, datetime, io, json, os, re, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True); ap.add_argument("--report", required=True)
ap.add_argument("--conversation", required=True); ap.add_argument("--item", required=True)
ap.add_argument("--seeds"); ap.add_argument("--out", default="results")
ap.add_argument("--date", default=datetime.date.today().isoformat())
ap.add_argument("--public-base", help="base URL for the public link (default: --base)")
ap.add_argument("--agree-min", type=float, default=0.60, help="every group agrees at least this share -> common ground")
ap.add_argument("--spread-min", type=float, default=0.50, help="groups differ by at least this share -> divides")
a = ap.parse_args()

def get(name):
    with urllib.request.urlopen(f"{a.base}/api/v3/reportExport/{a.report}/{name}") as f:
        return f.read().decode("utf-8")
def rows(name): return list(csv.DictReader(io.StringIO(get(name))))

summary = {r[0]: r[1] for r in csv.reader(io.StringIO(get("summary.csv"))) if len(r) >= 2}
comments = {int(r["comment-id"]): r for r in rows("comments.csv")}
cg = rows("comment-groups.csv")
pv = rows("participant-votes.csv")
seeds = {}
if a.seeds:
    for s in json.load(open(a.seeds)): seeds[s["text"]] = s["graph"]

group_ids = sorted({r["group-id"] for r in pv if r["group-id"] != ""})
letters = {g: chr(ord("a") + i) for i, g in enumerate(group_ids)}
group_size = {letters[g]: sum(1 for r in pv if r["group-id"] == g) for g in group_ids}

stmts = []
for r in cg:
    tid = int(r["comment-id"]); c = comments.get(tid, {})
    groups = {}
    for l in letters.values():
        v = int(r[f"group-{l}-votes"]) or 0
        groups[l] = {"votes": v, "agree": int(r[f"group-{l}-agrees"]), "disagree": int(r[f"group-{l}-disagrees"]),
                     "pass": int(r[f"group-{l}-passes"]),
                     "agree_share": round(int(r[f"group-{l}-agrees"]) / v, 3) if v else None,
                     "disagree_share": round(int(r[f"group-{l}-disagrees"]) / v, 3) if v else None}
    shares = [g["agree_share"] for g in groups.values() if g["agree_share"] is not None]
    tv = int(r["total-votes"])
    stmts.append({"id": tid, "text": r["comment"], "origin": "seed" if c.get("author-id") == "0" else "participant",
                  "graph_ref": seeds.get(r["comment"]),
                  "votes": tv, "agree": int(r["total-agrees"]), "disagree": int(r["total-disagrees"]), "pass": int(r["total-passes"]),
                  "agree_share": round(int(r["total-agrees"]) / tv, 3) if tv else None,
                  "groups": groups,
                  "min_group_agree": min(shares) if shares else None,
                  "spread": round(max(shares) - min(shares), 3) if shares else None})

common = sorted([s for s in stmts if s["min_group_agree"] is not None and s["min_group_agree"] >= a.agree_min],
                key=lambda s: -s["min_group_agree"])
divide = sorted([s for s in stmts if s["spread"] is not None and s["spread"] >= a.spread_min], key=lambda s: -s["spread"])
topic = summary.get("topic", "")
simulated = "SIMULATED" in topic.upper()
base_pub = a.public_base or a.base
doc = {
  "schema": "osos-discussion/1", "engine": "polis", "item": a.item, "exported": a.date,
  "simulated": simulated,
  "conversation": {"id": a.conversation, "topic": topic, "url": f"{base_pub}/{a.conversation}"},
  "participants": {"voters": int(summary.get("voters", 0)), "voters_in_groups": int(summary.get("voters-in-conv", 0)),
                   "commenters": int(summary.get("commenters", 0)), "statements": int(summary.get("comments", 0)),
                   "votes": int(summary.get("votes", 0) or 0)},
  "groups": [{"id": l, "size": group_size[l]} for l in letters.values()],
  "thresholds": {"common_ground_min_group_agree": a.agree_min, "divides_min_spread": a.spread_min},
  "common_ground": [s["id"] for s in common], "divides": [s["id"] for s in divide],
  "statements": stmts,
  "source": {"export": "polis-export/1", "note": "aggregates only; no per-participant rows stored"},
}
slug = a.item.replace("/", "-")
d = os.path.join(a.out, slug); os.makedirs(d, exist_ok=True)
json.dump(doc, open(os.path.join(d, a.date + ".json"), "w"), indent=2, ensure_ascii=False); 

pct = lambda x: "-" if x is None else f"{round(x*100)}%"
md = [f"# Discussion results: {a.item}", ""]
if simulated: md += ["> **SIMULATED TEST DATA.** Scripted participants, not real opinions.", ""]
md += [f"Topic: {topic}", f"Exported: {a.date}. Participants who voted: {doc['participants']['voters']}; "
       f"statements: {doc['participants']['statements']}; opinion groups: " +
       ", ".join(f"{g['id'].upper()} ({g['size']})" for g in doc["groups"]) + f". Link: {doc['conversation']['url']}", "",
       "## Where people agree", ""]
md += [f"- {s['text']} ({pct(s['agree_share'])} agree overall; lowest group {pct(s['min_group_agree'])})" for s in common[:5]] or ["- none yet"]
md += ["", "## Where they differ", ""]
for s in divide[:5]:
    md.append(f"- {s['text']} (" + ", ".join(f"group {l.upper()} {pct(g['agree_share'])} agree" for l, g in s["groups"].items()) + ")")
if not divide: md.append("- none yet")
md += ["", f"Method: Pol.is groups people by voting pattern. Common ground = every group agrees by at least {pct(a.agree_min)}; "
           f"divides = group agreement differs by at least {pct(a.spread_min)}. Counts are open data in the JSON next to this file."]
open(os.path.join(d, a.date + ".md"), "w").write("\n".join(md) + "\n")
print("wrote", d, "common", len(common), "divide", len(divide), "voters", doc["participants"]["voters"])
