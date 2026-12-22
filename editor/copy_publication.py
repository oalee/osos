"""Private records for first looks and independent projects. Caller holds the editor save lock."""
import json
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import unicodedata

import accounts
import contributions
import features
import identity
import marks
import proposals
import review


class Refused(Exception):
    def __init__(self, status, en, fa):
        self.status, self.en, self.fa = status, en, fa


MISSING = (404, "Not found", "پیدا نشد")
PRIVATE = (422, "Privacy check failed or unavailable. Kept private. Remove private details and try again.",
           "بررسی حریم خصوصی انجام نشد یا موفق نبود. خصوصی ماند. اطلاعات خصوصی را حذف کنید و دوباره تلاش کنید.")
STALE = (409, "This save has changed. Check again.", "این ذخیره تغییر کرده است. دوباره بررسی کنید.")
# Strip record references in released source as well as additions. Never turn
# a Markdown destination, filesystem path or editor anchor into a public link.
INTERNAL = re.compile(r"\b(?:[a-z]+-\d+|[ucsx][0-9a-f]{6,}|[cs](?=[a-z0-9]*\d)[a-z0-9]{4,8}|[0-9a-f]{7,64})\b", re.I)
PATH = re.compile(r"(?:file:|[a-z]:\\|(?<!\w)(?:~?/|\.\.?/)|\\\\)\S+", re.I)


def words(store, text):
    body = store.without_metadata(text)
    result = []
    for block in proposals.blocks(body)[0]:
        plain = store.plain(block)
        plain = re.sub(r'https?://\S+', '', plain)
        plain = re.sub(r"\S*[a-zA-Z0-9_.-]/[a-zA-Z_.-]\S*", "…", plain)
        plain = INTERNAL.sub("…", PATH.sub("…", plain))
        if plain:
            result.append(plain)
    return result


def safe_label(value, size=160):
    try:
        if isinstance(value, str) and not INTERNAL.search(value) and identity.public(value, size):
            return value.strip()
    except identity.Refused:
        pass
    raise Refused(*PRIVATE)


def scan(store, *values):
    if not store.privacy_ready() or any(store.privacy_warn(v) for v in values):
        raise Refused(*PRIVATE)


def space(store, slug):
    matches = [sp for _, sp in contributions.spaces(store)
               if sp["slug"] == slug and not proposals.forbidden(sp["path"], store.proposals["dir"])
               and not sp.get("plain")]
    if len(matches) != 1 or not accounts.enabled():
        raise Refused(*MISSING)
    return matches[0]


def source(sp, version):
    if type(version) is not int or not 1 <= version <= sp["released_version"]:
        raise Refused(*MISSING)
    return marks.clean(proposals.released_text(dict(sp, released_version=version)))


def projects(store):
    path = store.review_dir / "independent-papers.json"
    return json.loads(path.read_text("utf-8")) if path.exists() else {}


def save_project(store, item):
    rows = projects(store)
    rows[item["branch"]] = item
    marks.atomic(store.review_dir / "independent-papers.json", json.dumps(rows).encode())


def records(store, sp, own=False, *, select=None):
    data = projects(store) if own else proposals.load(store.review_dir)
    return {key: c for key, c in data.items() if c.get("root") == sp["label"]
            and c.get("slug") == sp["slug"] and c.get("kind") == ("independent" if own else "paper")
            and not c.get("wlf_text") and (select is None or select(c))
            and proposals.paper_location(store.proposals, sp, c, released=True)}


def mine(store, sp, user, own):
    if sp["label"] not in dict(contributions.papers(store, user)):
        raise Refused(*MISSING)
    return next(((key, c) for key, c in records(store, sp, own).items()
                 if c["uid"] == user["id"]), (None, None))


def revision(c):
    if proposals.forbidden(c["dir"], c.get("root_path"), c["doc"]):
        raise Refused(*MISSING)
    return proposals._git(c["dir"], "rev-parse", "HEAD").stdout.strip()


def read(c, head):
    if not head or proposals.forbidden(c["dir"], c.get("root_path"), c["doc"]):
        raise Refused(*MISSING)
    text = proposals.show(c["dir"], head, c["doc"])
    if not text.strip():
        raise Refused(*MISSING)
    if c["kind"] == "independent":
        return marks.clean(text)
    return marks.clean(review.strip(text, accept=True))


def eligible(db, uid, label):
    person = identity.person(db, uid)
    if not person or label in person["blocked_papers"] or db.execute(
            "SELECT 1 FROM self_registered WHERE uid=? AND removed", (uid,)).fetchone():
        return None
    return person


