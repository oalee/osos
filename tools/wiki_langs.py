#!/usr/bin/env python3
"""Reuse Wikipedia's own language versions for the wiki topics (docs/DESIGN.md section 11: reuse first, no AI translation).

    python3 tools/wiki_langs.py fetch [--refresh] [slug ...]   add `langs` to data/wiki/<slug>.json
    python3 tools/wiki_langs.py report                          counts

For each topic: the interlanguage links of the pinned English revision (MediaWiki API, action=query&prop=langlinks)
and, for the languages in LEAD_LANGS (only Farsi now), the REST summary (lead) of that language's article with its
revision id. Other languages follow by adding their code to LEAD_LANGS; no other code changes.

langs = {"fetched", "source", "codes": [...], "count": N, "links": {code: title}, "fa": {title, url, revision, timestamp, extract} | absent}
Text is CC BY-SA 4.0. Etiquette: one request at a time, >= 1 s apart, descriptive User-Agent, maxlag. Standard library only.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "wiki")
UA = "OSOS-wiki-seed/0.1 (open science platform; +https://ososcience.duckdns.org)"
DELAY = 1.1
LEAD_LANGS = ["fa"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(5):
        time.sleep(DELAY)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < 4:
                time.sleep(DELAY * 2 ** (attempt + 2))
                continue
            if e.code == 404:
                return None
            raise
        if isinstance(d, dict) and d.get("error", {}).get("code") == "maxlag":
            time.sleep(6)
            continue
        return d
    raise RuntimeError("giving up on " + url)


def langlinks(revision):
    out, cont = {}, ""
    while True:
        u = ("https://en.wikipedia.org/w/api.php?action=query&prop=langlinks&revids=%s&lllimit=max&format=json"
             "&formatversion=2&maxlag=5%s" % (revision, cont))
        d = get(u)
        for p in d["query"]["pages"]:
            for l in p.get("langlinks", []):
                out[l["lang"]] = l["title"]
        if "continue" not in d:
            return out
        cont = "&llcontinue=" + urllib.parse.quote(d["continue"]["llcontinue"])


def lead(code, title):
    d = get("https://%s.wikipedia.org/api/rest_v1/page/summary/%s" % (code, urllib.parse.quote(title.replace(" ", "_"), safe="")))
    if not d or d.get("type") != "standard" or not d.get("extract"):
        return None
    t = d["titles"]["canonical"]
    return {"title": d["title"], "url": d["content_urls"]["desktop"]["page"], "revision": d.get("revision"),
            "timestamp": d.get("timestamp"), "extract": d["extract"], "lang": d.get("lang", code), "dir": d.get("dir", "ltr"),
            "history": "https://%s.wikipedia.org/w/index.php?title=%s&action=history" % (code, urllib.parse.quote(t))}


def fetch(args):
    refresh = "--refresh" in args
    only = [a for a in args if not a.startswith("--")]
    for fn in sorted(os.listdir(DATA)):
        slug = fn[:-5]
        if not fn.endswith(".json") or slug == "plain" or (only and slug not in only):
            continue
        p = os.path.join(DATA, fn)
        rec = json.load(open(p, encoding="utf-8"))
        if "summary" not in rec or ("langs" in rec and not refresh):
            continue
        rev = rec["summary"].get("revision")
        links = langlinks(rev)
        langs = {"fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 "source": "https://en.wikipedia.org/w/api.php?action=query&prop=langlinks&revids=%s" % rev,
                 "user_agent": UA, "codes": sorted(links), "count": len(links), "links": dict(sorted(links.items()))}
        for code in LEAD_LANGS:
            if code in links:
                r = lead(code, links[code])
                if r:
                    r["fetched"] = langs["fetched"]
                    langs[code] = r
        rec["langs"] = langs
        with open(p, "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=1, ensure_ascii=False)
            f.write("\n")
        print("%s: %d languages%s" % (slug, len(links), ", fa lead rev %s" % langs["fa"]["revision"] if "fa" in langs else ""))


def report():
    n = fa = 0
    for fn in sorted(os.listdir(DATA)):
        if fn == "plain.json":
            continue
        l = json.load(open(os.path.join(DATA, fn), encoding="utf-8")).get("langs")
        if l:
            n += 1
            fa += "fa" in l
    print("topics with langs: %d; with Farsi lead: %d" % (n, fa))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("fetch", "report"):
        sys.exit(__doc__)
    fetch(sys.argv[2:]) if sys.argv[1] == "fetch" else report()
