#!/usr/bin/env python3
"""Check the sources of every question in site/qa/ (docs/QA.md, US-126): each source_url must answer HTTP 200 and each
`quote` must be found in the fetched page text (spaces and case ignored). Needs the network; not part of the build.

  qa_sources.py            check all; exit 1 on any failure; prints the list of URLs with their status
"""
import html, os, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idea_map as im  # noqa: E402

UA = "osos-source-check"


def fetch(url):
    req = urllib.request.Request(url.split("#")[0], headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    try:
        r = urllib.request.urlopen(req, timeout=40)
        raw = r.read()
        if raw[:2] == b"\x1f\x8b":                               # some servers gzip even when asked not to
            import gzip
            raw = gzip.decompress(raw)
        return r.status, raw.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return 0, ""


def squash(t):
    t = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = t.replace("\\/", "/").replace("\\\"", "\"").replace("\\u0027", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"[\s]+", "", t).lower()


def main():
    qs, faqs = im.load_qa()
    want = {}                                                     # url -> list of quotes
    for slug, q in qs.items():
        for a in q.get("answers") or []:
            for c in a.get("claims") or []:
                if c.get("source_url"):
                    want.setdefault(c["source_url"], []).append((("qa/%s/%s/%s" % (slug, a["id"], c["id"])), c.get("quote")))
                for x in c.get("counter_claims") or []:
                    if x.get("source_url"):
                        want.setdefault(x["source_url"], []).append((("qa/%s/%s/%s/%s" % (slug, a["id"], c["id"], x["id"])), None))
    for scope, f in faqs.items():
        for e in f.get("entries") or []:
            for sp in e.get("source_pages") or []:
                want.setdefault(sp["url"], []).append(("faq/%s/%s" % (scope, e["question"]), None))
    bad = 0
    for url, uses in sorted(want.items()):
        st, body = fetch(url)
        flat = squash(body) if body else ""
        notes = []
        for where, quote in uses:
            if quote and (not flat or squash(quote) not in flat):
                notes.append("quote NOT found for %s" % where); bad += 1
        if st != 200:
            bad += 1
        print("%s %s%s" % (st, url, ("  <-- " + "; ".join(notes)) if notes else ""))
    print("%d urls, %d problems" % (len(want), bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
