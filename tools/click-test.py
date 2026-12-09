#!/usr/bin/env python3
"""Crawl built static HTML over HTTP (same host, depth 3) and report the shortest click path to targets
and broken links.
Usage: click-test.py <start-url> [--targets wlf-paper,osos-paper,decisions#d-001,learn] [--broken] [--depth 3]
A target is the last path segment of a page ("wlf-paper"); "page#id" also needs an element with that id."""
import argparse, collections, re, sys, urllib.error, urllib.parse, urllib.request
from html.parser import HTMLParser


class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.links = []; s.ids = set()
    def handle_starttag(s, tag, a):
        a = dict(a)
        if a.get("id"): s.ids.add(a["id"])
        if tag == "a" and a.get("href"): s.links.append(a["href"])


def fetch(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "osos-click-test"}), timeout=30)
        ct = r.headers.get("Content-Type", "")
        return r.status, (r.read().decode("utf-8", "replace") if "html" in ct else ""), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, "", url
    except Exception:
        return 0, "", url


def norm(u):
    u = urllib.parse.urldefrag(u)[0]
    p = urllib.parse.urlparse(u)
    path = p.path or "/"
    if not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
        path += "/"
    return urllib.parse.urlunparse((p.scheme, p.netloc, path, "", p.query, ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("start"); ap.add_argument("--targets", default="wlf-paper,osos-paper,decisions#d-001,learn")
    ap.add_argument("--broken", action="store_true"); ap.add_argument("--depth", type=int, default=3)
    a = ap.parse_args()
    start = norm(a.start); host = urllib.parse.urlparse(start).netloc
    dist = {start: 0}; ids = {}; broken = {}; q = collections.deque([start]); seen_status = {}
    while q:
        u = q.popleft()
        st, body, final = fetch(u); seen_status[u] = st
        if st != 200:
            continue
        p = P(); p.feed(body); ids[u] = p.ids
        for h in p.links:
            if h.startswith(("mailto:", "javascript:", "tel:")): continue
            t = urllib.parse.urljoin(u, h); pt = urllib.parse.urlparse(t)
            if pt.netloc != host or pt.path.startswith("/git"):   # /git is the live Git forge, not built HTML
                continue
            n = norm(t)
            if n in dist: continue
            dist[n] = dist[u] + 1
            if a.broken or dist[n] <= a.depth:
                if dist[n] <= a.depth: q.append(n)
    rc = 0
    for t in [x for x in a.targets.split(",") if x]:
        name, _, frag = t.partition("#")
        hits = [u for u in dist if u.rstrip("/").rsplit("/", 1)[-1] == name and seen_status.get(u) == 200
                and (not frag or frag in ids.get(u, ()))]
        if hits:
            b = min(hits, key=lambda u: dist[u]); print("%-22s %d clicks  %s" % (t, dist[b], b))
        else:
            print("%-22s NOT FOUND within depth %d" % (t, a.depth)); rc = 1
    if a.broken:
        bad = [(u, s) for u, s in seen_status.items() if s != 200]
        print("crawled %d pages, %d broken" % (len(seen_status), len(bad)))
        for u, s in bad: print("  %s  %s" % (s, u))
        if bad: rc = 1
    sys.exit(rc)


main()
