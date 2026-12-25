#!/usr/bin/env python3
"""OSOS writing editor: a small standalone service (stdlib only) next to the Git repositories.

    python3 editor/server.py [--port 8130] [--config editor/config.json]

Serves the editor page and a JSON API: list / open / autosave / threads (comments, replies, suggestions) / presence /
history / diff. Binds to 127.0.0.1 only; https://ososcience.duckdns.org/edit/ reaches it through the site's Caddy.
It never pushes: it only commits locally. Access is by personal invite link (auth.py); requests that came through the
proxy need a session. Only in legacy mode, requests straight to 127.0.0.1 are the person at this computer (the first author).

RATE LIMITS (enforced here, the caddy:2-alpine image has no rate-limit module): signed-in people 60 writes a minute;
invite-link tries 10 a minute and anything without a session 30 requests a minute, per client address.
PRIVACY (A-017, default private): comment threads live in review_dir (outside every public repository). Roots listed in
"private_roots" are committed to a private shadow repository in review_dir, not to the project's own repository, because
their files carry unaccepted suggestions. See docs/COLLAB-UX.md section 5 and editor/README notes in this file's config.
"""
from editor_brand import shell as brand_shell
import argparse, difflib, datetime, hashlib, json, os, re, secrets, signal, subprocess, sys, tempfile, threading, time, mimetypes, collections
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, str(Path(__file__).resolve().parent))
import features
import advice
import ai_review
import contributions
import copy_update
import proposal_checks
import mentions
import wlf
import paper_work, paper_tasks, paragraph_restore
import public_copies
import plain_texts as fa_room
import mcp_agent
import account_ui, accounts, auth, identity, review, pseudonym, sandbox, outside, proposals, comments
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import latex_write
try:
    import privacy_scan
except Exception:   # the word list is optional for the editor; publishing refuses without it
    privacy_scan = None

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import for_you
import git_sync
import notify
import marks, inbox, decisions, proposal_page, proposal_list, release_status, review_session, following, sentence_review
import paper_release
import decision as decisions_ui
import stewards
import writing
import part_maintainers
from say import reader_reports, join_requests, receipts, request_guard

REPORT_FORMS = {"/api/reader-reports/form", "/api/reader-reports/status"}
REPORT_ROUTES = REPORT_FORMS | {"/api/reader-reports/appeal", "/api/reader-reports", "/api/reader-reports/inbox"}
STATIC = HERE / "static"
DEFAULT_ROOTS = [
    {"label": "Site", "path": str(HERE.parent / "site")},
    {"label": "WLF paper", "path": "/home/al/claude/osos-projects/wlf-propaganda/paper"},
]
SAVE_LOCK = threading.RLock()
MAX_BYTES = 5_000_000


PUBLIC_500 = "Something went wrong on the server. Try again in a moment; if it keeps happening, tell the author."


class Api(Exception):
    def __init__(self, code, msg, **extra):
        self.code, self.msg, self.extra = code, msg, extra


def load_config(path):
    cfg = {"port": 8130, "roots": DEFAULT_ROOTS}
    if path and Path(path).exists():
        cfg.update(json.loads(Path(path).read_text()))
    identity.signup_mode(cfg)
    labels = [r["label"] for r in cfg["roots"]]
    if len(set(labels)) != len(labels) or any("/" in l for l in labels):
        sys.exit("root labels must be unique and contain no '/'")
    return cfg


def pin_public_tree(cfg, env=os.environ):
    """Released-paper readers (error fixes, reports, credits) resolve the public
    build through OSOS_NOTE_PUBLIC. The service unit does not set it, so take it
    from config. An explicit environment value always wins."""
    tree = cfg.get("note_public")
    if tree and not env.get("OSOS_NOTE_PUBLIC"):
        env["OSOS_NOTE_PUBLIC"] = str(tree)
    return env.get("OSOS_NOTE_PUBLIC")


def _balanced(text, i):
    """text[i] is '{': return the index after the matching '}'."""
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "{": depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0: return j + 1
    return len(text)


def _tex(s):
    s = re.sub(r"\\[`'^\"~=.]\s*\{?\\?(\w)\}?", r"\1", s)
    s = re.sub(r"\\[a-zA-Z]+\s*", "", s)
    return re.sub(r"[{}]", "", s).replace("\\", "").strip()


def parse_bib(text):
    out = {}
    for m in re.finditer(r"@(\w+)\s*([{(])\s*([^,\s]+)\s*,", text):
        if m.group(1).lower() in ("comment", "string", "preamble"):
            continue
        end = _balanced(text, text.index("{", m.start())) if m.group(2) == "{" else text.find(")", m.end())
        body, fields, i = text[m.end():end], {}, 0
        for f in re.finditer(r"(\w+)\s*=\s*", body):
            if f.start() < i: continue
            j = f.end()
            if j < len(body) and body[j] == "{":
                k = _balanced(body, j); val = body[j + 1:k - 1]
            elif j < len(body) and body[j] == '"':
                k = body.find('"', j + 1); k = len(body) if k < 0 else k; val = body[j + 1:k]; k += 1
            else:
                k = j
                while k < len(body) and body[k] not in ",}\n": k += 1
                val = body[j:k]
            fields[f.group(1).lower()] = re.sub(r"\s+", " ", val)
            i = k
        authors = [a.strip() for a in re.split(r"\s+and\s+", fields.get("author", fields.get("editor", ""))) if a.strip()]
        sur = []
        for a in authors:
            a = _tex(a) if "{" not in a or "," in a else a
            raw = fields.get("author", "")
            sur.append(_tex(a.split(",")[0]) if "," in a else _tex(a.split()[-1]) if a.split() else a)
        y = re.search(r"\d{4}", fields.get("year", fields.get("date", "")))
        out[m.group(3)] = {"authors": sur, "year": y.group(0) if y else "", "title": _tex(fields.get("title", "")),
                           "venue": _tex(fields.get("journal", fields.get("booktitle", fields.get("publisher", ""))))}
    return out


def git(cwd, *args, check=True, input=None, env=None):
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, input=input,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})})
    if check and r.returncode != 0:
        raise Api(500, PUBLIC_500)
    return r


NOTICE = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
          "<meta name=robots content=noindex><title>Private</title><body style=\"font:18px/1.5 system-ui;max-width:30em;margin:18vh auto;padding:0 1.2em;color:#222\">"
          "%s")
INVITE_ERRORS = {
    "invalid": ("This invitation link is not valid.", "این پیوند دعوت معتبر نیست."),
    "used": ("This link was already used in another browser. Try the browser where you signed in.",
             "این پیوند قبلاً در مرورگر دیگری استفاده شده است. آن را در همان مرورگری باز کنید که با آن وارد شدید."),
    "expired": ("This invitation link has expired.", "مهلت این پیوند دعوت به پایان رسیده است."),
    "revoked": ("This invitation was revoked. The link no longer works.", "این دعوت لغو شده است."),
}


def invite_error(reason):
    en, fa = INVITE_ERRORS[reason]
    return (f'<p lang="en"><strong>{en}</strong> Ask the person who invited you for a new link. '
            '<a href="/en/contribute/">How to take part</a></p>'
            f'<p lang="fa" dir="rtl"><strong>{fa}</strong> از کسی که شما را دعوت کرده است پیوند تازه‌ای بخواهید. '
            '<a href="/fa/contribute/">چگونه مشارکت کنیم</a></p>')


