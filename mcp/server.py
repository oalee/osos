#!/usr/bin/env python3
"""OSOS read-only MCP server (Streamable HTTP, stateless, JSON responses).

Reads the built OSOS site from DATA_DIR (default /data, mounted read-only):
  en/*.json, fa/*.json (mystmd page JSON), en|fa/myst.search.json, versions.json, nav.json,
  mcp-src/decisions.md and mcp-src/levels.yml (copied there by build-sites.sh).
No network access, no tokens. Every result carries absolute public URLs.

mcp==2.3.0 API used: mcp.server.MCPServer, @tool(annotations=ToolAnnotations(...)), @resource(uri),
MCPServer.streamable_http_app(json_response=True, stateless_http=True, ...) wrapped in a small ASGI guard.
"""
import asyncio
import json
import math
import os
import re
import time
from collections import defaultdict, deque

import yaml
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

DATA = os.environ.get("DATA_DIR", "/data")
SITE = os.environ.get("SITE_URL", "https://ososcience.duckdns.org").rstrip("/")
GIT_HISTORY = SITE + "/git/osos/osos/commits/branch/main"
LANGS = ("en", "fa")
MAX_BODY = 64 * 1024
MAX_RESPONSE = 200 * 1024
TOOL_BUDGET = 90 * 1024          # bytes of tool text; leaves a wide margin below MAX_RESPONSE
TIMEOUT = 10.0
RATE_LIMIT = 60
RATE_WINDOW = 60.0
TRUSTED_PROXIES = {p.strip() for p in os.environ.get("TRUSTED_PROXIES", "127.0.0.1,::1").split(",") if p.strip()}
ALLOWED_ORIGINS = {SITE}
LOCAL_ORIGIN = re.compile(r"^https?://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?$")

INSTRUCTIONS = (
    "OSOS (Open Source Open Science) is a public platform where research is written, reviewed, explained and "
    "reproduced in the open, in English and Farsi. This server is read-only: it lets you search and read the "
    "published pages, the audience levels (easy, standard, informed, expert), the public record of questions (Q), "
    "problems (P), ideas (I) and decisions (D), each page's Git history and its AI provenance. "
    "OSOS is in a testing phase. Most content is AI-drafted and has NOT been verified by a person unless a page's "
    "provenance says human_reviewed is true; say so when you relay it. Always cite the absolute URL returned with "
    "each result so the user can open the source. Suggested start: search, then get_page; use get_navigation to see "
    "related pages and records."
)

# ---------------------------------------------------------------------------------------------- data access

_file_cache = {}   # path -> (mtime_ns, size, value)


def _load(path, loader):
    try:
        st = os.stat(path)
    except OSError:
        return None
    key = (st.st_mtime_ns, st.st_size)
    hit = _file_cache.get(path)
    if hit and hit[0] == key:
        return hit[1]
    try:
        with open(path, encoding="utf-8") as f:
            val = loader(f)
    except (OSError, ValueError, yaml.YAMLError):
        return None
    _file_cache[path] = (key, val)
    return val


def _json(path):
    return _load(path, json.load)


def _yaml(path):
    return _load(path, yaml.safe_load)


def _text(path):
    return _load(path, lambda f: f.read())


def nav():
    return _json(os.path.join(DATA, "nav.json")) or {}


def versions():
    return _json(os.path.join(DATA, "versions.json")) or {}


def levels_cfg():
    return (_yaml(os.path.join(DATA, "mcp-src", "levels.yml")) or {}).get("levels", [])


def search_index(lang):
    return (_json(os.path.join(DATA, lang, "myst.search.json")) or {}).get("records", [])


def norm_slug(slug):
    s = str(slug or "").strip().split("#")[0].split("?")[0].strip("/")
    s = s.rsplit("/", 1)[-1]
    if s.endswith(".md") or s.endswith(".json"):
        s = s.rsplit(".", 1)[0]
    if not re.fullmatch(r"[A-Za-z0-9._-]+", s) or s.startswith("."):
        raise ToolError("Invalid slug %r. Use a page slug such as 'osos-explainer' (see search results)." % slug)
    return s


def norm_lang(lang):
    lang = (lang or "en").strip().lower()
    if lang not in LANGS:
        raise ToolError("lang must be 'en' or 'fa'.")
    return lang


def page_slugs(lang="en"):
    d = os.path.join(DATA, lang)
    try:
        return sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json") and not f.startswith("myst."))
    except OSError:
        return []


def load_page(slug, lang):
    slug = norm_slug(slug)
    lang = norm_lang(lang)
    page = _json(os.path.join(DATA, lang, slug + ".json"))
    if page is None:
        raise ToolError("No page %r in %r. Known pages: %s" % (slug, lang, ", ".join(page_slugs(lang))))
    return slug, lang, page


def page_url(slug, lang="en", anchor=None):
    u = "%s/%s/%s/" % (SITE, lang, "" if slug == "index" else slug)
    return u + ("#" + anchor if anchor else "")


