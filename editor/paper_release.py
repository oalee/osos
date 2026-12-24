"""Private edition review. The only commit point is creation of the exact annotated tag.

Prepare the immutable decision, credits, artifacts and pending event in one private
SQLite transaction. They are invisible unless the tag points to that record's unique
tag object. Thus a crash on either side of update-ref leaves either a retryable
preparation or a complete receipt. Never put ledger data in the manuscript repo.
"""
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import difflib
import hashlib
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import sys
from urllib.parse import parse_qs

import yaml

import contributions
import features
import marks
import proposal_page
import proposals
import review


ROUTE = re.compile(r"/en/papers/([a-z0-9]+(?:-[a-z0-9]+)*)/release/(?:v([1-9][0-9]{0,8})(\.pdf|/))?")
STALE = "The paper or its review changed. Review the current edition again."


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def eligible(store, paper):
    return (features.enabled(store.cfg, "paper_release") and paper
            and paper == dict(contributions.spaces(store)).get(paper["label"])
            and sum(p["slug"] == paper["slug"] for p in store.review_papers.values()) == 1)


def authorize(store, user, slug, error):
    reader = proposal_page.paper_reader(store, user, slug, error)
    if not reader.member or reader.person.role(reader.paper["label"]) != "author" or not eligible(store, reader.paper):
        raise error(404, "Not found")
    store.require_decider(user, reader.fid)
    return reader.paper


def git(sp, *args, data=None):
    return subprocess.run(["git", "--no-replace-objects", *args], cwd=sp["main"], timeout=15,
                          input=data, capture_output=True, check=True).stdout.decode()


def tags(sp):
    prefix = "refs/tags/paper/" + sp["slug"] + "/"
    result = {}
    for line in git(sp, "for-each-ref", "--format=%(refname) %(objectname)", prefix).splitlines():
        ref, oid = line.split()
        if re.fullmatch(r"v[1-9][0-9]*", ref[len(prefix):]):
            result[int(ref[len(prefix)+1:])] = oid
    return result


