#!/usr/bin/env python3
"""The workspace's side of the build (contract C1 and C3 of docs/system/01-subsystems.md). AI draft, not reviewed by a person.

Run by tools/build_hooks/zzzzzzzzzzzzz-paper-workspace.sh after the papers hook and the versions hook:  paper_workspace.py DIST

  1. /api/papers/<slug>/activity.json for every paper of /api/papers.json: counts and links ONLY. No names, no thread text, no quotes,
     no queue numbers. The BUILD writes it (not the editor): it is made from what is already public, so it can never carry what the
     editor keeps private (comments, questions and errors that were raised but not published, change requests waiting for the author).
     Private counts come from the authorised /edit/api/ only (C3).
       questions   the research questions the paper answers (open = the paper says it has not tested it yet)
       changes     change requests ACCEPTED on the paper: commits of the manuscript with a Change-request trailer (open = 0 here)
       versions    paper/<slug>/vN tags, from /api/papers/<slug>/versions.json when the versions hook made it
       errors, discussion   0 until something is published for the paper
       life        brought 1 (the paper), evidence = public findings and claims, doubted = open questions and proof checks, carried = accepted change requests
     propose_url and report_url exist only for papers on the editor's allow-list (editor/config.json "proposals").
  2. shell/paper-bar.js and paper-bar.css are copied to /en/_app/ and linked from every built page that holds <div id="paper-bar">.
"""
import json, re, subprocess, sys
from pathlib import Path
from html import escape
from urllib.parse import quote, urlencode

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "editor"))
import wlf
import proposals  # noqa: E402  (stdlib only)

EDIT = "/edit/"


def allowed_papers(*, copies=False, cfg=None):
    """{slug: (root label, document)} of the papers where people may write from the reading page"""
    if cfg is None:
        cfg = json.loads((ROOT / "editor/config.json").read_text())
    if copies and cfg.get("features", {}).get("open_copies") is not True:
        return {}
    p = cfg.get("proposals") or {}
    if not isinstance(p, dict):
        return {}
    roots = {r["label"]: r for r in cfg.get("roots", [])}
    out = {}
    for label in p.get("allow") or []:
        meta = (p.get("papers") or {}).get(label) or {}
        r = roots.get(label) or {}
        if label == wlf.LABEL:
            if (p.get("wlf_text") is True and wlf.configured(label, r, meta)
                    and label not in cfg.get("private_roots", []) + cfg.get("blind_roots", [])):
                out.update({slug: (key, name) for key, (slug, name) in wlf.SECTIONS.items()})
            continue
        if copies:
            version = meta.get("released_version")
            if (not r or type(version) is not int or version <= 0 or meta.get("wlf_text")
                    or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", meta.get("slug") or "")
                    or not re.fullmatch(r"[\w.\-]+\.md", meta.get("doc") or "")
                    or proposals.forbidden(r.get("bib"), cfg.get("projects", {}).get(label))):
                continue
        if not meta.get("slug") or proposals.forbidden(label, r.get("path"), meta.get("slug"), meta.get("doc")) or label in cfg.get("private_roots", []) or label in cfg.get("blind_roots", []):
            continue
        out[meta["slug"]] = (label, meta["doc"])
    return out


def git_lines(*args):
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    return [x for x in r.stdout.splitlines() if x.strip()] if r.returncode == 0 else []


def accepted_changes(rec):
    if "source" not in rec:
        return 0
    src = "site/projects/" + rec["url"].rstrip("/").split("/")[-1] + "/" + rec["source"]
    return len(set(git_lines("log", "--extended-regexp", "--grep=^Change-request: ", "--format=%H", "--", src)))


def activity(slug, rec, dist, allow):
    ver = {}
    vf = dist / "api/papers" / slug / "versions.json"
    if vf.is_file():
        ver = json.loads(vf.read_text())
    latest = ver.get("latest") or {}
    versions = ver.get("versions") or []
    qs = [item for q in (json.loads((dist / "api/papers.json").read_text())["questions"]).values() for s, item in q["papers"] if s == slug]
    nq, oq = len(qs), len([i for i in qs if i.get("open")])
    nc = 0 if proposals.forbidden(slug) else accepted_changes(rec)
    url = rec.get("url") or f"/en/papers/{slug}/"
    pid = None
    if slug in allow:
        label, doc = allow[slug]
        pid = EDIT + "#" + quote(f"{label}/{doc}", safe="")
    # Use the exact public feed produced earlier in this build. Never read a private queue.
    total = doubts = 0
    results_url = None
    feed = dist / "api/papers" / slug / "results.json"
    if not proposals.forbidden(slug) and feed.is_file():
        data = json.loads(feed.read_text())
        if data["slug"] != slug:
            raise ValueError(f"Results feed does not belong to {slug}")
        total = len(data["findings"]) + len(data["claims"])
        doubts = len(data.get("doubts", []))
        results_url = f"/en/papers/{slug}/results/"
    counts = {"errors": (0, 0), "questions": (oq, nq), "changes": (0, nc), "results": (0, total), "discussion": (0, 0), "versions": (0, len(versions))}
    return {
        "schema_version": 1, "slug": slug,
        "version": {"number": latest.get("number"), "day": latest.get("day") or rec.get("date"), "tag": latest.get("tag"), "pdf_url": latest.get("pdf_url")},
        "counts": {k: {"open": o, "total": t} for k, (o, t) in counts.items()},
        "life": {"brought": 1 if "source" in rec else 0, "evidence": total, "doubted": oq + doubts, "carried": nc},
        "tab_urls": {"read": url, "errors": None, "questions": url + "#research-questions" if nq else None,
                     "changes": None, "results": results_url, "discussion": None, "versions": latest and f"/en/papers/{slug}/versions/" or None},
        "propose_url": pid + "&go=propose" if pid else None,
        "report_url": pid + "&raise=error" if pid else None,
    }