def abs_url(url, lang):
    if not url:
        return url
    if re.match(r"^[a-z][a-z0-9+.-]*:", url):
        return url
    if url.startswith("#"):
        return url
    if url.startswith("/"):
        if url.startswith("/%s/" % lang) or url.startswith("/provenance") or url.startswith("/assets") \
                or url.startswith("/git") or url.startswith("/learn") or url.startswith("/en/") or url.startswith("/fa/"):
            return SITE + url
        return SITE + "/" + lang + url
    return url


# ---------------------------------------------------------------------------------------- mdast -> markdown

INLINE = {"text", "emphasis", "strong", "link", "inlineCode", "inlineMath", "crossReference", "cite", "citeGroup",
          "footnoteReference", "delete", "subscript", "superscript", "break", "abbreviation", "span", "image",
          "inlineExpression", "mystRole", "underline", "smallcaps", "keyboard", "time", "linkBlock"}


def _join(children, lang, depth_lang=None):
    parts = [c for c in children if isinstance(c, dict)]
    inline = all(c.get("type") in INLINE for c in parts)
    outs = [md(c, lang) for c in parts]
    outs = [o for o in outs if o != ""]
    return ("" if inline else "\n\n").join(outs)


def md(n, lang):
    t = n.get("type")
    ch = n.get("children") or []
    if t in ("comment", "mystComment", "target", "footnoteDefinition_skip"):
        return ""
    if t == "text":
        return n.get("value", "")
    if t == "inlineCode":
        return "`%s`" % n.get("value", "")
    if t == "code":
        return "```%s\n%s\n```" % (n.get("lang") or "", n.get("value", ""))
    if t == "math":
        return "$$\n%s\n$$" % n.get("value", "")
    if t == "inlineMath":
        return "$%s$" % n.get("value", "")
    if t == "heading":
        return "#" * min(6, (n.get("depth") or 1)) + " " + _join(ch, lang)
    if t == "strong":
        return "**%s**" % _join(ch, lang)
    if t == "emphasis":
        return "*%s*" % _join(ch, lang)
    if t == "link":
        return "[%s](%s)" % (_join(ch, lang), abs_url(n.get("url", ""), lang))
    if t == "break":
        return "\n"
    if t == "thematicBreak":
        return "---"
    if t == "image":
        return "[Image: %s](%s)" % (n.get("alt", ""), abs_url(n.get("url", ""), lang))
    if t == "list":
        lines = []
        for i, li in enumerate(ch):
            body = _join(li.get("children", []), lang).replace("\n", "\n  ")
            lines.append(("%d. " % (i + 1) if n.get("ordered") else "- ") + body)
        return "\n".join(lines)
    if t == "blockquote":
        return "\n".join("> " + l for l in _join(ch, lang).split("\n"))
    if t == "admonition":
        return "> **%s**\n> " % (n.get("kind") or "note").capitalize() + _join(ch, lang).replace("\n", "\n> ")
    if t == "admonitionTitle":
        return "**%s**" % _join(ch, lang)
    if t == "tabSet":
        return "\n\n".join(md(c, lang) for c in ch)
    if t == "tabItem":
        return "#### Tab: %s\n\n%s" % (n.get("title", ""), _join(ch, lang))
    if t == "table":
        rows = []
        for r in ch:
            rows.append("| " + " | ".join(_join(c.get("children", []), lang).replace("\n", " ") for c in r.get("children", [])) + " |")
        if len(rows) > 1:
            rows.insert(1, "|" + "---|" * max(1, rows[0].count("|") - 1))
        return "\n".join(rows)
    if t == "container":
        return _join(ch, lang)
    if t == "caption":
        return "*%s*" % _join(ch, lang)
    if "value" in n and not ch:
        return str(n.get("value", ""))
    return _join(ch, lang)


def find_tabs(root):
    """The first tabSet of a page (explainer levels)."""
    if isinstance(root, dict):
        if root.get("type") == "tabSet":
            return root
        for c in root.get("children", []) or []:
            r = find_tabs(c)
            if r:
                return r
    return None


def match_level(query, lang_tabs_titles):
    q = norm_text(query)
    cfg = levels_cfg()
    ids = {}
    for lv in cfg:
        names = [lv["id"], lv.get("label", ""), lv.get("label_fa", "")] + list(lv.get("aliases") or [])
        ids[lv["id"]] = {norm_text(x) for x in names if x}
        v = lv.get("variant")
        if v:
            ids[v["id"]] = {norm_text(x) for x in [v["id"], v.get("label", ""), v.get("label_fa", "")] + list(v.get("aliases") or []) if x}
    for lid, names in ids.items():
        if q in names:
            return lid
    return None