REFUSED = brand_shell(r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>The BrandNameEn writing space (invite only)</title>
<style>
:root{color-scheme:light dark;--bg:#fbfaf7;--fg:#1f2328;--mu:#5b6470;--ln:#d9d6cf;--ac:#2f5d8a;--pn:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--fg:#e8e6e1;--mu:#a2a8b0;--ln:#34383d;--ac:#8fb7e0;--pn:#1d2024}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
.bar{display:flex;gap:8px;align-items:center;padding:6px 16px;border-bottom:1px solid var(--ln);font-size:14px;color:var(--mu)}
.bar a{color:var(--fg);text-decoration:none;font-weight:650}
@media(max-width:699px){body{overflow-wrap:anywhere}.bar{flex-wrap:wrap}
.bar a,.links a{display:inline-flex;align-items:center;min-height:44px;min-width:44px;max-width:100%}}
main{max-width:34em;margin:0 auto;padding:6vh 20px 10vh}
h1{font-size:1.55em;line-height:1.25;margin:.2em 0 .6em}
p{margin:.7em 0}.mu{color:var(--mu)}
.back{display:none;margin:1em 0;padding:.7em 1em;border:1px solid var(--ln);border-radius:10px;background:var(--pn)}
.links{display:flex;flex-wrap:wrap;gap:.6em;margin:1.4em 0}
.links a{display:inline-block;padding:.55em .95em;border:1px solid var(--ln);border-radius:999px;background:var(--pn);color:var(--ac);text-decoration:none;font-weight:600}
.links a:hover,.links a:focus-visible{border-color:var(--ac)}
a{color:var(--ac)}.note{border-left:3px solid var(--ln);padding-left:1em;margin-top:1.6em}
</style></head><body>
<div class="bar"><a href="/">BrandNameEn</a><span aria-hidden="true">&rsaquo;</span><span>Writing space</span></div>
<main>
<h1>This is the writing space for invited reviewers</h1>
<p>The editor is where people write, comment and suggest changes together, and see each other type. Every change is kept in the history.</p>
<p>It is <b>invite only</b> while the paper is in double-blind review: each person gets a personal link, and in the paper's project everybody, including the author, appears under a random name.</p>
<p id="back" class="back"></p>
<div class="links">
<a href="/en/projects/wlf-propaganda/">&lsaquo; Project home</a>
<a id="read" href="/en/case/wlf-propaganda/">Read the paper</a>
</div>
<!--TRY-->
<p class="note"><b>Have a personal link?</b> Open it once in this browser; you stay signed in, and this address then opens the editor.</p>
<p class="note"><b>How to ask for access.</b> See <a href="/en/contribute/">How to take part</a>.</p>
</main>
<script>
(function(){try{
var h=decodeURIComponent(location.hash.slice(1)),m=h.match(/^WLF paper\/([^&]+\.md)&p=(\d+)/);if(!m)return;
fetch("/en/_app/paper-paragraphs.json").then(function(r){return r.json()}).then(function(j){
var pn=(j[m[1].split("/").pop()]||{})[m[2]];if(!pn)return;
var b=document.getElementById("back"),a=document.createElement("a");a.href="/en/case/wlf-propaganda/#"+pn;a.textContent="\u2039 Back to paragraph "+pn;
b.appendChild(a);b.appendChild(document.createTextNode(" \u00b7 read it on the site."));b.style.display="block";}).catch(function(){});
}catch(e){}})();
</script></body></html>""")
TRY_FORM = ("<form class=\"note\" method=\"post\" action=\"%s/try\"><p><b>Just want to try it?</b> Try the editor in a practice document; what you write is "
            "deleted within a day and never published.</p><p><button type=\"submit\" style=\"font:inherit;font-weight:650;padding:.6em 1.1em;border-radius:999px;"
            "border:1px solid var(--ac);background:var(--ac);color:var(--bg);cursor:pointer\">Try it as a guest</button></p></form>")
COMMITTER = {"GIT_COMMITTER_NAME": "OSOS editor", "GIT_COMMITTER_EMAIL": "editor@osos.local"}
TYPES = ("comment", "question", "error", "claim", "idea")   # G3: what a comment thread is; old threads have no type and read as comment
CHANGES = ("edit", "suggest", "accept", "decline", "comment", "raise", "restore", "version", "publish", "discuss", "marks", "withdraw", "copy", "request")
HANDLE = re.compile(r"(?<![\w.])@[\w.]{2,}|(?:twitter|x)\.com/|t\.co/|https?://\S*(?:twitter|x)\.com", re.I)   # a handle or a link to a social account
TRAILER_RE = re.compile(r"^(File|Doc|Change|Thread|Suggested-by|Change-request|Account-credit|Accepted-words|Test-account|AI-help|Made-by|Record|Outside-file|Published): .*$", re.M)


def trailers(doc, change, thread=None, made_by="person"):
    """Git trailers of every editor commit (design G2). `Record:` is added only by promotion (G4), never here."""
    assert change in CHANGES
    return [f"Doc: {doc}", f"Change: {change}"] + ([f"Thread: {thread}"] if thread else []) + [f"Made-by: {made_by}"]


def show_message(body):
    """A commit message as History shows it: without the trailer lines."""
    return TRAILER_RE.sub("", body).strip()


HOOK_RE = r"\{>>[cs][a-z0-9]{4,8}<<\}"


def require_decider(user, fid=None):
    person = features.identity(user)
    if fid and fid.partition("/")[0] in wlf.SECTIONS and not wlf.author(user):
        raise Api(403, "Only the author of this paper can decide")
    if fid and "roles" in user and person.role(fid.partition("/")[0]) != "author":
        raise Api(403, "Only the author of this paper can decide")
    if os.getenv("OSOS_MADE_BY", "person") != "person":
        raise Api(403, "Human decision required")
    if person.ai or user.get("role") != "author" or (accounts.DB and not isinstance(user, auth.PersonSession)):
        raise Api(403, "A signed-in human author is required")


EMPTY_ROUND = "No wording changed. Revise a paragraph or reply to the author’s request."


class _Admission(dict):
    """Server-created reviewer for placing moderated suggestions, never a session."""


class Store:
    latex = {}  # Some read-only adapters construct a Store without loading configuration.
    require_decider = staticmethod(require_decider)
    IMG = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}

    def __init__(self, cfg):
        self.roots = {r["label"]: Path(r["path"]).resolve() for r in cfg["roots"]}
        self.latex = {r["label"]: r["latex_main"] for r in cfg["roots"] if "latex_main" in r}
        self.tex_writers = {}
        self.tex_tree = {}
        self.tex_owners = {}
        self.extra_bib = {r["label"]: [Path(b) for b in r.get("bib", [])] for r in cfg["roots"]}
        self.private = set(cfg.get("private_roots", []))
        self.review_dir = Path(cfg.get("review_dir") or HERE.parent.parent / "osos-review")
        self.review_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(self.review_dir, 0o700)
        self.cfg = cfg
        self.copies = {}
        self.sandbox = sandbox.cfg_of(cfg)
        self.threads = review.Threads(self.review_dir, cfg.get("private_roots", []), cfg.get("projects", {}),
                                      disposable=lambda l: bool((self.sandbox and l == self.sandbox["root"]) or l in self.copies))   # the practice room keeps its threads in a disposable store
        self.publish_roots = set(cfg.get("publish_roots", []))   # G5: papers whose author may publish a named version to the public repository
        self.osos_root = Path(cfg.get("osos_root") or HERE.parent)
        self.pending = {}    # (fid, uid) -> {first,last,name,comments,replies,suggestions}
        self.known = {}      # fid -> {version, by, at, external}
        self.presence = {}   # uid -> {...}
        self.shadow_dirs = {}
        self.top_cache = {}
        self.blind = set(cfg.get("blind_roots", []))
        self.checks_files = dict(cfg.get("checks", {}))
        self.requests_root = dict(cfg.get("requests", {}))   # R5: root label of a paper -> root label of its private folder of data requests
        self.projects = dict(cfg.get("projects", {}))   # root label -> project slug (the site's api/doors.json), for the project name and "See on the site"
        self.blind_file = self.review_dir / "blind.json"
        self.secret_file = self.review_dir / "collab.secret"
        if not self.secret_file.exists():
            fd = os.open(self.secret_file, os.O_WRONLY | os.O_CREAT, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_urlsafe(32))
        self.secret = self.secret_file.read_text().strip()
        self.collab_port = cfg.get("collab_port", 8131)
        self.seen_file = self.review_dir / "seen.json"
        self.seen_t = {}
        self.lock = SAVE_LOCK
        self.undo = {}       # token -> a decision of a proposed change that can still be undone while the text is as it was left
        if self.sandbox:   # "Try it as a guest": one practice root, outside every repository of the papers (sandbox.py)
            sl = self.sandbox["root"]
            if sl not in self.roots or sl in self.private or sl in self.blind:
                sys.exit("sandbox root must be a root that is neither private nor blind")
            if not (self.roots[sl] / sandbox.START).exists():
                sandbox.seed(self.roots[sl])
        self.paragraph_comments = features.enabled(cfg, "paragraph_comments")
        self.proposals = proposals.cfg_of(cfg, self.sandbox, self.review_dir)
        for label, sp in (self.proposals or {}).get("spaces", {}).items():
            if label in wlf.SECTIONS:
                self.roots[label] = sp["main"]
                self.projects[label] = wlf.SLUG
        self.reports = None
        if features.enabled(cfg, "reader_reports") and self.proposals:
            for label, space in self.proposals["spaces"].items():
                if (space["slug"] == reader_reports.PAPER and label not in self.private | self.blind
                        and not proposals.forbidden(label, self.projects.get(label), space["main"], space["slug"], *space["docs"])):
                    self.report_label = label
                    key = hashlib.sha256(b"reader-reports:" + self.secret.encode()).digest()
                    self.reports = reader_reports.Queue(self.review_dir / "reader-reports", key,
                                                        self.privacy_warn, enabled=True)
                    break

        for l in (self.proposals or {}).get("denied", []):
            sys.stderr.write(f"proposals: {l!r} is not allowed (private, blind, or not set up) and is left out\n")
        self.review_papers = marks.papers(cfg, self.review_dir)
        paper_release.restore(self)
        self.paper_labels = {label for label, sp in (self.proposals or {}).get("spaces", {}).items()
                             if sp["kind"] in ("paper", "plain")}
        self.roots.pop(fa_room.LABEL, None)
        if fa_room.LABEL in self.review_papers:
            self.roots[fa_room.LABEL] = self.review_papers[fa_room.LABEL]["main"]
        if self.proposals:
            self.copies = proposals.load(self.review_dir)
            for label, c in self.copies.items():
                if Path(c["dir"]).is_dir():
                    self.roots[label] = Path(c["dir"]).resolve()
        if self.proposals and features.enabled(cfg, "latex_write") and features.enabled(cfg, "latex_import"):
            import latex_papers
            latex_papers.restore(self)
        for label in self.private:
            if label in self.roots:
                self.shadow(label)
                self.sync_outside(label)
                self.guard_public(label)

    # ---- double-blind: names shown are pseudonyms until the author marks the project published ----------------------------
    def revealed(self):
        try:
            return json.loads(self.blind_file.read_text())
        except Exception:
            return {}

    def is_blind(self, label):
        return label in self.blind and label not in self.revealed()

    def nm(self, user, fid):
        """The name this person is shown under in this document (her pseudonym in a blind project; never her real name there)."""
        label = (fid or "").partition("/")[0]
        if label in self.blind and label not in self.revealed() and user.get("id") != "local":
            return auth.pseudonym_of(user, label)
        return user.get("name") or "Author"

    def byline(self, user, fid):
        person = features.identity(user)
        mark = "AI agent" if person.ai else "Test account" if person.test else ""
        return (mark + " · " if mark else "") + self.nm(user, fid)

    def nm_any(self, user):
        """Name for places without a document (header): pseudonym if any root she can open is blind."""
        if user.get("id") != "local":
            for l in self.roots:
                if self.is_blind(l) and self.can_open(user, l):
                    return auth.pseudonym_of(user, l)
        return user.get("name") or "Author"

    def hide_names(self, label, text):
        """History of a blind project: git authors and names inside commit messages become pseudonyms (or 'Earlier author')."""
        if not self.is_blind(label) or not text:
            return text
        for u in auth.load()["users"].values():
            p = auth.pseudonym_peek(u, label)
            old = None if u.get("account") else pseudonym.peek(label, u["id"])
            if old and p and old != p:   # the author's earlier random name of this project: now the one pen name
                text = re.sub(r"(?<![\w])" + re.escape(old) + r"(?![\w])", p, text)
            if p and u.get("name") and u["name"] not in (p, "Guest"):
                text = re.sub(r"(?<![\w])" + re.escape(u["name"]) + r"(?![\w])", p, text)
                text = text.replace(slugify(u["name"]) + "@editor.osos.local", slugify(p) + "@editor.osos.local")
        return text

    def hide_author(self, label, name):
        # Display historical system saves without changing Git credit or pen names.
        if name in ("OSOS", COMMITTER["GIT_COMMITTER_NAME"]):
            return "the platform"
        if not self.is_blind(label):
            return name
        n = self.hide_names(label, name)
        return n if n in set(pseudonym.mapping(label).values()) | self.author_pens() else "Earlier author"

    def author_pens(self):
        pen = pseudonym.author_pen()
        return {pen} if pen else set()

    def author_uids(self):
        return {k for k, u in auth.load()["users"].items() if auth.is_real_author(u)}

    def alias(self, label, name):
        """A name stored in an old thread: the author's earlier random name of a blind project shows as the one pen name."""
        if not name or not self.is_blind(label):
            return name
        for k, u in auth.load()["users"].items():
            if auth.is_real_author(u) and not u.get("account"):
                p, old = auth.pseudonym_peek(u, label), pseudonym.peek(label, k)
                if old and p and name == old:
                    return p
        return name

    def reveal_note(self, label):
        r = self.revealed().get(label)
        if not r:
            return None
        return {"at": r.get("at"), "map": r.get("map", {}),
                "text": "Names were revealed when the project was published. Saves made before that show the pseudonym: " + "; ".join(f"{k} is {v}" for k, v in r.get("map", {}).items())}

    # ---- repositories ----------------------------------------------------------------------------------
    def top(self, label):
        if label not in self.top_cache:
            r = git(self.roots[label], "rev-parse", "--show-toplevel", check=False)
            self.top_cache[label] = Path(r.stdout.strip()) if r.returncode == 0 else None
        return self.top_cache[label]

    def shadow(self, label):
        """Private shadow repository of a private root: a bare clone (full history) with the project's files as work tree.
        It has no remote. Editor commits go here, so suggestions and comment marks never enter the public repository."""
        if label in self.shadow_dirs:
            return self.shadow_dirs[label]
        top = self.top(label)
        d = self.review_dir / (re.sub(r"[^A-Za-z0-9]+", "-", label).strip("-").lower() + ".git")
        if not d.exists():
            r = subprocess.run(["git", "clone", "-q", "--bare", str(top), str(d)], capture_output=True, text=True)
            if r.returncode:
                raise Api(500, "Could not create the private history.")
            subprocess.run(["git", "--git-dir", str(d), "remote", "remove", "origin"], capture_output=True)
            subprocess.run(["git", "--git-dir", str(d), "--work-tree", str(top), "read-tree", "HEAD"], capture_output=True)
        self.shadow_dirs[label] = d
        return d

    def sync_outside(self, label, exclude=(), reason=None):
        """G1: before an editor commit, and on start: changes made in the paper's own repository since the private history last saw
        it become one commit "Changed outside the editor" (second parent = the paper's HEAD), so a person's save holds only her change."""
        top = self.top(label)
        if not top or label not in self.private:
            return None
        try:
            with SAVE_LOCK:
                rep = outside.sync(self.shadow(label), top, write=True, exclude=exclude, reason=reason)
            if rep: sys.stderr.write(f"outside changes recorded for {label}: {len(rep['files'])} files, {rep['commit'][:10]}\n")
            return rep
        except Exception as ex:
            sys.stderr.write(f"outside sync failed for {label}: {ex}\n")
            return None

    def pending_paths(self, label):
        """paths (relative to the repository) of the editor's own work not yet in Git: that is not "outside" """
        ex, top = [], self.top(label)
        for k in list(self.pending):
            try:
                l2, _r, p2 = self.resolve(k[0])
                if l2 == label: ex.append(str(p2.relative_to(top)))
            except Exception: pass
        return ex

    def guard_public(self, label):
        """Hooks in the project's public repository: refuse commits and pushes that contain review marks."""
        top = self.top(label)
        hooks = top / ".git" / "hooks"
        if not hooks.is_dir():
            return
        body = ("#!/bin/sh\n# written by the OSOS editor: review marks (comments, suggestions) must not enter this public repository\n"
                "# set OSOS_ALLOW_MARKS=1 to override on purpose\n[ -n \"$OSOS_ALLOW_MARKS\" ] && exit 0\n%s\n")
        pre_commit = ("if git diff --cached -U0 --diff-filter=AM -- '*.md' | grep -E '^\\+.*(" + HOOK_RE + ")' >/dev/null; then\n"
                      "  echo 'Refused: review marks of the editor are in the staged text (private by default). Accept or reject them first.' >&2; exit 1; fi")
        pre_push = ("while read lref lsha rref rsha; do [ \"$lsha\" = 0000000000000000000000000000000000000000 ] && continue\n"
                    "  if git grep -E '" + HOOK_RE + "' \"$lsha\" -- '*.md' >/dev/null 2>&1; then\n"
                    "    echo 'Refused: review marks of the editor are in the text being pushed (private by default).' >&2; exit 1; fi; done")
        for name, b in (("pre-commit", pre_commit), ("pre-push", pre_push)):
            f = hooks / name
            if f.exists() and "written by the OSOS editor" not in f.read_text(errors="replace"):
                continue
            f.write_text(body % b); f.chmod(0o755)

    def vcs(self, label, p):
        top = self.top(label)
        if not top:
            return None
        a = ["--git-dir", str(self.shadow(label)), "--work-tree", str(top)] if label in self.private else []
        return top, a, str(p.relative_to(top))

    def g(self, label, p, *args, **kw):
        v = self.vcs(label, p)
        return git(v[0], *v[1], *args, **kw) if v else None

    # ---- files -----------------------------------------------------------------------------------------
    def bib(self, fid):
        label, root, p = self.resolve(fid)
        if label in wlf.SECTIONS or self.copies.get(label, {}).get("root") in wlf.SECTIONS:
            try:
                bib = proposals.wlf_text(wlf.ROOT / "paper", "references.bib")
            except proposals.Refused:
                raise Api(404, "Bibliography unavailable") from None
            return {"entries": parse_bib(bib), "files": ["references.bib"]}
        files = sorted(p.parent.glob("*.bib")) + sorted(root.glob("*.bib")) + self.extra_bib.get(label, [])
        out, seen = {}, set()
        for f in files:
            if f in seen or not f.is_file():
                continue
            seen.add(f)
            for k, v in parse_bib(f.read_text("utf-8", "replace")).items():
                out.setdefault(k, v)
        return {"entries": out, "files": [str(f.name) for f in seen]}

    def checks(self, fid):
        """Open checks of the study register (R3) that touch this document: [{id, kind, margin, anchor}]. The register is a YAML file
        named in config.json under "checks" (root label -> path); each check says where it sits with paper: {file, anchor} and gives one
        plain sentence, margin. Checks of kind context, settled ones, and ones without a margin are not shown."""
        label, root, p = self.resolve(fid)
        path = self.checks_files.get(label)
        if not path or not Path(path).is_file():
            return {"checks": []}
        try:
            import yaml
            doc = yaml.safe_load(Path(path).read_text("utf-8")) or {}
        except Exception:
            return {"checks": []}
        out = []
        for c in doc.get("checks") or []:
            pp = c.get("paper") or {}
            if c.get("state") == "open" and c.get("kind") != "context" and c.get("margin") and pp.get("file") == p.name and pp.get("anchor"):
                out.append({"id": c["id"], "kind": c["kind"], "margin": c["margin"], "anchor": pp["anchor"]})
        return {"checks": out}

    # ---- Ask the data (R5): one Markdown file per request, in a private root ------------------------------------------
    def _ask_root(self, fid, user):
        label, _, _ = self.resolve(fid, user)
        rl = self.requests_root.get(label)
        if not rl or rl not in self.roots:
            raise Api(404, "Asking the data is not set up for this project")
        return label, rl, self.roots[rl] / "requests"

    @staticmethod
    def _front(text):
        m = re.match(r"---\n(.*?)\n---\n", text, re.S)
        out = {}
        for line in (m.group(1) if m else "").splitlines():
            k, _, v = line.partition(":")
            v = v.strip()
            try:
                v = json.loads(v)
            except Exception:
                pass
            out[k.strip()] = v
        return out

    @staticmethod
    def _section(text, name):
        m = re.search(r"^## " + re.escape(name) + r"[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        return m.group(1).strip() if m else ""

    def _asks_read(self):
        try:
            return json.loads((self.review_dir / "asks_read.json").read_text())
        except Exception:
            return {}

    def ask_read(self, fid, user, rid):
        """She has opened the answer of this request: the since-line stops counting it."""
        label, rl, d = self._ask_root(fid, user)
        f = d / (str(rid) + ".md")
        if not re.fullmatch(r"D-[0-9a-f-]+", str(rid)) or not f.is_file():
            raise Api(404, "No such request")
        fm = self._front(f.read_text("utf-8", "replace"))
        if fm.get("uid") != user["id"]:
            raise Api(403, "This is not your request")
        with self.lock:
            r = self._asks_read()
            r.setdefault(user["id"], {})[rid] = fm.get("status", "asked")
            (self.review_dir / "asks_read.json").write_text(json.dumps(r))
        return {"ok": True}

    def asks(self, fid, user):
        label, rl, d = self._ask_root(fid, user)
        mine, tot = [], {"asked": 0, "answered": 0, "declined": 0}
        read = self._asks_read().get(user["id"], {})
        for f in sorted(d.glob("D-*.md")) if d.is_dir() else []:
            text = f.read_text("utf-8", "replace")
            fm = self._front(text)
            st = fm.get("status", "asked")
            if st == "asked":
                tot["asked"] += 1
            elif st in tot:
                tot[st] += 1
            if fm.get("uid") == user["id"]:
                ans = self._section(text, "Answer")
                if ans.startswith("(The author writes"):
                    ans = ""
                done = st in ("answered", "declined")
                mine.append({"id": fm.get("id"), "status": st, "claim": fm.get("claim"), "asked": fm.get("asked"), "reason": fm.get("reason", ""),
                             "table": self._section(text, "The table asked for")[:1500], "answer": ans[:6000] if st == "answered" else "",
                             "answered": fm.get("answered") or "", "public": str(fm.get("publish")).lower() == "yes" and done,
                             "new": done and read.get(fm.get("id")) != st})
        return {"enabled": True, "mine": mine, "totals": tot, "days": 14}

    def ask(self, fid, user, d):
        label, rl, dirp = self._ask_root(fid, user)
        clip = lambda k, n: re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(d.get(k) or "")).strip()[:n]
        claim, table, program = clip("claim", 200).replace("\n", " "), clip("table", 1500), clip("program", 8000)
        if not claim or not table:
            raise Api(400, "Say which claim, and which table you want.")
        if len(self.asks(fid, user)["mine"]) >= 20:
            raise Api(429, "You have asked 20 times already. Wait for answers first.")
        day = datetime.date.today().isoformat()
        rid = "D-" + day.replace("-", "") + "-" + secrets.token_hex(2)
        who = self.nm(user, fid)
        fence = "`" * 3
        front = "".join(f"{k}: {json.dumps(v, ensure_ascii=False)}\n" for k, v in
                        (("id", rid), ("status", "asked"), ("asked", day), ("by", who), ("uid", user["id"]), ("claim", claim), ("publish", "no")))
        body = ("---\n" + front + "---\n\n# Request " + rid + "\n\n## The claim\n\n" + claim + "\n\n## The table asked for\n\n" + table + "\n\n"
                + ("## Program (optional)\n\n" + fence + "\n" + program.replace(fence, "'''") + "\n" + fence + "\n\n" if program else "")
                + "## Answer\n\n(The author writes the answer here, as totals. Then set status to answered or declined (add a reason line), and publish to yes.)\n")
        dirp.mkdir(parents=True, exist_ok=True)
        f = dirp / (rid + ".md")
        with self.lock:
            f.write_text(body, "utf-8")
            v = self.vcs(rl, f)
            if v:
                if rl in self.private: self.sync_outside(rl)
                slug = slugify(who)
                ident = {"GIT_AUTHOR_NAME": who, "GIT_AUTHOR_EMAIL": f"{slug}@editor.osos.local", **COMMITTER}
                git(v[0], *v[1], "add", "--", v[2], check=False)
                git(v[0], *v[1], "-c", "commit.gpgsign=false", "commit", "-q", "-m", f"{who}: data request {rid}\n\n" + "\n".join(trailers(v[2], "raise")), "--only", "--", v[2], env=ident, check=False)
        return {"id": rid, **self.asks(fid, user)}

    def asset(self, fid, rel):
        label, root, p = self.resolve(fid)
        rel = (rel or "").split("#")[0].split("?")[0]
        if not rel or "\\" in rel or "\0" in rel or proposals.forbidden(rel):
            raise Api(404, "No such image")
        if label in wlf.SECTIONS or self.copies.get(label, {}).get("root") in wlf.SECTIONS:
            root = wlf.ROOT / "paper"
            image = root / rel
            if (not wlf.figure(rel) or not proposals.canonical(image) or not image.is_file()
                    or image.stat().st_nlink != 1 or not self.privacy_ready()
                    or privacy_scan.scan(image.read_bytes().decode("utf-8", "replace"))):
                raise Api(404, "No such image")
            return image
        for base in (p.parent, root):
            candidate = base / rel.lstrip("/")
            f = candidate.resolve()
            if (root in f.parents and f.suffix.lower() in self.IMG and f.is_file()
                    and f == candidate and not any(x.startswith(".") for x in f.relative_to(root).parts)):
                return f
        raise Api(404, "No such image")

    def resolve(self, fid, user=None):
        if not isinstance(fid, str):
            raise Api(400, "Invalid document")
        label, _, rel = fid.partition("/")
        root = self.roots.get(label)
        section = self.copies.get(label, {}).get("root", label)
        if section in wlf.SECTIONS and (section not in self.review_papers or rel != wlf.SECTIONS[section][1]):
            raise Api(404, "Unknown manuscript")
        if self.plain_root(label) and (not root or rel != fa_room.DOC or not fa_room.canonical(root)):
            raise Api(404, "Unknown file")
        if label in self.latex:
            if (not latex_write.enabled(self, label, user) or not latex_write.valid(rel)
                    or not latex_write.safe(root, rel)):
                raise Api(404, "Unknown source file")
        elif (not root or not rel or not (rel.endswith(".md") or section in wlf.SECTIONS and rel == "references.bib") or "\\" in rel or "\0" in rel
                or any(not part or part.startswith(".") for part in rel.split("/"))):
            raise Api(404, "Unknown file")
        if user is not None and (not self.can_open(user, label) or self.hidden_for(user, label, rel)):
            raise Api(403, "This document is not part of your invitation")
        p = (root / rel).resolve()
        if root not in p.parents or p != root / rel:
            raise Api(404, "Unknown file")
        if (section not in wlf.SECTIONS and rel in wlf.DOCS
                or self.isolated(user) and proposals.forbidden(section, label, p, self.projects.get(label))):
            raise Api(403, "Paper unavailable")
        if not p.is_file():
            raise Api(404, "File not found")
        if section in wlf.SECTIONS and label == section:
            try:
                proposals.wlf_text(root, rel)
            except proposals.Refused as exc:
                raise Api(exc.code, exc.msg) from None
        if section in wlf.SECTIONS and p.stat().st_nlink != 1:
            raise Api(404, "Unknown manuscript")
        for paper in self.review_papers:
            if label in wlf.SECTIONS and paper in wlf.SECTIONS:
                continue
            if self.roots[paper] in p.parents and fid != paper + "/" + p.relative_to(self.roots[paper]).as_posix():
                raise Api(403, "Open this document through its paper workspace.")
        return label, root, p

    def scoped_user(self, user, label):
        if not user.get("account"):
            return user
        if label in self.latex and label in self.tex_owners and self.tex_owners[label]["uid"] == user["id"]:
            user["role"] = "author"
            user["roles"] = {**user["roles"], label: "author"}
            return user
        copy = self.copies.get(label)
        if copy and copy["uid"] == user["id"] and copy.get("kind") == "paper":
            user["role"] = "reviewer"  # own copy only, never live author access
            return user
        project = copy["root"] if copy and copy["uid"] == user["id"] else label
        return identity.scope(user, project)

    def isolated(self, user):
        """Apply path restrictions to platform grants and all collaborative sessions."""
        return bool(user and (user.get("account") or "roles" in user)) or any(features.enabled(getattr(self, "cfg", None) or {}, n) for n in features.NAMES)

    def plain_root(self, label):
        return label == fa_room.LABEL or self.copies.get(label, {}).get("root") == fa_room.LABEL

    def can_open(self, user, label):
        if label in self.latex:
            if not latex_write.enabled(self, label, user):
                return False
            if label in self.tex_owners:
                return True
        copy = self.copies.get(label)
        if copy and (copy["uid"] != user.get("id") or copy.get("root") in user.get("blocked_papers", ())):
            return False
        if self.plain_root(label):
            space = self.review_papers.get(fa_room.LABEL)
            person = features.identity(user)
            if (not space or not features.enabled(self.cfg, "farsi_texts")
                    or not comments.invited(user) or user.get("disabled")
                    or person.role(fa_room.LABEL) not in ("author", "reviewer")
                    or fa_room.LABEL in user.get("blocked_papers", ())
                    or self.roots.get(fa_room.LABEL) != space["main"]
                    or not fa_room.canonical(space["main"])):
                return False
            if label == fa_room.LABEL:
                return True
            copy = self.copies[label]
            return (copy["uid"] == person.id and copy.get("kind") == "plain"
                    and copy.get("doc") == fa_room.DOC and copy.get("slug") == fa_room.SLUG
                    and re.fullmatch("[0-9a-f]{6}", copy.get("id", ""))
                    and Path(copy["root_path"]) == space["path"]
                    and self.roots.get(label) == Path(copy["dir"]) == self.proposals["dir"] / copy["id"]
                    and fa_room.canonical(self.roots[label]))
        if label in wlf.SECTIONS:
            return bool(label in self.review_papers and (wlf.author(user) or isinstance(user, _Admission) and user["roots"] == [label])
                        and self.roots.get(label) == wlf.ROOT / "paper"
                        and not {label, wlf.LABEL}.intersection(user.get("blocked_papers", ())))
        if (self.isolated(user) or label == "WLF data requests") and proposals.forbidden(
                label, self.roots.get(label), self.projects.get(label)):
            return False
        if label in user.get("blocked_papers", ()):
            return False
        if user.get("account"):
            role = self.scoped_user(user.copy(), label)["role"]
            if role == "reader":
                return False
            if role == "co_writer" and (not features.enabled(self.cfg, "co_writers")
                                        or label not in dict(contributions.spaces(self, released=False))):
                return False
        if label in self.paper_labels and (user.get("guest") or user.get("sandbox")):
            return False   # an open paper's own text is for invited people, never for a guest
        if label in self.copies and user.get("account"):
            c = self.copies[label]
            if c.get("kind") == "paper":
                sp = dict(contributions.copy_spaces(self, user)).get(c["root"])
                return bool(sp and proposals.paper_location(self.proposals, sp, c, released=True)
                            and self.roots.get(label) == Path(c["dir"]))
            return c["uid"] == user["id"] and self.can_open(user, c["root"])
        if "*" in user["roots"] or label in user["roots"]:
            return True
        c = self.copies.get(label)   # a copy is opened by the person it belongs to, and by nobody else
        return bool(c and c["uid"] == user["id"])

    def hidden_for(self, user, label, rel):
        """J3: files a reviewer is not invited to read, by config: "reviewer_files" {root label: [globs]} lists the ONLY files she may open,
        "reviewer_hide" {root label: [globs]} lists the ones she may not. Globs match the path inside the root. Refused on the server (403), not only left out of the list."""
        copy = self.copies.get(label)
        if label in wlf.SECTIONS:
            return rel != wlf.SECTIONS[label][1]
        if copy and copy.get("kind") == "paper":
            return rel != copy.get("doc")
        if self.plain_root(label):
            return rel != fa_room.DOC or not fa_room.canonical(self.roots[label])
        role = self.scoped_user(user.copy(), label).get("role")
        if role == "co_writer" and user.get("account"):
            return True  # Named rooms have their own route. No access to manuscript files.
        if role != "reviewer":
            return False
        import fnmatch
        allow = (self.cfg.get("reviewer_files") or {}).get(label)
        if allow is not None and not any(fnmatch.fnmatch(rel, g) for g in allow):
            return True
        return any(fnmatch.fnmatch(rel, g) for g in (self.cfg.get("reviewer_hide") or {}).get(label) or [])

    def file_title(self, p):
        """What people call a document: its first heading ("Chapter 5: Propaganda Analysis: Case Study" -> "5. Propaganda Analysis"), else its title: line, else the file name."""
        try:
            head = p.read_text("utf-8", "replace")[:6000]
            fm = re.match(r"---\n(.*?)\n---\n", head, re.S)
            body = head[fm.end():] if fm else head
            for line in body.splitlines():
                if line.startswith("# "):
                    t = re.sub(r"\{#[^}]*\}|[*_`]", "", line[2:]).strip()
                    m = re.match(r"Chapter (\d+):\s*([^:]+)", t)
                    t = f"{m.group(1)}. {m.group(2).strip()}" if m else t
                    if t:
                        return t[:70]
            m = fm and re.search(r"^title:\s*[\"']?(.+?)[\"']?\s*$", fm.group(1), re.M)
            if m:
                return re.sub(r"\s+", " ", m.group(1))[:70]
        except Exception:
            pass
        return p.stem

    def list(self, user):
        out = []
        for label, root in list(self.roots.items()):
            if not root.is_dir() or not self.can_open(user, label):
                continue
            if label in self.latex:
                main = self.latex[label]
                if latex_write.safe(root, main):
                    for rel in latex_write.paths(root, Api):
                        if rel.endswith(latex_write.SOURCE):
                            out.append(dict(id=label + "/" + rel, root=label, path=rel, title=rel, latex=main,
                                            paperTitle=self.tex_owners.get(label, {}).get("title", label)))
                continue
            r = git(root, "ls-files", "-co", "--exclude-standard", "--", "*.md", "references.bib", check=False)
            if r.returncode == 0:
                rels = sorted(set(r.stdout.splitlines()))
            else:
                rels = sorted(str(p.relative_to(root)) for p in root.rglob("*.md")
                              if not any(x in ("_build", "node_modules") or x.startswith(".") for x in p.relative_to(root).parts))
            allow = (self.cfg.get("reviewer_files") or {}).get(label) if user.get("role") == "reviewer" else None
            if allow:   # K4: the reviewer's list follows the order of reviewer_files (chapters first, then the rest), not the alphabet
                import fnmatch
                pos = lambda r: next((i for i, g in enumerate(allow) if fnmatch.fnmatch(r, g)), len(allow))
                rels = sorted(rels, key=lambda r: (pos(r), r))
            for rel in rels:
                if rel == "references.bib" and self.copies.get(label, {}).get("root", label) not in wlf.SECTIONS:
                    continue
                if self.isolated(user) and proposals.forbidden(rel):
                    continue
                if ((root / rel).is_file() and (root / rel).resolve() == root / rel and not Path(rel).is_absolute()
                        and not any(x.startswith(".") for x in Path(rel).parts) and not self.hidden_for(user, label, rel)):
                    out.append({"id": f"{label}/{rel}", "root": label, "path": rel, "title": self.file_title(root / rel)})
                    if fa_room.LABEL in self.review_papers:
                        root_label = self.copies.get(label, {}).get("root", label)
                        space = self.review_papers.get(root_label)
                        if space and rel == space["doc"]:
                            out[-1]["copy_space"] = space["slug"]
                            if space["kind"] == "plain":
                                out[-1]["language"] = "fa"
                    if release_status.paper(self, label + "/" + rel):
                        out[-1]["release_status"] = True
                    if features.enabled(self.cfg, "proposal_pages") and label in self.review_papers and rel == self.review_papers[label]["doc"]:
                        out[-1]["proposal_slug"] = self.review_papers[label]["slug"]
        return out

    @staticmethod
    def parse_log(s, *, credit=False):
        out = []
        for line in s.strip().splitlines():
            h, an, ad, sub, ch, tr, proposer = (line.split("\x1f") + [""] * 7)[:7]
            out.append({"hash": h, "short": h[:7], "author": an, "date": ad, "subject": sub, "change": ch.strip(), "thread": tr.strip().split(",")[0].strip()})
            if credit and ch.strip() == "accept" and proposer.strip():
                out[-1]["proposer"] = proposer.strip()
        return out

    def last_commit(self, label, p, anywhere=False):
        v = self.vcs(label, p)
        if not v:
            return None
        r = git(v[0], *v[1], "log", "-1", "--format=%H%x1f%an%x1f%aI%x1f%s", *([] if anywhere else ["--", v[2]]), check=False)
        return self.parse_log(r.stdout)[0] if r.stdout.strip() else None

    def hide_commit(self, label, c):
        if c:
            c = dict(c, author=self.hide_author(label, c["author"]), subject=self.hide_names(label, c["subject"]))
        return c

    def own_revision(self, label, v, rev):
        """a copy shows only commits of its own branch: another person's copy shares the repository, but not its saves"""
        if label in self.copies and git(v[0], "merge-base", "--is-ancestor", rev, "HEAD", check=False).returncode != 0:
            raise Api(404, "No such save")

    def record_edit(self, fid, old, new, entry):
        if fid.partition("/")[0] not in self.review_papers or marks.clean(old) == marks.clean(new):
            return
        entry["canonical"] = True
        removed = review.mark_ids(old).keys() - review.mark_ids(new).keys()
        if removed:
            threads = self.threads.load(fid)
            for tid in sorted(removed):
                t = threads.get(tid, {})
                if t.get("kind") == "suggestion" and t.get("status") in ("accepted", "partial"):
                    entry["change"] = "accept"
                    names = entry.setdefault("suggested_by", [])
                    if t["author"] not in names:
                        names.append(t["author"])

    def document(self, fid, path):
        if fid.partition("/")[0] not in self.review_papers:
            return path.read_bytes().decode()
        with SAVE_LOCK:
            try:
                return marks.Draft(self.review_dir, fid, path).read(self.merge3)
            except marks.Conflict as exc:
                raise Api(409, str(exc))

    def write_document(self, fid, path, old, text):
        if fid.partition("/")[0] not in self.review_papers:
            return marks.atomic(path, text.encode(), path.stat().st_mode & 0o777)
        try:
            if fid.partition("/")[0] in wlf.SECTIONS:
                if proposal_checks.manuscript_warning(self, fid, marks.clean(text)):
                    raise Api(403, "Manuscript failed privacy review")
                try:
                    proposals.checked(text)
                    proposals.checked(marks.clean(text))
                except proposals.Refused as exc:
                    raise Api(exc.code, exc.msg) from None
            marks.Draft(self.review_dir, fid, path).write(old, text)
        except marks.Conflict as exc:
            raise Api(409, str(exc))

    def pending_reviews(self, user):
        counts = {}
        for label, paper in self.review_papers.items():
            if self.can_open(user, label) and not self.hidden_for(user, label, paper["doc"]):
                if self.isolated(user) and proposals.forbidden(self.projects.get(label), self.roots[label] / paper["doc"]):
                    continue
                try:
                    threads = self.threads.load(label + "/" + paper["doc"])
                except Exception:
                    continue  # omit an unavailable count, For you reports the failure
                counts[paper["slug"]] = sum(t.get("status") == "open" and
                    t.get("kind") in ("comment", "suggestion") for t in threads.values())
        return counts

    def read(self, fid, rev=None, user=None):
        label, root, p = self.resolve(fid, user)
        if rev:
            if not re.fullmatch(r"[0-9a-f]{7,40}", rev):
                raise Api(400, "Bad revision")
            v = self.vcs(label, p)
            self.own_revision(label, v, rev)
            name = v[2]
            if label in self.latex:
                name = latex_write.revision_paths(self, label, p).get(rev)
                if name is None:
                    raise Api(404, "No such save")
            r = git(v[0], *v[1], "show", f"{rev}:{name}")
            return {"text": r.stdout, "version": hashlib.sha1(r.stdout.encode()).hexdigest(), "rev": rev}
        data = self.document(fid, p).encode()
        v = self.vcs(label, p)
        dirty = False
        if v and label not in self.private:
            dirty = bool(git(v[0], "status", "--porcelain", "--", v[2], check=False).stdout.strip())
        return {"id": fid, "text": data.decode("utf-8"), "version": hashlib.sha1(data).hexdigest(),
                "repo": v[0].name if v else None, "git": bool(v), "uncommitted": dirty, "private": label in self.private,
                "last": self.hide_commit(label, self.last_commit(label, p)) if v else None, "me_name": self.nm(user, fid) if user else None,
                "copy": {"label": label, "of": self.copies[label]["root"]} if label in self.copies else None}

    # ---- saving: autosave, merge, role check, batched commits ----------------------------------------------
    def merge3(self, base, mine, disk):
        with tempfile.TemporaryDirectory() as d:
            files = []
            for name, content in (("mine", mine), ("base", base), ("disk", disk)):
                f = Path(d) / name; f.write_text(content, "utf-8"); files.append(str(f))
            r = subprocess.run(["git", "merge-file", "-p", "-L", "yours", "-L", "original", "-L", "on disk", *files], capture_output=True, text=True)
        if r.returncode < 0 or r.returncode > 127:
            raise Api(500, "We couldn’t combine the edits.")
        return r.stdout, r.returncode

    def union(self, base, mine, disk):
        with tempfile.TemporaryDirectory() as d:
            files = []
            for name, content in (("mine", mine), ("base", base), ("disk", disk)):
                f = Path(d) / name; f.write_text(content, "utf-8"); files.append(str(f))
            r = subprocess.run(["git", "merge-file", "-p", "--union", *files], capture_output=True, text=True)
        return r.stdout

    def check_reviewer(self, user, cur, new, label, fid):
        """A reviewer's change is accepted only if rejecting every suggestion in it gives back the text that was there."""
        plain = marks.clean if label in self.review_papers else review.strip
        try:
            changed = plain(new) != plain(cur)
        except marks.Conflict as exc:
            raise Api(409, str(exc))
        if changed:
            raise Api(403, "Reviewers can only comment and suggest. Your change to the text itself was not saved; "
                           "write it as a suggestion (Suggesting mode) and try again.")
        th = self.threads.load(fid)
        # a mark someone else made stays as it is: not removed, not edited (only the author may, and accept/decline/resolve go another way)
        before, after = review.mark_parts(cur), review.mark_parts(new)
        for i, body in before.items():
            t = th.get(i)
            if t and t.get("uid") and t["uid"] != user["id"] and after.get(i) != body:
                what = "suggestion" if i[0] == "s" else "comment"
                raise Api(403, f"That change removed or altered a {what} that belongs to someone else, so it was not saved. "
                               "Your own comments and suggestions you can change; to answer someone else's, reply to it.", restore=True)
        gone = set(review.mark_ids(cur)) - set(review.mark_ids(new))
        for i in gone:
            t = th.get(i)
            if t and t["kind"] == "suggestion" and t["status"] == "open" and t["uid"] != user["id"]:
                raise Api(403, "Only the author can accept or reject someone else's suggestion.")

    def save(self, fid, text, base_version, base_text, user, message=None, force=False, named=False, *, accepted_part=False):
        label, root, p = self.resolve(fid, user)
        if proposals.forbidden(self.copies.get(label, {}).get("root"), label, root, p, self.projects.get(label)):
            raise Api(403, "Paper unavailable")
        if label in self.latex and not latex_write.writer(self, label, user):
            raise Api(403, "Use your copy to suggest a change.")
        if not isinstance(text, str) or base_text is not None and not isinstance(base_text, str):
            raise Api(400, "Invalid text")
        if features.identity(user).role(label) == "co_writer":
            raise Api(403, "Use your section draft")
        if len(text.encode()) > MAX_BYTES:
            raise Api(413, "File too large")
        member_copy = user.get("account") and self.copies.get(label, {}).get("kind") == "paper"
        if member_copy:
            try:
                contributions.check_size(text)
                if base_text is not None:
                    contributions.check_size(base_text)
            except proposals.Refused as exc:
                raise Api(exc.code, exc.msg) from None
        if named:
            # resolve() already checks access. Copy owners remain reviewers on the original.
            own_copy = (user["role"] == "reviewer" and label in self.copies
                        and self.copies[label]["uid"] == user["id"])
            if user["role"] != "author" and not own_copy:
                raise Api(403, "Only the author can name a version")
            if not isinstance(message, str) or not message.strip() or any(ord(c) < 32 for c in message):
                raise Api(400, "Enter a version name on one line.")
        merged = False
        with SAVE_LOCK:
            cur = self.document(fid, p).encode()
            cur_v = hashlib.sha1(cur).hexdigest()
            cur_t = cur.decode("utf-8")
            if cur_v != base_version and not force:
                if base_text is None:
                    raise Api(409, "The file changed since you opened it.", current=self.read(fid))
                out, conflicts = self.merge3(base_text, text, cur_t)
                if conflicts:
                    raise Api(409, "Your change overlaps with a change someone else just made.", current=self.read(fid), conflicts=conflicts,
                              both=self.union(base_text, text, cur_t))
                text, merged = out, True
            if user["role"] == "reviewer" and label not in self.copies and not accepted_part:
                self.check_reviewer(user, cur_t, text, label, fid)
            data = text.encode("utf-8")
            if len(data) > MAX_BYTES:
                raise Api(413, "File too large")
            if member_copy and (named or data != cur):
                # Naming an unchanged draft still writes a commit. Charge its overhead once.
                try:
                    contributions.copy_budget(user, root, text if data != cur else "")
                except proposals.Refused as exc:
                    raise Api(exc.code, exc.msg) from None
            if data == cur:
                self.known.setdefault(fid, {"version": cur_v, "by": None, "at": review.now(), "external": False})
                if named:
                    e = self.pending.setdefault((fid, user["id"]), {"first": time.time(), "name": self.nm(user, fid), "comments": 0, "replies": 0, "suggestions": 0})
                    e["last"] = time.time()
                    return {"unchanged": True, "version": cur_v, "text": text if merged else None, "commit": self.flush(fid, user["id"], named=message)}
                return {"unchanged": True, "version": cur_v, "text": text if merged else None}
            self.write_document(fid, p, cur_t, text)
            ver = hashlib.sha1(data).hexdigest()
            self.known[fid] = {"version": ver, "by": self.nm(user, fid), "at": review.now(), "external": False}
            self.note_threads(fid, cur_t, text, user)
            e = self.pending.setdefault((fid, user["id"]), {"first": time.time(), "name": self.nm(user, fid), "comments": 0, "replies": 0, "suggestions": 0})
            self.record_edit(fid, cur_t, text, e)
            e["last"] = time.time()
        res = {"version": ver, "text": text if merged else None, "merged": merged, "git": bool(self.top(label))}
        if named or label in self.latex:
            res["commit"] = self.flush(fid, user["id"], named=message if named else None)
        return res

    # ---- live typing: the websocket service (editor/collab) keeps the shared text and calls these over localhost ----------
    def collab_load(self, fid):
        if writing.is_room(fid):
            return writing.draft(self, fid, Api)
        label, root, p = self.resolve(fid)
        data = self.document(fid, p).encode()
        return {"text": data.decode("utf-8"), "version": hashlib.sha1(data).hexdigest()}

    def collab_disk(self, fid, v):
        if writing.is_room(fid):
            return {"changed": self.collab_load(fid)["version"] != v}
        label, root, p = self.resolve(fid)
        data = self.document(fid, p).encode()
        ver = hashlib.sha1(data).hexdigest()
        if ver == v:
            return {"changed": False}
        k = self.known.get(fid)
        return {"changed": True, "version": ver}

    def collab_write(self, fid, text, base_version, base_text, uids, owners=None):
        """The shared text goes to the file. If the file changed meanwhile (a reviewer's save, an agent, a pull) the two are merged."""
        if len(text.encode()) > MAX_BYTES:
            raise Api(413, "File too large")
        if writing.is_room(fid):
            return writing.draft(self, fid, Api, text=text, base=base_version)
        label, root, p = self.resolve(fid)
        if label in self.copies or label in wlf.SECTIONS or proposals.forbidden(label, root, p, self.projects.get(label)):
            raise Api(403, "Unavailable draft")
        users = auth.load()["users"]
        with SAVE_LOCK:
            cur = self.document(fid, p).encode(); cur_v = hashlib.sha1(cur).hexdigest(); cur_t = cur.decode("utf-8")
            by, conflict, merged = None, False, False
            if cur_v != base_version:
                k = self.known.get(fid)
                by = k["by"] if k and k["version"] == cur_v and k["by"] else None
                out, c = self.merge3(base_text or "", text, cur_t)
                if c and (label in self.review_papers or label in self.latex):
                    raise Api(409, "Overlapping paper changes. Reload before saving.")
                if c:
                    out, conflict = self.union(base_text or "", text, cur_t), True
                merged = out != text
                text = out
            data = text.encode("utf-8")
            if len(data) > MAX_BYTES:
                raise Api(413, "File too large")
            if data != cur:
                self.write_document(fid, p, cur_t, text)
            ver = hashlib.sha1(data).hexdigest()
            names = []
            for uid in uids:
                u = users.get(uid)
                if not u or u["revoked"]:
                    continue
                names.append(self.nm(u, fid))
                e = self.pending.setdefault((fid, uid), {"first": time.time(), "name": self.nm(u, fid), "comments": 0, "replies": 0, "suggestions": 0})
                e["last"] = time.time()
                self.record_edit(fid, cur_t, text, e)
                if data != cur:
                    if label not in self.review_papers or e.get("canonical"):
                        e["live"] = True
                    self.note_threads(fid, cur_t, text, u, owners)
            if label in self.latex and uids:
                self.flush(fid)
                if self.g(label, p, "diff", "--quiet", "HEAD", "--", self.vcs(label, p)[2], check=False).returncode:
                    raise Api(503, "The file has not been committed. Retrying the save.")
            self.known[fid] = {"version": ver, "by": ", ".join(names) or by, "at": review.now(), "external": False}
        return {"version": ver, "text": text, "merged": merged, "conflict": conflict, "by": by, "external": merged and not by}

    def note_threads(self, fid, old, new, user, owners=None):
        """Suggestion marks with an id get a thread record (who, when); marks that vanished without a decision are withdrawn."""
        if fid.partition("/")[0] in self.latex:
            return
        sg = suggestions_in(new)
        oldids = review.mark_ids(old)
        newids = review.mark_ids(new)
        created = [i for i in sg if i not in oldids and (not owners or owners.get(i, user["id"]) == user["id"])]
        gone = [i for i in oldids if i not in newids and i[0] == "s"]
        # Typing may continue in an existing suggestion after the first autosave.
        previous = suggestions_in(old)
        edited = [i for i in sg if i in previous and any(
            sg[i][k] != previous[i][k] for k in ("old", "new"))]
        if not created and not gone and not edited:
            return

        def fn(th):
            for i in created:
                if i not in th:
                    th[i] = {"id": i, "kind": "suggestion", "status": "open", "uid": user["id"], "author": self.nm(user, fid), "created": review.now(),
                             "quote": sg[i]["old"] or sg[i]["new"], "old": sg[i]["old"], "new": sg[i]["new"], "before": sg[i]["before"], "after": sg[i]["after"], "messages": []}
                    if user.get("account"):
                        th[i]["account_credit"] = True
                    e = self.pending.setdefault((fid, user["id"]), {"first": time.time(), "name": self.nm(user, fid), "comments": 0, "replies": 0, "suggestions": 0})
                    e["suggestions"] += 1
            for i in edited:
                row = th.get(i)
                if (row and row.get("status") == "open" and not row.get("change")
                        and row.get("uid") == user["id"]):
                    row.update(sg[i], quote=sg[i]["old"] or sg[i]["new"])
            for i in gone:
                if i in th and th[i]["status"] == "open":
                    th[i]["status"] = "withdrawn"; th[i]["closed"] = review.now()
        self.threads.update(fid, fn, self.nm(user, fid), f"{self.nm(user, fid)}: suggestions in {fid}", trailers(fid.partition("/")[2], "suggest", ",".join(created + gone) or None))

    def title_of(self, fid):
        """First heading of the document (what people call it), else the file name."""
        try:
            label, root, p = self.resolve(fid)
            for line in p.read_text("utf-8").splitlines()[:60]:
                if line.startswith("#"):
                    t = line.lstrip("# ").strip()
                    if t:
                        return t[:70]
        except Exception:
            pass
        return Path(fid).stem

    def reconcile(self):
        """Forget copies that were removed behind this process's back (expiry, the daily reset in another process): their roots, caches and pending work."""
        if not self.proposals:
            return
        reg = proposals.load(self.review_dir)
        gone = [l for l, c in self.copies.items() if l not in reg or not Path(c["dir"]).is_dir()]
        with self.lock:
            for l in gone:
                self.copies.pop(l, None); self.roots.pop(l, None); self.top_cache.pop(l, None)
            for k in [k for k in self.pending if k[0].partition("/")[0] in gone or (k[0].partition("/")[0] not in self.roots)]:
                self.pending.pop(k, None)
        for l, c in reg.items():   # a copy made by another process
            if l not in self.copies and Path(c["dir"]).is_dir():
                self.copies[l] = c; self.roots[l] = Path(c["dir"]).resolve()

    def flush(self, fid=None, uid=None, named=None, label=None):
        """Commit pending work. Per person: when she pauses (2 min), leaves, or after 10 min of steady typing; named versions and
        thread actions at once. Others with unsaved-to-Git work on the same file become Co-authored-by. `label` limits it to one root.
        A document that no longer exists (an expired practice copy) never stops the others from being saved."""
        commit = None
        with self.lock:
            keys = [k for k in self.pending if (fid is None or k[0] == fid) and (uid is None or k[1] == uid) and (label is None or k[0].partition("/")[0] == label)]
            byfile = {}
            for k in keys:
                byfile.setdefault(k[0], []).append(k)
            for f, ks in byfile.items():
                try:
                    with SAVE_LOCK:
                        commit = self.commit_file(f, ks, named) or commit
                except Api as e:
                    if e.code >= 500 or (fid is not None and f == fid):
                        raise
                    for k in ks: self.pending.pop(k, None)
                    sys.stderr.write(f"flush: {f} skipped ({e.msg})\n")
        return commit

    def commit_file(self, fid, keys, named):
        label, root, p = self.resolve(fid)
        v = self.vcs(label, p)
        if not v:
            for k in keys: self.pending.pop(k, None)
            return None
        # A leave, timer or named save can select just one writer. Git takes
        # the whole file, so consume the other live edits in this same commit.
        live = [k for k, e in self.pending.items() if k[0] == fid and e.get("live")]
        selected = set(keys)
        keys.extend(k for k in live if k not in selected)
        if label in self.review_papers:
            self.document(fid, p)  # refuses unmigrated marks even on a thread-only flush
            # A private save must never commit an unrelated working-tree edit.
            if not named:
                for k in keys:
                    if not self.pending[k].get("canonical"):
                        self.pending.pop(k)
                keys = [k for k in keys if k in self.pending]
                if not keys:
                    return None
        ents = [(k, self.pending[k]) for k in keys]
        main_k, main = ents[0]
        others = [e["name"] for k, e in ents[1:] if e["name"] != main["name"]]
        if len(live) > 1:
            # Keep the entire writing group in the trailers, even when the
            # primary Git author also typed. Blame deduplicates the names.
            others.extend(self.pending[k]["name"] for k in live)
        parts = []
        for e in [main]:
            if e["comments"]: parts.append(f"{e['comments']} comment" + ("s" if e["comments"] != 1 else ""))
            if e["suggestions"]: parts.append(f"{e['suggestions']} suggestion" + ("s" if e["suggestions"] != 1 else ""))
            if e["replies"]: parts.append(f"{e['replies']} repl" + ("ies" if e["replies"] != 1 else "y"))
            if e.get("decided"): parts.append(f"{e['decided']} suggestion decision" + ("s" if e["decided"] != 1 else ""))
        change = "version" if named else main.get("change") or ("suggest" if main["suggestions"] and not main["comments"] else "comment" if main["comments"] or main["replies"] else self.marks_or_edit(v))
        if named:
            msg = "Version: " + named.strip()[:200]
            extra = ["File: " + v[2]]   # the File line lets History list a version saved when nothing had changed (an empty commit touches no file)
        else:
            msg = f"{main['name']}: " + (", ".join(parts) + " in " if parts else "changes in ") + self.title_of(fid)
            extra = []
        extra += trailers(v[2], change, None if label in self.review_papers else main.get("thread"))
        extra += self.credit_lines({"names": main.get("suggested_by") or [], "ids": main.get("change_request") or []})   # W4: the person whose paragraph this is
        # Credit through the public handle so future releases can honour pen
        # changes and deletion choices. Never project a private reviewer ID.
        platform = accounts.enabled()
        if (platform and label not in self.private and label not in self.blind
                and label not in self.copies and not proposals.forbidden(label, p)
                and change in ("accept", "comment")):
            contributors = main.get("accepted_uids", []) if change == "accept" else [main_k[1]]
            with accounts.connect() as db:
                for uid in sorted(set(filter(None, contributors))):
                    row = db.execute("SELECT handle,test FROM accounts WHERE id=? AND handle IS NOT NULL", (uid,)).fetchone()
                    if row:
                        extra.append("Account-credit: " + row[0])
                        if change == "accept" and main.get("accepted_words"):
                            extra.append(f"Accepted-words: {main['accepted_words']}")
                        if row[1]:
                            extra.append("Test-account: TEST")
        if platform:
            with accounts.connect() as db:
                if db.execute("SELECT 1 FROM accounts WHERE id=? AND test", (main_k[1],)).fetchone():
                    msg = "TEST · " + msg
        if main.get("ai"): extra.append("AI-help: yes" + (f" ({main['ai']})" if isinstance(main["ai"], str) else ""))   # text an AI wrote, kept apart from who decided
        extra += [f"Co-authored-by: {n} <{slugify(n)}@editor.osos.local>" for n in sorted(set(others))]
        msg += "\n\n" + "\n".join(extra)
        slug = slugify(main["name"])
        ident = {"GIT_AUTHOR_NAME": main["name"], "GIT_AUTHOR_EMAIL": f"{slug}@editor.osos.local", **COMMITTER}
        if label in wlf.SECTIONS:
            # The public repo never receives account handles, private thread IDs or version notes.
            msg = "Update paper text" + ("\n\nChange: accept" if change == "accept" else "")
            ident = {f"GIT_{role}_{field}": value for role in ("AUTHOR", "COMMITTER")
                     for field, value in (("NAME", "OSOS maintainer"), ("EMAIL", "maintainer@osos.local"))}
        if label in self.private:
            self.sync_outside(label, self.pending_paths(label))   # G1: other people's changes first, as their own commit
        git(v[0], *v[1], "add", "--", v[2])
        if not named and git(v[0], *v[1], "diff", "--cached", "--quiet", "--", v[2], check=False).returncode == 0:
            for k in keys:
                self.pending.pop(k, None)
            return None
        r = git(v[0], *v[1], "-c", "commit.gpgsign=false", "commit", "-q", "-m", msg, "--only", "--allow-empty", "--", v[2], env=ident, check=False)
        if r.returncode != 0 and "nothing to commit" not in (r.stdout + r.stderr) and "no changes added" not in (r.stdout + r.stderr):
            sys.stderr.write("commit failed: " + (r.stderr or r.stdout)[:200] + "\n")
            raise Api(500, PUBLIC_500)
        for k in keys:
            self.pending.pop(k, None)
        return self.hide_commit(label, self.last_commit(label, p, anywhere=bool(named)))

    def marks_or_edit(self, v):
        """"edit" when the words changed; "marks" when only comment or suggestion marks came or went (a reviewer taking back her own words)."""
        old = git(v[0], *v[1], "show", f"HEAD:{v[2]}", check=False)
        try:
            new = (v[0] / v[2]).read_text("utf-8")
        except OSError:
            return "edit"
        return "marks" if old.returncode == 0 and review.strip(old.stdout) == review.strip(new) else "edit"

    def ticker(self):
        while True:
            time.sleep(10)
            try:
                now = time.time()
                for k, e in list(self.pending.items()):
                    if now - e.get("last", now) >= 120 or now - e["first"] >= 600:
                        self.flush(k[0], k[1])
            except Exception as ex:
                sys.stderr.write(f"ticker: {ex}\n")
            try:
                decisions.deliver(self, Api)
            except Exception as ex:
                sys.stderr.write(f"Inbox delivery failed ({type(ex).__name__})\n")

    # ---- history, diff -------------------------------------------------------------------------------------
    def history(self, fid, user=None):
        label, root, p = self.resolve(fid, user)
        v = self.vcs(label, p)
        rng = [f"{self.copies[label]['start']}..HEAD"] if label in self.copies else []   # W1: the History of a copy holds only her own saves
        r = git(v[0], *v[1], "log", "-n", "300", "--follow", *rng, "--format=%H%x1f%an%x1f%aI%x1f%s%x1f%(trailers:key=Change,valueonly,separator=)%x1f%(trailers:key=Thread,key=Change-request,valueonly,separator=%x2c)%x1f%(trailers:key=Suggested-by,valueonly,separator=%x2c)", "--", v[2], check=False)
        cs = self.parse_log(r.stdout, credit=not self.is_blind(label))
        # a named version saved when nothing had changed is an empty commit: it is in no file's log, but carries "File: <path>"
        seen = {c["hash"] for c in cs}
        r2 = git(v[0], *v[1], "log", "-n", "300", *rng, "--fixed-strings", "--grep", "File: " + v[2], "--format=%H%x1f%an%x1f%aI%x1f%s%x1f%(trailers:key=Change,valueonly,separator=)%x1f%(trailers:key=Thread,key=Change-request,valueonly,separator=%x2c)%x1e", check=False)
        for rec in r2.stdout.split("\x1e"):
            rec = rec.strip("\n")
            if rec:
                for c in self.parse_log(rec):
                    if c["subject"].startswith("Version:") and c["hash"] not in seen:
                        cs.append(c); seen.add(c["hash"])
        def when(c):
            try: return datetime.datetime.fromisoformat(c["date"]).timestamp()
            except Exception: return 0
        cs.sort(key=when, reverse=True)
        pens = self.author_pens()
        th = self.threads.load(fid) if any(c["change"] == "raise" and c["thread"] for c in cs) else {}
        peers = latex_write.coauthors(self, label, p) if label in self.latex else {}
        for c in cs:
            t = th.get(c["thread"]) if c["change"] == "raise" else None
            c["raised"] = (t.get("type") if t else None) or None
            c["author"] = self.hide_author(label, c["author"]); c["subject"] = self.hide_names(label, c["subject"])
            c["role"] = "author" if c["author"] in pens else None
            if c["hash"] in peers:
                names = [c["author"], *(self.hide_author(label, n) for n in peers[c["hash"]])]
                c["author"] = ", ".join(dict.fromkeys(names))
        return {"commits": cs, "note": self.reveal_note(label)}

    def diff(self, fid, rev, user=None):
        label, root, p = self.resolve(fid, user)
        if not re.fullmatch(r"[0-9a-f]{7,40}", rev or ""):
            raise Api(400, "Bad revision")
        v = self.vcs(label, p)
        self.own_revision(label, v, rev)
        names = None
        if label in self.latex:
            names = latex_write.revision_paths(self, label, p)
            if rev not in names:
                raise Api(404, "No such save")
        r = git(v[0], *v[1], "show", "-s", "--format=%H%x1f%an%x1f%aI%x1f%B%x1e", "--follow", rev, "--", v[2])
        if not r.stdout.strip():   # an empty commit (a named version saved with nothing changed) touches no file: git prints nothing for it with a path
            r = git(v[0], *v[1], "show", "-s", "--no-color", "--format=%H%x1f%an%x1f%aI%x1f%B%x1e", rev, check=False)
        head, _, _ = r.stdout.partition("\x1e")
        h, an, ad, body = (head.strip().split("\x1f") + ["", "", "", ""])[:4]
        changes, patch = self.history_diff(v, rev, names=names)
        ids = [x for m in re.findall(r"^Thread: (.*)$", body, re.M) for x in m.split(",") if x.strip()]
        th = self.threads.load(fid) if ids else {}
        links = [{"id": x, "type": (th[x].get("type") or ("suggestion" if th[x]["kind"] == "suggestion" else "comment")), "state": self.thread_state(th[x])} for x in ids if x in th and th[x].get("kind") != "discussion"]
        return {"hash": h, "change": (re.findall(r"^Change: (\w+)", body, re.M) or [""])[0], "changes": changes, "author": self.hide_author(label, an), "date": ad, "message": self.hide_names(label, show_message(body)), "patch": patch, "threads": links,
                "suggested_by": "a reviewer" if "Suggested-by:" in body else None}

    @staticmethod
    def plain(par):
        """One Markdown paragraph as the words a reader sees: no heading signs, emphasis marks, link targets or review marks."""
        t = review.strip(par)
        t = re.sub(r"^\s*(#{1,6}|[-*+]|\d+[.)]|>)\s+", "", t, flags=re.M)
        t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", t)
        t = re.sub(r"(\*\*|__|\*|`)", "", t)
        t = re.sub(r"(?<!\w)_|_(?!\w)", "", t)
        t = re.sub(r"\{#[^}]*\}", "", t)
        return " ".join(t.split())

    def compare(self, fid, base, rev, user):
        label, root, path = self.resolve(fid, user)
        if proposals.forbidden(fid, root, path, self.projects.get(label)):
            raise Api(403, "Paper unavailable")
        # A hash alone gives no access, even to another branch of the same repo.
        visible = {c["hash"] for c in self.history(fid, user)["commits"]}
        if base not in visible or rev not in visible:
            raise Api(404, "No such save")
        names = latex_write.revision_paths(self, label, path) if label in self.latex else None
        changes, _ = self.history_diff(self.vcs(label, path), rev, base, names)
        return {"changes": changes}

    def history_diff(self, v, rev, base=None, names=None):
        """The paragraphs a save changed, before and after, as plain words (marks and Markdown signs removed)."""
        def text(r):
            name = v[2]
            if names is not None:
                if r.endswith("^"):
                    keys = list(names)
                    i = keys.index(rev) + 1
                    if i == len(keys):
                        return ""
                    r = keys[i]
                if r not in names:
                    raise Api(404, "No such save")
                name = names[r]
            x = git(v[0], *v[1], "show", f"{r}:{name}", check=False)
            if base and x.returncode:
                raise Api(404, "No such save")
            if names is not None:
                return x.stdout
            return self.without_metadata(x.stdout) if x.returncode == 0 else ""
        new, old = text(rev), text(base or rev + "^")
        def split(t):
            if v[2].endswith(latex_write.SOURCE):
                return t.splitlines()
            return [x for x in (self.plain(p) for p in re.split(r"\n\s*\n", t)) if x]
        a, b = split(old), split(new)
        out = []
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op == "equal": continue
            bs, as_ = a[i1:i2], b[j1:j2]
            for k in range(max(len(bs), len(as_))):
                out.append({"before": bs[k] if k < len(bs) else "", "after": as_[k] if k < len(as_) else ""})
        if base:
            return out, ""
        patch = difflib.unified_diff(old.splitlines(True), new.splitlines(True), n=2)
        return out[:40], "".join(list(patch)[2:])

    @staticmethod
    def without_metadata(text):
        return re.sub(r"\A\ufeff?---[ \t]*\r?\n.*?^(?:---|\.\.\.)[ \t]*(?:\r?\n|\Z)", "", text, count=1, flags=re.S | re.M)

    # ---- the word list and handle check, before anything becomes public (G5, discussions) --------------------------
    @staticmethod
    def handle_hit(text):
        """a handle or a link to a social account; citation groups [@key; @key2] of the paper's references are not handles"""
        return bool(request_guard.PRIVATE_DETAIL.search(text) or HANDLE.search(re.sub(r"\[[^\[\]]*@[^\[\]]*\]", "", text)))

    def scan_paragraphs(self, text):
        """-> (problems, paragraphs): problems are sentences with no word printed; paragraphs are the (1-based) numbers of blocks with a hit"""
        probs, where = [], []
        if not privacy_scan or not privacy_scan.words():
            return ["There is no word list on this computer, so the text cannot be shown to be clean."], []
        for i, para in enumerate(re.split(r"\n\s*\n", text), 1):
            if privacy_scan.scan(para) or self.handle_hit(para):
                where.append(i)
        if where:
            probs.append("The check for private words, handles and social-account links found something in %d paragraph%s (numbers: %s). Nothing was published." % (len(where), "" if len(where) == 1 else "s", ", ".join(map(str, where[:12]))))
        return probs, where

    def privacy_warn(self, text):
        return bool(self.handle_hit(text) or (privacy_scan and privacy_scan.words() and privacy_scan.scan(text)))

    # ---- G5: the author names a version and it goes to the paper's public repository --------------------------------------
    def published_load(self):
        try:
            return json.loads((self.review_dir / "published.json").read_text())
        except Exception:
            return {}

    def publish(self, fid, user, message, dry=True):
        """Commit this document WITHOUT review marks to the paper's own (public) repository, without touching the folder, and only when the
        author names the version. Never pushes: the paper step of publish.sh pushes it. Refused on a hit of the word list or a handle."""
        label, root, p = self.resolve(fid, user)
        if user["role"] != "author" or user.get("guest"):
            raise Api(403, "Only the author can publish a version")
        if label not in self.publish_roots:
            raise Api(404, "Publishing is not set up for this project")
        top = self.top(label)
        rel = str(p.relative_to(top))
        message = " ".join((message or "").split())[:200]
        if not dry and not message:
            raise Api(400, "Say in a few words what this version is.")
        with SAVE_LOCK:
            self.flush(fid)
            if label in self.private:
                self.sync_outside(label)
            text = p.read_text("utf-8")
            clean = review.strip(text)
            head = git(top, "rev-parse", "HEAD").stdout.strip()
            br = git(top, "symbolic-ref", "-q", "HEAD", check=False).stdout.strip()
            if not br:
                raise Api(409, "The paper's repository is not on a branch.")
            old = git(top, "show", f"{head}:{rel}", check=False)
            have = old.stdout if old.returncode == 0 else None
            marks = len(review.RE.findall(text)); sugg = review.suggestion_count(text)
            probs, where = self.scan_paragraphs(clean)
            added = removed = 0
            if have is not None:
                for l in difflib.ndiff(have.splitlines(), clean.splitlines()):
                    if l.startswith("+ "): added += 1
                    elif l.startswith("- "): removed += 1
            else:
                added = len(clean.splitlines())
            name = self.nm(user, fid)
            day = datetime.date.today().isoformat()
            th = self.threads.load(fid)
            since = (self.published_load().get(fid) or {}).get("at", "")
            by_reviewer = any(t["kind"] == "suggestion" and t["status"] == "accepted" and t.get("closed", "") > since and t["uid"] != user["id"] for t in th.values())
            info = {"as": name, "day": day, "branch": br.rsplit("/", 1)[-1], "added": added, "removed": removed, "marks": marks, "suggestions_left_out": sugg,
                    "unchanged": have is not None and have == clean, "problems": probs, "paragraphs": where, "suggested_by_reviewer": by_reviewer, "file": rel}
            if dry:
                return info
            if probs:
                raise Api(422, probs[0], **{k: info[k] for k in ("paragraphs",)})
            if info["unchanged"]:
                raise Api(409, "This text is already the latest public version.")
            msg = message + "\n\n" + "\n".join(trailers(rel, "version") + (["Suggested-by: a reviewer"] if by_reviewer else []) + ["Published: from the private review of this paper"])
            stamp = f"{day}T00:00:00+0000"   # the day, not the hour
            env = {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": f"{slugify(name)}@users.noreply.osos.local", "GIT_AUTHOR_DATE": stamp,
                   "GIT_COMMITTER_NAME": "OSOS editor", "GIT_COMMITTER_EMAIL": "editor@osos.local", "GIT_COMMITTER_DATE": stamp}
            with tempfile.TemporaryDirectory() as td:
                ienv = {"GIT_INDEX_FILE": os.path.join(td, "index")}
                git(top, "read-tree", head, env=ienv)
                blob = git(top, "hash-object", "-w", "--stdin", input=clean).stdout.strip()
                mode = git(top, "ls-tree", head, "--", rel, check=False).stdout.split(" ")[0] or "100644"
                git(top, "update-index", "--add", "--cacheinfo", f"{mode},{blob},{rel}", env=ienv)
                tree = git(top, "write-tree", env=ienv).stdout.strip()
            c = git(top, "commit-tree", tree, "-p", head, "-m", msg, env=env).stdout.strip()
            git(top, "update-ref", "-m", "published a version from the editor", br, c, head)   # fails if the branch moved meanwhile
            ib = git(top, "ls-files", "-s", "--", rel, check=False).stdout.split()
            if len(ib) > 1 and have is not None and ib[1] == git(top, "hash-object", "--stdin", input=have, check=False).stdout.strip():
                git(top, "update-index", "--cacheinfo", f"{mode},{blob},{rel}", check=False)   # the index follows, so nothing looks staged
            if label in self.private:
                self.sync_outside(label, self.pending_paths(label), reason={"title": "Published a version to the paper's repository: " + message, "change": "publish", "name": "OSOS editor"})
            pub = self.published_load(); pub[fid] = {"at": review.now(), "commit": c}
            (self.review_dir / "published.json").write_text(json.dumps(pub))
            info["commit"] = c
            return info

    # ---- G8: who wrote this, paragraph by paragraph (git blame of the last saved text, names as History shows them) -----------------
    @staticmethod
    def blame_lines(text):
        """The lines a reader of the paper sees, for authorship: no front matter, no comment or suggestion marks (a suggestion not accepted counts as
        not there), no MyST label lines and no directive fences. A save that changes none of these lines is not a text change."""
        t = Store.without_metadata(text)
        t = review.strip(t)
        return [l for l in t.split("\n") if not re.match(r"^\s*\([\w:.\-]+\)=\s*$", l) and not re.match(r"^\s*:{3,}(\{[^}]*\}.*)?\s*$", l)
                and not re.match(r"^\s*:[\w-]+:(\s.*)?$", l)]

    def blame(self, fid, user=None, rev="HEAD"):
        """G8, J5: who wrote this, paragraph by paragraph. Credited only for changes of the words: a save that only added or took back a comment or a suggestion
        changes no line (see blame_lines) and so credits nobody."""
        label, root, p = self.resolve(fid, user)
        v = self.vcs(label, p)
        if label in self.latex:
            return latex_write.blame(self, label, p)
        limit = "40" if label in self.copies else "400"
        r = git(v[0], *v[1], "log", "--first-parent", "--follow", "--reverse", "-n", limit, "--format=%H%x1f%an%x1f%at%x1f%s%x1f%(trailers:key=Thread,key=Change-request,valueonly,separator=%x2c)%x1f%(trailers:key=Suggested-by,valueonly,separator=%x2c)%x1f%(trailers:key=Co-authored-by,valueonly,separator=%x00)", rev, "--", v[2], check=False)
        commits = [(x.split("\x1f") + ["", "", ""])[:7] for x in r.stdout.splitlines() if x.strip()]
        if r.returncode != 0 or not commits:
            return {"paragraphs": [], "note": "Nothing is saved for this file yet."}
        meta, prev, attr = {}, None, []
        credit = {}   # commit -> thread ids, when the commit carries "Suggested-by:" (an accepted change request, W4)
        for h, an, at, sub, tids, sb, coauthors in commits:
            # Only the display names from editor trailers, never addresses.
            names = [an]
            for trailer in coauthors.split("\0"):
                match = re.fullmatch(r"([^<>]+) <[^<>]+@editor\.osos\.local>", trailer.strip())
                if match:
                    names.append(match[1].strip())
            an = ", ".join(dict.fromkeys(self.hide_author(label, name) for name in names))
            if sb.strip(): credit[h] = [x.strip() for x in tids.replace("\n", ",").split(",") if x.strip()]
            x = git(v[0], *v[1], "show", f"{h}:{v[2]}", check=False)
            if x.returncode != 0:
                continue
            cur = self.blame_lines(x.stdout)
            if prev is None:
                attr = [h] * len(cur); meta[h] = {"author": an, "time": int(at), "summary": sub}
            elif cur != prev:
                new = []
                for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, prev, cur, autojunk=label in self.copies).get_opcodes():
                    new += attr[i1:i2] if op == "equal" else [h] * (j2 - j1)
                attr = new; meta[h] = {"author": an, "time": int(at), "summary": sub}
            prev = cur
        paras, buf = [], []
        for c, t in list(zip(attr, prev or [])) + [(None, "")]:
            if t.strip():
                buf.append((c, t)); continue
            if buf:
                paras.append(buf); buf = []
        out, th_all = [], None
        pens = self.author_pens()
        for n, b in enumerate(paras, 1):
            txt = " ".join(" ".join(t for _, t in b).split())
            if not txt:
                continue
            c = max((c for c, _ in b), key=lambda x: meta[x].get("time", 0))
            m = meta[c]
            subj = self.hide_names(label, m.get("summary", ""))
            author = m["author"]
            proposer = None; ai_paragraph = False
            sentence_credit = None
            if c in credit:   # W4: the paragraph that an accepted suggestion of a change request brought in names the proposer, not the person who pressed Accept
                th = th_all if th_all is not None else self.threads.load(fid)
                th_all = th
                pl = " ".join(self.plain(" ".join(t for _, t in b)).split())
                ids = {tid for key in credit[c] for tid in th.get(key, {}).get("suggestions", [key])}
                cands = [th[i] for i in ids if i in th and th[i].get("change") and th[i].get("status") == "accepted" and th[i].get("landed") and th[i]["landed"] == pl]
                partials = [th[i] for i in ids if i in th and th[i].get("status") == "partial"
                            and th[i].get("applied") == pl and th[i].get("landed")]
                if len(partials) == 1 and not cands and not self.is_blind(label):
                    part = partials[0]
                    sentence_credit = dict(author=part.get("original_author") or part["author"], text=part["landed"])
                    ai_paragraph = bool(part.get("ai"))
                if not partials and cands and len({t["author"] for t in cands}) == 1:   # exactly this paragraph as accepted; two proposers of the same words: nobody is named
                    proposer = cands[0].get("original_author") or cands[0]["author"]; ai_paragraph = any(t.get("ai") for t in cands)
            if proposer and not self.is_blind(label):
                author = proposer
            out.append({**({"sentence_credit": sentence_credit} if sentence_credit else {}), "proposed": bool(proposer), "ai": ai_paragraph, "n": n, "text": txt[:110], "plain": self.plain(" ".join(t for _, t in b)), "heading": bool(re.match(r"\s*#{1,6}\s", b[0][1])), "author": author,
                        "role": "author" if author in pens else None, "date": datetime.datetime.fromtimestamp(m.get("time", 0), datetime.timezone.utc).date().isoformat(),
                        "hash": c, "short": c[:7], "how": subj})
        out = [o for o in out if o["plain"]]
        return {"paragraphs": out, "note": "As of the last save. Only changes of the words count: a comment or a suggestion that was not accepted credits nobody."}

    # ---- G9: the author publishes what a reviewer raised: the dry run first, then the command that does it ----------------------
    def promote(self, fid, user, tid, title, addresses, write):
        label, root, p = self.resolve(fid, user)
        if user["role"] != "author":
            raise Api(403, "Only the author can publish what a reviewer raised")
        if accounts.DB:
            require_decider(user, fid)
        if label not in self.projects:
            raise Api(404, "This project has no public store set up")
        import tempfile as _t
        with _t.TemporaryDirectory() as td:
            cf = Path(td) / "config.json"; cf.write_text(json.dumps(self.cfg))
            cmd = [sys.executable, str(HERE.parent / "tools" / "raise.py"), "--config", str(cf), "--review-dir", str(self.review_dir), "--osos-root", str(self.osos_root),
                   "promote", label, fid.partition("/")[2], tid]
            if title: cmd += ["--title", title[:200]]
            if addresses: cmd += ["--addresses", addresses[:100]]
            if write: cmd += ["--write"]
            r = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, "OSOS_MADE_BY": "person"}, timeout=120)
        out = (r.stdout or "").strip()
        if r.returncode != 0:
            return {"ok": False, "error": "Could not promote the discussion.", "threads": self.thread_list(fid, self.document(fid, p))}
        return {"ok": True, "text": out, "written": bool(write), "threads": self.thread_list(fid, self.document(fid, p))}

    def merge(self, fid, base, mine, user=None):
        label, root, p = self.resolve(fid, user)
        if not isinstance(base, str) or not isinstance(mine, str):
            raise Api(400, "Invalid text")
        if user and user.get("account") and label in self.copies:
            try:
                contributions.check_size(base)
                contributions.check_size(mine)
            except proposals.Refused as exc:
                raise Api(exc.code, exc.msg) from None
        current = self.document(fid, p)
        out, c = self.merge3(base, mine, current)
        return {"merged": out, "conflicts": c, "version": hashlib.sha1(current.encode()).hexdigest()}

    # ---- threads -----------------------------------------------------------------------------------------
    @staticmethod
    def thread_state(t):
        """What the person who started a thread sees (R6): open | answered | closed for a comment; open | accepted | declined for a suggestion.
        A comment is answered when the last message is from somebody else."""
        if t["kind"] == "suggestion":
            return {"accepted": "accepted", "rejected": "declined", "partial": "partial"}.get(t["status"], "open")
        if t["kind"] == "change":
            return "closed" if t["status"] == "decided" else "open"
        if t["status"] == "resolved":
            return "settled" if t.get("type") in ("error", "claim") else "closed"
        msgs = t.get("messages") or []
        return "answered" if msgs and msgs[-1].get("uid") != t.get("uid") else "open"

    _HKEY = secrets.token_bytes(16)   # K6: per-run key; other people's internal ids never leave the server, only opaque handles

    @classmethod
    def handle(cls, uid):
        return hashlib.sha256(cls._HKEY + str(uid).encode()).hexdigest()[:10] if uid else uid

    def thread_list(self, fid, text=None, user=None):
        th = self.threads.load(fid)
        allowed = part_maintainers.eligible(text, th, user, part_maintainers.sections(self, user, fid))
        present = review.mark_ids(text) if text is not None else {}
        out = []
        label = fid.partition("/")[0]
        preview = text is not None and sentence_review.eligible(self, fid)
        revisions = {}
        users = auth.load()["users"] if th else {}
        authors = {uid for uid, u in users.items() if auth.is_real_author(u)}
        for t in th.values():
            t = dict(t)
            if preview and t.get("change") in th and (choices := sentence_review.choices(t)):
                parent = th[t["change"]]
                if parent["id"] not in revisions:
                    revisions[parent["id"]] = review_session.revision(fid, text, parent, proposals.parts(th, parent))
                t.update(choices=choices, sentence_revision=revisions[parent["id"]])
            if t.get("status") == "withdrawn":   # J4: only the stub is shown to anyone; the words are gone
                t["messages"] = []
            t["author"] = self.alias(label, t.get("author"))
            t["test_account"] = bool(t.get("test_account") or features.identity(users.get(t.get("uid"))).test)
            t["author_role"] = "author" if t.get("uid") in authors else None
            if t.get("closed_by"):
                t["closed_by"] = self.alias(label, t["closed_by"])
            t["messages"] = [dict(m, test_account=bool(m.get("test_account") or features.identity(users.get(m.get("uid"))).test), who=self.alias(label, m.get("who")), role="author" if m.get("uid") in authors else None, uid=self.handle(m.get("uid"))) for m in t.get("messages") or []]
            for message in t["messages"]:
                message.pop("delivery", None)
            t["uid"] = self.handle(t.get("uid"))
            if t["kind"] == "change":   # the way to the copy stays on the server
                if t.get("number") and features.enabled(self.cfg, "proposal_pages") and label in self.review_papers:
                    t["slug"] = self.review_papers[label]["slug"]
                    if user and user.get("role") == "author" and th[t["id"]]["uid"] != user["id"]:
                        change = th[t["id"]]
                        parts = proposals.parts(th, change)
                        if review_session.can_return(self, change, parts):
                            t["return_revision"] = proposal_page.stamp(self, user, fid, change, parts)
                # Assessments contain private reviewer ids and reasons. Old YAML may
                # cache a paragraph decision as a claim verdict.
                t["claims"] = [dict({k: v for k, v in c.items() if k != "assessment"},
                                    state=proposals.claim_state(c, th[t["id"]]))
                               for c in t.get("claims", [])]
                for k in ("copy", "branch", "base", "head", "check_input"): t.pop(k, None)
                t["submissions"] = [{k: v for k, v in s.items() if k not in ("head", "advice", "paragraph_comments")}
                                    for s in t.get("submissions") or []]
            t["type"] = t.get("type") or ("suggestion" if t["kind"] == "suggestion" else "comment")
            t.pop("mark", None)   # the exact submitted mark stays on the server
            t.pop("editor_threads", None)
            t.pop("proposer_reason", None)  # shown only on private numbered pages
            t.pop("account_credit", None)
            t.pop("restore", None)
            t.pop("ai_location", None)
            for private in ("requests", "accepted_file", "before_file", "changed_blocks"):
                t.pop(private, None)
            if "fixes" in t and not (features.enabled(self.cfg, "proposal_links") and features.enabled(self.cfg, "issue_lists")):
                t.pop("fixes", None)
            t.pop("can_accept_part", None)
            if t["id"] in allowed:
                t["can_accept_part"] = True
            t["anchored"] = t["id"] in present
            if label in self.latex and "sourceVersion" in t:
                t["startAt"] = latex_write.locate(t, text)
                t["anchored"] = t["startAt"] is not None
            t["state"] = self.thread_state(t)
            out.append(t)
        return out

    def thread_action(self, fid, user, d):
        if features.identity(user).ai:
            raise Api(403, "Agent credentials are draft-only")
        if d.get("action") in ("decide", "resolve", "undo_decide"):
            require_decider(user, fid)
        label, root, p = self.resolve(fid, user)
        act = d.get("action")
        source_anchor = None
        if label in self.latex:
            if act not in ("new", "reply", "resolve", "reopen", "withdraw"):
                raise Api(400, "Unknown source comment action")
            if act == "new":
                self.flush(fid)
                if "draft_version" in d:
                    import latex_propose
                    source_anchor = latex_propose.shared_anchor(self, user, label, fid.partition("/")[2], d, Api)
                else:
                    source_anchor = latex_write.anchor(self.document(fid, p), d, self.last_commit(label, p), Api)
        tid = d.get("tid") or ""
        text = (d.get("text") or "").strip()
        if len(text) > 2000:
            raise Api(413, "A message can have at most 2,000 characters")
        me = {"uid": user["id"], "who": self.nm(user, fid), "t": review.now()}
        counters = {"comments": 0, "replies": 0, "suggestions": 0}
        change_of = ["comment"]   # for the commit trailer; "decide" becomes accept or decline below
        changed = []
        cr = {"names": [], "ids": [], "accepted": []}   # W4: who proposed what was just accepted, and in which change request

        def fn(th):
            if act == "new":
                if not review.ID.match(tid) or tid[0] != "c" or tid in th or not text:
                    raise Api(400, "Bad comment")
                q = (d.get("quote") or "")[:600]
                ty = d.get("type") or "comment"
                if ty not in TYPES:
                    raise Api(400, "Unknown kind of item")
                ex = (d.get("extra") or "").strip()[:600]
                if ex and ty not in ("error", "claim"):
                    raise Api(400, "Only an error or a claim has a second line")
                change_of[0] = "comment" if ty == "comment" else "raise"
                th[tid] = {"id": tid, "kind": "comment", "type": ty, **({"extra": ex} if ex else {}), "status": "open", "uid": user["id"], "author": self.nm(user, fid), "created": me["t"],
                           "quote": q, "before": (d.get("before") or "")[-40:], "after": (d.get("after") or "")[:40], "messages": [{**me, "text": text}]}
                if source_anchor:
                    th[tid].update(source_anchor)
                counters["comments"] = 1
                return
            if act == "flush":
                return
            if act == "discuss":   # G7: the recorded discussion of a document (section "") or of one heading
                sec = " ".join((d.get("section") or "").split())[:120]
                if not text:
                    raise Api(400, "Write something first")
                warn = self.privacy_warn(text)
                if warn and not d.get("confirm"):
                    raise Api(409, "This looks like it holds a handle, a link to an account, or a word from the private list. The discussion is kept in the project's record and is never public before the reveal, but the rule for this paper's data is: no account names, no post text. Send it anyway?", warn=True)
                did = "d-" + (hashlib.sha1(sec.encode()).hexdigest()[:6] if sec else "doc")
                t = th.get(did)
                if not t:
                    t = th[did] = {"id": did, "kind": "discussion", "type": "discussion", "status": "open", "uid": user["id"], "author": self.nm(user, fid), "created": me["t"],
                                   "section": sec, "quote": "", "before": "", "after": "", "messages": []}
                t["messages"].append({**me, "text": text, **({"flagged": True} if warn else {})})
                change_of[0] = "discuss"; counters["replies"] = 1
                changed.append(t)
                d["tid"] = did
                return
            if act == "to_question":   # G7: the author turns one message of a discussion into a question of the margin
                if user["role"] != "author":
                    raise Api(403, "Only the author can turn a message into a question")
                src = th.get(tid)
                try:
                    i = int(d.get("index", -1)); m = src["messages"][i]
                except Exception:
                    raise Api(404, "No such message")
                if not src or src.get("kind") != "discussion" or m.get("question"):
                    raise Api(400, "Not possible for this message")
                nid = "c" + secrets.token_hex(3)
                th[nid] = {"id": nid, "kind": "comment", "type": "question", "status": "open", "uid": m["uid"], "author": m["who"], "created": me["t"], "quote": "", "before": "", "after": "",
                           "unplaced": True, "section": src.get("section", ""), "from_discussion": {"id": tid, "index": i}, "turned_by": self.nm(user, fid), "messages": [dict(m, question=None)]}
                th[nid]["messages"][0].pop("question", None)
                m["question"] = nid
                change_of[0] = "raise"; d["tid"] = nid
                return
            if act == "undo_decide":
                if user["role"] != "author":
                    raise Api(403, "Only the author can undo a decision")
                if any(th.get(i, {}).get("change") for i in d.get("tids") or []):
                    raise Api(409, "A decision on a proposed change is undone with its Undo button right after it. It can no longer be undone from here.")
                for i in d.get("tids") or []:
                    if i in th and th[i]["kind"] == "suggestion" and th[i]["status"] in ("accepted", "rejected"):
                        th[i]["status"] = "open"; th[i].pop("closed_by", None); th[i].pop("closed", None); th[i].pop("reason", None)
                for c in {th[i].get("change") for i in d.get("tids") or [] if i in th}:
                    if c: proposals.refresh(th, c)
                return
            t = th.get(tid)
            if not t:
                raise Api(404, "No such thread")
            if act in ("reply", "resolve", "decide"):
                changed.append(t)
            if act == "explain":
                if t.get("uid") != user["id"] or t["kind"] != "suggestion" or t.get("change"):
                    raise Api(403, "Only the person who suggested this can give a reason.")
                if t["status"] != "open":
                    raise Api(409, "This was already decided.")
                if not text or len(text) > 500:
                    raise Api(400, "Give a reason in 500 characters or less.")
                t["suggestion_reason"] = text
            elif act == "reply":
                if not text:
                    raise Api(400, "Empty reply")
                if t["status"] == "open" and t["kind"] in ("comment", "suggestion"):
                    me.update(mentions.address(self, user, fid, text))
                t["messages"].append({**me, "text": text})
                counters["replies"] = 1
            elif act == "resolve":
                if t["kind"] != "comment":
                    raise Api(400, "Suggestions are accepted or rejected")
                if user["role"] != "author" or features.identity(user).ai:
                    raise Api(403, "Only the author can resolve a comment")
                t["status"] = "resolved"; t["closed_by"] = self.nm(user, fid); t["closed"] = me["t"]
            elif act == "reopen":
                if t["status"] not in ("resolved",):
                    raise Api(400, "Nothing to reopen")
                if user["role"] == "reviewer":   # the starter may say once that the answer does not settle it
                    if t.get("uid") != user["id"] or t.get("reopened"):
                        raise Api(403, "Only the author can reopen this")
                    t["reopened"] = True
                t["status"] = "open"; t.pop("closed_by", None); t.pop("closed", None)
            elif act == "decide":
                if user["role"] != "author":
                    raise Api(403, "Only the author can accept or reject suggestions")
                st = d.get("status")
                if st not in ("accepted", "rejected") or t["kind"] != "suggestion":
                    raise Api(400, "Bad decision")
                if t.get("change"):
                    raise Api(409, "A proposed change is decided in the Changes list, so that exactly the submitted wording is used.")
                if t["status"] != "open":
                    raise Api(409, "This was already decided.")
                t["status"] = st; t["closed_by"] = self.nm(user, fid); t["closed"] = me["t"]
                change_of[0] = "accept" if st == "accepted" else "decline"
                if st == "accepted" and t.get("account_credit"):
                    cr["accepted"].append(t["uid"])
                if text:
                    t["reason"] = text[:300]
                if t.get("change"):
                    proposals.refresh(th, t["change"]); cr["names"], cr["ids"] = self.credit(th, [tid])
            elif act == "withdraw":
                if t.get("number") or th.get(t.get("change"), {}).get("number"):
                    raise Api(409, "Take this proposal back on its proposal page.")
                if t.get("kind") == "discussion":
                    raise Api(400, "A discussion message cannot be withdrawn")
                if t.get("uid") != user["id"]:
                    raise Api(403, "You can take back only what you wrote yourself")
                if t.get("status") not in ("open", "withdrawn"):
                    raise Api(409, "This has been decided already")
                if any(m.get("uid") != user["id"] for m in t.get("messages") or []):
                    raise Api(409, "Somebody has answered already. Write to the author if you want it removed.")
                for k in ("quote", "old", "new", "before", "after", "extra", "reason", "suggestion_reason"):
                    if k in t: t[k] = ""
                t["messages"] = []; t["status"] = "withdrawn"; t["withdrawn"] = me["t"]
                t.pop("closed", None); t.pop("closed_by", None)
                change_of[0] = "withdraw"
            elif act == "delete_message":
                i = int(d.get("index", -1))
                if i < 1 or i >= len(t["messages"]) or t["messages"][i]["uid"] != user["id"]:
                    raise Api(403, "You can delete your own replies only")
                t["messages"].pop(i)
            else:
                raise Api(400, "Unknown action")
        self.threads.update(fid, fn, self.nm(user, fid), f"{self.nm(user, fid)}: {act} {tid} in {fid}",
                            lambda: trailers(fid.partition("/")[2], change_of[0], d.get("tid") or tid or None) + self.credit_lines(cr))   # read after fn ran: it sets the kind of change and the id of a new thread
        tid = d.get("tid") or tid
        if label in self.latex:
            # The sidecar has its own commit. There is no inline mark to save.
            inbox.record(self, fid, changed)
            return {"threads": self.thread_list(fid, self.document(fid, p)), "commit": None}
        with self.lock:
            e = self.pending.setdefault((fid, user["id"]), {"first": time.time(), "name": self.nm(user, fid), "comments": 0, "replies": 0, "suggestions": 0})
            for k, n in counters.items(): e[k] += n
            e["last"] = time.time()
            if change_of[0] != "comment" or tid: e["change"], e["thread"] = change_of[0], tid or None
            if cr["accepted"]: e["accepted_uids"] = cr["accepted"]
            if cr["ids"]: e["suggested_by"], e["change_request"] = cr["names"], cr["ids"]
        commit = self.flush(fid, user["id"])
        inbox.record(self, fid, changed)
        return {"threads": self.thread_list(fid, self.document(fid, p)), "commit": commit}

    def credit(self, th, tids):
        """W4: the proposers and the change requests behind the ACCEPTED suggestions among tids"""
        names, ids = [], []
        for i in tids:
            t = th.get(i)
            if t and t.get("change") and t.get("status") == "accepted":
                if t["author"] not in names: names.append(t["author"])
                if t["change"] not in ids: ids.append(t["change"])
        return names, ids

    @staticmethod
    def credit_lines(cr):
        return [f"Suggested-by: {n}" for n in cr["names"]] + [f"Change-request: {c}" for c in cr["ids"]]

    def decide_many(self, fid, user, items, shown=None):
        require_decider(user, fid)
        cr = {"names": [], "ids": [], "accepted": []}
        label, root, p = self.resolve(fid, user)

        changed = []

        def fn(th):
            if shown is not None:
                current = review.mark_parts(self.document(fid, p))
                if (not isinstance(shown, dict) or not items or len(shown) != len(items)
                        or any(not current.get(tid) or shown.get(tid) != current[tid]
                               or th.get(tid, {}).get("status") != "open" for tid, _, _ in items)):
                    raise Api(409, "Check the latest changes and retry.")
            for tid, st, why in items:
                t = th.get(tid)
                if t and t.get("change"):
                    raise Api(409, "A proposed change is decided in the Changes list, so that exactly the submitted wording is used.")
                if t and t["kind"] == "suggestion" and st in ("accepted", "rejected") and t["status"] == "open":
                    t["status"] = st; t["closed_by"] = self.nm(user, fid); t["closed"] = review.now()
                    changed.append(t)
                    if st == "accepted" and t.get("account_credit"):
                        cr["accepted"].append(t["uid"])
                    if why:
                        t["reason"] = str(why).strip()[:300]
            for c in {th[i[0]].get("change") for i in items if i[0] in th}:
                if c: proposals.refresh(th, c)
            cr["names"], cr["ids"] = self.credit(th, [i[0] for i in items])
        chg = "accept" if any(i[1] == "accepted" for i in items) else "decline"
        # Same order as manuscript saves: document lock, then thread lock.
        with SAVE_LOCK:
            self.threads.update(fid, fn, self.nm(user, fid), f"{self.nm(user, fid)}: {len(items)} suggestion decisions in {fid}",
                                lambda: trailers(fid.partition("/")[2], chg, ",".join(i[0] for i in items) or None) + self.credit_lines(cr))
        with self.lock:
            e = self.pending.setdefault((fid, user["id"]), {"first": time.time(), "name": self.nm(user, fid), "comments": 0, "replies": 0, "suggestions": 0})
            e["decided"] = e.get("decided", 0) + len(items); e["last"] = time.time(); e["change"] = chg; e["thread"] = ",".join(i[0] for i in items) or None
            if cr["accepted"]: e.setdefault("accepted_uids", []).extend(cr["accepted"])
            if cr["ids"]: e["suggested_by"], e["change_request"] = cr["names"], cr["ids"]
        inbox.record(self, fid, changed)
        return {"threads": self.thread_list(fid, self.document(fid, p))}

    # ---- W1 to W4: propose a change (the practice room only; proposals.py) ----------------------------------------------------------
    def report_author(self, user):
        return bool(self.reports and user and not features.identity(user).ai
                    and features.identity(user).role(self.report_label) == "author"
                    and not user.get("guest") and not user.get("sandbox")
                    and self.can_open(user, self.report_label)
                    and not proposals.forbidden(self.projects.get(self.report_label), self.roots[self.report_label]))

    def space_for(self, user, paper=None):
        """The place where this person may propose a change, or None: a practice guest has the practice room; an invited reviewer has the open papers she can open.
        Never a guest on a paper, never the owner (who edits the paper itself), WLF requires a member account."""
        if not self.proposals:
            return None
        sp = self.proposals["spaces"]
        if fa_room.LABEL in sp and paper in (None, fa_room.SLUG):
            if (self.can_open(user, fa_room.LABEL)
                    and features.identity(user).role(fa_room.LABEL) == "reviewer"):
                return sp[fa_room.LABEL]
        if paper == fa_room.SLUG:
            return None
        if user.get("sandbox"):
            return sp.get(self.proposals["root"])
        if user.get("account"):
            choices = list(contributions.copy_spaces(self, user))
            if paper is not None:
                return next((s for _, s in choices if s["slug"] == paper), None)
            for label, s in choices:
                if features.identity(user).role(label) != "author":
                    return s
            return None
        if user.get("guest") or user.get("id") == "local" or user.get("role") != "reviewer":
            return None
        for l, s in sp.items():
            if l not in wlf.SECTIONS and s["kind"] == "paper" and paper in (None, s["slug"]) and not proposals.forbidden(l, s["main"], s["slug"], *s["docs"]) and self.can_open(user, l) and self.scoped_user(user.copy(), l)["role"] == "reviewer":
                return s
        return None

    def need_proposals(self, user, paper=None):
        sp = self.space_for(user, paper)
        if not sp:
            raise Api(404, "Not found")
        return sp

    def privacy_ready(self):
        """The check for handles and private words can only be trusted when its word list is there."""
        try:
            return bool(privacy_scan and privacy_scan.words())
        except Exception:
            return False

    def my_copy(self, user, label=None):
        self.reconcile()
        reg = proposals.load(self.review_dir)
        paper = reg.get(label, {}).get("slug")
        space = self.need_proposals(user, paper)
        l, c = proposals.mine(reg, user["id"], space["label"])
        if not c or (label and label != l) or not Path(c["dir"]).is_dir():
            raise Api(404, "You have no copy")
        if (c != self.copies.get(l) or not self.can_open(user, l)):
            raise Api(403, "Unavailable copy")
        return l, c

    def copy_info(self, user, paper=None):
        """what /api/me tells: whether this person may propose a change, and her copy (named by its folder label, which holds only her own made-up name)"""
        sp = self.space_for(user, paper)
        if not sp:
            return None
        l, c = proposals.mine(proposals.load(self.review_dir), user["id"], sp["label"])
        if c and (not self.can_open(user, l) or not Path(c["dir"]).is_dir()):
            l, c = None, None
        info = {"of": sp["label"], "kind": sp["kind"], "slug": sp["slug"], "doc": sp["doc"], "copy": l, "sent": bool(c and c.get("change"))}
        if user.get("account"):
            info["copy_only"] = not self.can_open(user, sp["label"])
        return info

    def copy_start(self, user, doc=None, paper=None, *, resume=False):
        sp = self.need_proposals(user, paper)
        if (user.get("account") or sp["kind"] == "plain") and doc is not None and doc != sp["doc"]:
            raise Api(404, "Unknown manuscript")
        self.reconcile()
        root = sp["label"]
        with SAVE_LOCK:
            released = contributions.member(user) and sp["kind"] == "paper"
            if released:
                # Don't refresh the mirror to reopen an existing private branch.
                existing, record = proposals.mine(self.copies, user["id"], root)
                if record:
                    if not self.can_open(user, existing):
                        raise Api(404, "Not found")
                    if not resume:
                        raise Api(409, contributions.COPY_LIMIT)
                    return {"copy": existing, "start": existing + "/" + sp["doc"], "created": False}
                # The working mirror may have unreleased ancestors.
                sp = dict(sp, path=sp["path"].parent / "released" / sp["slug"], base_version=sp["released_version"])
            else:
                self.flush(label=root)
            pen = self.nm(user, root) if sp["kind"] in ("paper", "plain") or user.get("account") else pseudonym.get(root, user["id"])
            try:
                if released:
                    volume = Path(self.proposals["dir"])
                    while not volume.exists() and volume != volume.parent:
                        volume = volume.parent
                    contributions.copy_budget(user, volume)
                if sp["kind"] in ("paper", "plain"):
                    proposals.mirror_sync(sp, released=released)
                label, c, created = proposals.create(self.review_dir, self.proposals, sp["path"] if sp["kind"] in ("paper", "plain") else self.roots[root], root, user["id"], pen, space=sp)
            except proposals.Refused as e:
                raise Api(e.code, e.msg)
            if released and (c.get("uid") != user["id"] or not proposals.paper_location(
                    self.proposals, self.proposals["spaces"][root], c, released=True)):
                raise Api(404, "Copy unavailable")
            if released and not created and not resume:
                raise Api(409, contributions.COPY_LIMIT)
            self.copies[label] = c
            self.roots[label] = Path(c["dir"]).resolve()
            self.top_cache.pop(label, None)
        dflt = c.get("doc") or sandbox.START
        doc = doc if doc and re.fullmatch(r"[\w.\- ]+\.md", doc) and not doc.startswith(".") and (self.roots[label] / doc).is_file() else dflt
        return {"copy": label, "start": f"{label}/{doc}", "created": created}

    def copy_discard(self, user, label):
        with SAVE_LOCK:
            l, c = self.my_copy(user, label)
            self.flush(label=l)
            if not proposals.discard(self.review_dir, l, expected=c):
                raise Api(500, "Your copy could not be deleted completely. Try again in a moment.")
            self.copies.pop(l, None)
            self.roots.pop(l, None)
            self.top_cache.pop(l, None)
            with self.lock:
                for k in [k for k in self.pending if k[0].partition("/")[0] == l]:
                    self.pending.pop(k, None)
        return {"ok": True, "start": f"{c['root']}/{c.get('doc') or sandbox.START}"}

    def update_space(self, user, c):
        sp = self.proposals["spaces"].get(c["root"])
        # Updating a member's released, private branch is part of open copies.
        # Keep the separate rollout for invited workspaces and plain texts.
        member_copy = (features.enabled(self.cfg, "open_copies") and contributions.member(user)
                       and c.get("uid") == user["id"] and c.get("base_version")
                       and sp and c["root"] in dict(contributions.copy_spaces(self, user))
                       and proposals.paper_location(self.proposals, sp, c, released=True))
        if (not (member_copy or features.enabled(self.cfg, "copy_updates")) or features.identity(user).ai
                or not sp or not sp.get("released_version") or sp.get("wlf_text")
                or sp["kind"] not in ("paper", "plain") or c.get("kind") != sp["kind"]
                or sp["doc"] != c["doc"] or sp["slug"] != c["slug"]
                or proposals.forbidden(c["root"], c["doc"], c["slug"], c["dir"], c["root_path"],
                                       sp["main"], self.projects.get(c["root"]))):
            return None
        # A member's release mirror and the invited workspace have separate histories.
        mirror = Path(c["root_path"])
        if mirror not in (sp["path"], sp["path"].parent / "released" / sp["slug"]):
            return None
        return dict(sp, path=mirror)

    def use_wording(self, user, fid, change, row, wording):
        """One private save. Resolve the submitted edit again, never by display number."""
        stale = Api(409, "The copy changed. Check this paragraph in your copy.")
        with SAVE_LOCK, proposals.locked(self.review_dir):
            label, c = self.my_copy(user, change["copy"])
            paper, _, doc = fid.partition("/")
            if (label != change["copy"] or label in self.review_papers or c["kind"] != "paper"
                    or c["uid"] != user["id"] or user["id"] != change["uid"]
                    or c["root"] != paper or c["doc"] != doc or not change.get("branch")
                    or c["branch"] != change["branch"] or c["base"] != change["base"]):
                raise stale
            target = label + "/" + doc
            self.scoped_user(user, label)
            _, root, path = self.resolve(target, user)
            if root != Path(c["dir"]).resolve() or path != root / doc or path == self.roots[paper] / doc:
                raise stale
            if not self.privacy_ready() or self.privacy_warn(wording):
                raise Api(422, "Check the suggested wording for private details.")
            current = self.document(target, path)
            try:
                base = review.strip(copy_update.read_revision(c, c["base"])).replace("\r\n", "\n")
                submitted = copy_update.read_revision(c, change["head"])
                pinned, original, _, _ = copy_update.split(submitted)
                copy_update.check(current)
                copy_update.check(wording)
            except (proposals.Refused, ValueError):
                raise stale from None
            # Keep unrelated edits, but refuse moved, marked or rewritten targets.
            proposed = review.strip(pinned, accept=True)
            units = proposals.units(base, proposed, self.plain, doc)
            # Split at the same boundaries as proposals.blocks, retaining raw CRLF
            # separators and the final newline for a byte-for-byte splice.
            body = current.removesuffix("\n").removesuffix("\r")
            pieces = re.split(r"(\r?\n[ \t]*\r?\n\s*)", body)
            blocks = pieces[::2]
            unit = next((u for u in units if u["key"] == row["key"]), None)
            if (not unit or unit["cj"] is None or unit["after"] != row["new_plain"]
                    or len(original) != len(blocks) or unit["cj"] >= len(original)
                    or len(proposals.blocks(proposed)[0]) != len(original)):
                raise stale
            i = unit["cj"]
            if (blocks[i].replace("\r\n", "\n") != original[i] or review.RE.search(original[i])
                    or self.plain(original[i]) != unit["after"]
                    or proposals.links_of(original[i]) != proposals.links_of(wording)
                    or proposals.norm(original[i]) == proposals.norm(wording)):
                raise stale
            pieces[i * 2] = wording
            text = "".join(pieces) + current[len(body):]
            self.save(target, text, hashlib.sha1(current.encode()).hexdigest(), None, user)
            self.flush(target)

    def copy_update(self, user, data):
        label = data.get("label")
        if (not isinstance(label, str) or not label or not (
                features.enabled(self.cfg, "copy_updates") or
                features.enabled(self.cfg, "open_copies") and contributions.member(user))):
            raise Api(404, "Not found")
        if features.identity(user).ai:
            raise Api(403, "Human decision required")
        with SAVE_LOCK, proposals.locked(self.review_dir):
            _, c = self.my_copy(user, label)
            sp = self.update_space(user, c)
            if not sp:
                raise Api(404, "Not found")
            fid = label + "/" + c["doc"]
            _, root, path = self.resolve(fid, user)
            if root != Path(c["dir"]).resolve() or path != root / c["doc"]:
                raise Api(404, "Not found")
            self.flush(fid)
            try:
                return self._update_copy(user, data, sp, c, fid, self.document(fid, path))
            except proposals.Refused as exc:
                raise Api(exc.code, "The released manuscript or copy is unavailable.") from None
            except copy_update.Unmatched:
                raise Api(409, "A paragraph could not be matched.", unmatched=True)
            except ValueError:
                raise Api(400, "Check the paragraph choices.", invalid=True)

    def _update_copy(self, user, data, sp, c, fid, mine):
        action, label = data.get("action"), data["label"]
        stale = Api(409, "The paper or copy changed. Check again.", stale=True)
        if action == "undo":
            undo = c.get("update_undo")
            if (not undo or undo["save"] != data.get("save") or
                    undo["save"] != copy_update.saved_revision(c, mine)):
                raise stale
            new = copy_update.read_revision(c, undo["before"])
            copy_update.check(new)
            changes = dict(base=undo["base"], base_version=undo["version"], update_undo=None)
        elif action in ("preview", "finish"):
            version = sp["released_version"]
            base = copy_update.read_revision(c, c["base"])
            paper = proposals.released_text(sp)
            if (c.get("base_version") or 0) >= version or (not c.get("base_version") and base == paper):
                raise stale
            key = copy_update.fingerprint(c, version, mine, paper)
            if action == "finish" and key != data.get("fingerprint"):
                raise stale
            plan = copy_update.Plan(base, mine, paper)
            if action == "preview":
                return dict(plan.report, fingerprint=key, version=version)
            new = plan.finish(data.get("choices"), self.merge3)
            before = copy_update.saved_revision(c, mine)
            latest = proposals.mirror_sync(sp, released=True)
            if copy_update.read_revision(c, latest) != paper:
                raise stale
            changes = dict(base=latest, base_version=version,
                           update_undo=dict(before=before, base=c["base"], version=c.get("base_version")))
        else:
            raise Api(400, "Unknown action")

        # Save through the ordinary private writer. Undo appends a save and restores
        # the previous comparison base, leaving every submitted head intact.
        previous = hashlib.sha1(mine.encode()).hexdigest()
        saved = self.save(fid, new, previous, None, user)
        try:
            # Even "Keep mine" on the only change advances the comparison
            # base. Give that update its own save and a distinct undo target.
            if saved.get("unchanged"):
                self.pending[fid, user["id"]] = dict(first=time.time(), last=time.time(),
                    name=self.nm(user, fid), comments=0, replies=0, suggestions=0)
            commit = self.flush(fid, named="Undo copy update" if action == "undo" else "Update my copy")
            if not commit:
                raise Api(503, "Could not save the copy.")
            head = copy_update.saved_revision(c, new)
            if changes["update_undo"]:
                changes["update_undo"]["save"] = head
            record = proposals.update_entry(self.review_dir, label, **changes)
            if not record:
                raise stale
            self.copies[label] = record
        except Exception:
            self.save(fid, mine, saved["version"], None, user)
            self.flush(fid)
            raise
        return dict(text=new, version=saved["version"], threads=self.thread_list(fid, new),
                    equal=action == "finish" and new == paper)

    def _copy_units(self, c, head=None):
        """the changed paragraphs of a copy (its working folder, or the pinned head) against its base, in paper words: (units, per-file data)"""
        wdir = Path(c["dir"])
        files, out, n0 = [], [], 0
        names = sorted(set(proposals.md_changed(wdir, c["base"], "HEAD")) | {f for f in proposals._git(wdir, "ls-files", "-m", "*.md", "references.bib").stdout.splitlines()})
        for rel in names:
            if (not proposals.canonical(wdir / rel) or wdir not in (wdir / rel).parents
                    or any(part.startswith(".") for part in Path(rel).parts)
                    or (c.get("kind") == "paper" and rel != c.get("doc"))):
                raise Api(404, "Unknown file")
            if c.get("kind") == "plain" and (rel != fa_room.DOC or not fa_room.canonical(wdir)):
                raise Api(404, "Unknown file")
            base_clean = review.strip(proposals.show(wdir, c["base"], rel))
            # A paper copy starts clean. Preview and submit the proposed side of its
            # CriticMarkup, never applying those marks to the paper itself.
            proposed = c.get("kind") in ("paper", "plain")
            if head:
                head_clean = review.strip(proposals.show(wdir, head, rel), accept=proposed)
            else:
                p = wdir / rel
                head_clean = review.strip(p.read_text("utf-8"), accept=proposed) if p.is_file() else ""
            us = proposals.units(base_clean, head_clean, self.plain, rel)
            for u in us: u["file"] = rel; u["n"] += n0
            files.append((rel, base_clean, head_clean, n0)); out += us; n0 += len(us)
        return out, files

    def _sent_by_key(self, c):
        """{key: (suggestion id, thread)} of the latest suggestion of each changed paragraph of this copy's request, and the request"""
        if not c.get("change"):
            return {}, None
        th = self.threads.load(c["root"] + "/" + (c.get("doc") or sandbox.START))
        t = th.get(c["change"])
        out = {}
        for sid in (t or {}).get("suggestions", []):
            s = th.get(sid)
            if s and s.get("key") and s["status"] != "withdrawn":
                out[s["key"]] = (sid, s)
        return out, t

    @staticmethod
    def _declined_keys(threads, uid, branch):
        # A copy can outlive several numbered proposals. Match the exact edit,
        # never its display number, which shifts as other paragraphs change.
        return {row["key"]: row.get("reason", "")
                for change in threads.values()
                if change["kind"] == "change" and change.get("number")
                and change.get("uid") == uid and change.get("branch") == branch
                for row in proposals.parts(threads, change)
                if row["status"] == "rejected" and row.get("key")}

    def copy_status(self, user, label, *, flush=True):
        """for the form and the banner of a copy: the changed paragraphs (paper words, with a stable key) and, once sent, what became of each and of each claim"""
        l, c = self.my_copy(user, label)
        if flush:
            self.flush(label=l)
        us, files = self._copy_units(c)
        sent, t = self._sent_by_key(c)
        changes = []
        for u in us:
            s = sent.get(u["key"])
            state = "new" if not s else {"open": "waiting", "accepted": "accepted", "rejected": "declined", "partial": "partial"}.get(s[1]["status"], "new")
            changes.append({**{k: u[k] for k in ("n", "key", "kind", "before", "after", "links_before", "links_after")}, "state": state, "reason": s[1].get("reason", "") if s else ""})
        res = {"changes": changes, "fingerprint": proposals.fingerprint(c["base"], [u["key"] for u in us]), "sent": bool(c.get("change")), "affects": list(proposals.AFFECTS),
               "outstanding": [x["key"] for x in changes if x["state"] in ("new", "declined")]}
        if link := git_sync.binding(self, user, c):
            res["gitSync"] = link[2]
        if sp := self.update_space(user, c):
            try:
                undo = c.get("update_undo")
                behind = (c.get("base_version") or 0) < sp["released_version"]
                if behind or undo:
                    fid = l + "/" + c["doc"]
                    _, _, path = self.resolve(fid, user)
                    if behind:
                        base = copy_update.read_revision(c, c["base"])
                        paper = proposals.released_text(sp)
                    mine = self.document(fid, path)
                    if undo and undo["save"] == copy_update.saved_revision(c, mine):
                        res["undoUpdate"] = undo["save"]
                    if behind and (base != paper or c.get("base_version")):
                        report = copy_update.Plan(base, mine, paper).report
                        res["update"] = dict(changed=len(report["paper"]) + len(report["both"]), both=len(report["both"]))
            except copy_update.Unmatched:
                res["update"] = dict(unmatched=True)
            except (proposals.Refused, ValueError):
                pass  # The existing status and send form remain available.
        if t:
            th = self.threads.load(c["root"] + "/" + (c.get("doc") or sandbox.START))
            res["request"] = self.request_status(th, t)
            if t.get("number") and features.enabled(self.cfg, "proposal_pages"):
                res["request"].update(number=t["number"], slug=c["slug"], title=t.get("title"),
                                      status=t["status"])
        if contributions.member(user) and c.get("kind") == "paper":
            with accounts.connect() as db:
                row = db.execute("""SELECT coalesce(parent,ticket) FROM intake WHERE uid=? AND project=? AND kind='proposal'
                    AND state!='removed' AND json_extract(payload,'$.branch')=? ORDER BY rowid DESC LIMIT 1""",
                    (user["id"], c["root"], c["branch"])).fetchone()
            if row:
                request = self.proposal_status(user, row[0])
                states = {p["key"]: p for p in request["paragraphs"]}
                for ch in changes:
                    if ch["key"] in states:
                        item = states[ch["key"]]
                        ch.update(state="waiting" if item["state"] == "open" else item["state"], reason=item["reason"])
                res.update(request=request, sent=True,
                           outstanding=[x["key"] for x in changes if x["state"] in ("new","declined","returned")])
        if c.get("kind") == "paper" and features.enabled(self.cfg, "proposal_pages"):
            threads = self.threads.load(c["root"] + "/" + c["doc"])
            declined = self._declined_keys(threads, user["id"], c["branch"])
            for ch in changes:
                if ch["key"] in declined and ch["state"] in ("new", "declined"):
                    ch.update(state="declined", omitted=True, reason=declined[ch["key"]])
            res["outstanding"] = [ch["key"] for ch in changes if not ch.get("omitted")
                                  and ch["state"] in ("new", "declined", "returned")]
        return res

    @staticmethod
    def request_status(threads, change):
        """The submitted words and decisions, independent of later edits to the copy."""
        states = {"accepted": "accepted", "rejected": "declined", "partial": "partial", "returned": "returned"}
        request = change["submissions"][-1]["returned"] if change.get("status") == "returned" else {}
        paragraphs = []
        for sid in change.get("suggestions", []):
            row = threads.get(sid)
            if not row or row["status"] == "withdrawn":
                continue
            paragraphs.append({"n": row.get("para"), "key": row.get("key"),
                               **({"sentences": row["sentences"]} if row.get("sentences") else {}),
                               "before": row.get("old_plain", ""), "after": row.get("new_plain", ""),
                               "state": states.get(row["status"], "open"), "reason": request.get("reason", row.get("reason", ""))})
        return {"id": change["id"], "summary": change["summary"], "reason": request.get("reason", ""), "sent": change.get("sent", 1),
                "claims": [{"statement": x["statement"], "evidence": x["evidence"], "state": proposals.claim_state(x, change)}
                           for x in change["claims"]], "paragraphs": paragraphs}

    def proposal_status(self, user, cid, lang="en", paper=None, *, include_checks=True):
        """A sender may revisit a proposal after discarding the working copy."""
        if contributions.member(user):
            with accounts.connect() as db:
                row = db.execute("""SELECT project,state,reason,payload,coalesce(parent,ticket) FROM intake
                    WHERE (ticket=? OR parent=?) AND uid=? AND kind='proposal' ORDER BY rowid DESC LIMIT 1""",
                    (cid, cid, user["id"])).fetchone()
            if row:
                label, state, reason, raw, cid = row
                if state == "removed":
                    raise Api(404, "Not found")
                space = dict(contributions.copy_spaces(self, user)).get(label)
                data = json.loads(raw)
                if not space or (space["slug"], space["doc"]) != (data["slug"], data["doc"]):
                    raise Api(404, "Not found")
                checks = proposal_checks.intake(self, label, data, lang) if include_checks else []
                extra = {"checks": checks} if checks else {}
                if state != "accepted":
                    rows = [dict(p, state="open" if state == "held" else "declined", reason=reason or "")
                            for p in data["paragraphs"]]
                    return dict(id=cid, summary=data["form"]["summary"], paragraphs=rows,
                                claims=data["form"]["claims"], sent=1, held=state=="held", **extra)
                threads = self.threads.load(label + "/" + space["doc"])
                if threads.get(cid, {}).get("uid") == user["id"]:
                    change = threads[cid]
                    credit = proposal_page.private_credit(threads, change, user, account_ui.translator(lang == "fa"))
                    if credit:
                        extra["credit"] = credit
                    if change.get("number") and features.enabled(self.cfg, "proposal_pages"):
                        extra.update(number=change["number"], slug=space["slug"], title=change.get("title"),
                                     status=change["status"], outcome=proposals.outcome(threads, change)[0])
                    if change.get("kind") == "change":
                        extra["status"] = change["status"]
                        if change["status"] == "returned":
                            extra["return_reason"] = change["submissions"][-1]["returned"]["reason"]
                    return self.request_status(threads, change) | extra
                raise Api(404, "Not found")
        space = self.need_proposals(user, paper)
        if space["kind"] in ("paper", "plain"):
            threads = self.threads.load(space["label"] + "/" + space["doc"])
            change = threads.get(cid)
            if change and change.get("kind") == "change" and change.get("uid") == user["id"]:
                result = self.request_status(threads, change)
                if (features.enabled(self.cfg, "proposal_checks") and space["label"] in self.review_papers
                        and change.get("status") != "withdrawn"):
                    fid = space["label"] + "/" + space["doc"]
                    checks = proposal_checks.submitted(self, fid, change, proposals.parts(threads, change))
                    result["checks"] = proposal_checks.lines(checks, lang, space.get("released_version"))
                return result
        raise Api(404, "Not found")

    def send_change(self, user, d):
        """W2: the form. One thread of type `change` in the thread files of the practice document, pinning the base and the head commit of the copy;
        W3: each changed paragraph (as of that head) becomes a suggestion in the practice text under this request's id. Sending again adds a submission:
        the earlier ones, their paragraphs, claims and decisions stay as they were."""
        with SAVE_LOCK:
            label, c = self.my_copy(user, d.get("copy"))
            preflight = d.get("action") == "check"
            checking = c.get("kind") == "paper" and features.enabled(self.cfg, "proposal_checks")
            if preflight and not checking:
                raise Api(404, "Not found")
            if not preflight and not self.privacy_ready():
                raise Api(503, "Privacy check unavailable. Please try again later.")
            root = c["root"]
            wdir = Path(c["dir"])
            self.flush(label=label)
            us, files = self._copy_units(c)   # (the copy cannot change while the lock is held: its saves take it too)
            if not us:
                raise Api(400, "Nothing is different in your copy yet.")
            if len(files) != 1:
                raise Api(400, "Send a separate proposal for each document.")
            keys = [u["key"] for u in us]
            if d.get("fingerprint") != proposals.fingerprint(c["base"], keys):
                raise Api(409, "Your copy changed. Check which paragraphs each claim belongs to.", changed=True)
            rel = files[0][0]
            fid = f"{root}/{rel}"
            moderated = contributions.member(user) and c.get("kind") == "paper"
            if checking:
                paper = self.review_papers.get(root)
                if (not paper or c["uid"] != user["id"] or features.identity(user).ai
                        or auth.expired(user) or user.get("revoked") or user.get("disabled")
                        or root in self.private | self.blind or paper.get("wlf_text")
                        or (paper["doc"], paper["slug"]) != (rel, c["slug"])
                        or proposals.forbidden(fid, c["slug"], self.projects.get(root), self.roots[root] / rel)):
                    raise Api(403, "Unavailable")
            if moderated:
                if rel != c["doc"]:
                    raise Api(403, "Unknown manuscript")
                p = self.roots[root] / rel
                # Intake owns the link for account copies. Never accept a thread id from the client.
                with accounts.connect() as db:
                    admitted = db.execute("""SELECT ticket FROM intake WHERE uid=? AND project=?
                        AND kind='proposal' AND state='accepted' AND parent IS NULL
                        AND json_extract(payload,'$.branch')=? ORDER BY rowid DESC LIMIT 1""",
                        (user["id"], root, c["branch"])).fetchone()
                th0 = self.threads.load(fid) if admitted else {}
                prev = th0.get(admitted[0]) if admitted else None
                if prev and (prev.get("uid") != user["id"] or prev.get("branch") != c["branch"]):
                    raise Api(409, "Check your copy and try again.")
                if prev and (not prev.get("number") or prev["status"] in ("withdrawn", "decided")):
                    prev = None
            else:
                _, _, p = self.resolve(fid, user)
                th0 = self.threads.load(fid)
                prev = th0.get(c.get("change") or "")
            pages = root in self.review_papers and features.enabled(self.cfg, "proposal_pages")
            if pages:
                paper = self.review_papers[root]
                if (features.identity(user).ai or rel != paper["doc"] or c["slug"] != paper["slug"]
                        or proposals.forbidden(fid, c["slug"], self.projects.get(root), p)):
                    raise Api(403, "Unavailable")
                if any(x["kind"] == "change" and x.get("uid") == user["id"] and
                       x["status"] in ("held", "open", "returned") and x != prev for x in th0.values()):
                    raise Api(409, "You already have a proposal waiting on this paper.")
            if prev and prev.get("number"):
                if prev["status"] == "held":
                    raise Api(409, decisions_ui.SPEC["status"]["held"])
                if prev["status"] == "returned" and not features.enabled(self.cfg, "proposal_rounds"):
                    raise Api(409, decisions_ui.SPEC["status"]["returned"])
            new_number = prev and prev.get("number") and prev["status"] in ("withdrawn", "decided")
            fixes = None if new_number else (prev or {}).get("fixes")
            if "fixes" in d:
                if moderated:
                    raise Api(403, "Unavailable")
                paper_tasks.lookup(self, user, fid, d["fixes"], Api)
                if fixes and fixes != d["fixes"]:
                    raise Api(409, "This proposal is already linked to another item.")
                fixes = d["fixes"]
            prev_sugg = {i: th0[i] for i in (prev or {}).get("suggestions", []) if i in th0}
            kept = {s["key"]: i for i, s in prev_sugg.items() if s["status"] == "open" and s.get("key") in keys}   # still waiting, unchanged: stays as it is
            done = {s["key"] for s in prev_sugg.values() if s["status"] in ("accepted", "partial") and s.get("key")}
            omitted = set()
            if pages and c.get("kind") == "paper":
                omitted = self._declined_keys(th0, user["id"], c["branch"]).keys() & set(keys)
                omitted.difference_update(s["key"] for s in prev_sugg.values() if s["status"] == "returned")
                done.update(omitted)
            outstanding = [u["key"] for u in us if u["key"] not in kept and u["key"] not in done]
            if not outstanding and omitted:
                raise Api(400, "Only previously declined edits remain. Revise them before sending.")
            if not outstanding:
                raise Api(400, "No new changes to send.")
            reply = ""
            if prev and prev.get("number") and prev["status"] == "returned":
                raw = d.get("reply", "")
                if not isinstance(raw, str) or len(raw) > 300:
                    raise Api(400, "Keep your reply within 300 characters.")
                reply = proposals.one_line(raw, 300)
                if reply and self.privacy_warn(reply):
                    raise Api(422, "Remove private details from your reply.")
                returned = {s["key"] for s in prev_sugg.values() if s["status"] == "returned"}
                if (reply or set(outstanding) == returned) and not any(c.isalnum() for c in reply):
                    raise Api(400, EMPTY_ROUND)
            reasons = d.get("paragraph_reasons", {})
            if not isinstance(reasons, dict) or any(not isinstance(v, str) or len(v) > 300 for v in reasons.values()):
                raise Api(400, "Keep each paragraph explanation within 300 characters.")
            if reasons:
                if not pages or c.get("kind") != "paper":
                    raise Api(403, "Unavailable")
                if not reasons.keys() <= set(outstanding):
                    raise Api(409, "Check which paragraphs your explanations belong to.", changed=True)
                reasons = {k: proposals.one_line(v, 300) for k, v in reasons.items() if v.strip()}
                d = dict(d, paragraph_reasons=reasons)
            if checking:
                try:
                    results = proposal_checks.evaluate(self, fid, files[0][2], d, c.get("base_version"))
                except (TypeError, AttributeError, ValueError):
                    raise Api(400, "Check the form.") from None
                if preflight:
                    return {"checks": proposal_checks.lines(results, d.get("lang"), paper.get("released_version"))}
                if not results["privacy"]:
                    raise Api(422, "Remove private details before sending.")
            try:
                form = proposals.check_form(d, outstanding, self.privacy_warn)
                if c.get("kind") == "plain":
                    if self.privacy_warn(files[0][2]):
                        raise Api(422, "Remove private details before sending.")
                    if d.get("checked_source") is not True:
                        raise Api(400, "Check the answer against the original.")
                    needs_source = not form["wording_only"] or any(u["kind"] == "add" for u in us)
                    if needs_source and not any(item["evidence"] == "source" for item in form["claims"]):
                        raise Api(400, "Include at least one source.")
            except proposals.Refused as e:
                raise Api(e.code, e.msg, source_index=e.source_index)
            if reasons:
                if not checking and any(self.privacy_warn(v) for v in reasons.values()):
                    raise Api(422, "Remove private details from the paragraph explanations.")
                form["paragraph_reasons"] = reasons
            if reply:
                form["reply"] = reply
            if fixes:
                form["fixes"] = fixes
            if new_number:
                prev = None
                prev_sugg = {}
            cid = prev["id"] if prev else "x" + secrets.token_hex(3)
            numbered = pages or (prev or {}).get("number")
            if numbered:
                first = next(u for u in us if u["key"] in outstanding)
                title = proposals.one_line(d.get("title") or "", 140) or (prev or {}).get("title")
                title = title or proposals.one_line(first["after"] or first["before"], 140) or form["summary"]
                if self.privacy_warn(title):
                    raise Api(422, "Remove private details from the title.")
                form["title"] = title
            # Member intake pins the already flushed save. Failed attempts must
            # not append empty commits or unreviewed metadata to copy history.
            if not moderated:
                pen = self.nm(user, root) if c.get("kind") in ("paper", "plain") else c["pen"]
                ai_line = ("AI-help: yes" + (f" ({form['ai_model']})" if form["ai_model"] else "")) if form["ai"] else None
                msg = f"Sent for review: {form['summary']}\n\n" + "\n".join(trailers("copy", "request") + [f"Change-request: {cid}"] + ([ai_line] if ai_line else []))
                ident = {"GIT_AUTHOR_NAME": pen, "GIT_AUTHOR_EMAIL": f"{slugify(pen)}@editor.osos.local", **COMMITTER}
                git(wdir, "add", "-A")
                git(wdir, "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", msg, env=ident)
            head = git(wdir, "rev-parse", "HEAD").stdout.strip()   # pinned: everything below is made from this commit, never from the working folder
            preview = files
            us2, files = self._copy_units(c, head)
            if [u["key"] for u in us2] != keys or ((moderated or checking) and preview != files):
                raise Api(409, "Your copy changed. Check which paragraphs each claim belongs to.", changed=True)
            rel, base_clean, head_clean, n0 = files[0]
            if moderated:
                if proposal_checks.manuscript_warning(self, fid, head_clean):
                    raise Api(422, "Remove private details before sending.")
                payload = dict(title=title if numbered else None, form=form, slug=c["slug"], doc=rel, base=c["base"], head=head,
                               base_version=c.get("base_version"),
                               branch=c["branch"], copy=label, omitted=sorted(omitted), before=base_clean, after=head_clean,
                               paragraphs=[{k: u[k] for k in ("key","n","before","after")} for u in us2 if u["key"] not in omitted])
                with accounts.connect(write=True) as db:
                    ticket, held = contributions.admit(db, user, root, "proposal", payload, Api,
                                                       parent=prev["id"] if prev else None)
                    if held:
                        return dict(ok=True, id=ticket, held=True, paragraphs=len(payload["paragraphs"]), sent=1)
                    result = self.admit_proposal(user, root, ticket, payload, prev, prev_sugg, kept, done)
                    return dict(result, held=False)
            result = self._share_proposal(user, fid, label, c, form, cid, head, files[0],
                                          prev, prev_sugg, kept, done, fixes, title if numbered else None)
            if proposals.update_entry(self.review_dir, label, change=cid, head=head) is None:
                raise Api(404, "You have no copy")
            self.copies[label] = proposals.load(self.review_dir)[label]
        self.flush(fid)
        return result

    def withdraw_proposals(self, actor, fid, uid, tickets):
        """Caller holds SAVE_LOCK. Remove only open marks, never reverse landed words."""
        label = fid.partition("/")[0]
        moderator = self.scoped_user(auth.PersonSession(actor), label)
        require_decider(moderator, fid)
        _, _, path = self.resolve(fid, moderator)
        threads = self.threads.load(fid)
        ids = {tid for tid, t in threads.items() if t.get("uid") == uid and
               t.get("change") in tickets and t["kind"] == "suggestion" and t["status"] == "open"}
        if not ids:
            return
        current = self.document(fid, path)
        updated = proposals.unmark(current, ids)
        if marks.clean(current) != marks.clean(updated) or ids.intersection(review.mark_ids(updated)):
            raise Api(409, "Review marks changed. Check the paper.")

        def withdraw(rows):
            for tid in ids:
                rows[tid] = dict(id=tid, kind="suggestion", status="withdrawn", uid=uid,
                                 change=threads[tid]["change"], created=threads[tid]["created"], messages=[])
            for ticket in tickets.intersection(rows):
                proposals.refresh(rows, ticket)
                if all(rows[s]["status"] == "withdrawn" for s in rows[ticket]["suggestions"]):
                    rows[ticket].pop("check_input", None)
                    rows[ticket].update(status="withdrawn", summary="", claims=[], submissions=[], messages=[])

        if updated != current:
            self.write_document(fid, path, current, updated)
        try:
            self.threads.update(fid, withdraw, moderator["name"], "Withdraw member proposals")
        except Exception:
            if updated != current:
                self.write_document(fid, path, updated, current)
            raise
        for key in list(self.undo):
            if self.undo[key]["fid"] == fid:
                self.undo.pop(key)

    def admit_proposal(self, contributor, root, ticket, payload, prev=None, previous=None, kept=None, done=None):
        """Moderator allows one immutable submission into ordinary paragraph review."""
        sp = dict(contributions.papers(self, contributor)).get(root)
        if not sp or (sp["slug"], sp["doc"]) != (payload["slug"], payload["doc"]):
            raise Api(409, "Paper unavailable")
        fid = root + "/" + sp["doc"]
        checks = proposal_checks.intake(self, root, payload, "en")
        if (not self.privacy_ready() or proposal_checks.manuscript_warning(self, fid, payload["after"])
                or any(self.privacy_warn(v) for v in payload["form"].get("paragraph_reasons", {}).values())
                or any(not line["passed"] for line in checks if line["check"] == "privacy")):
            raise Api(422, "Privacy review unavailable")
        existing = self.threads.load(fid).get(ticket)
        if existing and existing.get("uid") == contributor["id"] and existing.get("head") == payload["head"]:
            return  # retry after a completed private write
        # A local reviewer can only add suggestion marks to this one paper.
        # No grant, session or client-supplied role is created.
        writer = _Admission(contributor, role="reviewer", roles={root: "reviewer"}, roots=[root])
        snapshot = (sp["doc"], payload["before"], payload["after"], 0)
        result = self._share_proposal(writer, fid, payload["copy"], payload, payload["form"],
                                      prev["id"] if prev else ticket, payload["head"], snapshot,
                                      prev, previous or {}, kept or {}, done or set(payload.get("omitted", [])), title=payload.get("title"))
        self.flush(fid)
        return result

    def _share_proposal(self, user, fid, label, c, form, cid, head, snapshot, prev, prev_sugg, kept, done, fixes=None, title=None):
        rel, base_clean, head_clean, n0 = snapshot
        ai_line = ("AI-help: yes" + (f" ({form['ai_model']})" if form["ai_model"] else "")) if form["ai"] else None
        _, _, p = self.resolve(fid, user)
        pages = fid.partition("/")[0] in self.review_papers and features.enabled(self.cfg, "proposal_pages")
        numbered = pages or (prev or {}).get("number")
        title = form.get("title") or form["summary"]
        old_open = [i for i, s in prev_sugg.items() if s["status"] == "open" and i not in kept.values()]
        current = self.document(fid, p)
        cur_t = proposals.unmark(current, set(old_open))   # an earlier open paragraph that was changed again is taken back and replaced
        new_text, items = proposals.plan(base_clean, head_clean, cur_t, self.plain, rel=rel, skip=set(kept) | done)
        if not items and not kept:
            raise Api(400, "The paper already has these words, so there is nothing to decide.")
        # Planning can also drop edits already present in the paper.
        if numbered and prev and not form.get("reply"):
            prior = {s["key"] for s in proposals.parts(prev_sugg, prev)}
            if prior == set(kept) | {item["key"] for item in items}:
                raise Api(400, EMPTY_ROUND if prev["status"] == "returned" else "No new changes to send.")
        ver = hashlib.sha1(current.encode()).hexdigest()
        if new_text != current:
            self.save(fid, new_text, ver, None, user)
        linked = (paper_work.comment_links(self, user, fid, cur_t)
                  if pages and features.enabled(self.cfg, "proposal_links") else {})
        for it in items: it["n"] += n0
        id_of = {it["key"]: it["id"] for it in items}
        now = review.now()
        name = self.nm(user, fid)

        def fn(th):
            for it in items:
                t = th.get(it["id"])
                if not t and it["unplaced"]:   # no mark can hold it: it exists as an item that can only be kept as it is, or declined
                    t = th[it["id"]] = {"id": it["id"], "kind": "suggestion", "status": "open", "uid": user["id"], "author": name, "created": now, "quote": it["old"],
                                        "old": it["old"], "new": "", "before": "", "after": "", "messages": []}
                if not t:
                    continue
                if user.get("account"):
                    t["account_credit"] = True
                if numbered and (why := form.get("paragraph_reasons", {}).get(it["key"])):
                    t["proposer_reason"] = why
                t.update({"change": cid, "para": it["n"], "key": it["key"], "old_plain": it["old"], "new_plain": it["new"], "proposer": name, "conflict": bool(it["conflict"]),
                          "solo": bool(it["solo"]), "unplaced": bool(it["unplaced"]), "beside": bool(it.get("beside")), "mark": it["mark"], "ai": form["ai"], "ai_model": form["ai_model"],
                          "links_before": it["links_before"], "links_after": it["links_after"], "sent_n": ((prev or {}).get("sent") or 0) + 1})
                if ids := linked.get(it.get("theirs") or it["old"]):
                    t["editor_threads"] = ids
                if it["conflict"]:
                    t["theirs"], t["mine"] = it["theirs"], it["mine"]
            if numbered:
                for i, row in prev_sugg.items():
                    if i in th and (i in old_open or row["status"] == "returned"):
                        th[i]["status"] = "withdrawn"
            keep_ids = [i for i in (prev or {}).get("suggestions", []) if i in th]
            new_claims = [dict(x, supports=[id_of[k] for k in x["paragraphs"] if k in id_of], unmapped=len([k for k in x["paragraphs"] if k not in id_of])) for x in form["claims"]]
            sub = {"n": ((prev or {}).get("sent") or 0) + 1, "at": now, "head": head, "summary": form["summary"], "ai": form["ai"], "ai_model": form["ai_model"], "affects": form["affects"],
                   "wording_only": form["wording_only"], "claims": [x["statement"] for x in form["claims"]], "suggestions": [it["id"] for it in items]}
            # First look passes the pinned intake payload here. A later update
            # of the live copy must never change the base of an earlier round.
            if numbered and type(c.get("base_version")) is int and c["base_version"] > 0:
                sub["base_version"] = c["base_version"]
            if form.get("reply"):
                sub["reply"] = form["reply"]
            messages = th.get(cid, {}).get("messages", [])
            th[cid] = {"id": cid, "kind": "change", "type": "change", "status": "open", "uid": (prev or {}).get("uid") or user["id"], "author": (prev or {}).get("author") or name,
                       "created": (prev or {}).get("created") or now, "quote": "", "before": "", "after": "", "messages": [], "summary": form["summary"],
                       "claims": list((prev or {}).get("claims") or []) + new_claims, "affects": form["affects"], "wording_only": form["wording_only"],
                       "ai": bool((prev or {}).get("ai")) or form["ai"], "made_by": "person", "copy": label, "branch": c["branch"], "base": c["base"], "head": head, "docs": [rel],
                       "suggestions": keep_ids + [it["id"] for it in items], "submissions": list((prev or {}).get("submissions") or []) + [sub],
                       "sent": ((prev or {}).get("sent") or 0) + 1, "sent_at": now}
            if features.identity(user).test:
                th[cid]["test_account"] = True
            if features.enabled(self.cfg, "proposal_checks") and fid.partition("/")[0] in self.review_papers:
                th[cid]["check_input"] = dict(head=head, text=head_clean, form=form, base_version=c.get("base_version"))
            if form.get("fixes"):
                th[cid]["fixes"] = form["fixes"]
            if numbered:
                th[cid]["messages"] = messages
                # Requests expire on resubmission. Keep answers with the text
                # they reviewed, never as endorsements of the new round.
                if prev and prev.get("submissions") and (answers := advice.human_answers(prev)):
                    prior = th[cid]["submissions"][-2]
                    th[cid]["submissions"][-2] = dict(prior, advice=answers)
                proposals.numbered(th, th[cid], prev, title)
            proposals.refresh(th, cid)
            return th[cid].get("number")
        number = self.threads.update(fid, fn, name, f"{name}: sent a change request in {fid}", trailers(rel, "request", cid) + [f"Change-request: {cid}"] + ([ai_line] if ai_line else []))
        unmapped = sum(len([k for k in x["paragraphs"] if k not in id_of]) for x in form["claims"])
        return {**({"number": number, "slug": c["slug"]} if pages else {}),
                "ok": True, "id": cid, "paragraphs": len(items), "both_wordings": sum(1 for i in items if i["conflict"]), "sent": ((prev or {}).get("sent") or 0) + 1,
                "unmapped": unmapped, "unplaced": sum(1 for i in items if i["unplaced"])}

    # ---- deciding a proposed change: one operation that applies exactly what was submitted and records it (items 2, 3) --------------------------
    def change_decide(self, fid, user, d):
        """Accept or decline paragraphs of a change request. Under the save lock: the open suggestions must be open and their marks in the text must be exactly the
        submitted ones; then the text, the decisions and the credit are written together and committed as one change; if anything fails, all of it is put back."""
        status = d.get("status")
        session = "review_revision" in d
        returning = status == "returned" and session
        delegated = fid.partition("/")[0] not in wlf.SECTIONS and not session and user.get("role") == "reviewer" and status == "accepted"
        if not delegated or not part_maintainers.sections(self, user, fid):
            require_decider(user, fid)
        if returning and set(d) != {"id", "proposal", "review_revision", "status", "reason"}:
            raise Api(400, "Check the request.")
        tids = list(dict.fromkeys(str(x) for x in d.get("tids") or []))
        reason = " ".join(str(d.get("reason") or "").split())[:300]
        partial = status == "partial"
        accepting = status in ("accepted", "partial")
        if partial:
            if not sentence_review.eligible(self, fid):
                raise Api(404, "Not found")
            if len(tids) != 1 or not isinstance(d.get("reason"), str) or not reason:
                raise Api(400, "Decide one paragraph and give a reason for declining.")
        elif "sentences" in d or "sentence_revision" in d:
            raise Api(400, "Bad decision")
        if not returning and (status not in ("accepted", "rejected", "partial") or not tids):
            raise Api(400, "Bad decision")
        if status == "rejected" and (not isinstance(d.get("reason"), str)
                                     or not any(c.isalnum() for c in reason)
                                     or reason == "Kept the current wording."):
            raise Api(400, "Why are you declining this change?")
        shown = d.get("shown") or {}
        label, root, p = self.resolve(fid, user)
        name = self.nm(user, fid)
        with SAVE_LOCK:
            if session:
                if (not inbox.available(self, user) or not review_session.eligible(self, fid)
                        or dict(inbox.allowed(self, user)).get(fid) != "author"):
                    raise Api(404, "Not found")
            if reason or (session and status != "accepted"):
                if not isinstance(d.get("reason"), str) or len(d["reason"]) > 300 or not any(c.isalnum() for c in reason):
                    raise Api(400, "Give a short reason.")
                if not self.privacy_ready() or self.privacy_warn(reason):
                    raise Api(422, "Check the reason for private details.")
            self.flush(fid)   # what others typed so far is committed as their own work first
            cur = self.document(fid, p)
            th = self.threads.load(fid)
            if session:
                change = th.get(str(d.get("proposal")))
                if (not change or change["kind"] != "change" or change["status"] != "open"
                        or change["uid"] == user["id"]
                        or d["review_revision"] != review_session.revision(fid, cur, change, proposals.parts(th, change))):
                    raise Api(409, "Refresh to review the current text.", stale=True)
                parts = proposals.parts(th, change)
                if decisions.proposal_scheduled(self, fid, change, parts):
                    raise Api(409, "A decision is already scheduled.", stale=True)
                if returning:
                    # Same canonical author grant, mark checks and rollback as the numbered page.
                    if not review_session.can_return(self, change, parts):
                        raise Api(409, "This proposal cannot be returned.")
                    form = dict(action="return", reason=reason,
                                revision=proposal_page.stamp(self, user, fid, change, parts))
                    return proposal_page.act(self, user, fid, th, change, "author", form, Api, require_decider)
                if (len(tids) != 1 or tids[0] not in change["suggestions"]
                        or th.get(tids[0], {}).get("change") != change["id"]):
                    raise Api(409, "Refresh to review the current text.", stale=True)
            if (len({th.get(t, {}).get("change") for t in tids}) > 1
                    and features.enabled(self.cfg, "review_session")):
                raise Api(409, "Review one proposal at a time.")
            if delegated:
                names = part_maintainers.sections(self, user, fid)
                if not set(tids) <= part_maintainers.eligible(cur, th, user, names):
                    raise Api(403, "Only the owner can decide this change.")
                if (d.get("version") != hashlib.sha1(cur.encode()).hexdigest()
                        or not isinstance(shown, dict) or set(shown) != set(tids)):
                    raise Api(409, "Refresh the paper before accepting.", stale=True)
            for tid in tids:
                t = th.get(tid)
                if not t or t.get("kind") != "suggestion" or not t.get("change"):
                    raise Api(404, "This is not a proposed change")
                parent = th.get(t["change"], {})
                if parent.get("number") and (parent["status"] != "open" or parent["uid"] == user["id"]):
                    raise Api(409, "This proposal is unavailable for review.")
                if t["status"] != "open":
                    raise Api(409, "This was already decided. Reload to see the latest.", stale=True)
                if tid in shown and (t.get("new_plain") or "") != shown[tid]:
                    raise Api(409, "This paragraph changed. Review the latest wording before deciding.", stale=True)
                if t.get("ai_location"):
                    require_decider(user, fid)
                    if len(tids) != 1 or partial or not ai_review.allowed(self, user, fid):
                        raise Api(403, "Only the paper owner can decide one AI suggestion at a time.")
                    if accepting and not session and shown != {tid: t["new"]}:
                        raise Api(409, "Refresh the suggestion.")
                elif t.get("restore"):
                    if len(tids) != 1:
                        raise Api(409, "Decide a paragraph restore on its own.")
                    paper_tasks.require(self, user, fid, "paragraph_restore", Api)
                elif t.get("mark") is None:
                    if accepting:
                        raise Api(409, "Lost its place. Choose where this belongs.", stale=True)
                elif proposals.mark_of(cur, tid) != t["mark"]:
                    raise Api(409, "This paragraph changed. Review the latest wording before deciding.", stale=True)
            snap = {t: dict(th[t]) for t in tids}
            replacements, mixed = {}, {}
            if partial:
                tid = tids[0]
                parent = th.get(th[tid]["change"])
                if (not parent or parent.get("kind") != "change" or parent["status"] != "open"
                        or parent["uid"] == user["id"] or tid not in parent["suggestions"]
                        or d.get("sentence_revision") != review_session.revision(fid, cur, parent, proposals.parts(th, parent))):
                    raise Api(409, "Refresh to review the current text.", stale=True)
                replacements[tid], mixed = sentence_review.decide(cur, th[tid], d.get("sentences"), Api)
            new = proposals.apply(cur, {t: accepting for t in tids if th[t].get("mark") is not None},
                                  replacements=replacements)
            restoring = bool(th[tids[0]].get("restore") or th[tids[0]].get("ai_location"))
            if accepting and restoring:
                new = paragraph_restore.apply(self, cur, th[tids[0]], Api)
            cr = {"names": [], "ids": []}
            acc = []
            if accepting:
                space = (self.proposals or {}).get("spaces", {}).get(label)
                try:
                    proposals.pre_accept(space, root, fid.partition("/")[2], new)
                except proposals.Refused as e:
                    raise Api(e.code, e.msg)
                for t in tids:
                    s = th[t]
                    if s["author"] not in cr["names"]: cr["names"].append(s["author"])
                    if s["change"] not in cr["ids"]: cr["ids"].append(s["change"])
                acc = [th[t] for t in tids]
            ai = next((s.get("ai_model") or True for s in acc if s.get("ai")), False)
            chg = "accept" if accepting else "decline"
            now = review.now()

            decided = []
            snapshot = {}
            if accepting and (release_status.paper(self, fid) or
                              paper_release.eligible(self, self.review_papers.get(label))):
                snapshot = release_status.snapshot(cur, new)

            def fn(th2):
                for tid in tids:
                    t = th2.get(tid)
                    if not t or t["status"] != "open":
                        raise Api(409, "This was already decided. Reload to see the latest.", stale=True)
                    if partial:
                        current = th2.get(t.get("change"))
                        if current != parent or proposals.parts(th2, current) != proposals.parts(th, parent):
                            raise Api(409, "Refresh to review the current text.", stale=True)
                        t.update(mixed)
                    t["status"] = status; t["closed_by"] = name; t["closed"] = now
                    decided.append(t)
                    t.update(snapshot)
                    if reason: t["reason"] = reason
                    if status == "accepted": t["landed"] = " ".join((t.get("new_plain") or "").split())
                for c in {th2[i].get("change") for i in tids}:
                    if c: proposals.refresh(th2, c)

            def back(th2):
                for tid, s in snap.items(): th2[tid] = s
                for c in {s.get("change") for s in snap.values()}:
                    if c: proposals.refresh(th2, c)
            self.threads.update(fid, fn, name, f"{name}: {len(tids)} suggestion decisions in {fid}", trailers(fid.partition("/")[2], chg, ",".join(tids)) + self.credit_lines(cr))
            try:
                if new != cur:
                    self.save(fid, new, hashlib.sha1(cur.encode()).hexdigest(), None, user, force=not (restoring or partial or delegated), accepted_part=delegated)
                with self.lock:
                    e = self.pending.setdefault((fid, user["id"]), {"first": time.time(), "name": name, "comments": 0, "replies": 0, "suggestions": 0})
                    # Pre-migration work keeps its original credit. Never join
                    # old blind names to a newly claimed public handle by UID.
                    e["accepted_uids"] = [s["uid"] for s in acc if s.get("account_credit")]
                    if (features.enabled(self.cfg, "profile_credits") and len(e["accepted_uids"]) == len(acc)
                            and len(set(e["accepted_uids"])) == 1):
                        # Count only the accepted sentences in a split decision.
                        e["accepted_words"] = sum(len(s.get("landed", "").split()) for s in decided)
                    e.update({"decided": len(tids), "last": time.time(), "change": chg, "thread": ",".join(tids), "suggested_by": cr["names"], "change_request": cr["ids"], "ai": ai})
                commit = self.flush(fid, user["id"])
                changed = marks.clean(new) != marks.clean(cur) if label in self.review_papers else new != cur
                if changed and commit is None:
                    raise Api(500, "The decision could not be saved. Nothing was changed.")
            except Exception:
                try:
                    actual = self.document(fid, p)
                    if actual != cur and (not (restoring or partial or delegated) or actual == new):
                        self.save(fid, cur, hashlib.sha1(actual.encode()).hexdigest(), None, user, force=not (restoring or partial or delegated), accepted_part=delegated)
                except Exception as e2:
                    sys.stderr.write(f"decision: the text could not be put back: {e2}\n")
                try:
                    self.threads.update(fid, back, name, f"{name}: decision put back in {fid}", trailers(fid.partition("/")[2], "marks", ",".join(tids)))
                except Exception as e2:
                    sys.stderr.write(f"decision: the threads could not be put back: {e2}\n")
                with self.lock:
                    self.pending.pop((fid, user["id"]), None)
                raise
            inbox.record(self, fid, decided)
            if delegated:
                return dict(threads=self.thread_list(fid, new, user), text=new,
                            version=hashlib.sha1(new.encode()).hexdigest(), commit=commit)
            token = secrets.token_urlsafe(9)
            self.undo[token] = {"fid": fid, "uid": user["id"], "version": hashlib.sha1(new.encode()).hexdigest(), "before": cur, "snap": snap, "status": status}
            while len(self.undo) > 50: self.undo.pop(next(iter(self.undo)))
        return {"threads": self.thread_list(fid, new), "text": new, "version": hashlib.sha1(new.encode()).hexdigest(), "undo": token, "commit": commit}

    def change_undo(self, fid, user, token):
        """Undo of a decision right after it: only while the text is exactly as the decision left it."""
        require_decider(user, fid)
        u = self.undo.get(token)
        if user["role"] != "author" or not u or u["fid"] != fid or u["uid"] != user["id"]:
            raise Api(409, "This can no longer be undone.", stale=True)
        label, root, p = self.resolve(fid, user)
        if any(s.get("restore") for s in u["snap"].values()):
            paper_tasks.require(self, user, fid, "paragraph_restore", Api)
        name = self.nm(user, fid)
        with SAVE_LOCK:
            self.flush(fid)
            cur = self.document(fid, p)
            if hashlib.sha1(cur.encode()).hexdigest() != u["version"]:
                raise Api(409, "The text changed after that decision, so it can no longer be undone here.", stale=True)
            th = self.threads.load(fid)
            if paper_release.eligible(self, self.review_papers.get(label)):
                credits = paper_release.credit_map(self, self.review_papers[label])
                if any(part in u["snap"] for _, _, part in credits):
                    raise Api(409, "This edit has been released. Propose a correction instead.")
            if any(th.get(t, {}).get("status") != u["status"] for t in u["snap"]):
                raise Api(409, "This was changed since. Reload to see the latest.", stale=True)

            def fn(th2):
                for tid, s in u["snap"].items(): th2[tid] = dict(s)
                for c in {s.get("change") for s in u["snap"].values()}:
                    if c: proposals.refresh(th2, c)
            self.threads.update(fid, fn, name, f"{name}: decision undone in {fid}", trailers(fid.partition("/")[2], "restore", ",".join(u["snap"])))
            self.save(fid, u["before"], u["version"], None, user, force=True)
            with self.lock:
                e = self.pending.setdefault((fid, user["id"]), {"first": time.time(), "name": name, "comments": 0, "replies": 0, "suggestions": 0})
                e.update({"last": time.time(), "change": "restore", "thread": ",".join(u["snap"])})
            self.flush(fid, user["id"])
            self.undo.pop(token, None)
        return {"threads": self.thread_list(fid, u["before"]), "text": u["before"], "version": hashlib.sha1(u["before"].encode()).hexdigest()}

    # ---- presence, since, poll ---------------------------------------------------------------------------------
    def report(self, user, fid, para, section):
        if fid:
            self.resolve(fid, user)
        k = (user["id"], fid)
        if time.time() - self.seen_t.get(k, 0) > 20 and fid:
            self.seen_t[k] = time.time()
            self.mark_seen(user, fid)   # while a document is open, what happens in it is seen (the "since" line starts from the last visit)
        with self.lock:
            self.presence[user["id"]] = {"id": user["id"], "name": self.byline(user, fid), "color": user["color"], "file": fid, "para": para,
                                         "section": (section or "")[:120], "t": time.time()}

    def online(self, user):
        """Who is here now: only people in documents of roots the caller may open (a guest of a blind project sees nothing of other roots)."""
        now = time.time()
        with self.lock:
            for k in [k for k, v in self.presence.items() if now - v["t"] > 30]:
                del self.presence[k]
            return [dict(v, id=self.handle(v["id"]), age=int(now - v["t"])) for v in self.presence.values()
                    if v.get("file") and self.can_open(user, v["file"].partition("/")[0])
                    and not self.hidden_for(user, v["file"].partition("/")[0], v["file"].partition("/")[2])]

    def poll(self, user, fid):
        label, root, p = self.resolve(fid, user)
        data = self.document(fid, p).encode()
        ver = hashlib.sha1(data).hexdigest()
        k = self.known.get(fid)
        if not k or k["version"] != ver:
            self.known[fid] = k = {"version": ver, "by": None, "at": review.now(), "external": True}
        return {"version": ver, "writer": {"name": k["by"], "at": k["at"], "external": k["external"]},
                "threads": self.thread_list(fid, data.decode("utf-8"), user), "presence": self.online(user)}

    def seen_load(self):
        try:
            return json.loads(self.seen_file.read_text())
        except Exception:
            return {}

    def mark_seen(self, user, fid):
        with self.lock:
            s = self.seen_load()
            s.setdefault(user["id"], {})[fid] = review.now()
            self.seen_file.write_text(json.dumps(s))

    def since(self, user, fid):
        last = self.seen_load().get(user["id"], {}).get(fid)
        try:
            data_new = sum(1 for m in self.asks(fid, user)["mine"] if m["new"])
        except Api:
            data_new = 0
        if not last:
            return {"since": None, "counts": {"comments": 0, "suggestions": 0, "replies": 0, "resolved": 0}, "ids": [], "who": [], "mine": {"answered": 0, "accepted": 0, "declined": 0},
                    "mine_ids": [], "data": data_new} if data_new else None
        n = {"comments": 0, "suggestions": 0, "replies": 0, "resolved": 0}
        ids, who = [], set()
        for t in self.threads.load(fid).values():
            hit = False
            if t.get("status") == "withdrawn" or t.get("kind") == "change":
                continue
            if t["created"] > last and t["uid"] != user["id"] and t["kind"] != "discussion":
                n["comments" if t["kind"] == "comment" else "suggestions"] += 1; hit = True; who.add(t["author"])
            for m in t["messages"][1 if t["kind"] == "comment" else 0:]:
                if m["t"] > last and m["uid"] != user["id"]:
                    n["replies"] += 1; hit = True; who.add(m["who"])
            if t.get("closed") and t["closed"] > last and t.get("closed_by") != self.nm(user, fid):
                n["resolved"] += 1; hit = True; who.add(t["closed_by"])
            if hit: ids.append(t["id"])
        # what happened to the threads this person started (R6)
        mine = {"answered": 0, "accepted": 0, "declined": 0}; mids = []; reasons = []
        own = list(self.threads.load(fid).values())
        cp = self.copies.get(fid.partition("/")[0])
        if cp and cp.get("change"):   # W4: in her copy, "since your last visit" tells what happened to the paragraphs she sent
            own += [t for t in self.threads.load(cp["root"] + "/" + fid.partition("/")[2]).values() if t.get("change") == cp["change"]]
        for t in own:
            if t["uid"] != user["id"] or t.get("kind") == "change":
                continue
            hit = None
            if t["kind"] == "suggestion" and t.get("closed") and t["closed"] > last:
                if t["status"] == "partial":
                    for decision in t["sentences"]:
                        mine[decision["state"]] += 1
                    reasons.append(t["reason"])
                    mids.append(t["id"])
                    continue
                hit = "accepted" if t["status"] == "accepted" else "declined" if t["status"] == "rejected" else None
                if hit == "declined" and t.get("reason"): reasons.append(t["reason"])
            elif t["kind"] == "comment" and any(m["t"] > last and m["uid"] != user["id"] for m in t["messages"][1:]):
                hit = "answered"
            if hit:
                mine[hit] += 1; mids.append(t["id"])
        if not ids and not mids and not data_new:
            return {"since": last, "none": True}
        return {"since": last, "counts": n, "ids": ids, "who": sorted(who), "mine": mine, "mine_ids": mids, "data": data_new, "reasons": reasons}


