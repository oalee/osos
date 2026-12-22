#!/usr/bin/env python3
"""OSOS "say something" service: the message box of the case page (docs/CORE-EXPERIENCE.md section 3, task T4).

    python3 say/server.py [--port 8140] [--pending /home/al/claude/osos-say/pending.jsonl]

POST /say   one message from a reader: {project, part, kind, text, name?, website?}. No account, no cookies, no tracking.
POST /say   {kind:"join", pen, track, area, text, contact?, website?} goes only to the separate private owner inbox.
GET  /say?join  availability and UTC ISO week counts only. Preview stays closed.
GET  /say   {"ok": true}: the box asks this first; if it gets no answer it shows "Writing to the author opens soon".
GET  /say?invite=TOKEN   {"ok": true, "invite": {pseudonym, field, question}} for a valid personal invite (docs/PLAN-2026-12-11-CHIP-IN.md);
                         {"ok": true} alone when the token is not valid. Sets the invite's first-opened time (local file only).
POST /say with project "reply": a reply on a record, ONLY with a valid invite token: {project:"reply", part:"<scope>/<id>", kind: wrong|missing|agree,
                         text, proposed?, version?, invite}. No valid invite: 403 and nothing is stored. kind "undo" (part = message id) takes
                         the guest's own waiting reply back out of the queue.
POST /say with project "open": writing that is open to everyone, no invite (docs/PLAN-2026-12-11-PROFILES-IDEAS.md section 8): {project:"open",
                         part:"<record id>" (an idea or feature may name an area/<id> or infrastructure/<id> instead), kind: comment|idea|feature|topic|offer, text,
                         title? (idea, feature), link?: answers|relates-to|builds-on, area? and persona? (idea, feature), pen?}. "pen" is a random
                         token the reader may choose to keep; the public name is derived from it ("Quiet Heron 4821"), so one reader keeps one name
                         with no account. The answer gives id, pseudonym and pen. kind "undo" (part = message id, same pen) takes it back.
                         Only when site/chipin.yml open_writing says so for this site (--site preview|live); else 403 and nothing is stored.
GET  /say?mine=PEN       {"ok": true, "open": bool, "waiting": [{id, part, kind, title}]}: what this reader sent that still waits for review.
                         More kinds (docs/DESIGN-2026-12-12-CONTRIBUTE.md section 9, ticket W1): challenge (source?), edit (field, base, old, new; text = why),
                         problem (title; part = the record it is about, or "new"), solution (title; part = the problem), reason (side for|against|depends,
                         source?; part = the solution, idea or proposal), metoo (no words; part = the problem), answer (state, reason; part = a record the
                         pen owns, target? = the contribution answered), report (code; part = the contribution). Each kind has its own switch.
GET /say?mine=PEN also gives "outcomes" (what the reviewer did: state seen|published|returned|not-published, a reason code and note, never the words),
                         "returned" (a returned draft, to open again in the form), "answer_days" and "paused_until" (docs/DESIGN-2026-12-12-CONTRIBUTE.md
                         section 5.1, ticket W2). Outcomes live in outcomes.jsonl beside the queue (chmod 600, same backup folder), 90 days.
Binds to 127.0.0.1 only; the site's Caddy would forward /say here once the author has said yes (not yet).

PRIVACY: messages wait in a private queue file OUTSIDE every Git repository (chmod 600). Nothing is published until the
author presses Approve in the dashboard. The client address is used only for the rate limit, in memory; it is never
written to disk and never logged. The honeypot field "website" is hidden from people; a robot that fills it gets a
normal-looking answer and nothing is stored.
LIMITS: sixth message in one minute from one address is refused (429); text 2000 characters, name 60; body 8 KB;
queue 500 messages; 30 per pen per day and 120 in all per hour (above that only pens with something already published may write: slow
mode); 500 characters for a reason, 4000 each for the old and new text of an edit. These counters are in memory only (a pen's hash, never an address).
"""
import argparse, collections, fcntl, hashlib, json, os, re, sys, threading, time
from datetime import datetime
from urllib.parse import parse_qsl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

if __package__:
    from . import join_requests, receipts, status_page, note_form, findings, notes, discussion, journeys, request_guard, record_writing
else:
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import join_requests, receipts, status_page, note_form, findings, notes, discussion, journeys, request_guard, record_writing