def tab_levels(tabs):
    """[(level_id, title)] for each tabItem, matched to levels.yml by label or label_fa."""
    out = []
    cfg = levels_cfg()
    for it in tabs.get("children", []):
        title = it.get("title", "")
        lid = None
        for lv in cfg:
            for cand, lab in ((lv["id"], [lv.get("label"), lv.get("label_fa")]),
                              ((lv.get("variant") or {}).get("id"), [(lv.get("variant") or {}).get("label"), (lv.get("variant") or {}).get("label_fa")])):
                if cand and norm_text(title) in {norm_text(x) for x in lab if x}:
                    lid = cand
        out.append((lid, title, it))
    return out


# ---------------------------------------------------------------------------------------------- text / search

def norm_text(s):
    s = (s or "").lower().replace("ي", "ی").replace("ك", "ک")
    return re.sub(r"\s+", " ", s).strip()


def tokens(s):
    return [t for t in re.findall(r"\w+", norm_text(s)) if t]


def search_pages(query, lang, limit):
    toks = tokens(query)
    if not toks:
        raise ToolError("Empty query.")
    need = max(1, math.ceil(len(toks) / 2)) if len(toks) > 1 else 1
    best = {}
    for rec in search_index(lang):
        hier = rec.get("hierarchy") or {}
        heads = " ".join(str(v) for v in hier.values() if v)
        content = rec.get("content") or ""
        nh, nc = norm_text(heads), norm_text(content)
        score, hit = 0.0, 0
        for t in toks:
            ch, cc = nh.count(t), nc.count(t)
            if ch or cc:
                hit += 1
                score += (3 * (1 + math.log(ch)) if ch else 0) + ((1 + math.log(cc)) if cc else 0)
        if hit < need:
            continue
        score *= hit / len(toks)
        url = rec.get("url") or "/"
        path, _, frag = url.partition("#")
        slug = path.strip("/") or "index"
        key = url
        # snippet
        text = content or heads
        low = norm_text(text)
        pos = min([low.find(t) for t in toks if low.find(t) >= 0] or [0])
        snip = re.sub(r"\s+", " ", text[max(0, pos - 100): pos + 200]).strip()
        levels = [k for k in ("lvl6", "lvl5", "lvl4", "lvl3", "lvl2") if hier.get(k)]
        section = hier.get(levels[0]) if levels else None
        item = {
            "title": hier.get("lvl1"),
            "section": section,
            "snippet": snip,
            "slug": slug,
            "lang": lang,
            "url": page_url(slug, lang, frag or None),
            "score": round(score, 2),
        }
        if key not in best or best[key]["score"] < item["score"]:
            best[key] = item
    res = sorted(best.values(), key=lambda r: -r["score"])
    return res[:limit]


# ------------------------------------------------------------------------------------------------ records

def parse_records():
    path = os.path.join(DATA, "mcp-src", "decisions.md")

    def parse(f):
        return _parse_records_text(f.read())
    return _load(path, parse) or []


def _md_links(s):
    def rep(m):
        label, href = m.group(1), m.group(2)
        if href.startswith("#"):
            return "[%s](%s)" % (label, page_url("decisions", "en", href[1:]))
        if re.match(r"^[a-z]+:", href):
            return m.group(0)
        if href.startswith("/provenance/"):   # verbatim copies are served under /provenance-files/
            href = "/provenance-files/" + href[len("/provenance/"):]
        if href.startswith("/"):
            return "[%s](%s)" % (label, SITE + href)
        base = href.split("#")[0].rsplit("/", 1)[-1]
        if base.endswith(".md"):
            return "[%s](%s)" % (label, page_url(base[:-3], "en"))
        return m.group(0)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", rep, s)


KINDS = {"question": "question", "problem": "problem", "idea": "idea", "decision": "decision"}
LETTER = {"q": "question", "p": "problem", "i": "idea", "d": "decision"}


