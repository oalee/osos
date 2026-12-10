#!/usr/bin/env python3
"""Converts site/timelines/propaganda.yml + the works in site/map/graph.yml into data.json for the history variants."""
import json, sys, pathlib, yaml
root = pathlib.Path(__file__).resolve().parents[2]
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("data.json")
tl = yaml.safe_load((root / "site/timelines/propaganda.yml").read_text())
g = yaml.safe_load((root / "site/map/graph.yml").read_text())
works = {w["key"]: w for w in g["works"]}
ev = []
for e in tl["events"]:
    w = works[e["work"]]
    doi, url = w.get("doi"), w.get("url")
    link = ("https://doi.org/" + doi) if doi else url
    ev.append({"id": e["id"], "year": e["year"], "kind": e["kind"], "lane": e["lane"], "title": e["title"], "text": e["text"],
               "links": e.get("links", []),
               "work": {"key": w["key"], "title": w["title"], "authors": w["authors"], "year": w["year"], "link": link}})
data = {"topic": tl["topic"], "curator": tl["curator"], "reviewed": tl["reviewed"],
        "lanes": [{"id": k, "name": v} for k, v in tl["lanes"].items()],
        "events": ev, "now": tl["now"],
        "wlf_url": "https://ososcience.duckdns.org/en/wlf-overview/"}
data["wlf_builds_on"] = [e["id"] for e in ev if "wlf-propaganda" in works[e["work"]["key"]].get("cited_by", [])]
ids = {e["id"] for e in ev}
for e in ev:
    for l in e["links"]:
        assert l["to"] in ids, l
out.write_text(json.dumps(data, ensure_ascii=False, indent=1))
print("history data ->", out)