def database(store):
    db = sqlite3.connect(store.review_dir / "editions.sqlite")
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS editions (
        operation TEXT PRIMARY KEY, actor TEXT NOT NULL, slug TEXT NOT NULL,
        revision TEXT NOT NULL, number INTEGER NOT NULL, oid TEXT UNIQUE NOT NULL,
        decision TEXT NOT NULL, credits TEXT NOT NULL, event TEXT NOT NULL,
        receipt TEXT NOT NULL, pdf BLOB NOT NULL, page TEXT NOT NULL)""")
    return closing(db)


def history(store, sp):
    if not eligible(store, sp) or not (store.review_dir / "editions.sqlite").exists():
        return []
    with database(store) as db:
        rows = list(db.execute("SELECT number, oid, credits FROM editions WHERE slug=? ORDER BY number",
                               (sp["slug"],)))
    current = tags(sp) if rows else {}
    return [row for row in rows if current.get(row["number"]) == row["oid"]]


def pin(store, sp, number):
    label = sp["label"]
    for target in (store.review_papers[label], store.proposals["spaces"][label],
                   store.cfg["proposals"]["papers"][label]):
        target["released_version"] = max(number, target.get("released_version", 0))


def restore(store):
    if features.enabled(store.cfg, "paper_release"):
        for sp in store.review_papers.values():
            if rows := history(store, sp):
                pin(store, sp, rows[-1]["number"])


def credit_map(store, sp):
    result = {}
    for row in history(store, sp):
        for edit in json.loads(row["credits"]):
            result.setdefault((edit["uid"], edit["change"], edit["part"]), row["number"])
    return result


def since(credits, change, parts):
    editions = {credits.get((change["uid"], change["id"], p["id"])) for p in parts
                if p["status"] in ("accepted", "partial")}
    return min(editions - {None}, default=None)


def edition(sp, oid, number, rec):
    from paper_versions import split_front
    text = git(sp, "show", f"{oid}:./{sp['doc']}")
    meta, _ = split_front(text)
    profile = yaml.safe_load(git(sp, "show", oid + ":data/profile.yml"))
    return text, dict(number=number, day=git(sp, "log", "-1", "--format=%as", oid).strip(),
                      title=meta.get("title") or rec["title"], author=profile["pseudonym"],
                      pdf_url=f"/papers/{sp['slug']}/v{number}.pdf")


def repository(sp, error):
    refs = tags(sp)
    if not refs or max(refs) != sp["released_version"]:
        raise error(409, "Check the latest release tag and the configured paper version.")
    base = max(refs)
    head = git(sp, "rev-parse", "HEAD").strip()
    git(sp, "merge-base", "--is-ancestor", refs[base], head)

    def saved(name):
        path = sp["main"] / name
        source = git(sp, "show", head + ":./" + name)
        if path.is_symlink() or not path.is_file() or path.read_bytes() != source.encode():
            raise error(409, "Save the paper details and evidence checks before reviewing the edition.")
        return yaml.safe_load(source)

    rec = saved("paper.yml")
    if rec["source"] != sp["doc"] or rec.get("blind"):
        raise error(404, "Not found")
    checks = []
    if git(sp, "ls-tree", "--name-only", head, "--", "checks.yml").strip():
        doc = saved("checks.yml")
        checks = [(r["text"], r.get("settle", "")) for r in doc.get("checks") or []
                  if r.get("kind") == "proof-needed" and r.get("state") == "open"]
    elif (sp["main"] / "checks.yml").exists():
        raise error(409, "Save the evidence checks before reviewing the edition.")
    versions = []
    for n, oid in sorted(refs.items()):
        old, item = edition(sp, oid, n, rec)
        versions.append(item)
    text, item = edition(sp, head, base + 1, rec)
    versions.append(item)
    return dict(refs=refs, head=head, rec=rec, old=old, text=text, checks=checks, versions=versions)


def acceptances(sp, repo):
    """Use actual changes to this manuscript after the tag, including older unsnapshotted decisions."""
    start = repo["refs"][sp["released_version"]]
    log = git(sp, "log", "--first-parent", "--format=%H %(trailers:key=Change-request,valueonly,separator=%x2c)",
              start + ".." + repo["head"], "--", sp["doc"])
    for line in log.splitlines():
        commit, _, ids = line.partition(" ")
        if ids:
            before, after = [git(sp, "show", f"{ref}:./{sp['doc']}") for ref in (commit + "^", commit)]
            yield ids.split(","), before, after


def blocks(text):
    return Counter(block.strip() for block in proposals.blocks(text)[0])


def accepted_edits(sp, repo, threads):
    # A proposal may have several decisions and a decision may replace several
    # blocks. Match each accepted block to its own commit and to the final diff.
    previous, current = blocks(repo["old"]), blocks(repo["text"])
    added, removed = current - previous, previous - current
    found = {}
    for ids, before, after in acceptances(sp, repo):
        left, right = blocks(before), blocks(after)
        for cid in ids:
            change = threads.get(cid, {})
            if change.get("kind") != "change" or change["status"] not in ("open", "decided"):
                continue
            for part in proposals.parts(threads, change):
                if (part["status"] not in ("accepted", "partial") or part.get("change") != cid
                        or part.get("uid") != change["uid"] or part["id"] in found):
                    continue
                if part.get("accepted_file") and (
                        part["accepted_file"] != hashlib.sha256(after.encode()).hexdigest()
                        or part["before_file"] != hashlib.sha256(before.encode()).hexdigest()):
                    continue
                mark = part.get("mark") or ""
                old = review.strip(mark).strip()
                new = (part.get("applied") or review.strip(mark, True)).strip()
                if new:
                    if not added[new] or right[new] <= left[new]:
                        continue
                    added[new] -= 1
                elif old and removed[old] and right[old] < left[old]:
                    removed[old] -= 1
                else:
                    continue
                found[part["id"]] = dict(part=part["id"], change=cid, uid=change["uid"],
                    number=change.get("number"), paragraph=part.get("para"), author=part["author"],
                    text=new, removed=old if not new else "", ai=bool(part.get("ai")))
    return sorted(found.values(), key=lambda e: (e["number"] or 0, e["paragraph"] or 0, e["part"]))


def preview(store, sp, error):
    fid = sp["label"] + "/" + sp["doc"]
    repo = repository(sp, error)
    text = marks.clean(store.document(fid, sp["main"] / sp["doc"]))
    if text != repo["text"] or marks.clean(repo["old"]) != repo["old"]:
        raise error(409, "Save the clean manuscript before reviewing this edition.")
    threads = store.threads.load(fid)
    edits = accepted_edits(sp, repo, threads)
    for change in threads.values():
        if change["kind"] == "change" and change["status"] in ("open", "decided"):
            # Revalidate assessments against the exact round and source. On
            # pre-assessment editors, editorial acceptance proves no claim.
            assessed = hasattr(proposals, "current_claims")
            if assessed:
                claims = proposals.current_claims(change)
            else:
                earlier = sum(len(sub.get("claims", [])) for sub in change.get("submissions", [])[:-1])
                claims = change.get("claims", [])[earlier:]
            for claim in claims:
                verdict = proposals.claim_state(claim, change if assessed else threads)
                if verdict in ("supported", "unsupported", "not accepted"):
                    continue
                check = (claim["statement"], claim.get("settle") or claim.get("source") or
                         claim.get("source_url") or "")
                if check not in repo["checks"]:
                    repo["checks"].append(check)
    repo.update(edits=edits, fid=fid)
    repo["revision"] = digest(repo)
    return repo


def render_pdf(html, label):
    renderer = Path(__file__).with_name("edition_pdf.py")
    if importlib.util.find_spec("playwright"):
        cmd = [sys.executable, "-B", str(renderer)]
    else:
        cmd = ["docker", "run", "--pull=never", "--network=none", "--rm", "-i",
               "osos-pw", "python3", "-B", "-c", renderer.read_text()]
    pdf = subprocess.run(cmd, input=json.dumps([html, label]).encode(), capture_output=True,
                         check=True, timeout=60).stdout
    if not pdf.startswith(b"%PDF-") or not pdf.rstrip().endswith(b"%%EOF"):
        raise ValueError("Invalid PDF")
    return pdf


def check_privacy(store, view, html, label, error):
    from paper_versions import plain
    # Scan rendered paper text and citation inputs, excluding trusted CSS
    # and BibTeX syntax (@media and @misc look like account handles).
    fields = [view["text"], plain(html.split("<body", 1)[1]), view["rec"]["title"], label]
    fields.extend(v[key] for v in view["versions"] for key in ("title", "author"))
    if not store.privacy_ready() or any(store.privacy_warn(text) for text in fields):
        raise error(422, "Check the manuscript and version details for private information.")


def versions_document(slug, view, label):
    from paper_versions import versions_page
    rec, versions = view["rec"], view["versions"]
    latest = versions[-1]
    n = latest["number"]
    page = versions_page(slug, rec["title"], versions, label)
    # Keep the canonical citation URLs. The author can inspect the staged PDF
    # immediately, even before the separate public site build.
    page = page.replace(f'href="{latest["pdf_url"]}"', f'href="../v{n}.pdf"')
    page = page.replace(f'href="/papers/{slug}/latest.pdf"', f'href="../v{n}.pdf"')
    return document(rec["title"], page)


def prepare_tag(sp, view, stamp):
    number = view["versions"][-1]["number"]
    name = f"paper/{sp['slug']}/v{number}"
    # A unique, public-safe creation time distinguishes concurrent preparations.
    body = (f"object {view['head']}\ntype commit\ntag {name}\n"
            f"tagger OSOS maintainer <maintainer@osos.local> {int(stamp.timestamp())} +0000\n\n"
            f"Version {number} of {sp['slug']}. Approved {stamp.isoformat()}.\n")
    return git(sp, "mktag", data=body.encode()).strip()


def activate(sp, view, oid, error):
    base = max(view["refs"])
    tag = "refs/tags/paper/" + sp["slug"] + "/v"
    transaction = (f"verify HEAD {view['head']}\nverify {tag}{base} {view['refs'][base]}\n"
                   f"create {tag}{base+1} {oid}\n")
    try:
        git(sp, "update-ref", "--stdin", data=transaction.encode())
    except subprocess.CalledProcessError:
        if tags(sp).get(base + 1) != oid:
            raise error(409, STALE) from None


def lookup(db, operation, actor, slug, revision, error):
    row = db.execute("SELECT actor,slug,revision,number,oid,receipt FROM editions WHERE operation=?",
                     (operation,)).fetchone()
    if row and (row["actor"], row["slug"], row["revision"]) != (actor, slug, revision):
        raise error(409, "That operation was used for a different decision.")
    return row


def release(handler, store, user, slug, data, error):
    operation = digest(data["operation"])
    revision = data["revision"]
    actor = user["id"]
    with store.lock:
        sp = authorize(store, user, slug, error)
        with database(store) as db:
            row = lookup(db, operation, actor, slug, revision, error)
        if row and tags(sp).get(row["number"]) == row["oid"]:
            pin(store, sp, row["number"])
            return row["receipt"]
        view = preview(store, sp, error)
        if revision != view["revision"] or not view["edits"]:
            raise error(409, STALE)
    # No editor lock while printing. Check session, grants, text, evidence,
    # base tag and credit again before committing the human decision.
    from paper_versions import edition_html
    latest = view["versions"][-1]
    n = latest["number"]
    html, label = edition_html(view["text"], view["rec"], str(n), latest["day"])
    if not row:
        check_privacy(store, view, html, label, error)
        page = versions_document(slug, view, label)
        pdf = render_pdf(html, label)
    with store.lock:
        fresh = handler.user()
        sp = authorize(store, fresh, slug, error)
        if fresh["id"] != actor:
            raise error(409, STALE)
        with database(store) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = lookup(db, operation, actor, slug, revision, error)
            if row and tags(sp).get(row["number"]) == row["oid"]:
                pin(store, sp, row["number"])
                return row["receipt"]
            if preview(store, sp, error)["revision"] != revision:
                raise error(409, STALE)
            check_privacy(store, view, html, label, error)
            if row:
                oid, receipt = row["oid"], row["receipt"]
            else:
                stamp = datetime.now(timezone.utc)
                oid = prepare_tag(sp, view, stamp)
                receipt = confirmation(slug, n, revision, view["edits"])
                decision = dict(action="release", at=stamp.isoformat(), commit=view["head"],
                                base=view["refs"][n-1], checks=view["checks"])
                event = dict(kind="paper_release", state="pending", slug=slug, version=n)
                db.execute("INSERT INTO editions VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                           (operation, actor, slug, revision, n, oid, json.dumps(decision),
                            json.dumps(view["edits"]), json.dumps(event), receipt, pdf, page))
        activate(sp, view, oid, error)
        pin(store, sp, n)
        return receipt


def document(title, body):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title>
<style>{proposal_page.STYLE}
main{{max-width:52rem;margin:auto}}h2{{margin-top:1.6em}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}
.diff{{padding:1em;border-inline-start:3px solid #718988}}pre.diff>*{{display:block}}
code{{font-size:1rem}}li{{margin-block:.75em}}label{{display:block;margin-bottom:1em}}
input[type=checkbox]{{width:1.2em;height:1.2em;vertical-align:middle}}
</style><main>{body}</main></html>"""