def _parse_records_text(txt):
    recs, cur = [], None
    project, pname = None, None
    label, label_scope = None, None
    for line in txt.split("\n"):
        m = re.match(r"^\(project-([a-z0-9]+)\)=$", line)
        if m:
            project = m.group(1)
            continue
        if line.startswith("## "):
            pname = line[3:].strip()
            cur = None
            continue
        m = re.match(r"^\((?:([a-z][a-z0-9-]*)-)?([qpid]-\d+)\)=$", line)
        if m:
            cur = None
            label = m.group(0)[1:-2]          # the MyST anchor, e.g. "q-001" or "wlf-propaganda-p-001"
            label_scope = m.group(1)          # set for records of projects other than osos
            continue
        m = re.match(r"^### ([QPID]-\d+) · (\w+) · (.+?)(?: \(([^)]*)\))?\s*$", line)
        if m:
            scoped = label_scope and label and label.endswith(m.group(1).lower())
            cur = {"id": ("%s/%s" % (label_scope, m.group(1))) if scoped else m.group(1),
                   "type": KINDS.get(m.group(2).lower(), m.group(2).lower()),
                   "status": m.group(3).strip(), "date": m.group(4), "project": project, "project_name": pname,
                   "_anchor": label if scoped else None, "_lines": []}
            recs.append(cur)
            continue
        if cur is not None:
            cur["_lines"].append(line)
    for r in recs:
        lines = r.pop("_lines")
        fields, body, last = {}, [], None
        for l in lines:
            fm = re.match(r"^- (?:\*\*)?([A-Za-z][A-Za-z ]*?):(?:\*\*)?\s*(.*)$", l)
            cm = re.match(r"^\s+(?:- )?(.*\S)\s*$", l)
            if fm:
                last = fm.group(1).strip()
                fields[last] = _md_links(fm.group(2).strip())
            elif cm and last:
                item = cm.group(1)
                fields[last] = (fields[last] + "\n" + _md_links(item)).strip()
                sub = re.match(r"^([A-Za-z][A-Za-z ]*): (.*)$", item)
                if last == "Links" and sub:
                    fields[sub.group(1)] = _md_links(sub.group(2))
            elif l.strip():
                body.append(l.strip())
        title, rest = "", body
        if body:
            first = body[0]
            bm = re.match(r"^\*\*(.+?)\*\*:?\s*(.*)$", first)
            if bm:
                title = bm.group(1).rstrip(":").strip()
                rest = ([bm.group(2)] if bm.group(2) else []) + body[1:]
            else:
                title = first
                rest = body[1:]
        r["title"] = _md_links(title)
        r["text"] = _md_links("\n".join(rest))
        r["fields"] = fields
        r["anchor"] = r.pop("_anchor", None) or r["id"].lower()
        rid = r["id"] if "/" in r["id"] else "osos/" + r["id"]
        r["url"] = SITE + "/en/records/" + rid + "/"
    return recs


# ------------------------------------------------------------------------------------------------- output

def out(obj):
    """Serialize to compact JSON text; shrink the largest string until under TOOL_BUDGET bytes."""
    s = json.dumps(obj, ensure_ascii=False)
    if len(s.encode()) <= TOOL_BUDGET:
        return s
    obj = json.loads(s)
    for _ in range(40):
        s = json.dumps(obj, ensure_ascii=False)
        over = len(s.encode()) - TOOL_BUDGET
        if over <= 0:
            return s
        # find largest string field
        best = (0, None, None)
        stack = [obj]
        while stack:
            o = stack.pop()
            items = o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else []
            for k, v in items:
                if isinstance(v, str) and len(v) > best[0]:
                    best = (len(v), o, k)
                elif isinstance(v, (dict, list)):
                    stack.append(v)
        _, holder, key = best
        if holder is None:
            break
        v = holder[key]
        cut = max(200, len(v) - over - 100)
        holder[key] = v[:cut] + "\n[truncated: response size limit; open the URL for the full text]"
        if isinstance(holder, dict):
            holder["truncated"] = True
    return json.dumps(obj, ensure_ascii=False)[:TOOL_BUDGET]


# ------------------------------------------------------------------------------------------------- server

mcp = MCPServer("osos", instructions=INSTRUCTIONS, version="0.1.0")
RO = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)


@mcp.tool(annotations=RO, title="Search OSOS")
def search(query: str, lang: str = "en", limit: int = 10) -> str:
    """Full-text search over all published OSOS pages (research papers, explainers, roadmap, decisions, how it
    works). Use this first when you do not know a page slug. lang is 'en' or 'fa' (Farsi pages are searched in
    Farsi). Returns up to `limit` (1-25) results, each with page title, section, a text snippet, the page slug
    (pass it to get_page) and an absolute URL you should cite."""
    lang = norm_lang(lang)
    limit = max(1, min(25, int(limit)))
    res = search_pages(query, lang, limit)
    return out({"query": query, "lang": lang, "count": len(res), "results": res,
                "note": "OSOS is in testing; content is AI-drafted unless its provenance says human reviewed."})