def suggestions_in(text):
    """{id: {old,new,before,after}} for suggestion marks followed by their id."""
    out = {}
    for m in review.RE.finditer(text):
        if m.group(5) is not None or m.group(7) is not None:
            continue
        nxt = review.ID_MARK.match(text, m.end())
        if not nxt:
            continue
        old = m.group(2) if m.group(2) is not None else (m.group(3) or "")
        new = m.group(1) if m.group(1) is not None else (m.group(4) or "")
        out[nxt.group(1)] = {"old": old[:500], "new": new[:500], "before": text[max(0, m.start() - 40):m.start()], "after": text[nxt.end():nxt.end() + 40]}
    return out


def slugify(n):
    return re.sub(r"[^a-z0-9]+", ".", n.lower()).strip(".") or "author"


class Limits:
    def __init__(self):
        self.hits = collections.defaultdict(collections.deque)
        self.lock = threading.Lock()
        self.expiry = {}

    def ok(self, key, n, per=60):
        now = time.monotonic()
        with self.lock:
            if key not in self.hits and len(self.hits) >= 8192:
                for stale in [k for k, end in self.expiry.items() if end <= now]:
                    del self.expiry[stale], self.hits[stale]
                if len(self.hits) >= 8192:
                    return False
            q = self.hits[key]
            while q and now - q[0] > per:
                q.popleft()
            if len(q) >= n:
                return False
            q.append(now)
            self.expiry[key] = now + per
            return True