PENDING = join_requests.DEFAULT_PENDING
INVITES = None            # private invites file (tools/chipin.py); default: invites.json next to the queue
REPLY_KINDS = {"wrong", "missing", "agree"}
OPEN_KINDS = {"comment", "idea", "feature", "topic", "offer", "challenge", "edit", "problem", "solution", "reason", "metoo", "answer", "report", "proposal"}
OPEN_TITLED = {"idea", "feature", "topic", "problem", "solution"}
SIDES = {"for", "against", "depends"}
ANSWER_STATES = {"merged", "merged-with-changes", "linked", "answered", "not-merged", "not-linked", "declined"}
ANSWER_NEEDS_REASON = {"not-merged", "not-linked", "declined"}
REPORT_CODES = {"names-a-person", "could-identify-you", "advertisement", "insult-or-threat", "off-record", "already-said"}
MAX_REASON, MAX_EDIT = 500, 4000
PROPOSAL_FIELDS = ("problem", "why", "want", "show", "cost", "sources", "risks", "questions", "connects")   # the nine questions of docs/proposal-template.md, in its order
MAX_PROPOSAL_FIELD = 6000
MAX_EDIT_BODY = 24576     # an edit carries two texts of up to 4000 characters; every other kind stays within MAX_BODY
PER_PEN_DAY, PER_HOUR = 30, 120
CHIPIN = None             # path of the chipin.yml to obey (--chipin); default site/chipin.yml
CONTRIB = None            # path of the public contributions.yml (--contrib); default site/map/contributions.yml
OPEN_LINKS = {"answers", "relates-to", "branch", "builds-on"}
OPEN_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,119}$")
PEN = re.compile(r"^[A-Za-z0-9_-]{16,80}$")
SITE = "live"             # which switch of site/chipin.yml open_writing this server obeys (--site)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REC = re.compile(r"^[a-z0-9][a-z0-9-]{0,59}/[A-Za-z0-9][A-Za-z0-9._-]{0,59}$")
KINDS = {"remark", "wrong", "build"}
PROBLEM_KINDS = {"metoo", "view", "buildon", "newproblem"}   # project "problems": part = problem id (or "new"), optional target = proposal slug, title for a new problem
MAX_BODY, MAX_TEXT, MAX_NAME, MAX_QUEUE = 8192, 2000, 60, 500
PER_MINUTE = 5            # five are accepted, the sixth within 60 seconds is refused
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,59}$")
PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._#:-]{0,59}$")
HITS = collections.defaultdict(collections.deque)   # address -> times; memory only
LOCK = threading.Lock()
PEN_DAY = {}              # (pen hash, day) -> count; memory only
HOUR = collections.deque()   # times of the messages accepted in the last hour; memory only


def pen_day_over(ph, now):
    day = now.strftime("%Y-%m-%d")
    with LOCK:
        for k in [k for k in PEN_DAY if k[1] != day]:
            PEN_DAY.pop(k, None)
        return PEN_DAY.get((ph, day), 0) >= PER_PEN_DAY


def hour_over():
    t = time.monotonic()
    with LOCK:
        while HOUR and t - HOUR[0] > 3600:
            HOUR.popleft()
        return len(HOUR) >= PER_HOUR


def count_accepted(ph, now):
    with LOCK:
        key = (ph, now.strftime("%Y-%m-%d"))
        PEN_DAY[key] = PEN_DAY.get(key, 0) + 1
        HOUR.append(time.monotonic())


def open_kinds(*, include_paused=False):
    """the kinds of writing that are open on this site: the list under open_writing in site/chipin.yml for --site, read at each request
    (no restart). Written `{preview: [comment, idea], live: []}`; the older `true` means every kind, `false` or a missing line none."""
    try:
        with open(CHIPIN or os.path.join(ROOT, "site", "chipin.yml"), encoding="utf-8") as stream:
            txt = stream.read()
    except OSError:
        return set()
    if SITE == "live" and chipin_value("receipt_lookup") != "true":
        return set()
    m = re.search(r"^open_writing:\s*\{([^}]*)\}", txt, re.M)
    v = re.search(r"\b%s:\s*(true|false|\[[^\]]*\])" % re.escape(SITE), m.group(1)) if m else None
    if not v:
        return set()
    kinds = (set(OPEN_KINDS) if v.group(1) == "true" else
             {k.strip().strip("'\"") for k in v.group(1)[1:-1].split(",")} & OPEN_KINDS)
    if include_paused:
        return kinds
    try:
        return kinds.difference(notes.meter.pauses(notes.settings(CHIPIN)))
    except (AttributeError, KeyError, ValueError, TypeError, OSError):
        return kinds.intersection({"report"})


def open_on():
    """is any writing open to everyone on this site?"""
    return bool(open_kinds())


_PUB = {"mtime": None, "names": set(), "owners": {}}


def published():
    """(names that have something published, {record id: its `by`}) from the public contributions.yml; re-read when the file changes"""
    path = CONTRIB or os.path.join(ROOT, "site", "map", "contributions.yml")
    try:
        mt = os.stat(path).st_mtime
        if mt != _PUB["mtime"]:
            import yaml
            data = yaml.safe_load(open(path, encoding="utf-8")) or {}
            names, owners = set(), {}
            for rows in data.values():
                for r in rows if isinstance(rows, list) else []:
                    if isinstance(r, dict) and r.get("by"):
                        names.add(r["by"])
                        if r.get("id"):
                            owners[str(r["id"])] = r["by"]
            _PUB.update(mtime=mt, names=names, owners=owners)
    except (OSError, ImportError, ValueError):
        _PUB.update(mtime=None, names=set(), owners={})
    return _PUB["names"], _PUB["owners"]


def pen_name(pen):
    """the public name of a pen: two words and four digits from its hash; the pen itself is never stored"""
    sys.path.insert(0, os.path.join(ROOT, "editor"))
    import pseudonym                                  # only its word lists
    h = hashlib.sha256(("name:" + pen).encode()).digest()
    return "%s %s %04d" % (pseudonym.ADJ[h[0] % len(pseudonym.ADJ)], pseudonym.ANIMAL[h[1] % len(pseudonym.ANIMAL)], int.from_bytes(h[2:4], "big") % 10000)