@mcp.tool(annotations=RO, title="Get a page")
def get_page(slug: str, lang: str = "en", level: str | None = None) -> str:
    """Return the text of one OSOS page as Markdown, with its absolute URL, title, provenance summary and the
    audience levels it offers. slug is the page id from search results (for example 'osos-explainer', 'roadmap',
    'wlf-paper'). lang is 'en' or 'fa'. For explainer pages that have level tabs, pass level (easy, standard,
    informed, expert, children, or an alias such as 'simple' or 'teen'; see list_levels) to receive only that
    tab, which is much shorter than the full page. Pages without tabs ignore level."""
    slug, lang, page = load_page(slug, lang)
    root = page.get("mdast") or {}
    full = md(root, lang)
    fm = page.get("frontmatter") or {}
    prov = (fm.get("options") or {}).get("provenance") or {}
    res = {"slug": slug, "lang": lang, "title": fm.get("title"), "url": page_url(slug, lang),
           "other_language_url": page_url(slug, "fa" if lang == "en" else "en"),
           "provenance": _prov_summary(prov)}
    tabs = find_tabs(root)
    available = []
    if tabs:
        tl = tab_levels(tabs)
        available = [{"level": lid, "tab": title} for lid, title, _ in tl]
    res["available_levels"] = available
    if level:
        if not tabs:
            res["level_note"] = "This page has no level tabs; returning the full page."
        else:
            lid = match_level(level, None)
            if lid == "research":
                raise ToolError("The 'research' level is not a text: read the paper, method and data pages (see get_navigation).")
            if lid is None:
                raise ToolError("Unknown level %r. Use one of: %s." % (level, ", ".join(l["id"] for l in levels_cfg() if l["id"] != "research") + ", children"))
            for l_id, title, item in tl:
                if l_id == lid:
                    text = _join(item.get("children", []), lang)
                    anchor = next((l["anchor"] for l in levels_cfg() if l["id"] == lid), None)
                    res.update({"level": lid, "tab": title, "text": text, "chars": len(text), "full_chars": len(full),
                                "url": page_url(slug, lang, anchor)})
                    return out(res)
            raise ToolError("This page has no %r tab. Available: %s." % (level, ", ".join(a["tab"] for a in available)))
    res.update({"text": full, "chars": len(full), "full_chars": len(full)})
    return out(res)


def _prov_summary(prov):
    if not prov:
        return {"recorded": False, "summary": "No provenance recorded in this page's frontmatter."}
    reviewed = bool(prov.get("human_reviewed"))
    p = prov.get("prompt")
    return {"recorded": True, "made_by": prov.get("made_by"), "human_reviewed": reviewed,
            "prompt_path": p, "prompt_url": prov_url(p),
            "summary": "%s. %s" % (prov.get("made_by"), "Reviewed by a person." if reviewed else "Not yet reviewed by a person.")}


def prov_url(p):
    if not p:
        return None
    p = str(p)
    if p.startswith("provenance/"):
        p = p[len("provenance/"):]
    return "%s/provenance-files/%s" % (SITE, p)


def _projects():
    n = nav()
    projects = {}
    for slug, e in n.items():
        pid = e.get("project")
        if not pid:
            continue
        p = projects.setdefault(pid, {"id": pid, "name": None, "tabs": [], "records": set()})
        crumbs = e.get("crumbs", {}).get("en", [])
        if len(crumbs) >= 2 and p["name"] is None:
            p["name"] = crumbs[-2]["title"] if "slug" not in crumbs[-2] else None
        if not p["tabs"]:
            p["tabs"] = [{"key": t["key"], "title": t["title"], "slug": t["slug"], "url": page_url(t["slug"])}
                         for t in e.get("tabs", {}).get("en", [])]
        for r in e.get("records", []):
            p["records"].add(r["id"])
    return projects


@mcp.tool(annotations=RO, title="List projects")
def list_projects() -> str:
    """List the research projects hosted on OSOS (project #0 is OSOS itself, #1 is a study of propaganda around
    Woman Life Freedom). Each project has an id, a name, its tabs (overview, explainer, paper, method, data,
    process log) with absolute URLs, and the IDs of related Q/P/I/D records. Start here to explore a project."""
    recs = parse_records()
    projs = []
    for pid, p in sorted(_projects().items()):
        overview = next((t for t in p["tabs"] if t["key"] == "overview"), None)
        projs.append({"id": pid, "name": p["name"], "url": overview["url"] if overview else page_url("projects"),
                      "tabs": p["tabs"],
                      "records": sorted(r["id"] for r in recs if r.get("project") == pid)})
    return out({"projects_index_url": page_url("projects"), "projects": projs})


def _rec_short(r):
    return {"id": r["id"], "type": r["type"], "status": r["status"], "date": r["date"], "project": r["project"],
            "title": r["title"], "url": r["url"]}


@mcp.tool(annotations=RO, title="List records")
def list_records(project: str | None = None, type: str | None = None, status: str | None = None) -> str:
    """List entries of the public record of questions (Q), problems (P), ideas (I) and decisions (D), with
    optional filters. project: 'osos' or 'wlf'. type: question, problem, idea or decision (or Q/P/I/D).
    status: for example open, answered, accepted, resolved. Returns id, type, status, date, title and a URL
    anchor on the decisions page. Use get_record for the full entry."""
    recs = parse_records()
    t = None
    if type:
        t = LETTER.get(type.strip().lower()[:1]) if len(type.strip()) == 1 else type.strip().lower().rstrip("s")
    sel = [r for r in recs
           if (not project or (r["project"] or "") == project.strip().lower())
           and (not t or r["type"] == t)
           and (not status or r["status"].lower() == status.strip().lower())]
    return out({"count": len(sel), "records_url": page_url("decisions"), "records": [_rec_short(r) for r in sel]})


