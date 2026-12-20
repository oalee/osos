"""Private reports. Call mutations inside journeys.ledger's immediate transaction."""
from datetime import date
import json
import os
from pathlib import Path
import re
import unicodedata

if __package__:
    from . import join_requests, notes, receipts, status_page
else:
    import join_requests, notes, receipts, status_page


def words(lang="en"):
    return status_page.words()[lang]["paper_reports"]


def public_paper(slug):
    return bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
                and "wlf" not in slug and "propaganda" not in slug)


def load(name):
    path = os.getenv(name)
    return json.loads(Path(path).read_text(), object_pairs_hook=join_requests.unique) if path else {}


def catalog():
    """Only operator-pinned public papers, numbered versions and aggregate recipes."""
    return {slug: spec for slug, spec in load("OSOS_REPORT_CATALOG").items()
            if public_paper(slug) and spec.get("public") is True and not spec.get("blind")}


def review_open(slug=None):
    papers = catalog()
    if not any(spec.get("versions") for key, spec in papers.items() if not slug or key == slug):
        return False
    flags = json.loads(notes.EDITOR.read_text(), object_pairs_hook=join_requests.unique)["features"]
    return all(flags.get(k) is True for k in ("journeys", "paper_reports", "inbox", "inbox_invited"))


def recipe(slug, key):
    item = catalog()[slug]["results"][key]
    if (not re.fullmatch(r"[a-z]+(?:-[a-z]+)*", key) or item["tier"] != "public aggregate"
            or not re.fullmatch(r"/en/(?:papers|projects)/(?:[a-z0-9-]+/)+", item["code"])
            or "wlf" in item["code"] or "propaganda" in item["code"]):
        raise ValueError
    for field in ("command", "expected", "duration", "statement"):
        safe_text(item[field])
    return item