def visible(store, sp, own, state="public", *, include_hidden=False, handle=None, query=""):
    import safety
    if own and not features.enabled(store.cfg, "own_paper_from_this"):
        return

    def candidate(c):
        e = c.get("edition")
        return (c.get("visibility") == state and e and (handle is None or handle == e["handle"])
                and (not query or query.casefold() in
                     " ".join((e["pen"], e["handle"], c.get("title", ""))).casefold()))

    with accounts.connect() as db:
        for key, c in records(store, sp, own, select=candidate).items():
            e = c["edition"]
            if state == "public" and (not c.get("public_head") or c["public_head"] != e["head"]
                                      or not e.get("passed_by") or e["passed_by"] == c["uid"]):
                continue
            if state == "public" and not include_hidden and safety.blocked(db, c):
                continue
            person = eligible(db, c["uid"], sp["label"])
            if state == "public" and person and person.get("test"):
                continue
            if (person and person["account"] == e["handle"] and identity.valid_handle(e["handle"])
                    and person["name"] == e["pen"] and e["version"] <= sp["released_version"]):
                yield key, dict(c, edition=dict(e, test_account=person.get("test", False)))


def first_looks(store, user, scopes):
    if features.enabled(store.cfg, "public_copies"):
        for label, sp in contributions.spaces(store):
            if label in scopes:
                count = sum(c["uid"] != user["id"] for own in (False, True)
                            for _, c in visible(store, sp, own, "held"))
                if count:
                    yield sp, count


def proposal(store, sp, c, head):
    # A member's submission only enters the paper's threads after admission.
    if c["kind"] != "paper":
        return None
    threads = store.threads.load(sp["label"] + "/" + sp["doc"])
    return next((row for row in threads.values() if row.get("kind") == "change" and row.get("number")
                 and row.get("branch") == c["branch"] and row.get("uid") == c["uid"]
                 and row.get("head") == head and row["status"] != "held"), None)


def visibility(store, sp, key, c, state, user, *, decline=False):
    """Clear consent first. A failed scan or a withdrawn hold leaves no readable snapshot."""
    def put(**changes):
        if c["kind"] == "independent":
            save_project(store, dict(c, **changes))
        else:
            updated = proposals.update_entry(store.review_dir, key, **changes)
            if not updated:
                raise Refused(*MISSING)
            store.copies[key] = updated

    if state == "public" or decline:
        if (sp["label"] not in contributions.moderators(store, user) or user["id"] == c["uid"]
                or c.get("visibility") != "held"):
            raise Refused(*MISSING)
    if state == "public":
        edition = dict(c["edition"])
    else:
        if c["uid"] != user["id"] and not decline:
            raise Refused(*MISSING)
        put(visibility="private", public_head=None, edition=None)
        if state == "private":
            return
        if c["kind"] == "paper":
            store.flush(label=key)
        edition = dict(version=c.get("base_version"), head=revision(c),
                       pen=user["name"], handle=user["account"], date=review.now(),
                       stamp=secrets.token_urlsafe(24))

    try:
        head = edition["head"]
        base = source(sp, edition["version"])
        text = read(c, head)
        safe_label(edition["pen"])
        if not identity.valid_handle(edition["handle"]):
            raise Refused(*PRIVATE)
        if state == "held":
            # Never consult the working branch to date a public edition.
            changed = proposals._git(c["dir"], "log", "-1", "--format=%cI", head, "--", c["doc"]).stdout.strip()
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}T[0-9:+-]+", changed):
                edition["changed"] = max(changed, c.get("created") or "")
        change = proposal(store, sp, c, head)
        if state == "held" and change:
            edition["proposal"] = change["id"]
            edition["proposal_title"] = change["title"]
        scan(store, text, base, edition["pen"], c.get("title", ""), c.get("based", ""),
             edition.get("proposal_title", ""))
        edition["count"] = len(proposals.units("\n\n".join(words(store, base)),
                                               "\n\n".join(words(store, text)), str))
    except Refused:
        put(visibility="private", public_head=None, edition=None)
        raise
    fields = dict(visibility=state, edition=edition, public_head=head if state == "public" else None)
    if state == "public":
        edition["passed_by"] = user["id"]
    put(**fields)


def asset(sp, version, name):
    """Only operator-listed data files at the chosen release tag, never a checkout."""
    if (not re.fullmatch(r"(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.(?:png|jpe?g|webp|bib)", name)
            or proposals.forbidden(name)):
        raise Refused(*MISSING)
    ref = f"refs/tags/paper/{sp['slug']}/v{version}:./{name}"
    result = subprocess.run(["git", "-C", str(sp["main"]), "show", ref], capture_output=True)
    if result.returncode or not result.stdout:
        raise Refused(*MISSING)
    return result.stdout