@mcp.tool(annotations=RO, title="Get a record")
def get_record(id: str) -> str:
    """Return one Q/P/I/D record in full by its ID (for example 'D-001' or 'Q-002' for project osos, or
    'wlf-propaganda/P-001' for another project): title, status, date, text, and fields such as pages affected,
    source, implemented-by commits, and what it supersedes or revisits. Includes the absolute URL of the entry on
    the decisions page, which you should cite."""
    key = (id or "").strip().upper()
    if key.startswith("OSOS/"):
        key = key[5:]
    for r in parse_records():
        if r["id"].upper() == key:
            return out(r)
    raise ToolError("No record %r. IDs look like Q-001, P-001, I-001, D-001; use list_records to see them." % id)


def _versions_for(slug):
    n = nav().get(slug)
    v = versions()
    path = (n or {}).get("path")
    if path and path in v:
        return path, v[path]
    for k in v:
        if k.rsplit("/", 1)[-1] == slug + ".md":
            return k, v[k]
    return None, None


@mcp.tool(annotations=RO, title="Get page history")
def get_history(slug: str) -> str:
    """Return the Git version history of a page (newest first): each version's date, commit SHA, commit subject,
    and absolute URLs to view the page at that commit and to compare it with the current main branch, in the
    read-only public Git record. Use it to answer how a page changed and when. slug is a page id such as 'roadmap'."""
    slug = norm_slug(slug)
    path, rec = _versions_for(slug)
    if not rec:
        raise ToolError("No history for %r. Known pages: %s" % (slug, ", ".join(page_slugs("en"))))
    vs = rec.get("versions", [])
    return out({"slug": slug, "source_path": path, "page_url": page_url(slug), "version_count": len(vs),
                "git_history_url": GIT_HISTORY, "versions": vs})


@mcp.tool(annotations=RO, title="Get page provenance")
def get_provenance(slug: str, lang: str = "en") -> str:
    """Return who or what made a page: the frontmatter provenance (made_by, whether a person reviewed it, the
    prompt that produced it) with an absolute URL to the verbatim prompt, plus the notice shown in the page footer.
    OSOS is in testing: unless human_reviewed is true, treat the content as an AI draft and say so."""
    slug, lang, page = load_page(slug, lang)
    prov = ((page.get("frontmatter") or {}).get("options") or {}).get("provenance") or {}
    s = _prov_summary(prov)
    s.update({"slug": slug, "lang": lang, "page_url": page_url(slug, lang), "provenance_page_url": page_url("provenance", lang),
              "footer": "AI-drafted unless marked reviewed. " + s["summary"],
              "history_url": GIT_HISTORY})
    return out(s)


@mcp.tool(annotations=RO, title="List audience levels")
def list_levels() -> str:
    """List the audience levels OSOS uses to explain the same work at different depths (easy, standard, informed,
    expert, plus a children's variant of easy and a research level that points to the paper, method and data).
    Returns each level's id, labels in English and Farsi, writing rules, aliases accepted by get_page, and a URL.
    The method is interim (decision D-001) and not yet validated."""
    return out(_levels_obj())


def _levels_obj():
    lv = []
    for l in levels_cfg():
        e = {"id": l["id"], "label": l.get("label"), "label_fa": l.get("label_fa"), "rules": l.get("rules"),
             "aliases": l.get("aliases") or [], "anchor": l.get("anchor")}
        if l.get("variant"):
            e["variant"] = l["variant"]
        lv.append(e)
    return {"status": "interim (decision D-001); validation not yet done",
            "decision_url": page_url("decisions", "en", "d-001"), "method_page_url": page_url("decisions", "en", "d-001"),
            "example_url": page_url("osos-explainer"), "levels": lv}


@mcp.tool(annotations=RO, title="Get page navigation")
def get_navigation(slug: str, lang: str = "en") -> str:
    """Return where a page sits: its breadcrumb, its project, the sibling tabs of that project (overview,
    explainer, paper, method, data, process log) and the Q/P/I/D records related to it, all with absolute URLs.
    Use it to move from one page to its neighbours or to find the decisions behind a page."""
    slug = norm_slug(slug)
    lang = norm_lang(lang)
    e = nav().get(slug)
    if e is None:
        raise ToolError("No navigation for %r. Known pages: %s" % (slug, ", ".join(sorted(nav()))))
    crumbs = []
    for c in e.get("crumbs", {}).get(lang, []):
        crumbs.append({"title": c["title"], "url": page_url(c["slug"], lang) if "slug" in c else None})
    tabs = [{"key": t["key"], "title": t["title"], "slug": t["slug"], "url": page_url(t["slug"], lang)}
            for t in e.get("tabs", {}).get(lang, [])]
    recs = [{"id": r["id"], "title": r["title"].get(lang) or r["title"].get("en"), "url": page_url("decisions", lang, r["anchor"])}
            for r in e.get("records", [])]
    return out({"slug": slug, "lang": lang, "url": page_url(slug, lang), "source_path": e.get("path"),
                "project": e.get("project"), "breadcrumb": crumbs, "tabs": tabs, "related_records": recs})