def confirmation(slug, n, revision, edits):
    title = f"Released version {n}"
    authors = ", ".join(dict.fromkeys(edit["author"] for edit in edits))
    return document(title, f"""<h1>{title}</h1><p>Revision <code>{revision[:16]}</code></p>
<p>Credited to {escape(authors)}.</p><p>The edition is saved. The public site updates separately.</p>
<nav><a href="v{n}.pdf">Download the PDF</a> <a href="v{n}/">Versions</a>
<a href="/edit/en/papers/{slug}/changes/">Proposals</a></nav>""")


def screen(view):
    n = view["versions"][-1]["number"]
    title = "Ready for a new edition"
    heading = f'<a href="../changes/">Proposals</a><h1>{title}</h1><p>{escape(view["rec"]["title"])}</p>'
    if not view["edits"]:
        return document("Edition review", f'<a href="../changes/">Proposals</a><h1>Edition review</h1>'
                        f'<p>No new accepted edits since version {n-1}.</p>')
    items = ""
    for edit in view["edits"]:
        number = edit["number"]
        source = f'<a href="../changes/{number}/">Proposal {number}</a>' if number else "Proposal"
        text = escape(edit["text"]) or f'<del>{escape(edit["removed"])}</del>'
        items += (f'<li>{source} · Paragraph {edit["paragraph"]} · <bdi>{escape(edit["author"])}</bdi>'
                  f'{" · AI-assisted" if edit["ai"] else ""}<div dir="auto">{text}</div></li>')
    checks = "".join(f'<li>{escape(text)} {escape(settle)}</li>' for text, settle in view["checks"])
    changes = []
    for line in difflib.unified_diff(view["old"].splitlines(keepends=True),
                                     view["text"].splitlines(keepends=True), lineterm=""):
        tag = {"+": "ins", "-": "del"}.get(line[:1], "span")
        content = escape(line.removesuffix("\n"))
        if line.startswith(("+", "-", " ")) and not line.endswith("\n"):
            content += " ⟨no final newline⟩"
        changes.append(f'<{tag}>{content}</{tag}>')
    revision = view["revision"]
    return document(title, f"""{heading}
<h2>Accepted edits since version {n-1}</h2><ol>{items}</ol>
<h2>Open evidence checks</h2>{'<ul>' + checks + '</ul>' if checks else '<p>None open.</p>'}
<p>Releasing the wording leaves these checks open.</p>
<h2>All changes from version {n-1}</h2><p>− Removed lines · + Added lines</p>
<pre class="diff">{''.join(changes[2:])}</pre>
<form method="post">
<input type="hidden" name="operation" value="{secrets.token_hex(24)}">
<input type="hidden" name="revision" value="{revision}">
<label><input required type="checkbox" name="confirm" value="release">
I reviewed the changes, credits and open checks for revision <code>{revision[:16]}</code>.</label>
<button class="primary">Release version {n}</button></form>""")