OUTCOME_DAYS = 90
OUTCOME_STATES = {"published", "returned", "not-published"}


def outcomes_path(pending=None):
    return os.path.join(os.path.dirname(pending or PENDING), "outcomes.jsonl")


def add_outcome(pending, pen_hash, mid, kind, part, state, code="", note="", ref="", receipt_hash="", credit="", *, day=None, sent=None, link=""):
    """one line per thing the reviewer did, with NO words of the sender; the caller holds the queue lock"""
    row = {"id": mid, "pen": pen_hash, "kind": kind, "part": part, "state": state, "code": code, "note": note, "ref": ref,
           "date": day or datetime.now().strftime("%Y-%m-%d")}
    if link:
        row["link"] = link
    if sent:
        row["sent"] = sent
    if receipt_hash:
        row.update(receipt_hash=receipt_hash, credit=credit)
    fd = os.open(outcomes_path(pending), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.chmod(outcomes_path(pending), 0o600)


def old_date(d, today=None):
    try:
        return (datetime.strptime(str(d)[:10], "%Y-%m-%d") - (today or datetime.now())).days < -OUTCOME_DAYS
    except ValueError:
        return True


def prune(pending=None, today=None):
    """drop outcomes, and returned drafts, older than 90 days"""
    pending = pending or PENDING
    lock = open(pending + ".lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        for path, dated in ((outcomes_path(pending), lambda m: m.get("date")), (pending, lambda m: m.get("returned_on"))):
            try:
                with open(path, encoding="utf-8") as source:
                    rows = [line for line in source if line.strip()]
            except OSError:
                continue
            keep = []
            for l in rows:
                try:
                    m = json.loads(l)
                except ValueError:
                    keep.append(l); continue
                if dated(m) and old_date(dated(m), today):
                    continue
                keep.append(l)
            if len(keep) != len(rows):
                fd = os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.writelines(keep)
                os.replace(path + ".tmp", path)
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN); lock.close()


def outcomes_of(pen_hash):
    out = []
    try:
        for line in open(outcomes_path(), encoding="utf-8"):
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("pen") == pen_hash:
                out.append({k: m.get(k, "") for k in ("id", "kind", "part", "state", "code", "note", "ref", "date")})
    except OSError:
        pass
    return out[-50:]


def waiting_of(pen_hash, returned=False):
    """what this pen sent that waits for review (returned=True: the drafts the reviewer sent back instead)"""
    out = []
    try:
        for line in open(PENDING, encoding="utf-8"):
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("project") == "open" and m.get("pen") == pen_hash and bool(m.get("returned")) == returned:
                row = {"id": m.get("id"), "part": m.get("part"), "kind": m.get("kind"), "title": m.get("title", ""), "text": m.get("text", "")[:(2000 if returned else 200)], "area": m.get("area", ""), "persona": m.get("persona", "")}
                if returned:
                    row.update({k: m[k] for k in ("link", "source", "side", "field", "base", "old", "new") if k in m}); row["note"] = m["returned"]
                else:
                    row["seen"] = bool(m.get("seen"))
                out.append(row)
    except OSError:
        pass
    return out[-50:]


def chipin_value(key):
    try:
        with open(CHIPIN or os.path.join(ROOT, "site", "chipin.yml"), encoding="utf-8") as stream:
            txt = stream.read()
    except OSError:
        return ""
    m = re.search(r"^%s:[ \t]*[\"']?([^\"'\n#]*)" % re.escape(key), txt, re.M)
    return m.group(1).strip() if m else ""


def paused_until():
    """the day writing opens again, when the reviewer is away (site/chipin.yml paused_until, YYYY-MM-DD), else ''"""
    v = chipin_value("paused_until")
    try:
        return v if datetime.strptime(v, "%Y-%m-%d").date() > datetime.now().date() else ""
    except ValueError:
        return ""


def answer_days():
    try:
        return notes.promise(notes.settings(CHIPIN))
    except (AttributeError, KeyError, ValueError, TypeError, OSError):
        return 0


def take_back_open(mid, pen_hash):
    lock = open(PENDING + ".lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        try:
            rows = [l for l in open(PENDING, encoding="utf-8") if l.strip()]
        except OSError:
            return False
        keep = []
        for l in rows:
            try:
                m = json.loads(l)
            except ValueError:
                keep.append(l); continue
            if not (m.get("id") == mid and m.get("pen") == pen_hash and m.get("project") == "open"):
                keep.append(l)
        if len(keep) == len(rows):
            return False
        tmp = PENDING + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.writelines(keep)
        os.replace(tmp, PENDING)
        return True
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN); lock.close()


def token_hash(tok):
    return hashlib.sha256(str(tok).encode()).hexdigest()


def invite_file():
    return INVITES or os.path.join(os.path.dirname(PENDING), "invites.json")


def find_invite(tok, touch=False):
    """the active invite whose token this is, or None. touch: record first-opened and last-seen (in the private file only)."""
    tok = str(tok or "")
    if not 16 <= len(tok) <= 80:
        return None
    lock = open(invite_file() + ".lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        try:
            rows = json.load(open(invite_file(), encoding="utf-8"))
        except (OSError, ValueError):
            return None
        h = token_hash(tok)
        for r in rows:
            if r.get("hash") == h and not r.get("revoked"):
                if touch:
                    now = datetime.now().strftime("%Y-%m-%d %H:%M")
                    r["first_opened"] = r.get("first_opened") or now
                    r["last_seen"] = now
                    tmp = invite_file() + ".tmp"
                    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                    with os.fdopen(fd, "w", encoding="utf-8") as f:
                        json.dump(rows, f, indent=1, ensure_ascii=False)
                    os.replace(tmp, invite_file())
                return r
        return None
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN); lock.close()


def take_back(mid, invite_id):
    """remove the guest's own waiting reply from the queue; True when it was there"""
    lock = open(PENDING + ".lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        rows = [json.loads(l) for l in open(PENDING, encoding="utf-8") if l.strip()]
        keep = [m for m in rows if not (m.get("id") == mid and m.get("invite") == invite_id and m.get("project") == "reply")]
        if len(keep) == len(rows):
            return False
        with open(PENDING, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in keep))
        os.chmod(PENDING, 0o600)
        return True
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN); lock.close()