def graph():
    return _json(os.path.join(DATA, "mcp-src", "graph.json")) or {}


def _node_id(raw, g):
    """Accept a project slug ('wlf-propaganda'), 'osos/D-013' or a bare record id ('D-013', read as osos/D-013)."""
    key = (raw or "").strip().strip("/")
    ids = {n["id"] for n in g.get("nodes", [])}
    if key.lower() in ids:
        return key.lower()
    if re.fullmatch(r"[A-Za-z]-\d+", key):
        key = "osos/" + key
    if "/" in key:
        scope, rid = key.rsplit("/", 1)
        key = scope.lower() + "/" + rid.upper()
    return key if key in ids else None


def _gn(n):
    return {"id": n["id"], "kind": n["kind"], "status": n.get("status"), "title": n["title"], "audience": n["audience"],
            "level": n.get("level"), "url": n["url"]}


@mcp.tool(annotations=RO, title="Idea map view")
def idea_map(view: str = "list") -> str:
    """Return one view of the OSOS idea map, a knowledge graph of projects, proposals, questions, problems, ideas,
    decisions, topics (disciplines and concepts), cited works, bugs (flaws in an argument or institution), claims
    and case studies, joined by typed links (depends-on, supports, part-of, addresses, answers, supersedes,
    relates-to, broader, about, cites, affects, contradicts, case-of, implements). view: 'list' (all views),
    'projects' (how the projects connect), 'all' (records visible by default), 'questions', 'problems', 'ideas',
    'decisions', 'topics', 'proposals', 'works', or 'project-<slug>' (for example 'project-osos'). Each node has its
    kind, status, audience (general, feature or technical), level (1 discipline to 4 works and technical) and a URL.
    Large views show only the most linked items (see shown and total). Not reviewed by a person."""
    g = graph()
    if not g:
        raise ToolError("The idea map data is not available on this server yet.")
    nodes = {n["id"]: n for n in g["nodes"]}
    v = (view or "list").strip().lower()
    if v == "list":
        return out({"idea_map_url": page_url("idea-map"), "link_types": g["link_types"],
                    "views": [{"view": x["key"], "title": x["title"], "page_url": x["page"], "svg_url": x["svg"],
                               "shown": len(x["nodes"]), "total": x["total"]} for x in g["views"]] +
                             [{"view": "projects", "title": "How the projects connect",
                               "page_url": SITE + "/en/", "svg_url": SITE + "/explore/#/map", "shown": 5, "total": 5}]})
    if v == "projects":
        ids = [n["id"] for n in g["nodes"] if n["type"] == "project"]
        title, page, svg = "How the projects connect", SITE + "/en/", SITE + "/explore/#/map"
        total = len(ids)
    else:
        x = next((x for x in g["views"] if x["key"] == v), None)
        if not x:
            raise ToolError("Unknown view %r. Use one of: projects, %s." % (view, ", ".join(y["key"] for y in g["views"])))
        ids, title, page, svg, total = x["nodes"], x["title"], x["page"], x["svg"], x["total"]
    s = set(ids)
    return out({"view": v, "title": title, "page_url": page, "svg_url": svg, "shown": len(ids), "total": total,
                "nodes": [_gn(nodes[i]) for i in ids],
                "links": [dict(l) for l in g["links"] if l["from"] in s and l["to"] in s]})


@mcp.tool(annotations=RO, title="Related items")
def related(id: str) -> str:
    """List what is linked to one item of the idea map, with the type of each link and a URL. id: a project slug
    ('wlf-propaganda'), a record ID ('osos/D-013', or 'D-013' for project osos), or a knowledge-graph id such as
    'topic/propaganda', 'work/kermani2023mahsaamini', 'proposal/wlf-labelling', 'bug/manipulation',
    'claim/prebunking-works' or 'case/vtaiwan'. Returns neighbours grouped as outgoing (this item links to the other)
    and incoming (the other links to this item). Use it to find what answers a question, what a project cites, which
    topics something is about, or what addresses a bug."""
    g = graph()
    if not g:
        raise ToolError("The idea map data is not available on this server yet.")
    nid = _node_id(id, g)
    nodes = {n["id"]: n for n in g["nodes"]}
    if not nid:
        raise ToolError("No project or record %r. Use a project slug such as 'osos' or a record ID such as 'osos/D-013'." % id)
    outg = [{"type": l["type"], "to": _gn(nodes[l["to"]])} for l in g["links"] if l["from"] == nid]
    inc = [{"type": l["type"], "from": _gn(nodes[l["from"]])} for l in g["links"] if l["to"] == nid]
    n = nodes[nid]
    res = {"item": dict(_gn(n), type=n["type"]), "outgoing": outg, "incoming": inc, "idea_map_url": page_url("idea-map")}
    if n["type"] == "project":
        res["item"].update({"repository": n.get("repo") or "repository not created yet", "goal": n.get("goal"),
                            "records_in_project": sum(1 for m in g["nodes"] if m["type"] == "record" and m["scope"] == nid)})
    return out(res)