def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS sheets(
        slug TEXT, version INTEGER, owner TEXT, pen TEXT, credit TEXT, body TEXT,
        answers TEXT, state TEXT, revision INTEGER, PRIMARY KEY(slug,version,owner))""")
    db.execute("""CREATE TABLE IF NOT EXISTS reproductions(
        receipt TEXT PRIMARY KEY, slug TEXT, result TEXT, statement TEXT, day TEXT,
        verdict TEXT, environment TEXT, output TEXT, difference TEXT, credit TEXT,
        actor TEXT, decision TEXT, summary TEXT)""")


def safe_text(value):
    if (not isinstance(value, str) or not status_page.public_text(value)
            or re.search(r"[<>@]|\b[A-Z]{1,6}-\d+\b|[\x00-\x1f]", value)):
        raise ValueError
    return value.strip()


def scanned(value, limit=900, optional=False):
    if not value and optional:
        return ""
    if len(value) > limit:
        raise ValueError
    value = safe_text(value)
    notes.scan(dict(text=value, source="", target="", credit="", ai_model=""))
    return value


def claims_for(slug, version):
    claims = catalog()[slug]["versions"][str(version)]
    if not isinstance(claims, list) or not 1 <= len(claims) <= 20 or version < 1:
        raise ValueError
    return [safe_text(c) for c in claims]


def points(slug, version, form, draft):
    claims = claims_for(slug, version)
    rows = [dict(kind="summary", text=scanned(form["summary"], optional=draft))]
    for i, claim in enumerate(claims):
        mark = form[f"mark{i}"]
        if mark not in words()["marks"] and not (draft and not mark):
            raise ValueError
        rows.append(dict(kind="claim", claim=claim, mark=mark,
                         text=scanned(form[f"note{i}"], optional=draft)))
    for line in form["comments"].splitlines():
        if line.strip():
            number, _, text = line.partition(" ")
            if not re.fullmatch("[1-9][0-9]{0,4}", number):
                raise ValueError
            rows.append(dict(kind="paragraph", number=int(number), text=scanned(text)))
    rows.append(dict(kind="mind", text=scanned(form["mind"], optional=draft)))
    return rows


def review(db, slug, version, owner, pen, form, *, profile=None):
    """Only the reviewer may edit a draft or change its credit before approval."""
    op, credit = form["op"], form["credit"]
    if not public_paper(slug) or credit not in words()["credits"]:
        raise ValueError
    if profile and credit != "named":
        raise ValueError
    pen = scanned(pen, 48) if credit == "named" else ""
    key = slug, version, owner
    old = db.execute("SELECT * FROM sheets WHERE slug=? AND version=? AND owner=?", key).fetchone()
    revision = int(form["revision"])
    if revision != (old["revision"] if old else 0):
        raise ValueError
    if op == "credit" and old and old["state"] == "sent":
        body = json.loads(old["body"])
        body[0].pop("profile", None)
        if profile:
            body[0]["profile"] = profile
        db.execute("""UPDATE sheets SET credit=?,pen=?,body=?,revision=revision+1
                      WHERE slug=? AND version=? AND owner=?""", (credit, pen, json.dumps(body), *key))
        return
    if op not in ("save", "send") or old and old["state"] != "draft":
        raise ValueError
    body = points(slug, version, form, op == "save")
    if profile:
        body[0]["profile"] = profile
    db.execute("INSERT OR REPLACE INTO sheets VALUES(?,?,?,?,?,?,?,?,?)",
               (*key, pen, credit, json.dumps(body), "{}", "draft" if op == "save" else "sent", revision+1))


def checked_answer(slug, action, value):
    if action == "changed":
        if not re.fullmatch(fr"/en/papers/{re.escape(slug)}/(?:versions/v[1-9]\d*|changes/[1-9]\d*)/", value):
            raise ValueError
    elif action == "unchanged":
        value = scanned(value)
    else:
        raise ValueError
    return dict(action=action, value=value)


def report(row):
    """Build the release candidate with no account, receipt or private metadata."""
    slug, version = row["slug"], row["version"]
    if not public_paper(slug) or row["state"] != "approved":
        return None
    body, answers = json.loads(row["body"]), json.loads(row["answers"])
    if ([p["claim"] for p in body if p["kind"] == "claim"] != claims_for(slug, version)
            or set(answers) != {str(i) for i in range(len(body))}):
        raise ValueError
    for i, point in enumerate(body):
        answer = answers[str(i)]
        point["answer"] = checked_answer(slug, answer["action"], answer["value"])
    credit = row["credit"]
    if credit == "count":
        return dict(credit=credit)
    if credit not in ("named", "unnamed"):
        raise ValueError
    profile = body[0].pop("profile", None)
    result = dict(credit=credit, points=body)
    if credit == "named":
        result["pen"] = scanned(row["pen"], 48)
        if profile:
            if not re.fullmatch(r"[a-z][a-z0-9-]{1,30}[a-z0-9]", profile) or re.fullmatch(
                    r"[ucsx][0-9a-f]{6,}|[a-z]+-[0-9]+|[0-9a-f]{7,}", profile):
                raise ValueError("Invalid public profile address")
            result["profile"] = profile
    return result


def answer(db, slug, actor, form):
    key = slug, int(form["version"]), form["owner"]
    row = db.execute("SELECT * FROM sheets WHERE slug=? AND version=? AND owner=?", key).fetchone()
    if (not row or row["state"] != "sent" or actor == row["owner"]
            or row["revision"] != int(form["revision"]) or not public_paper(slug)):
        raise ValueError
    answers = json.loads(row["answers"])
    state = "sent"
    if form["op"] == "answer":
        index = int(form["index"])
        if not 0 <= index < len(json.loads(row["body"])):
            raise ValueError
        answers[str(index)] = dict(checked_answer(slug, form["action"], form["value"]), actor=actor)
    elif form["op"] == "approve":
        state = "approved"
        if not report(dict(row, state=state)):
            raise ValueError
    else:
        raise ValueError
    db.execute("""UPDATE sheets SET answers=?,state=?,revision=revision+1
                  WHERE slug=? AND version=? AND owner=?""", (json.dumps(answers), state, *key))


def aggregate_line(value, limit, optional=False, *, environment=False):
    """Reject row-shaped data even when a sender flattens it into a single field."""
    value = unicodedata.normalize("NFKC", value)
    fields = re.sub(r"\b(python|linux|ubuntu|debian|windows|macos|r|node) +(?=\d)", r"\1",
                    value, flags=re.I) if environment else value
    if (not re.fullmatch(r"[\w .()+%-]*", value) or "_" in value
            or re.fullmatch(r" *[\w.-]+(?: +[+-]?\d+)+ *", fields)
            or re.search(r"\b\w+ +\d+ +\w+ +\d+\b", fields)
            or re.search(r"account|user|handle|screen.?name|profile|tweet|follower|\bid\b|\d{7}", value, re.I)):
        raise notes.Private
    return scanned(value, limit, optional)


def reproduce(db, slug, key, form):
    item = recipe(slug, key)
    if set(form) != {"verdict", "environment", "output", "difference", "pen"}:
        raise ValueError
    verdict = form["verdict"]
    if verdict not in words()["verdicts"]:
        raise ValueError
    environment = aggregate_line(form["environment"], 120, environment=True)
    difference = aggregate_line(form["difference"], 320, verdict == "same")
    pen = aggregate_line(form["pen"], 48, True)
    if pen and not all(c.isalpha() or c in " -" for c in pen):
        raise ValueError
    output = form["output"]
    if not (verdict == "failed" and not output or re.fullmatch(
            r"(?:[a-fA-F0-9]{64}|[+-]?\d{1,6}(?:\.\d{1,16})?%?)", output)):
        raise notes.Private
    notes.scan(dict(text=output, source="", target="", credit="", ai_model=""))
    if db.execute("SELECT count(*) FROM reproductions WHERE actor IS NULL").fetchone()[0] >= 500:
        raise OverflowError
    code = receipts.issue()
    db.execute("INSERT INTO reproductions VALUES(?,?,?,?,?,?,?,?,?,?,NULL,NULL,NULL)",
               (receipts.digest(code), slug, key, item["statement"], date.today().isoformat(),
                verdict, environment, output, difference, pen))
    return code


def decide(db, slug, actor, form):
    row = db.execute("SELECT * FROM reproductions WHERE slug=? AND receipt=? AND actor IS NULL",
                     (slug, form["receipt"])).fetchone()
    if not row or row["statement"] != recipe(slug, row["result"])["statement"]:
        raise ValueError
    decision = {"different": "error", "same": "confirmed", "failed": "task"}[row["verdict"]]
    summary = scanned(form["summary"], 400) if decision == "error" else ""
    if summary and any(row[k] and (row[k].casefold() == summary.casefold()
                                   or len(row[k]) >= 4 and row[k].casefold() in summary.casefold())
                       for k in ("difference", "environment", "credit", "output")):
        raise ValueError
    db.execute("UPDATE reproductions SET actor=?,decision=?,summary=? WHERE receipt=?",
               (actor, decision, summary, row["receipt"]))


def status(db, key, withdraw=False):
    row = db.execute("SELECT * FROM reproductions WHERE receipt=?", (key,)).fetchone()
    if not row:
        return None
    if not row["actor"]:
        if withdraw:
            db.execute("DELETE FROM reproductions WHERE receipt=?", (key,))
            return dict(state="withdrawn")
        return dict(state="sent", kind="reproduce", sent=row["day"], withdraw=True)
    return dict(state="answered", kind="reproduce", credit=row["credit"] if row["decision"] == "confirmed" else "",
                outcome=dict(note=row["summary"] or words()[row["decision"]],
                             link=f'/en/papers/{row["slug"]}/results/'))


def projection(db):
    """Offline export for human review. The static builder never opens this DB."""
    result = {}
    papers = catalog()
    for row in db.execute("SELECT * FROM sheets WHERE state='approved'"):
        slug = row["slug"]
        if slug in papers and (item := report(row)):
            paper = result.setdefault(slug, {})
            paper.setdefault("versions", {}).setdefault(str(row["version"]), []).append(item)
    for row in db.execute("SELECT * FROM reproductions WHERE actor IS NOT NULL"):
        slug, key = row["slug"], row["result"]
        if slug not in papers or row["decision"] == "task":
            continue
        if row["statement"] != recipe(slug, key)["statement"]:
            raise ValueError
        if row["decision"] == "error":
            item = dict(error=scanned(row["summary"], 400))
        else:
            item = dict(day=row["day"], pen=scanned(row["credit"], 48, True))
        group = result.setdefault(slug, {}).setdefault("results", {}).setdefault(
            key, dict(statement=row["statement"], reports=[]))
        group["reports"].append(item)
    return result