def clean(s, limit):
    s = "".join(c for c in str(s) if c in "\n\t" or ord(c) >= 32)
    return s.strip()[:limit]


def limited(addr, cap=None):
    now = time.monotonic()
    with LOCK:
        if addr not in HITS and len(HITS) >= 5000:
            for k in [k for k, v in HITS.items() if not v or now - v[-1] > 60]:
                HITS.pop(k, None)
            if len(HITS) >= 5000:
                return True
        q = HITS[addr]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= (cap or PER_MINUTE):
            return True
        q.append(now)
    return False


def store(msg):
    try:
        with notes.locked(PENDING, True) as rows:
            if len(rows) >= MAX_QUEUE:
                return False
            notes.persist(PENDING, rows, msg, None)
        return True
    except (OSError, OverflowError, ValueError):
        return False


class H(BaseHTTPRequestHandler):
    server_version = "say"

    def send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def addr(self):
        return request_guard.client(self)

    def receipt_post(self, n):
        if self.path != '/say?note' and (limited("lookup:" + self.addr(), 60) or limited("lookup", 600)):
            return self.send(429, {"error": "Please try later."})
        if (self.headers.get_content_type() != 'application/x-www-form-urlencoded'
                or self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1
                or self.headers.get('Sec-Fetch-Site', 'same-origin') != 'same-origin'):
            return self.send(403, {"error": "Same site only."})
        lang = 'en'
        try:
            raw = self.rfile.read(n)
            if len(raw) != n:
                raise ValueError
            data = join_requests.unique(parse_qsl(raw.decode(), keep_blank_values=True,
                                                   strict_parsing=True, max_num_fields=16, errors="strict"))
            if self.path == '/say?note':
                return note_form.respond(self, PENDING, CHIPIN, SITE, limited, data)
            lang = 'fa' if data.pop('lang', '') == 'fa' else 'en'
            if self.path == '/say?join-form':
                if SITE != 'live' or chipin_value('receipt_lookup') != 'true' or not join_requests.enabled():
                    return self.send(403, {"enabled": False})
                if limited(self.addr()):
                    return self.send(429, {"error": "Please try later."})
                values, track = join_requests.validate(dict(data, kind='join'))
                code = receipts.issue()
                if not values['website'] and not join_requests.Inbox(PENDING).submit(values, track, receipts.digest(code)):
                    return self.send(429, {"error": "Please try later."})
                return status_page.send(self, status_page.page(lang, answer_days(), code=code, issued=True))
            action = data.pop('action', 'show')
            extended = chipin_value("journeys") == "true"
            followups = extended and notes.editor_journeys()
            text = data.pop("text", "")
            if action in ("appeal", "remove-name") and followups:
                if limited(self.addr()):
                    return self.send(403, {})
            elif action not in ("show", "confirm", "withdraw"):
                raise ValueError()
            if set(data) != {"code"}:
                raise ValueError()
            code = data['code']
            row = receipts.lookup(PENDING, code, undo=action == 'withdraw',
                                  can_withdraw=chipin_value('receipt_withdraw') == 'true')
            if extended and row.get("state") == "unknown" and receipts.digest(code):
                with journeys.ledger(PENDING) as db:
                    if __package__:
                        from . import support
                    else:
                        import support
                    key = receipts.digest(code)
                    row = (support.status(db, key, action == "withdraw", chipin_value("receipt_withdraw") == "true")
                           or journeys.check_result(db, key) or row)
                    if row["state"] == "unknown" and chipin_value("paper_reports") == "true":
                        if __package__:
                            from . import paper_reports
                        else:
                            import paper_reports
                        paper_reports.schema(db)
                        undo = action == "withdraw" and chipin_value("receipt_withdraw") == "true"
                        row = paper_reports.status(db, receipts.digest(code), undo) or row
            if extended and row.get("state") in ("accepted", "answered", "declined"):
                with journeys.ledger(PENDING) as db:
                    row = journeys.extend(db, receipts.digest(code), row, action, text)
                # Preserve earlier outcomes and completed removals when the
                # editor stops accepting new follow-ups.
                if not followups:
                    row.pop("request", None)
            return status_page.send(self, status_page.page(lang, answer_days(), row, code=code, confirm=action == 'confirm'))
        except (ValueError, KeyError, OSError, join_requests.sqlite3.Error):
            return status_page.send(self, status_page.page(lang, answer_days(), {'state': 'unavailable'}), 400)

    def discussion(self, n=None):
        if not discussion.enabled(CHIPIN, SITE):
            return self.send(403, {"enabled": False})
        if limited("discussion:" + self.addr(), 60) or n is not None and limited(self.addr()):
            return self.send(429, {"ok": False})
        try:
            if n is None:
                query = self.path.partition("&")[2]
                args = join_requests.unique(parse_qsl(query, strict_parsing=True, max_num_fields=2))
                item = discussion.target(args["item"])
                if args["lang"] not in ("en", "fa"):
                    raise ValueError()
                with discussion.queue(PENDING) as db:
                    html = discussion.render(db, item, args["lang"])
                return self.send(200, {"html": html})
            if (n > MAX_BODY or self.headers.get("Transfer-Encoding")
                    or len(self.headers.get_all("Content-Length", [])) != 1
                    or self.headers.get_content_type() != "application/json"
                    or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"
                    or self.headers.get("X-OSOS-Discussion") != "1"):
                return self.send(403, {"ok": False})
            raw = self.rfile.read(n)
            if len(raw) != n:
                raise ValueError
            data = json.loads(raw.decode(), object_pairs_hook=join_requests.unique)
            if not isinstance(data, dict):
                raise ValueError()
            item = discussion.target(data.pop("item"))
            if paused_until():
                return self.send(503, {"ok": False})
            with discussion.queue(PENDING, write=True) as db:
                discussion.submit(db, item, data)
            return self.send(202, {"ok": True})
        except (ValueError, KeyError, RecursionError):
            return self.send(400, {"ok": False})
        except (OverflowError, OSError, join_requests.sqlite3.Error):
            return self.send(503, {"ok": False})

    def do_GET(self):
        if self.path.split("?")[0].rstrip("/") == "/say":
            q = self.path.partition("?")[2]
            if q.partition("&")[0] == "discussion":
                return self.discussion()
            if q.partition('&')[0] in ('note', 'note='):
                return note_form.respond(self, PENDING, CHIPIN, SITE, limited)
            if q in ('join-form', 'join-form&lang=en', 'join-form&lang=fa'):
                if SITE != 'live' or chipin_value('receipt_lookup') != 'true' or not join_requests.enabled():
                    return self.send(403, {"enabled": False})
                return status_page.send(self, status_page.intake('fa' if q.endswith('=fa') else 'en', answer_days()))
            if q == "join":
                return self.join()
            m = re.search(r"(?:^|&)invite=([A-Za-z0-9_-]{16,80})(?:&|$)", q)
            inv = find_invite(m.group(1), touch=True) if m and not limited("g" + self.addr(), 60) else None
            if inv:
                return self.send(200, {"ok": True, "invite": {"pseudonym": inv.get("pseudonym", ""), "field": inv.get("field", ""), "profile": inv.get("profile", ""),
                                                              "question": inv.get("question") or {}, "id": inv.get("id", "")}})
            mm = re.search(r"(?:^|&)mine=([A-Za-z0-9_-]{16,80})(?:&|$)", q)
            if mm and not limited("g" + self.addr(), 60):
                return self.mine(mm.group(1))
            return self.send(200, {"ok": True, "open": open_on(), "kinds": sorted(open_kinds()), "answer_days": answer_days(), "paused_until": paused_until()})
        self.send(404, {"error": "not found"})

    def mine(self, pen):
        prune()
        return self.send(200, {"ok": True, "open": open_on(), "kinds": sorted(open_kinds()), "name": pen_name(pen), "waiting": waiting_of(token_hash(pen)),
                                      "returned": waiting_of(token_hash(pen), True), "outcomes": outcomes_of(token_hash(pen)),
                                      "answer_days": answer_days(), "paused_until": paused_until()})

    def join(self, data=None):
        if SITE != "live" or not join_requests.enabled():
            return self.send(503, {"enabled": False, "error": "Ask to join is not open yet."})
        try:
            if data is None:
                if limited("join-status:" + self.addr(), 60):
                    return self.send(429, {"error": "Please try later."})
                return self.send(200, {"enabled": True, "weeks": join_requests.Inbox(PENDING).public()})
            if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1:
                return self.send(400, {"error": "Check request length."})
            if self.headers.get_content_type() != "application/json":
                return self.send(415, {"error": "Send JSON."})
            values, track = join_requests.validate(data)
            if not values["website"] and not join_requests.Inbox(PENDING).submit(values, track):
                return self.send(429, {"error": "Please try later."})
            return self.send(200, {"ok": True})
        except ValueError:
            return self.send(400, {"error": "Check the join request fields."})
        except (OSError, join_requests.sqlite3.Error):
            return self.send(503, {"error": "Requests unavailable."})

    def do_POST(self):
        if "Authorization" in self.headers:
            return self.send(403, {"error": "Draft credentials cannot send."})
        if self.path.split("?")[0].rstrip("/") != "/say" and self.path != "/contribute/status/":
            return self.send(404, {"error": "not found"})
        upload = self.path == '/say?note' and self.headers.get_content_type() == 'multipart/form-data'
        if not request_guard.framed(self.headers, findings.MAX_BODY if upload else MAX_EDIT_BODY):
            return self.send(413, {"error": "That message is too long."})
        host = self.headers.get("Host", "")
        local = bool(re.fullmatch(r"(?:localhost|127[.]0[.]0[.]1)(?::[0-9]+)?", host))
        if not request_guard.same_origin(self.headers, local=local):
            return self.send(403, {"error": "Same site only."})
        n = int(self.headers["Content-Length"])
        try:
            if upload:
                readers = findings.READERS
                if not readers.acquire(blocking=False):
                    return self.send(429, {"ok": False})
                try:
                    return note_form.respond(self, PENDING, CHIPIN, SITE, limited, multipart_length=n)
                finally:
                    readers.release()
            if self.path == '/say?discussion':
                return self.discussion(n)
            if self.path in ('/say?note', '/say?status', '/say?join-form', '/contribute/status/'):
                return self.receipt_post(n)
            if self.headers.get_content_type() != "application/json":
                return self.send(415, {"ok": False})
            raw = self.rfile.read(n)
            if len(raw) != n:
                raise ValueError
            d = json.loads(raw.decode() or "{}", object_pairs_hook=join_requests.unique)
            if not isinstance(d, dict) or ("deliverables" in d and not isinstance(d["deliverables"], list)):
                raise ValueError
            json.dumps(d, ensure_ascii=False).encode("utf-8")
        except (ValueError, RecursionError):
            return self.send(400, {"error": "That could not be read."})
        if set(d) == {'mine'} and isinstance(d['mine'], str) and PEN.fullmatch(d['mine']):
            if limited('g' + self.addr(), 60):
                return self.send(429, {"error": "Please try later."})
            return self.mine(d['mine'])
        if n > MAX_BODY and clean(d.get("kind", ""), 20) not in ("edit", "proposal"):
            return self.send(413, {"error": "That message is too long."})
        if limited(self.addr()):
            return self.send(429, {"error": "Too many messages in a minute. Please wait a little and send again."})
        if d.get("kind") == "join":
            return self.join(d)
        now = datetime.now()
        if clean(d.get("website", ""), 200):           # honeypot: looks like success, stores nothing
            return self.send(200, {"ok": True, "time": now.strftime("%H:%M")})
        project, part, kind = (clean(d.get(k, ""), 60) for k in ("project", "part", "kind"))
        if any("wlf" in clean(v, 400).lower() for v in (project, part, d.get("target", ""))):
            return self.send(404, {"error": "Not found."})
        if kind in ("reason", "answer", "metoo") and (
                os.getenv("OSOS_MADE_BY", "person") != "person" or d.get("ai") or d.get("ai_model")
                or d.get("role") in ("ai", "agent") or d.get("made_by") in ("ai", "agent")
                or isinstance(d.get("flags"), dict) and d["flags"].get("ai")):
            return self.send(403, {"error": "A person must send this."})
        if project == "problems" and kind == "newproblem" and record_writing.handoff(self, "problem"):
            return
        if project == "problems" and kind in ("newproblem", "metoo") and chipin_value("journeys") == "true":
            return self.send(409, {"project":"open", "kind":"problem" if kind == "newproblem" else "metoo",
                                   "url":"/say"})
        if project in ("note", "discussion"):  # reserved for the plain, switch-gated receipt route
            return self.send(403, {"enabled": False})
        if project == "reply":
            return self.reply(d, clean(d.get("part", ""), 60), kind, now)
        if project == "open":
            return self.open(d, clean(d.get("part", ""), 120), kind, now)
        text, name = clean(d.get("text", ""), MAX_TEXT), clean(d.get("name", ""), MAX_NAME)
        inv = find_invite(clean(d.get("invite", ""), 80)) if d.get("invite") else None   # an invited reviewer writes as her made-up name, and the message is tied to her invite (J9)
        if inv:
            name = inv.get("pseudonym", "")
        problem = project == "problems"
        if not SLUG.match(project) or not PART.match(part) or kind not in (PROBLEM_KINDS if problem else KINDS):
            return self.send(400, {"error": "That could not be read."})
        extra = {}
        if problem:
            target, title = clean(d.get("target", ""), 60), clean(d.get("title", ""), 120)
            if target and not SLUG.match(target):
                return self.send(400, {"error": "That could not be read."})
            if kind == "newproblem":
                if part != "new" or len(title) < 4 or len(text) < 10:
                    return self.send(400, {"error": "Please write a short title and one sentence."})
                extra["title"] = title
            elif kind == "metoo":
                text = ""                            # a me-too carries no words
            elif len(text) < 2:
                return self.send(400, {"error": "Please write a few words."})
            if target and kind == "buildon":
                extra["target"] = target
        elif len(text) < 2:
            return self.send(400, {"error": "Please write a few words."})
        msg = {"id": os.urandom(6).hex(), "time": now.strftime("%Y-%m-%d %H:%M"), "project": project, "part": part,
               "kind": kind, "text": text, "name": name}
        if inv:
            msg["invite"] = inv.get("id", "")
        sub = clean(d.get("sub", ""), 40)                  # the part of a record a comment or challenge is about (a deliverable row, a block of a study)
        if sub and re.match(r"^[A-Za-z0-9._#:-]+$", sub) and kind in ("comment", "challenge", "reason"):
            msg["sub"] = sub
        msg.update(extra)
        if not store(msg):
            return self.send(503, {"error": "The box is full for now. Please try again later."})
        self.send(200, {"ok": True, "time": now.strftime("%H:%M")})

    def reply(self, d, part, kind, now):
        inv = find_invite(clean(d.get("invite", ""), 80))
        if not inv:                                    # a reply needs a personal invite; the box for everyone stays closed
            return self.send(403, {"error": "This link is not valid any more. Please ask the author for a new one."})
        if kind == "undo":
            ok = take_back(part, inv.get("id"))
            return self.send(200 if ok else 404, {"ok": ok})
        text, proposed = clean(d.get("text", ""), MAX_TEXT), clean(d.get("proposed", ""), MAX_TEXT)
        if not REC.match(part) or kind not in REPLY_KINDS:
            return self.send(400, {"error": "That could not be read."})
        if kind != "agree" and len(text) < 2:
            return self.send(400, {"error": "Please write a few words."})
        msg = {"id": "r-" + os.urandom(6).hex(), "time": now.strftime("%Y-%m-%d %H:%M"), "project": "reply", "part": part, "kind": kind,
               "text": text, "name": "", "pseudonym": inv.get("pseudonym", ""), "invite": inv.get("id", ""),
               "version": clean(d.get("version", ""), 40)}
        if proposed and kind == "wrong":
            msg["proposed"] = proposed
        if not store(msg):
            return self.send(503, {"error": "The box is full for now. Please try again later."})
        self.send(200, {"ok": True, "time": now.strftime("%H:%M"), "id": msg["id"], "pseudonym": msg["pseudonym"]})

    def open(self, d, part, kind, now):
        kinds = open_kinds(include_paused=True)
        if not kinds:
            return self.send(403, {"error": "Writing is not open yet."})
        pen = clean(d.get("pen", ""), 80)
        if not PEN.match(pen):
            pen = os.urandom(18).hex()
        ph = token_hash(pen)
        if kind == "undo":
            ok = take_back_open(part, ph)
            return self.send(200 if ok else 404, {"ok": ok})
        if not OPEN_PART.match(part) or ".." in part or kind not in OPEN_KINDS:
            return self.send(400, {"error": "That could not be read."})
        if kind not in kinds:
            return self.send(403, {"error": "This kind of writing is not open yet."})
        if kind != "report":
            try:
                until = max(paused_until(), notes.meter.pauses(notes.settings(CHIPIN)).get(kind, ""))
            except (AttributeError, KeyError, ValueError, TypeError, OSError):
                return self.send(503, {"error": "Please keep your draft."})
            if until:
                return self.send(503, {"error": "Writing is paused until %s. Please keep your draft." % until,
                                       "paused_until": until})
        if kind in ("idea", "problem") and record_writing.handoff(self, kind):
            return
        text, title, link = clean(d.get("text", ""), MAX_TEXT), clean(d.get("title", ""), 140), clean(d.get("link", ""), 20)
        name = pen_name(pen)
        extra = {}
        if kind in OPEN_TITLED and len(title) < 4:
            return self.send(400, {"error": "Please write it in one sentence."})
        if kind in ("comment", "challenge", "reason") and len(text) < 2:
            return self.send(400, {"error": "Please write a few words."})
        if kind == "challenge":
            text = text[:MAX_TEXT]
            extra["source"] = clean(d.get("source", ""), 300)
        elif kind == "reason":
            text = text[:MAX_REASON]
            side = clean(d.get("side", ""), 10)
            if side not in SIDES:
                return self.send(400, {"error": "Please say whether it is for, against or depends."})
            extra["side"] = side
            extra["source"] = clean(d.get("source", ""), 300)
        elif kind == "edit":
            old, new = clean(d.get("old", ""), MAX_EDIT), clean(d.get("new", ""), MAX_EDIT)
            fld, base = clean(d.get("field", ""), 40), clean(d.get("base", ""), 60)
            if not fld or not re.match(r"^[A-Za-z0-9._#:-]+$", fld) or (base and not re.match(r"^[A-Za-z0-9._-]+$", base)):
                return self.send(400, {"error": "That could not be read."})
            if not new or new == old:
                return self.send(400, {"error": "Please change some words."})
            text = text[:200]                              # the one line of why
            extra.update({"field": fld, "base": base, "old": old, "new": new})
        elif kind == "proposal":
            # a draft proposal for an idea (part): title, the nine answers, deliverables as rows (what, how will we know, by when)
            if len(title) < 4:
                return self.send(400, {"error": "Please give the proposal a short name."})
            fields = {f: clean(d.get(f, ""), MAX_PROPOSAL_FIELD) for f in PROPOSAL_FIELDS}
            rows = []
            for r in (d.get("deliverables") or [])[:12]:
                if isinstance(r, dict) and clean(r.get("title", ""), 140):
                    rows.append({"title": clean(r.get("title", ""), 140), "criterion": clean(r.get("criterion", ""), 300), "due": clean(r.get("due", ""), 40)})
            if not fields["want"] and not fields["problem"]:
                return self.send(400, {"error": "Please say what you want to do, or what problem you see."})
            text = ""
            extra.update({"fields": fields, "deliverables": rows, "at_risk": bool(d.get("at_risk"))})
        elif kind == "metoo":
            text = ""                                      # a me-too carries no words
            if any(m["part"] == part and m["kind"] == "metoo" for m in waiting_of(ph)):
                return self.send(200, {"ok": True, "duplicate": True, "pseudonym": name, "pen": pen})
        elif kind == "answer":
            state, reason = clean(d.get("state", ""), 30), clean(d.get("reason", ""), MAX_REASON)
            if state not in ANSWER_STATES or (state in ANSWER_NEEDS_REASON and len(reason) < 2):
                return self.send(400, {"error": "Please choose an answer and, if it is a no, give the reason."})
            target = clean(d.get("target", ""), 120)
            if target and (not OPEN_PART.match(target) or ".." in target):
                return self.send(400, {"error": "That could not be read."})
            owner = published()[1].get(part.rsplit("/", 1)[-1])
            if owner != name:                              # only the pen that owns the record may answer on it
                return self.send(403, {"error": "Only the person who wrote this record can answer on it."})
            text = ""
            extra.update({"state": state, "reason": reason})
            if target:
                extra["target"] = target
        elif kind == "report":
            code = clean(d.get("code", ""), 30)
            if code not in REPORT_CODES:
                return self.send(400, {"error": "Please choose a reason."})
            text = text[:300]
            extra["code"] = code
        if len(waiting_of(ph)) >= 20:
            return self.send(429, {"error": "Twenty of your messages are waiting for review. Please wait until some are read."})
        if pen_day_over(ph, now):
            return self.send(429, {"error": "You have sent many messages today. Please come back tomorrow."})
        if kind != "report" and hour_over() and name not in published()[0]:
            return self.send(429, {"error": "Writing is slowed for an hour. Please keep your draft and try again later."})
        msg = {"id": "o-" + os.urandom(6).hex(), "time": now.strftime("%Y-%m-%d"), "project": "open", "part": part, "kind": kind,
               "text": text, "name": "", "pseudonym": name, "pen": ph}
        if kind == "proposal":
            msg["title"] = title
        if kind in OPEN_TITLED:
            msg["title"] = title
            msg["link"] = link if link in OPEN_LINKS else ("answers" if kind == "solution" else "relates-to")
        if kind in ("idea", "feature"):       # the area an idea belongs to, and the kind of user a feature is for (ids from site/map/areas.yml and site/personas.yml)
            for f in ("area", "persona"):
                v = clean(d.get(f, ""), 40)
                if SLUG.match(v):
                    msg[f] = v
        msg.update(extra)
        code = receipts.issue()
        msg['receipt_hash'] = receipts.digest(code)
        if not store(msg):
            return self.send(503, {"error": "The box is full for now. Please try again later."})
        count_accepted(ph, now)
        self.send(200, {"ok": True, "id": msg["id"], "pseudonym": msg["pseudonym"], "pen": pen, "receipt": code})

    def log_message(self, *a):      # no access log: it would hold addresses
        pass