def make_handler(store, port, public_host):
    allowed_local = {f"127.0.0.1:{port}", f"localhost:{port}"}
    limits = Limits()

    class H(BaseHTTPRequestHandler):
        server_version = "OSOSEditor/0.2"

        def log_message(self, *a):
            pass

        def local_live(self):
            """Direct use on this computer reaches the live-typing service on its own port. Never added behind the proxy."""
            host = self.headers.get("Host", "")
            if host in allowed_local and not self.proxied():
                return " ws://127.0.0.1:* ws://localhost:*"
            return ""

        def send(self, code, body, ctype="application/json; charset=utf-8", headers=()):
            if not isinstance(body, bytes):
                path = urlparse(self.path).path
                if code >= 400 and (path in ("/account/inbox/", "/account/errors/", "/account/projects/", "/account/records/", "/account/project-join/", "/account/record-merge/") or proposal_page.ROUTE.fullmatch(path)
                                    or proposal_list.ROUTE.fullmatch(path) or paper_release.ROUTE.fullmatch(path) or public_copies.ROUTE.fullmatch(path)):
                    retry = None
                    if path == "/account/project-join/":
                        retry = "/en/projects/"
                    return account_ui.problem(self, code, body.get("error"), headers, retry=retry)
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Robots-Tag", "noindex, nofollow")
            # no-referrer would also suppress the Origin of a form POST.
            form = (self.path.startswith("/account/") or proposal_page.ROUTE.fullmatch(urlparse(self.path).path)
                    or paper_release.ROUTE.fullmatch(urlparse(self.path).path)
                    or public_copies.ROUTE.fullmatch(urlparse(self.path).path))
            page = urlparse(self.path)
            shell = page.path in ("/", "/index.html") and "i" not in parse_qs(page.query)
            self.send_header("Referrer-Policy", "same-origin" if form or shell else "no-referrer")
            if ctype.startswith("text/html") and not any(k.lower() == "content-security-policy" for k, _ in headers):
                # Hash of the static index's early theme selection. Never hash submitted HTML.
                self.send_header("Content-Security-Policy",
                    "default-src 'none'; script-src 'self' 'sha256-F9LdIw7PeJQG6cyKpR4CpajN71nYzJPCCYw831S2vmo='; "
                    "style-src 'self' 'unsafe-inline'; font-src 'self' data:; img-src 'self' data:; "
                    "connect-src 'self' wss://" + public_host + self.local_live() + "; frame-ancestors 'none'; "
                    "base-uri 'none'; form-action 'self'; object-src 'none'")
            if ctype.startswith("image/svg+xml"):
                self.send_header("Content-Security-Policy", "sandbox; default-src 'none'; style-src 'unsafe-inline'")
            for k, v in headers:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def proxied(self):
            return (self.client_address[0] not in request_guard.PROXIES or self.headers.get("Host") not in allowed_local
                    or any(name in self.headers for name in ("X-Forwarded-For", "X-Forwarded-Host", "X-Forwarded-Proto")))

        def internal(self):
            """Calls from the live-typing service on this computer: shared secret, and never through the public proxy."""
            if self.proxied() or not secrets.compare_digest(self.headers.get("X-Collab-Secret", ""), store.secret):
                raise Api(403, "Not allowed")

        def remote(self):
            return os.environ.get("OSOS_EDITOR_FORCE_REMOTE") == "1" or self.proxied()

        def allow_error_submission(self):
            return limits.ok(("member-errors", self.client()), 5) and limits.ok(("member-errors",), 60)

        def client(self):
            return request_guard.client(self)

        def member_budget(self, group, user):
            """Share a budget across HTML and JSON, including multiple sessions."""
            subject = ("account", user["id"]) if user and user.get("id") else ("client", self.client())
            key = (group, self.command)
            if not limits.ok(key + subject, 60) or not limits.ok(key, 600):
                raise Api(429, "Slow down")

        def paper_request(self, group, page, match):
            if not limits.ok((group, self.client()), 60):
                raise Api(429, "Slow down")
            user = self.user()
            self.member_budget(group, user)
            return page.handle(self, store, match, user, Api, require_decider)

        def prefix(self):
            return "/edit" if self.headers.get("X-Forwarded-Prefix") == "/edit" else ""

        def guard(self):
            host = self.headers.get("Host", "")
            if (len(self.headers.get_all("Host", [])) != 1
                    or host not in allowed_local and host != public_host):
                raise Api(403, "Bad host")
            if self.headers.get_all("X-Forwarded-Prefix", [""]) not in ([""], ["/edit"]):
                raise Api(403, "Bad prefix")
            if self.command != "POST":
                return
            if not request_guard.framed(self.headers, MAX_BYTES * 2):
                raise Api(413, "Check request size")
            path = urlparse(self.path).path
            if self.path == mcp_agent.PATH:
                if not limits.ok(("mcp", self.client()), 120):
                    raise Api(429, "Slow down")
                return  # receive() requires an isolated bearer credential
            if path == "/api/collab/write":
                return  # authenticated by a separate internal secret
            if path == "/api/agent/draft":
                # Only a single, scoped bearer can replace browser credentials.
                credentials = self.headers.get_all("Authorization", [])
                if (not accounts.DB or self.path != path or len(credentials) != 1
                        or not re.fullmatch(r"Bearer (?:assistant|agent)\.[a-zA-Z0-9_-]{43}", credentials[0])
                        or "Cookie" in self.headers):
                    raise Api(403, "Draft credential required")
                if not limits.ok(("draft", self.client()), 60) or not limits.ok(("draft",), 240):
                    raise Api(429, "Slow down")
                if "Origin" not in self.headers and "Sec-Fetch-Site" not in self.headers:
                    return
            if (path == "/account/propose/" and self.headers.get_content_type() == "application/json"
                    and not any(k in self.headers for k in ("Cookie", "Origin", "Sec-Fetch-Site"))):
                return  # one-use CLI code, no browser session
            if (path == notify.STOP and self.headers["Content-Length"] == "26"
                    and self.headers.get_content_type() == "application/x-www-form-urlencoded"
                    and not any(k in self.headers for k in ("Cookie", "Origin", "Authorization", "Sec-Fetch-Site"))):
                return  # Mail client one-click POST, scoped to an opaque opt-out capability.
            if not request_guard.same_origin(self.headers, local=host in allowed_local and not self.proxied()):
                if public_copies.ROUTE.fullmatch(path):
                    raise Api(404, "Not found")
                raise Api(403, "Bad origin")

        def json_body(self, maximum):
            n = int(self.headers["Content-Length"])
            if n > maximum:
                raise Api(413, "Too large")
            if self.headers.get_content_type() != "application/json":
                raise Api(400, "Expected JSON")
            try:
                raw = self.rfile.read(n)
                if len(raw) != n:
                    raise ValueError
                data = json.loads(raw.decode(), object_pairs_hook=join_requests.unique)
                json.dumps(data, ensure_ascii=False).encode()
                if not isinstance(data, dict):
                    raise ValueError
                return data
            except (ValueError, RecursionError):
                raise Api(400, "Invalid request") from None

        def collaboration_target(self, path, data):
            if not isinstance(data, dict):
                raise Api(400, "Invalid request")
            if path in ("/api/paper-work", "/api/paper-waiting"):
                return   # these answer 404 for isolated papers themselves
            for key in ("id", "root", "label", "copy", "paper", "slug", "doc", "start", "project"):
                target = data.get(key)
                if isinstance(target, str):
                    label = target.partition("/")[0]
                    if (key == "id" and label in getattr(store, "latex", {})
                            and path not in latex_write.ROUTES):
                        raise Api(404, "Unknown call")
                    if key in ("paper", "slug") and target in wlf.SLUGS and any(
                            sp["slug"] == target for sp in getattr(store, "review_papers", {}).values()):
                        continue
                    if (self.command == "POST" or path == "/api/collab/auth"
                            or store.isolated(auth.user_for_cookie(self.session_cookie()))) and proposals.forbidden(
                            target, getattr(store, "copies", {}).get(label, {}).get("root"),
                            getattr(store, "projects", {}).get(label), getattr(store, "roots", {}).get(label)):
                        raise Api(403, "Paper unavailable")
            if path in paper_tasks.ROUTES and not (features.enabled(store.cfg, "issue_lists")
                    and features.enabled(store.cfg, paper_tasks.ROUTES[path])):
                raise Api(404, "Not found")
            if path in ("/api/inbox", "/api/inbox/read") and not features.enabled(store.cfg, "inbox"):
                raise Api(404, "Not found")

        def user(self):
            if "Authorization" in self.headers:
                raise Api(403, "Agent credentials are draft-only")
            if not accounts.DB and not self.remote():
                return {**auth.local_user(), "local": True}
            return auth.user_for_cookie(self.session_cookie())

        def session_cookie(self):
            if accounts.DB and (session := account_ui.cookie(self, account_ui.SESSION)):
                return session
            cookie = account_ui.cookie(self, "osos_ed")
            if cookie and accounts.enabled():
                # Legacy cookie names remain valid only for practice guests.
                user = auth.user_for_cookie(cookie)
                if not user or not user.get("sandbox"):
                    return None
            return cookie or None

        def notice(self, text, code=401):
            self.send(code, (NOTICE % text).encode(), "text/html; charset=utf-8")

        def claim_invitation(self):
            if not (decisions.enabled(store) and features.enabled(store.cfg, "inbox_invites")
                    and join_requests.enabled()):
                raise Api(404, "Not found")
            length = self.headers.get("Content-Length", "")
            if (self.headers.get_content_type() != "application/x-www-form-urlencoded"
                    or urlparse(self.headers.get("Origin", "")).netloc != self.headers.get("Host")
                    or self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1
                    or not re.fullmatch("[0-9]{1,3}", length)):
                raise Api(403, "Same site only")
            if not limits.ok(("claim", self.client()), 10):
                raise Api(429, "Slow down")
            fields = parse_qs(self.rfile.read(int(length)).decode("ascii", "ignore"))
            code = fields.get("code", [""])[0]
            key = receipts.digest(code)
            if not key or not receipts.lookup(join_requests.DEFAULT_PENDING, code).get("invitation"):
                return self.notice(invite_error("invalid"), 410)
            return self.invitation([decisions.sign(store, "invite", key)], {})

        def join_inbox(self):
            user = self.user()
            if not join_requests.enabled():
                raise Api(404, "Requests closed")
            if not inbox.can_join(user):
                raise Api(403, "Author only")
            require_decider(user)
            if decisions.enabled(store):
                raise Api(404, "Use For you")
            self.member_budget("inbox", user)
            try:
                requests = join_requests.Inbox(join_requests.DEFAULT_PENDING)
                if self.command == "GET":
                    return self.send(200, requests.listing())
                if (self.headers.get("X-OSOS-Editor") != "1" or self.headers.get_content_type() != "application/json"
                        or urlparse(self.headers.get("Origin", "")).netloc != self.headers.get("Host")):
                    raise Api(403, "Same site only")
                length = self.headers.get("Content-Length", "")
                if (not re.fullmatch("[0-9]{1,4}", length) or int(length) > 8192
                        or self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length")) != 1):
                    raise Api(413, "Check decision size")
                requests.decide(self.json_body(8192))
                return self.send(200, {"ok": True})
            except (ValueError, RecursionError):
                raise Api(400, "Check decision or reload the inbox")
            except (OSError, join_requests.sqlite3.Error):
                raise Api(503, "Requests unavailable")

        def reader_reports(self, path):
            queue = getattr(store, 'reports', None)
            if queue is None:
                raise Api(404, "Reports closed")
            actor = auth.user_for_cookie(self.session_cookie())
            self.member_budget("reader-reports", actor)
            from say import report_form
            if path.endswith("/form") or (path == "/api/reader-reports" and self.command == "POST"):
                report_form.intake_days(Api)
            if path in REPORT_FORMS:
                if not limits.ok(("reports", False, self.client()), 20):
                    raise Api(429, "Slow down")
                return report_form.respond(self, store, path, auth.test_account(actor))
            if path.endswith("/appeal"):
                raise Api(501, "Appeals are not open yet")
            private = path == "/api/reader-reports/inbox"
            if private and not store.report_author(self.user()):
                raise Api(403, "Author only")
            if private and decisions.enabled(store):
                raise Api(404, "Use For you")
            if self.command == "GET":
                if private:
                    return self.send(200, queue.waiting())
                if not limits.ok(("public-errors", self.client()), 30):
                    raise Api(429, "Slow down")
                if not store.privacy_ready():
                    raise Api(503, "Privacy check unavailable")
                return self.send(200, {"errors": queue.public(include_resolved=features.enabled(store.cfg, "issue_lists"))})
            if (self.headers.get("X-OSOS-Editor") != "1" or self.headers.get_content_type() != "application/json"
                    or urlparse(self.headers.get("Origin", "")).netloc != self.headers.get("Host")):
                raise Api(403, "Same site only")
            if not limits.ok(("reports", private, self.client()), 60 if private else 20):
                raise Api(429, "Slow down")
            length = self.headers.get("Content-Length", "")
            if (not re.fullmatch("[0-9]{1,5}", length) or int(length) > 16384
                    or self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length")) != 1):
                raise Api(413, "Check report size")

            try:
                data = self.json_body(16384)
                if private:
                    if set(data) != {"receipt", "action", "text"}:
                        raise ValueError()
                    if data["action"] == "accept" and not store.privacy_ready():
                        raise Api(503, "Privacy check unavailable")
                    require_decider(self.user(), store.report_label)
                    queue.moderate(**data)
                    return self.send(200, {"ok": True})
                required = {"slug", "lang", "version", "anchor", "problem"}
                if (not required <= data.keys() <= required | {"evidence", "pen"}
                        or data["slug"] != reader_reports.PAPER or type(data["anchor"]) is not str):
                    raise ValueError()
                if not store.privacy_ready():
                    raise Api(503, "Privacy check unavailable")
                try:
                    version, anchors = report_form.paragraphs(store)
                except (OSError, KeyError, TypeError, ValueError):
                    raise Api(503, "Paper unavailable")
                if data["version"] != version or data["anchor"] not in anchors:
                    raise ValueError()
                receipt = queue.submit(self.client(), test_account=features.identity(actor).test, **data)
                return self.send(201, {"receipt": receipt})
            except reader_reports.Full:
                raise Api(429, "Try later")
            except (ValueError, RecursionError):
                raise Api(400, "Check fields, paragraph and version. Leave out links and private details.")

        def invitation(self, links, params):
            if "Authorization" in self.headers:
                raise Api(403, "Use a personal invitation")
            if not limits.ok(("invite", self.client()), 10):
                return self.notice("Too many tries. Wait a minute.", 429)
            if params or len(links) != 1 or not re.fullmatch(r"[A-Za-z0-9_-]{10,80}", links[0]):
                return self.notice(invite_error("invalid"), 410)
            token = links[0]
            if accounts.enabled():
                with accounts.connect() as db:
                    invite = db.execute("SELECT digest FROM invites WHERE digest=? AND (expires IS NULL OR expires>?)",
                                        (auth.h(token), time.time())).fetchone()
                if invite and secrets.compare_digest(invite[0], auth.h(token)):
                    return account_ui.begin(self, token)
            usr, cookie, error = auth.open_invite(token, self.session_cookie())
            if error:
                return self.notice(invite_error(error), 410)
            pre = self.prefix()
            if not cookie:
                return self.send(302, b"", "text/plain", [("Location", pre + "/")])
            secure = "; Secure" if accounts.DB or (self.headers.get("X-Forwarded-Proto") == "https" or pre) else ""
            ck = f"osos_ed={cookie}; Path={pre or ''}/; HttpOnly; SameSite=Lax; Max-Age={auth.SESSION_DAYS*86400}{secure}"
            return self.send(302, b"", "text/plain", [("Set-Cookie", ck), ("Location", (pre or "") + "/" + ("#osos-i=" + token if usr.get("bundle") else ""))])

        def do_GET(self):
            try:
                self.guard()
                if self.path == mcp_agent.PATH:
                    return self.send(405 if mcp_agent.enabled(store) else 404, {})
                if "Authorization" in self.headers:
                    raise Api(403, "Agent credentials are draft-only")
                u = urlparse(self.path)
                if (u.path in ("/api/blame", "/api/copy", "/api/diff", "/api/history", "/api/proposal")
                        and (not limits.ok(("history", self.client()), 30) or not limits.ok(("history",), 600))):
                    raise Api(429, "Slow down")
                if match := public_copies.ROUTE.fullmatch(u.path):
                    return self.paper_request("copies", public_copies, match)
                if match := paper_release.ROUTE.fullmatch(u.path):
                    return self.paper_request("edition", paper_release, match)
                if match := proposal_page.ROUTE.fullmatch(u.path):
                    return self.paper_request("proposal", proposal_page, match)
                if match := proposal_list.ROUTE.fullmatch(u.path):
                    return self.paper_request("proposal", proposal_list, match)
                if u.path == "/api/profile-credits":
                    if (not features.credits(store.cfg) or not accounts.enabled()
                            or not re.fullmatch(r"handle=[a-z][a-z0-9-]{2,31}", u.query)):
                        raise Api(404, "Not found")
                    if not limits.ok(("profile", self.client()), 30) or not limits.ok(("profiles",), 240):
                        raise Api(429, "Slow down")
                    import profile_credits
                    rows = profile_credits.load(store, self.user(), u.query[7:], account_ui.translator(False), Api)
                    if rows is None:
                        raise Api(503, "Credits unavailable")
                    return self.send(200, dict(credits=rows))
                if u.path == "/api/first-contributions":
                    if u.query:
                        raise Api(404, "Not found")
                    if (not limits.ok(("first-contributions", self.client()), 30)
                            or not limits.ok(("first-contributions",), 240)):
                        raise Api(429, "Slow down")
                    import first_tasks
                    return self.send(200, {"available": first_tasks.available(store, Api)})
                if u.path == "/api/error-fixes":
                    if not limits.ok(("error-fixes", self.client()), 30):
                        raise Api(429, "Slow down")
                    import error_pilot
                    slug = wlf.SLUG if u.query == "paper=" + wlf.SLUG else error_pilot.SLUG
                    return self.send(200, error_pilot.public(store, Api, slug=slug))
                if u.path == "/account/projects/" and not limits.ok(("projects", self.client()), 60):
                    raise Api(429, "Slow down")
                if u.path == "/account/errors/" and not limits.ok(("error-read", self.client()), 60):
                    raise Api(429, "Slow down")
                if u.path == "/account/style.css":
                    return self.send(200, (HERE / "account.css").read_bytes(), "text/css; charset=utf-8")
                if u.path.startswith("/account/propose/"):
                    if not limits.ok(("patches", self.client()), 30) or not limits.ok(("patches",), 600):
                        raise Api(429, "Slow down")
                    import platform_proposals
                    return platform_proposals.page(self, u, store.cfg)
                if u.path.startswith("/account/"):
                    return account_ui.page(self, u, store, Api)
                if u.path == "/api/me" and not self.prefix() and accounts.enabled():
                    return account_ui.me(self, store)
                if u.path.startswith("/api/"):
                    self.collaboration_target(u.path, {k: v[0] for k, v in parse_qs(u.query).items()})
                if u.path == "/api/join/inbox":
                    return self.join_inbox()
                if u.path in REPORT_ROUTES:
                    return self.reader_reports(u.path)
                if u.path in ("/api/paper-work", "/api/paper-waiting"):
                    if not features.enabled(store.cfg, "issue_lists"):
                        raise Api(404, "Not found")
                    if u.path == "/api/paper-waiting":
                        if not limits.ok(("public-waiting", self.client()), 30):
                            raise Api(429, "Slow down")
                        slug = parse_qs(u.query).get("paper", [None])[0]
                        return self.send(200, paper_work.waiting(store, slug, Api))
                invite_path = u.path == "/i" or u.path.startswith("/i/")
                if invite_path or u.path == "/":
                    links = parse_qs(u.query, keep_blank_values=True).get("i", [])
                    if invite_path:
                        links.append(u.path.removeprefix("/i/"))
                    if links:
                        return self.invitation(links, u.params)

                if u.path in ("/api/collab/load", "/api/collab/disk"):
                    self.internal(); q = {k: v[0] for k, v in parse_qs(u.query).items()}
                    return self.send(200, store.collab_load(q.get("id")) if u.path.endswith("load") else store.collab_disk(q.get("id"), q.get("v")))
                usr = self.user()
                copy_landing = u.path in ("/", "/index.html") and parse_qs(u.query).get("do") == ["copy"]
                if copy_landing:
                    if not features.enabled(store.cfg, "open_copies") or not contributions.member(usr):
                        raise Api(404, "Not found")
                if u.path == "/inbox/":
                    if not inbox.available(store, usr):
                        raise Api(404, "Not found")
                    # Keep relative asset and API URLs at the editor root, with or without /edit.
                    lang = "&lang=fa" if parse_qs(u.query).get("lang") == ["fa"] else ""
                    return self.send(302, b"", "text/plain", [("Location", "../?inbox=1" + lang)])
                if not usr:
                    if not limits.ok(("ip", self.client()), 30):
                        return self.send(429, {"error": "Too many requests, slow down"})
                    if u.path.startswith("/api/"):
                        return self.send(401, {"error": "Not signed in"})
                    # A real page for strangers, with status 200 (the site's link check treats any other status on a linked address as
                    # broken). It is not a lie: the address does answer with a page; the editor itself and every /api/ call stay 401.
                    if accounts.enabled():
                        if (fa_room.LABEL in store.review_papers
                                and parse_qs(u.query).get("paper") == [fa_room.SLUG]):
                            return account_ui.redirect(self, "/account/login/?lang=fa&next=%2Fedit%2F%3Flang%3Dfa%26paper%3Dfarsi-texts")
                        return account_ui.redirect(self, "/account/login/?next=/edit/")
                    page = REFUSED.replace("<!--TRY-->", TRY_FORM % self.prefix() if store.sandbox else "")
                    return self.send(200, page.encode(), "text/html; charset=utf-8")
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                if usr.get("account") and q.get("id"):
                    store.scoped_user(usr, q["id"].partition("/")[0])
                if u.path == "/api/paragraph-restore":
                    return self.send(200, paragraph_restore.request(store, usr, q, False, Api))
                if u.path == "/api/paper-work":
                    return self.send(200, paper_work.request(store, usr, q, Api))
                if u.path == "/api/comments":
                    return self.send(200, comments.request(store, usr, q, False, Api))
                if u.path in ("/api/follow", "/api/following"):
                    self.member_budget("following", usr)
                if u.path == "/api/following":
                    return self.send(200, for_you.request(store, usr, q, False, Api))
                if u.path == "/api/follow":
                    return self.send(200, following.request(store, usr, q, False, Api))
                if u.path == "/api/release-status":
                    fid = q.get("id", "")
                    paper = release_status.paper(store, fid)
                    person = features.identity(usr)
                    if (not paper or not person.id or person.ai or person.id == "local"
                            or person.role(paper["label"]) not in ("author", "reviewer")
                            or any(usr.get(k) for k in ("revoked", "guest", "disabled", "sandbox", "local"))
                            or auth.expired(usr) or not store.can_open(usr, paper["label"])
                            or store.hidden_for(usr, paper["label"], paper["doc"])):
                        raise Api(404, "Not found")
                    store.resolve(fid, usr)
                    with store.lock, review._LOCK:
                        threads = store.threads.load(fid)
                    return self.send(200, {"accepted": release_status.listing(paper, threads)})
                if u.path == "/api/inbox":
                    if not inbox.available(store, usr):
                        raise Api(404, "Not found")
                    self.member_budget("inbox", usr)
                    if decisions.author(store, usr) and (not q or set(q) == {"group"} or q == {"count": "1"}):
                        try:
                            view = decisions.present(store, usr, q.get("group"))
                        except LookupError:
                            raise Api(409, "Refresh and review the current group")
                        if "count" in q:
                            view = {} if view["errors"] else {"waiting": inbox.waiting_count(view)}
                        return self.send(200, view)
                    if not q:
                        return self.send(200, inbox.project(store, usr))
                    if q == {"count": "1"}:
                        view = inbox.project(store, usr)
                        return self.send(200, {} if view["errors"] else {"waiting": inbox.waiting_count(view)})
                    if set(q) == {"id", "review"} and review_session.eligible(store, q["id"]):
                        fid = q["id"]
                        if dict(inbox.allowed(store, usr)).get(fid) != "author":
                            raise Api(404, "Not found")
                        require_decider(usr, fid)
                        _, _, path = store.resolve(fid, usr)
                        with store.lock, review._LOCK:
                            threads = store.threads.load(fid)
                            change = threads.get(q["review"])
                            if (not change or change["kind"] != "change" or change.get("uid") == usr["id"]
                                    or change["status"] not in ("open", "decided", "withdrawn", "returned")):
                                raise Api(404, "Not found")
                            return self.send(200, review_session.detail(store, fid, path, threads, change))
                    if set(q) == {"id", "proposal"} and dict(inbox.allowed(store, usr)).get(q["id"]) == "author":
                        store.resolve(q["id"], usr)
                        with store.lock, review._LOCK:
                            threads = store.threads.load(q["id"])
                            change = threads.get(q["proposal"])
                            if (change and change["kind"] == "change" and change["status"] == "open"
                                    and change.get("uid") != usr["id"]):
                                return self.send(200, store.request_status(threads, change))
                    raise Api(404, "Not found")
                if u.path == "/api/me":
                    return self.send(200, {"account": usr.get("account"), "test_account": auth.test_account(usr),
                                           "paper_owner": any(sp["slug"] == q.get("paper") and features.identity(usr).role(label) == "author"
                                                              and (label not in wlf.SECTIONS or wlf.author(usr))
                                                              for label, sp in contributions.papers(store, usr)),
                                           "contributor_inbox": bool(contributions.moderators(store, usr))} |
                                     {k: usr.get(k) for k in ("id", "role", "color", "roots", "start")} | {"handle": store.handle(usr["id"]), "guest": bool(usr.get("guest")), "name": store.nm_any(usr), "local": bool(usr.get("local")),
                                                                                                                  "blind": any(store.is_blind(l) for l in store.roots if store.can_open(usr, l)),
                                                                                                                  "pending_reviews": store.pending_reviews(usr),
                                                                                                                  "features": features.switches(store.cfg),
                                                                                                                  "inbox_available": inbox.available(store, usr),
                                                                                                                  "projects": {l: p for l, p in store.projects.items() if l in store.roots and store.can_open(usr, l)},
                                                                                                                  "publish": [l for l in store.publish_roots if l in store.roots and store.can_open(usr, l)] if usr["role"] == "author" and not usr.get("guest") else [],
                                                                                                                  "join_requests": not decisions.enabled(store) and inbox.can_join(usr) and join_requests.enabled(),
                                                                                                                  "paper_work": paper_work.available(store, usr),
                                                                                                                  "comment_papers": comments.available(store, usr),
                                                                                                                  "reader_reports": not decisions.enabled(store) and store.report_author(usr), "promote": usr["role"] == "author", "question": usr.get("question"), "proposals": store.copy_info(usr, q.get("paper"))})
                if u.path == "/api/collab/rooms":
                    return self.send(200, {"rooms": writing.available(store, usr)})
                if u.path == "/api/collab/auth":
                    if features.identity(usr).ai:
                        raise Api(403, "Agent credentials are draft-only")
                    if writing.is_room(q.get("id")):
                        room = next((r for r in writing.available(store, usr) if r["id"] == q["id"]), None)
                        if not room:
                            raise Api(403, "Unavailable draft")
                        return self.send(200, dict(uid=usr["id"], name=store.byline(usr, q["id"]),
                                                   role=room["role"], color=usr["color"], port=store.collab_port,
                                                   room=room["id"]))
                    label, root, p = store.resolve(q.get("id"), usr)
                    if (usr["role"] != "author" or label in store.copies or label in wlf.SECTIONS
                            or proposals.forbidden(label, root, p, store.projects.get(label))
                            or label in store.latex and not latex_write.writer(store, label, usr)):
                        raise Api(403, "Live typing is for authors")
                    if label in store.latex:
                        store.tex_writers.setdefault(q["id"], {})[usr["id"]] = time.monotonic()
                    return self.send(200, {"uid": usr["id"], "name": store.byline(usr, q.get("id")), "color": usr["color"], "role": usr["role"], "port": store.collab_port})
                if u.path == "/api/latex":
                    self.member_budget("latex", usr)
                    if q.get("action") not in ("tree", "pdf", "proposals", "source"):
                        raise Api(400, "Unknown request")
                    data = latex_write.request(store, usr, q, Api)
                    return self.send(200, data, "application/pdf") if isinstance(data, bytes) else self.send(200, data)
                if u.path == "/api/files":
                    return self.send(200, {"files": store.list(usr), "roots": [r for r in store.roots if store.can_open(usr, r)]})
                if u.path == "/api/file":
                    j = store.read(q.get("id"), q.get("rev"), usr)
                    if usr.get("account"):
                        j["me_role"] = usr["role"]
                    if not q.get("rev"):
                        j["since"] = store.since(usr, q.get("id"))
                        j["threads"] = store.thread_list(q.get("id"), j["text"], usr)
                        if ai_review.allowed(store, usr, q["id"]):
                            j["ai_review"] = store.cfg.get("ai_review", {}).get("provider")
                        j.update(mentions.picker(store, usr, q["id"]))
                        if features.enabled(store.cfg, "part_maintainers"):
                            j["section_owners"] = part_maintainers.owners(store, q["id"], j["text"])
                        store.known.setdefault(q.get("id"), {"version": j["version"], "by": None, "at": review.now(), "external": False})
                    return self.send(200, j)
                if u.path == "/api/proposal":
                    return self.send(200, store.proposal_status(usr, q.get("id"), q.get("lang"), q.get("paper")))
                if u.path == "/api/copy":
                    return self.send(200, store.copy_status(usr, q.get("label")))
                if u.path == "/api/poll":
                    return self.send(200, store.poll(usr, q.get("id")))
                if u.path == "/api/bib":
                    store.resolve(q.get("id"), usr)
                    return self.send(200, store.bib(q.get("id")))
                if u.path == "/api/checks":
                    store.resolve(q.get("id"), usr)
                    return self.send(200, store.checks(q.get("id")))
                if u.path == "/api/asks":
                    try:
                        return self.send(200, store.asks(q.get("id"), usr))
                    except Api as e:
                        if e.code == 404 and "not set up" in e.msg:
                            return self.send(200, {"enabled": False})
                        raise
                if u.path == "/api/asset":
                    store.resolve(q.get("id"), usr)
                    f = store.asset(q.get("id"), q.get("p"))
                    return self.send(200, f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")
                if u.path == "/api/history":
                    return self.send(200, store.history(q.get("id"), usr))
                if u.path == "/api/diff":
                    if "base" in q:
                        return self.send(200, store.compare(q.get("id"), q["base"], q.get("rev"), usr))
                    return self.send(200, store.diff(q.get("id"), q.get("rev"), usr))
                if u.path == "/api/blame":
                    return self.send(200, store.blame(q.get("id"), usr))
                if u.path == "/api/publish":   # the dry run: what would be published, and the check
                    return self.send(200, store.publish(q.get("id"), usr, q.get("message"), dry=True))
                if u.path.startswith("/api/"):
                    raise Api(404, "Unknown call")
                rel = "index.html" if u.path in ("/", "") else u.path.lstrip("/")
                f = (STATIC / rel).resolve()
                if STATIC not in f.parents or not f.is_file():
                    raise Api(404, "Not found")
                ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                if ctype.startswith("text/") or ctype.endswith("javascript"):
                    ctype += "; charset=utf-8"
                content = f.read_bytes()
                if f == STATIC / "index.html":
                    content = brand_shell(content.decode("utf-8")).encode("utf-8")
                if copy_landing:
                    info = store.copy_info(usr, q.get("paper", ""))
                    if not info or not info["copy"]:
                        raise Api(404, "Not found")
                    fid = info["copy"] + "/" + info["doc"]
                    _, _, path = store.resolve(fid, usr)
                    rows = comments.paragraphs(store.document(fid, path))
                    content = account_ui.copy_reader(content, rows, q.get("lang") == "fa", info)
                return self.send(200, content, ctype)
            except Api as e:
                self.send(e.code, {"error": e.msg, **e.extra})
            except Exception as e:  # keep the service alive
                sys.stderr.write(f"Editor GET failed: {type(e).__name__}\n")
                self.send(500, {"error": PUBLIC_500})

        def try_guest(self):
            """The button on the entry page: a sandbox guest, signed in at once, opened on the practice document. Nothing about the
            visitor is stored: the limit is one counter for everybody, not per address."""
            sc = store.sandbox
            if not sc:
                raise Api(404, "Unknown call")
            if int(self.headers.get("Content-Length", "0")) > 2000:
                raise Api(413, "Too large")
            if not limits.ok(("try",), sc["per_minute"]):
                return self.notice("Many people are trying the editor right now. Wait a minute and try again.", 429)
            try:
                uid, token, name = sandbox.create(sc, store.review_dir)
            except ValueError:
                return self.notice("The practice space is full for now. Try again later today.", 503)
            usr, cookie = auth.redeem(token)
            pre = self.prefix()
            secure = "; Secure" if accounts.DB or (self.headers.get("X-Forwarded-Proto") == "https" or pre) else ""
            ck = f"osos_ed={cookie}; Path={pre or ''}/; HttpOnly; SameSite=Lax; Max-Age={int(sc['hours'] * 3600)}{secure}"
            return self.send(303, b"", "text/plain", [("Set-Cookie", ck), ("Location", (pre or "") + "/#" + sc["root"].replace(" ", "%20") + "/" + sandbox.START)])

        def do_POST(self):
            try:
                self.guard()
                path = urlparse(self.path).path
                if self.path == mcp_agent.PATH:
                    return mcp_agent.receive(self, store)
                if "Authorization" in self.headers:
                    if self.path != "/api/agent/draft" or not accounts.DB:
                        raise Api(403, "Agent credentials are draft-only")
                    if self.headers["Authorization"].startswith("Bearer assistant."):
                        import assistant_drafts
                        return assistant_drafts.receive(self, store)
                if match := public_copies.ROUTE.fullmatch(path):
                    return self.paper_request("copies", public_copies, match)
                if path.startswith("/account/") and not limits.ok(("account", self.client()), 90):
                    raise Api(429, "Slow down")
                if path == "/account/propose/":
                    if not limits.ok(("patch-post",), 240):
                        raise Api(429, "Slow down")
                    import platform_proposals
                    return platform_proposals.page(self, urlparse(self.path), store.cfg)
                if match := paper_release.ROUTE.fullmatch(path):
                    return self.paper_request("edition", paper_release, match)
                if match := proposal_page.ROUTE.fullmatch(path):
                    return self.paper_request("proposal", proposal_page, match)
                if path.startswith("/account/"):
                    return account_ui.page(self, urlparse(self.path), store, Api)
                if path.startswith("/api/"):
                    self.collaboration_target(path, {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()})
                if accounts.DB and path == "/api/agent/draft":
                    key = self.headers["Authorization"]
                    d = self.json_body(MAX_BYTES)
                    project, text = d.get("project"), d.get("text")
                    if (not isinstance(project, str) or project not in store.roots or project in wlf.SECTIONS
                            or proposals.forbidden(project, store.roots[project], store.projects.get(project))
                            or not isinstance(text, str) or not text.strip()
                            or not accounts.draft(auth.h(key[7:]), project, text)):
                        raise Api(403, "Draft refused")
                    return self.send(201, {"ok": True})
                if "Authorization" in self.headers:
                    raise Api(403, "Agent credentials are draft-only")
                if self.path == "/api/item-browse":
                    if not limits.ok(("item-browse", self.client()), 90) or not limits.ok(("item-browse",), 2400):
                        raise Api(429, "Slow down")
                    import scale_live
                    return scale_live.respond(self)
                if path == "/api/join/claim":
                    return self.claim_invitation()
                if path == "/api/join/inbox":
                    return self.join_inbox()
                if path in REPORT_ROUTES:
                    return self.reader_reports(path)
                if path == "/api/collab/write":
                    self.internal()
                    d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", "0")), MAX_BYTES * 2)) or b"{}")
                    return self.send(200, store.collab_write(d.get("id"), d.get("text", ""), d.get("base_version"), d.get("base_text"), d.get("uids") or [], d.get("owners")))
                if path == "/try":
                    return self.try_guest()
                usr = self.user()
                if not usr:
                    raise Api(401, "Not signed in")
                origin = self.headers.get("Origin")
                if path == "/api/leave":
                    if not limits.ok(("leave", usr["id"]), 30):
                        raise Api(429, "Slow down")
                    # sendBeacon cannot add headers: the cookie plus the origin check above stand in for them
                    d = self.json_body(10000)
                    if d.get("id"):
                        store.resolve(d["id"], usr)
                        store.flush(d["id"], usr["id"])
                        store.mark_seen(usr, d["id"])
                    store.presence.pop(usr["id"], None)
                    return self.send(200, {"ok": True})
                if self.headers.get_all("X-OSOS-Editor") != ["1"]:
                    raise Api(403, "Missing header")
                if path == "/api/logout":
                    auth.sign_out(self.session_cookie())
                    if usr.get("account"):
                        return self.send(200, {"ok": True}, headers=[account_ui.set_cookie(account_ui.SESSION, "", 0)])
                    return self.send(200, {"ok": True}, headers=[
                        ("Set-Cookie", f"osos_ed=; Path={self.prefix()}/; Max-Age=0; HttpOnly; SameSite=Lax")])
                n = int(self.headers.get("Content-Length", "0"))
                size = MAX_BYTES * 2 if path in ("/api/save", "/api/merge", "/api/copyupdate", "/api/latex") else 256_000
                d = self.json_body(size)
                if any(key in d and not isinstance(d[key], str) for key in ("id", "label", "root", "copy", "paper", "doc")):
                    raise Api(400, "Invalid request")
                if path == "/api/following":
                    if not isinstance(d, dict) or set(d) - {"action", "url", "version"}:
                        raise Api(400, "Invalid request")
                if usr.get("account") and path not in ("/api/copy", "/api/comments"):
                    label = d.get("root") if path == "/api/guest" else (d.get("id") or "").partition("/")[0]
                    if label:
                        store.scoped_user(usr, label)
                        if not store.can_open(usr, label):
                            raise Api(403, "Unavailable project")
                self.collaboration_target(path, d)
                if features.identity(usr).ai:
                    raise Api(403, "Agent credentials are draft-only")
                if usr["role"] == "co_writer" and path in (
                        "/api/save", "/api/guest", "/api/decide", "/api/changedecide", "/api/changeundo",
                        "/api/publish", "/api/promote", "/api/inbox/decide", "/api/paragraph-restore"):
                    raise Api(403, "A co-writer may only edit the section draft")
                if path == "/api/guest":
                    if usr["role"] != "author" or usr.get("guest"):
                        raise Api(403, "Only the author can invite guests")
                    if not limits.ok(("guest", usr["id"]), 20, 3600):
                        raise Api(429, "Too many invitations in an hour")
                    role = d.get("role") if d.get("role") in auth.ROLES else "reviewer"
                    root = d.get("root")
                    if root not in store.roots or not store.can_open(usr, root):
                        raise Api(400, "Open a document first: a guest is invited to the project of the open document")
                    uid, token = auth.create_guest(role, roots=[root], start=d.get("start"))
                    return self.send(200, {"id": uid, "pseudonym": "Invited contributor" if usr.get("account") else pseudonym.get(root, uid), "role": role, "root": root, "token": token})
                if not (limits.ok(("presence", usr["id"]), 120) if path == "/api/presence"
                        else limits.ok(("w", usr["id"]), 60)):
                    raise Api(429, "Too many changes in a minute. Wait a few seconds.")
                if path == "/api/latex":
                    if d.get("action") not in ("compile", "sync", "rename", "add", "upload", "start", "draft", "propose"):
                        raise Api(400, "Unknown request")
                    return self.send(200, latex_write.request(store, usr, d, Api, refresh=self.user))
                if path in ("/api/follow", "/api/following"):
                    self.member_budget("following", usr)
                    if (origin != "https://" + self.headers.get("Host", "")
                            or self.headers.get_content_type() != "application/json"):
                        raise Api(403, "Bad origin or content type")
                    module = for_you if path == "/api/following" else following
                    return self.send(200, module.request(store, usr, d, True, Api))
                if path in ("/api/inbox/decide", "/api/inbox/read"):
                    self.member_budget("inbox", usr)
                if path == "/api/inbox/decide":
                    if not decisions.enabled(store):
                        raise Api(404, "Not found")
                    if not stewards.grant(store, usr):
                        require_decider(usr)
                    elif accounts.DB and not isinstance(usr, auth.PersonSession):
                        raise Api(403, "Human session required")
                    limit = 65536 if stewards.active(store) else 8192
                    if (not origin or self.headers.get_content_type() != "application/json" or not 0 < n <= limit
                            or self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length")) != 1):
                        raise Api(400, "Check the decision")
                    try:
                        decisions.submit(store, usr, d, self.session_cookie())
                    except PermissionError:
                        raise Api(403, "Human author and current review required")
                    except LookupError:
                        raise Api(409, "Refresh and review the current group")
                    except (ValueError, TypeError):
                        raise Api(400, "Check the decision and reason")
                    return self.send(200, {"ok": True})
                if path == "/api/ai-review":
                    if (origin != "https://" + self.headers.get("Host", "")
                            or self.headers.get_content_type() != "application/json" or n > 2048):
                        raise Api(403, "Bad review request")
                    return self.send(200, ai_review.request(store, usr, d, self.user, Api))
                if path == "/api/paragraph-restore":
                    return self.send(200, paragraph_restore.request(store, usr, d, True, Api))
                if path in ("/api/assignment", "/api/proposal-link"):
                    return self.send(200, paper_tasks.update(store, usr, path, d, Api, require_decider))
                if path == "/api/inbox/read":
                    if not inbox.available(store, usr):
                        raise Api(404, "Not found")
                    if (not origin or self.headers.get_content_type() != "application/json"
                            or not isinstance(d, dict) or set(d) != {"event"}
                            or not isinstance(d["event"], str) or not re.fullmatch("[0-9a-f]{64}", d["event"])):
                        raise Api(400, "Check the event")
                    result = inbox.project(store, usr, d["event"])
                    for row in result["yours"] + result["waiting"]:
                        if row.get("event") == d["event"]:
                            return self.send(200, row)
                    if result["errors"]:
                        raise Api(503, "Retry")
                    raise Api(404, "Not found")
                if path == "/api/comments":
                    return self.send(200, comments.request(store, usr, d, True, Api))
                if path == "/api/presence":
                    store.report(usr, d.get("id"), d.get("para"), d.get("section"))
                    out = store.poll(usr, d.get("id"))
                    return self.send(200, out)
                if path == "/api/save":
                    return self.send(200, store.save(d.get("id"), d.get("text", ""), d.get("base_version"), d.get("base"), usr,
                                                     d.get("message"), bool(d.get("force")), bool(d.get("named"))))
                if path == "/api/ask":
                    return self.send(200, store.ask(d.get("id"), usr, d))
                if path == "/api/askread":
                    return self.send(200, store.ask_read(d.get("id"), usr, d.get("rid")))
                if path == "/api/copyupdate":
                    return self.send(200, store.copy_update(usr, d))
                if path == "/api/copy":
                    act = d.get("action")
                    if act == "git": return self.send(200, git_sync.sync(store, usr, d, SAVE_LOCK, Api))
                    if act == "start": return self.send(200, store.copy_start(usr, d.get("doc"), d.get("paper")))
                    if act == "discard": return self.send(200, store.copy_discard(usr, d.get("label")))
                    if act in ("check", "send"): return self.send(200, store.send_change(usr, d))
                    raise Api(400, "Unknown action")
                if path == "/api/thread":
                    if (d.get("id") or "").partition("/")[0] in store.latex:
                        with store.lock:
                            result = store.thread_action(d.get("id"), usr, d)
                        return self.send(200, result)
                    return self.send(200, store.thread_action(d.get("id"), usr, d))
                if path == "/api/publish":
                    return self.send(200, store.publish(d.get("id"), usr, d.get("message"), dry=not d.get("write")))
                if path == "/api/promote":
                    return self.send(200, store.promote(d.get("id"), usr, d.get("tid") or "", d.get("title"), d.get("addresses"), bool(d.get("write"))))
                if path == "/api/claim-assess":
                    review_session.assess(store, usr, d, Api)
                    return self.send(200, {"ok": True})
                if path == "/api/changedecide":
                    result = store.change_decide(d.get("id"), usr, d)
                    return self.send(200, {"ok": True} if "review_revision" in d else result)
                if path == "/api/changeundo":
                    return self.send(200, store.change_undo(d.get("id"), usr, d.get("token")))
                if path == "/api/decide":
                    return self.send(200, store.decide_many(d.get("id"), usr, [(x["tid"], x["status"], x.get("reason")) for x in d.get("items", [])], d.get("shown")))
                if path == "/api/seen":
                    store.resolve(d.get("id"), usr)
                    store.mark_seen(usr, d.get("id")); return self.send(200, {"ok": True})
                if path == "/api/merge":
                    return self.send(200, store.merge(d.get("id"), d.get("base", ""), d.get("mine", ""), usr))
                raise Api(404, "Unknown call")
            except Api as e:
                self.send(e.code, {"error": e.msg, **e.extra})
            except Exception as e:
                sys.stderr.write(f"Editor POST failed: {type(e).__name__}\n")
                self.send(500, {"error": PUBLIC_500})

    return H


stopping = threading.Event()


def run_collab(store, port):
    """The live-typing service (Node, in a container because this computer has no Node) is started and watched by this process,
    so the editor's own systemd unit runs everything: no extra unit. Set "collab_start": false in config.json to run it yourself."""
    name = f"osos-collab-{store.collab_port}"
    # third-party npm code with host networking: it sees only its own code, its modules and the secret, as an ordinary user, read-only
    cmd = (f"docker rm -f {name} >/dev/null 2>&1; exec docker run --rm --name {name} --network host --user {os.getuid()}:{os.getgid()} "
           f"--read-only --cap-drop ALL --security-opt no-new-privileges --memory 1g --pids-limit 200 "
           f"-v {HERE}/collab:/app/collab:ro -v {HERE}/node_modules:/app/node_modules:ro -v {store.secret_file}:/secret:ro "
           f"-e PORT={store.collab_port} -e PY=http://127.0.0.1:{port} -w /app node:22-slim node collab/server.mjs")

    def watch():
        while True:
            if stopping.is_set():
                return
            p = subprocess.Popen(["sg", "docker", "-c", cmd])
            p.wait()
            if stopping.is_set():
                return
            sys.stderr.write(f"live typing service stopped (exit {p.returncode}); restarting in 3 s\n"); sys.stderr.flush()
            time.sleep(3)
    threading.Thread(target=watch, daemon=True).start()
    return name


def stop_collab(name):
    if name:
        subprocess.run(["sg", "docker", "-c", f"docker stop -t 15 {name}"], capture_output=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int)
    ap.add_argument("--config", default=str(HERE / "config.json"))
    a = ap.parse_args()
    if not accounts.DB and not os.getenv("OSOS_EDITOR_USERS") and os.getenv("OSOS_EDITOR_STRICT") == "1":
        ap.error("Set OSOS_EDITOR_DB. JSON requires an explicit test fixture.")
    cfg = load_config(a.config)
    pin_public_tree(cfg)
    join_requests.upgrade_stored(accounts.DB)
    port = a.port or cfg["port"]
    store = Store(cfg)
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(store, port, cfg.get("public_host", "ososcience.duckdns.org")))
    if accounts.DB and notify.mail_enabled(store):
        threading.Thread(target=notify.worker, args=(store,), daemon=True).start()
    threading.Thread(target=store.ticker, daemon=True).start()
    collab = run_collab(store, port) if cfg.get("collab_start", True) and (HERE / "collab" / "server.mjs").exists() else None

    def bye(*_):
        def down():   # in a thread so this process keeps answering while the live service makes its last writes
            try:
                stopping.set()
                stop_collab(collab)
                store.flush()
            finally:
                os._exit(0)
        threading.Thread(target=down, daemon=True).start()
    signal.signal(signal.SIGTERM, bye)
    print(f"OSOS editor on http://127.0.0.1:{port}/  roots: {', '.join(f'{k}={v}' for k, v in store.roots.items())}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        bye(); time.sleep(40)


if __name__ == "__main__":
    main()