# ---- resources

@mcp.resource("osos://levels", name="levels", title="OSOS audience levels", mime_type="application/json",
              description="The audience levels (from levels.yml).")
def res_levels() -> str:
    return out(_levels_obj())


@mcp.resource("osos://records", name="records", title="OSOS questions, problems, ideas and decisions",
              mime_type="application/json", description="All Q/P/I/D records (short form).")
def res_records() -> str:
    return out({"records_url": page_url("decisions"), "records": [_rec_short(r) for r in parse_records()]})


@mcp.resource("osos://page/{lang}/{slug}", name="page", title="OSOS page (Markdown)", mime_type="text/markdown",
              description="The Markdown text of a published page, for example osos://page/en/roadmap.")
def res_page(lang: str, slug: str) -> str:
    slug, lang, page = load_page(slug, lang)
    text = md(page.get("mdast") or {}, lang)
    head = "# %s\n\nURL: %s\n\n" % ((page.get("frontmatter") or {}).get("title") or slug, page_url(slug, lang))
    b = (head + text).encode()
    if len(b) > TOOL_BUDGET:
        return b[:TOOL_BUDGET].decode("utf-8", "ignore") + "\n\n[truncated: response size limit; open the URL for the full text]"
    return head + text


# ----------------------------------------------------------------------------------------- ASGI guard

class Guard:
    """Origin check, per-IP rate limit, body and time limits in front of the MCP app. Only /mcp is served."""

    def __init__(self, app, limit=RATE_LIMIT, window=RATE_WINDOW):
        self.app, self.limit, self.window = app, limit, window
        self.hits = defaultdict(deque)
        self.calls = 0

    @staticmethod
    def _reply(status, msg, extra=()):
        body = json.dumps({"error": msg}).encode()
        headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())] + list(extra)
        return status, headers, body

    async def _send(self, send, status, msg, extra=()):
        s, h, b = self._reply(status, msg, extra)
        await send({"type": "http.response.start", "status": s, "headers": h})
        await send({"type": "http.response.body", "body": b})

    def client_ip(self, scope, headers):
        peer = (scope.get("client") or ("unknown", 0))[0]
        if peer in TRUSTED_PROXIES:
            xff = headers.get(b"x-forwarded-for", b"").decode("latin1")
            if xff:
                return xff.split(",")[-1].strip() or peer
        return peer

    def allowed(self, ip):
        now = time.monotonic()
        self.calls += 1
        if self.calls % 500 == 0:
            for k in [k for k, d in self.hits.items() if not d or now - d[-1] > self.window]:
                del self.hits[k]
        d = self.hits[ip]
        while d and now - d[0] > self.window:
            d.popleft()
        if len(d) >= self.limit:
            return False
        d.append(now)
        return True

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        if scope["path"].rstrip("/") != "/mcp":
            return await self._send(send, 404, "Not found. The MCP endpoint is /mcp.")
        if scope["method"] != "POST":
            return await self._send(send, 405, "Use POST on /mcp (Streamable HTTP, stateless).", [(b"allow", b"POST")])
        origin = headers.get(b"origin")
        if origin is not None:
            o = origin.decode("latin1").rstrip("/")
            if o not in ALLOWED_ORIGINS and not LOCAL_ORIGIN.match(o):
                return await self._send(send, 403, "Origin not allowed.")
        if not self.allowed(self.client_ip(scope, headers)):
            return await self._send(send, 429, "Rate limit: 60 requests per minute.", [(b"retry-after", b"60")])
        try:
            if int(headers.get(b"content-length", b"0")) > MAX_BODY:
                return await self._send(send, 413, "Request body too large (64 KB max).")
        except ValueError:
            return await self._send(send, 400, "Bad Content-Length.")
        seen = 0
        too_big = False

        async def limited_receive():
            nonlocal seen, too_big
            m = await receive()
            if m["type"] == "http.request":
                seen += len(m.get("body", b""))
                if seen > MAX_BODY:
                    too_big = True
                    return {"type": "http.request", "body": b"", "more_body": False}
            return m

        started = False

        async def tracking_send(m):
            nonlocal started
            if m["type"] == "http.response.start":
                started = True
            await send(m)

        try:
            await asyncio.wait_for(self.app(scope, limited_receive, tracking_send), TIMEOUT)
        except asyncio.TimeoutError:
            if not started:
                await self._send(send, 504, "Timed out after 10 s.")
            return
        if too_big and not started:
            await self._send(send, 413, "Request body too large (64 KB max).")


def build_app():
    inner = mcp.streamable_http_app(
        streamable_http_path="/mcp", json_response=True, stateless_http=True, max_request_body_size=MAX_BODY,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))
    return Guard(inner)


app = build_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), server_header=False,
                proxy_headers=False, log_level="warning")
