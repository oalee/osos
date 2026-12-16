"""People of science: site/people-of-science.yml (docs/DESIGN-2026-12-16-PEOPLE-OF-SCIENCE.md). AI draft, not reviewed by a person.

    load()    the file as a dict
    check()   P1: list of fault strings, each naming the person id (used by tools/history_timeline.py and learn_pages.py --check)
    ids()     the set of profile ids

Pages are built by tools/people_pages.py.
"""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "site", "people-of-science.yml")
HIST = os.path.join(ROOT, "site", "learn", "history-of-science.yml")


def load():
    import yaml
    with open(DATA, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def ids():
    return {p["id"] for p in (load().get("people") or []) if p.get("id")}


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _filled(v, lg):
    return isinstance(v, dict) and bool(str(v.get(lg) or "").strip())


def check():
    errs = []
    if not os.path.exists(DATA):
        return ["people: %s is missing" % DATA]
    d = load()
    srcs = d.get("sources") or {}
    for k, s in srcs.items():
        if not str((s or {}).get("url") or "").startswith("https://") or not str((s or {}).get("title") or "").strip():
            errs.append("people: source %s needs a title and an https address" % k)
    W = d.get("words") or {}
    for k in (W.get("en") or {}):
        for lg in ("en", "fa"):
            if not str((W.get(lg) or {}).get(k) or "").strip():
                errs.append("people: words.%s.%s is empty or missing" % (lg, k))
    steps = set()
    if os.path.exists(HIST):
        import yaml
        steps = {s.get("id") for s in (yaml.safe_load(open(HIST, encoding="utf-8")) or {}).get("steps", [])}
    seen = set()
    for p in d.get("people") or []:
        pid = p.get("id") or "?"
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(pid)):
            errs.append("people: id %r is not a slug" % pid)
        if pid in seen:
            errs.append("people: id %s is used twice" % pid)
        seen.add(pid)
        for f in ("name", "added"):
            for lg in ("en", "fa"):
                if not _filled(p.get(f), lg):
                    errs.append("people: %s: %s.%s is missing" % (pid, f, lg))
        if not _int(p.get("year")):
            errs.append("people: %s: year is not a whole number" % pid)
        if p.get("portrait") is not None:
            errs.append("people: %s: portrait must be null" % pid)
        for k in ("born", "died"):
            b = p.get(k)
            if b is None:
                continue
            if b.get("year") is not None and not _int(b.get("year")):
                errs.append("people: %s: %s.year is not a whole number" % (pid, k))
            if not isinstance(b.get("about"), bool):
                errs.append("people: %s: %s.about must be true or false" % (pid, k))
            if b.get("about") and not b.get("note"):
                errs.append("people: %s: %s is 'about' but has no note" % (pid, k))
            for f in ("note", "place"):
                if b.get(f):
                    for lg in ("en", "fa"):
                        if not _filled(b[f], lg):
                            errs.append("people: %s: %s.%s.%s is missing" % (pid, k, f, lg))
        if p.get("living") and (p.get("born") or {}).get("year") is not None:
            errs.append("people: %s: a living person has no birth year" % pid)
        for i, pl in enumerate(p.get("places") or []):
            for lg in ("en", "fa"):
                if not _filled(pl, lg):
                    errs.append("people: %s: places[%d].%s is missing" % (pid, i, lg))
        for i, n in enumerate(p.get("not_known") or []):
            for lg in ("en", "fa"):
                if not _filled(n, lg):
                    errs.append("people: %s: not_known[%d].%s is missing" % (pid, i, lg))
        own = set(p.get("sources") or [])
        for sk in own:
            if sk not in srcs:
                errs.append("people: %s: source %r is not in sources" % (pid, sk))
        cs = p.get("contributions") or []
        if not cs:
            errs.append("people: %s has no contribution" % pid)
        for i, c in enumerate(cs):
            where = "%s: contribution %d" % (pid, i + 1)
            if not _int(c.get("year")):
                errs.append("people: %s: year is not a whole number" % where)
            if not isinstance(c.get("about"), bool):
                errs.append("people: %s: about must be true or false" % where)
            for f in ("work", "text"):
                for lg in ("en", "fa"):
                    if not _filled(c.get(f), lg):
                        errs.append("people: %s: %s.%s is missing" % (where, f, lg))
            if not c.get("src"):
                errs.append("people: %s: no source" % where)
            for sk in c.get("src") or []:
                if sk not in srcs:
                    errs.append("people: %s: source %r is not in sources" % (where, sk))
                elif sk not in own:
                    errs.append("people: %s: source %r is not in the person's sources" % (where, sk))
            for w in c.get("wiki") or []:
                if not os.path.exists(os.path.join(ROOT, "site", "wiki", "wiki-%s.md" % w)):
                    errs.append("people: %s: wiki page %r does not exist" % (where, w))
            if c.get("step") and steps and c["step"] not in steps:
                errs.append("people: %s: step %r does not exist" % (where, c["step"]))
    return errs