def form(handler, error):
    if handler.headers.get("Origin") != "https://" + handler.headers["Host"]:
        raise error(403, "Bad origin")
    if handler.headers.get_content_type() != "application/x-www-form-urlencoded":
        raise error(400, "Check the form.")
    try:
        size = int(handler.headers["Content-Length"])
        if not 0 < size <= 1024:
            raise ValueError
        raw = handler.rfile.read(size)
        if len(raw) != size:
            raise ValueError
        fields = parse_qs(raw.decode(), keep_blank_values=True, strict_parsing=True,
                          errors="strict", max_num_fields=3)
        if (set(fields) != {"operation", "revision", "confirm"} or fields["confirm"] != ["release"]
                or not re.fullmatch("[a-f0-9]{48}", fields["operation"][0])
                or not re.fullmatch("[a-f0-9]{64}", fields["revision"][0])):
            raise ValueError
    except (TypeError, ValueError):
        raise error(400, "Confirm the edition shown.") from None
    return {k: v[0] for k, v in fields.items()}


def handle(handler, store, match, user, error, require_decider):
    slug, number, pdf = match.groups()
    if not features.enabled(store.cfg, "paper_release") or handler.path != match[0]:
        raise error(404, "Not found")
    try:
        sp = authorize(store, user, slug, error)
        if number:
            if handler.command != "GET" or not (oid := tags(sp).get(int(number))):
                raise error(404, "Not found")
            with database(store) as db:
                row = db.execute("SELECT pdf,page FROM editions WHERE slug=? AND number=? AND oid=?",
                                 (slug, int(number), oid)).fetchone()
            if not row:
                raise error(404, "Not found")
            if pdf == ".pdf":
                return handler.send(200, row["pdf"], "application/pdf")
            body = row["page"]
        elif handler.command == "POST":
            body = release(handler, store, user, slug, form(handler, error), error)
        else:
            with store.lock:
                body = screen(preview(store, sp, error))
    except (OSError, sqlite3.Error, marks.Conflict, subprocess.SubprocessError,
            ValueError, KeyError, TypeError, yaml.YAMLError) as exc:
        raise error(503, "Edition unavailable. Check the paper and PDF renderer, then retry.") from exc
    return handler.send(200, body.encode(), "text/html; charset=utf-8", [
        ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'")])