def main():
    global PENDING, INVITES, SITE, CHIPIN, CONTRIB
    ap = argparse.ArgumentParser()
    ap.add_argument("--invites", default=None, help="private invites file (default: invites.json next to the queue)")
    ap.add_argument("--port", type=int, default=8140)
    ap.add_argument("--pending", default=PENDING)
    ap.add_argument("--site", default="live", choices=["live", "preview"], help="which switch of site/chipin.yml open_writing to obey")
    ap.add_argument("--chipin", default=None, help="chipin.yml to obey (default site/chipin.yml; for tests)")
    ap.add_argument("--contrib", default=None, help="contributions.yml to read published names from (default site/map/contributions.yml; for tests)")
    a = ap.parse_args()
    CHIPIN, CONTRIB = a.chipin, a.contrib
    PENDING = a.pending
    INVITES = a.invites
    SITE = a.site
    join_requests.upgrade_stored(os.environ.get("OSOS_EDITOR_DB"))
    os.makedirs(os.path.dirname(PENDING), exist_ok=True)
    if not os.path.exists(PENDING):
        os.close(os.open(PENDING, os.O_CREAT | os.O_WRONLY, 0o600))
    ThreadingHTTPServer.daemon_threads = True
    print("say on http://127.0.0.1:%d" % a.port, flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()


if __name__ == "__main__":
    main()