def original_credit(store, sp, version):
    original = source(sp, version)
    body = store.without_metadata(original)
    meta = {}
    if body != original:
        front = original[:-len(body)] if body else original
        import yaml
        try:
            meta = yaml.safe_load("\n".join(front.strip().splitlines()[1:-1])) or {}
        except yaml.YAMLError:
            raise Refused(*MISSING)
        if not isinstance(meta, dict):
            raise Refused(*MISSING)
    settings = store.cfg["proposals"]["papers"][sp["label"]].get("origins", {}).get(str(version), {})
    heading = re.match(r"^#\s+([^\n]+)", body.lstrip())
    original_title = safe_label(settings.get("title") or meta.get("title") or (heading and heading[1]))
    by = safe_label(settings.get("by") or meta.get("author"))
    based = f'Based on “{original_title}”, version {version}, by {by}.'
    return based, original_title, body, heading, meta, settings


def initial_files(store, sp, version, title, intent):
    based, original_title, body, heading, meta, settings = original_credit(store, sp, version)
    licence = meta.get("license") or settings.get("license")
    if (not isinstance(licence, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9. +_-]{0,64}", licence)
            or (INTERNAL.search(licence) and not re.fullmatch(r"CC(?:0|-BY(?:-SA)?)-[1-9]\.[0-9]", licence))):
        raise Refused(422, "Check the original licence before starting.", "ابتدا مجوز متن اصلی را بررسی کنید.")
    title, intent = safe_label(title), safe_label(intent, 350)

    def norm(s):
        return " ".join(unicodedata.normalize("NFKC", s).casefold().split())

    if norm(title) in {norm(original_title), norm(heading[1]) if heading else ""}:
        raise Refused(422, "Choose a title different from the original.", "عنوانی متفاوت از عنوان اصلی انتخاب کنید.")
    if heading:
        body = body.lstrip()[heading.end():].lstrip()
    scan(store, title, intent, based, body, licence)
    readme = (f"# {title}\n\n{based}\n\nA separate paper. The original authors have not reviewed or approved it.\n\n"
              f"{intent}\n\nLicence: {licence}\n\nManuscript: paper.md\n")
    files = {"README.md": readme.encode(), "paper.md": body.encode()}
    for name in settings.get("files", []):
        files[name] = asset(sp, version, name)
    return based, licence, files


def commit(path, pen, message, files=("paper.md",)):
    proposals._git(path, "add", "--", *files)
    proposals._git(path, "commit", "-q", "-m", message,
                   env=dict(GIT_AUTHOR_NAME=pen, GIT_AUTHOR_EMAIL="writer@osos.local",
                            GIT_COMMITTER_NAME="OSOS editor", GIT_COMMITTER_EMAIL="editor@osos.local"))


def create_project(store, sp, user, version, title, intent):
    if mine(store, sp, user, True)[1]:
        raise Refused(*STALE)
    with accounts.connect() as db:
        new = db.execute("SELECT 1 FROM self_registered WHERE uid=?", (user["id"],)).fetchone()
    if new and not any(row.get("uid") == user["id"] and row.get("kind") == "suggestion"
                       and row.get("change") and row["status"] == "accepted"
                       for label, paper in contributions.papers(store, user)
                       for row in store.threads.load(label + "/" + paper["doc"]).values()):
        raise Refused(403, "First have a proposed change accepted.", "نخست باید یک تغییر پیشنهادی شما پذیرفته شود.")
    based, licence, files = initial_files(store, sp, version, title, intent)
    key = secrets.token_hex(16)
    path = Path(store.proposals["dir"]) / "_papers" / key
    if proposals.forbidden(path) or not proposals.canonical(path):
        raise Refused(*MISSING)
    contributions.copy_budget(user, store.review_dir)
    path.mkdir(mode=0o700, parents=True)
    try:
        proposals._git(path, "init", "-q", "-b", "main")
        for name, data in files.items():
            (path / name).parent.mkdir(exist_ok=True, parents=True)
            (path / name).write_bytes(data)
        commit(path, user["name"], "Start a separate paper", files)
        # No editable manuscript field supplies the title, credit, owner or source.
        item = dict(kind="independent", branch=key, dir=str(path), uid=user["id"],
                    root=sp["label"], slug=sp["slug"], base_version=version, doc="paper.md",
                    created=review.now(), title=title.strip(), based=based, license=licence, visibility="private")
        save_project(store, item)
    except Exception:
        shutil.rmtree(path)
        raise
    return item


def save_body(c, user, text, saved):
    if (c["kind"] != "independent" or c["uid"] != user["id"] or not text.strip()
            or revision(c) != saved or marks.clean(text) != text):
        raise Refused(*STALE)
    path = Path(c["dir"])
    if read(c, saved) != text:
        contributions.copy_budget(user, path, text)
        marks.atomic(path / "paper.md", text.encode())
        commit(path, user["name"], "Revise manuscript")