def copy_url(slug, lang, anchor=""):
    target = f"/edit/?do=copy&paper={slug}&lang={lang}" + ("#" + anchor if anchor else "")
    return "/account/?" + urlencode(dict(lang=lang, next=target))


def copy_links(html, slug, lang):
    """Keep links outside the quoted paragraph. Only public slugs and anchors travel."""
    fa = lang == "fa"

    def button(anchor=""):
        href = copy_url(slug, lang, anchor)
        words = "پیشنهاد تغییر" if fa else "Suggest a change"
        style = "pb-jump" if anchor else "pb-btn pb-propose"
        return f'<a class="{style}" data-copy="{anchor}" href="{escape(href)}">{words}</a>'

    marker = f'<div id="paper-bar" data-paper="{slug}">'
    if (marker not in html or 'data-copy=""' in html or (slug not in wlf.SLUGS and proposals.forbidden(slug))
            or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug)):
        return html
    html = html.replace(marker, marker + button() + " ", 1)

    def insert(match):
        prefix = match[1] + (match[3] or '') + (match[4] or '')
        return prefix + button(match[2]) + (" · " if match[3] and not match[4] else "")

    return re.sub(r'(<p id="(p-[a-z0-9-]+-[1-9][0-9]*)">.*?</p>)'
                  r'(<div class="rp-note"[^>]*>)?'
                  r'(<details class="rp-options"><summary>.*?</summary><div class="rp-choices">)?',
                  insert, html, flags=re.S)


def inject(dist):
    """link the script and the style into every built page with the bar's slot (once)"""
    n = 0
    copies = allowed_papers(copies=True)
    for f in list((dist / "en").rglob("index.html")) + list((dist / "fa").rglob("index.html")):
        t = f.read_text(encoding="utf-8", errors="replace")
        if 'id="paper-bar"' not in t or "paper-bar.js" in t:
            continue
        paper = re.search(r'id="paper-bar" data-paper="([a-z0-9-]+)"', t)
        if paper and paper[1] in copies:
            t = copy_links(t, paper[1], f.relative_to(dist).parts[0])
        add = '<link rel="stylesheet" href="/en/_app/paper-bar.css"><script defer src="/en/_app/paper-bar.js"></script>'
        t = t.replace("</head>", add + "</head>", 1) if "</head>" in t else t + add
        f.write_text(t, encoding="utf-8"); n += 1
    return n


def main(dist):
    dist = Path(dist)
    api = json.loads((dist / "api/papers.json").read_text())
    allow = allowed_papers()
    copies = allowed_papers(copies=True)
    import paper_repo
    flags = json.loads((ROOT / "editor/config.json").read_text()).get("features", {})
    (dist / "en/_app/paper-repo.js").write_bytes((ROOT / "shell/paper-repo.js").read_bytes())
    for slug, rec in api["papers"].items():
        a = activity(slug, rec, dist, allow)
        if slug == wlf.SLUG or not proposals.forbidden(slug):
            if slug in allow:
                a.update(propose_url=EDIT + "#paper=" + slug, report_url=None)
            paper_repo.build(dist, slug, rec, a, copies=slug in copies,
                             reports=slug in allow and flags.get("error_pilot") is True,
                             summaries=slug in allow and flags.get("reader_reports") is True,
                             reviews=slug in allow and flags.get("proposal_pages") is True)
        out = dist / "api/papers" / slug
        out.mkdir(parents=True, exist_ok=True)
        (out / "activity.json").write_text(json.dumps(a, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for n in ("paper-bar.js", "paper-bar.css"):
        data = (ROOT / "shell" / n).read_bytes()
        if n == "paper-bar.js":
            words = json.loads((ROOT / "editor/writer.yml").read_text())
            data = data.replace(b"/*WRITER_WORDS*/null", json.dumps(words).encode())
        (dist / "en/_app" / n).write_bytes(data)
    print(f"paper workspace: activity.json for {len(api['papers'])} papers, bar linked in {inject(dist)} pages, writing from the reading page for {sorted(allow)}")


def scratch_workspace(directory, grants, *, enabled=False):
    """Seed a new private pilot from the tracked civic manuscript only. Never run by the build."""
    from paper_journal import DOC, SLUG, Workspace
    if enabled is not True:
        raise proposals.Refused("Pilot unavailable", 404)
    source = f"site/projects/{SLUG}/{DOC}"
    text = subprocess.check_output(["git", "-C", str(ROOT), "show", "HEAD:" + source]).decode()
    return Workspace(directory, grants, enabled=True, seed=proposals.review.strip(text))


if __name__ == "__main__":
    main(sys.argv[1])
