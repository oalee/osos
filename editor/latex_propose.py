"""Private LaTeX drafts and numbered rounds. Never put review markup into TeX."""
import difflib
import hashlib
import hmac
from html import escape
import json
import re
import secrets
from urllib.parse import parse_qs, quote

import auth
import features
import latex_write
import marks
import proposals
import review
import tex_compile


def slug(store, label):
    return store.projects.get(label) or review.slug_of(label)


def available(store, label):
    # A proposal and its two PDFs require a whole-project invitation.
    if label not in store.latex:
        return False
    name = slug(store, label)
    return bool(all(features.enabled(store.cfg, key) for key in ("latex_write", "proposal_pages", "proposal_rounds"))
            and label not in store.blind | store.private and label not in store.tex_owners
            and re.fullmatch("[a-z0-9][a-z0-9-]*", name or "")
            and not proposals.forbidden(name, label, store.roots[label])
            and sum(slug(store, k) == name for k in store.latex) == 1
            and all(p["slug"] != name for p in store.review_papers.values()))


def review_id(label):
    return label + "/.latex-proposals"


def blocks(text):
    """Return exact slices with their following whitespace, retaining nested environments."""
    stack, start, blank, offset = [], 0, False, 0
    for line in text.splitlines(keepends=True):
        if line.strip():
            if blank:
                yield start, text[start:offset]
                start = offset
            blank = False
            for match in re.finditer(r"\\\\|\\%|%|\\(begin|end)\s*\{([^{}]+)\}", line):
                if match[0] == "%":
                    break
                kind, env = match.groups()
                if not kind or env == "document":
                    continue
                if kind == "begin":
                    stack.append(env)
                elif stack and stack[-1] == env:
                    stack.pop()
        elif not stack and offset > start:
            blank = True
        offset += len(line)
    if offset > start:
        yield start, text[start:]


def edits(name, old, new):
    left, right = list(blocks(old)), list(blocks(new))
    # When a paragraph is appended, the new blank line belongs to that
    # insertion. Otherwise a separate decision on it could join two words.
    for shorter, longer in ((left, right), (right, left)):
        if not shorter or len(shorter) >= len(longer):
            continue
        last = len(shorter)-1
        p, original = shorter[last]
        q, extended = longer[last]
        if p == q and extended.startswith(original) and extended.rstrip() == original.rstrip():
            end = q + len(original)
            longer[last] = (q, original)
            longer[last+1] = (end, extended[len(original):] + longer[last+1][1])
    a, b = [v for _, v in left], [v for _, v in right]
    for op, i, j, x, y in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if op == "equal":
            continue
        for n in range(max(j-i, y-x)):
            p, before = left[i+n] if i+n < j else (left[j][0] if j < len(left) else len(old), "")
            q, after = right[x+n] if x+n < y else (right[y][0] if y < len(right) else len(new), "")
            yield dict(file=name, offset=p, original_offset=p, proposed_offset=q, old_plain=before, new_plain=after,
                       line=1+old.count("\n", 0, p), proposed_line=1+new.count("\n", 0, q))


def citations(files):
    keys = set()
    for name, data in files.items():
        if name.endswith(".bib"):
            bib = re.sub(r"(?<!\\)%[^\n]*", "", data.decode())
            for kind, key in re.findall(r"@(\w+)\s*[{(]\s*([^\s,{}]+)\s*,", bib):
                if kind.lower() not in ("comment", "string", "preamble"):
                    if key in keys:
                        return False
                    keys.add(key)
    for name, data in files.items():
        if name.endswith(".tex"):
            text = re.sub(r"(?<!\\)%[^\n]*", "", data.decode())
            for group in re.findall(r"\\(?:[A-Za-z]*cite[A-Za-z]*)\*?\s*(?:\[[^\]]*\]\s*)*\{([^{}]*)\}", text, re.I):
                if any(k.strip() != "*" and k.strip() not in keys for k in group.split(",")):
                    return False
    return True


def snapshot(store, label, error):
    root = store.roots[label]
    return {name: (root / name).read_bytes() for name in latex_write.paths(root, error)}


def draft_path(store, label, user):
    key = hashlib.sha256(json.dumps([label, str(store.roots[label]), user["id"]]).encode()).hexdigest()
    directory = store.review_dir / "tex-drafts"
    return directory / key


def draft(store, user, label, files, data, error):
    """Called under the save lock. Only the authenticated person's overlay is visible."""
    if not available(store, label):
        raise error(404, "Unknown paper")
    path = draft_path(store, label, user)
    base = tex_compile.digest(files, store.latex[label])
    action = data["action"]
    current = json.loads(path.read_bytes()) if path.exists() else None
    if action == "start" and (not current or data.get("reset") is True):
        if current and data.get("version") != current["version"]:
            raise error(409, "Reopen your copy first.")
        current = dict(version=secrets.token_hex(16), base=base, edits={})
        path.parent.mkdir(mode=0o700, exist_ok=True)
        marks.atomic(path, json.dumps(current).encode())
    if not current:
        raise error(409, "Make your copy first.")
    if action in ("draft", "propose") and current["version"] != data.get("version"):
        raise error(409, "Your copy changed in another tab. Reload before continuing.")
    if action == "draft":
        name, text = data.get("name"), data.get("text")
        if (not latex_write.valid(name, (".tex",)) or name not in files or not isinstance(text, str)
                or "\0" in text or len(text.encode()) > 5_000_000):
            raise error(400, "Choose a TeX file up to 5 MB.")
        current["edits"][name] = text
        current["version"] = secrets.token_hex(16)
    overlay = files | {k: v.encode() for k, v in current["edits"].items()}
    if sum(map(len, overlay.values())) > latex_write.MAX_PROJECT:
        raise error(413, "Your copy is too large.")
    if action == "draft":
        marks.atomic(path, json.dumps(current).encode())
    return current, overlay, base


def listing(store, label, user):
    with review._LOCK:
        threads = store.threads.load(review_id(label))
    return [dict(number=t["number"], title=t["title"], status=proposals.outcome(threads, t)[0],
                 mine=t["uid"] == user["id"]) for t in sorted(threads.values(),
                 key=lambda t: -t.get("number", 0)) if t["kind"] == "change" and t["status"] != "withdrawn"]


def check_privacy(store, fields, error):
    if not store.privacy_ready() or any(store.privacy_warn(text) for text in fields):
        raise error(422, "Remove private details or try again when the privacy check is available.")


def shared_anchor(store, user, label, name, data, error):
    """Only share the explicitly selected words. Omit surrounding private text."""
    if not available(store, label):
        raise error(404, "Unknown paper")
    current, overlay, _ = draft(store, user, label, snapshot(store, label, error), data, error)
    if current["version"] != data.get("draft_version"):
        raise error(409, "Your copy changed. Select the passage again.")
    anchor = latex_write.anchor(overlay[name].decode(), data, None, error)
    check_privacy(store, [data["quote"], data.get("text", "")], error)
    return dict(anchor, before="", after="", shared_quote=True)


def overlaps(row, proposed, pos, quote):
    start = row["proposed_offset" if proposed else "original_offset"]
    text = row["new_plain" if proposed else "old_plain"]
    return bool(text and pos is not None and pos < start + len(text) and pos + len(quote) > start)


def previews(cache, files, main, rows, side):
    result = tex_compile.compile_project(cache, files, main)
    if result.get("error"):
        return False
    ranges, targets = [], []
    for row in rows:
        text = row[side + "_plain"].rstrip()
        if text:
            line = row["line" if side == "old" else "proposed_line"]
            # A document wrapper or heading may map to the title, far from the edit.
            other = row["new_plain" if side == "old" else "old_plain"].rstrip().splitlines()
            lines = text.splitlines()
            first = next((i for i, s in enumerate(lines) if i >= len(other) or s != other[i]), 0)
            last = len(lines)-1
            while other and last > first and lines[last] == other[-1]:
                last -= 1
                other.pop()
            ranges.append((row["file"], line+first, line+last))
            targets.append(row)
    try:
        for row, key in zip(targets, tex_compile.passages(cache, files, main, ranges)):
            row[side + "_image"] = key
    except tex_compile.Unavailable:
        pass  # The source comparison remains readable if a crop is unavailable.
    return True


def propose(store, user, data, error, refresh=None):
    with store.lock:
        label, _, _ = store.resolve(data.get("id"), user)
        if not available(store, label):
            raise error(404, "Unknown paper")
        files = snapshot(store, label, error)
        copy, submitted, base = draft(store, user, label, files, data, error)
        main = store.latex[label]
        if copy["base"] != base:
            raise error(409, "The paper changed. Keep your wording and start a fresh copy.")
        fid = review_id(label)
        fields = [data.get(k) for k in ("title", "summary")]
        if not all(isinstance(s, str) and 0 < len(s.strip()) <= limit for s, limit in zip(fields, (120, 2000))):
            raise error(400, "Give the proposal a short title and explain your changes.")
    # Diff and compile immutable snapshots outside the global save lock.
    rows = []
    for name in sorted(copy["edits"]):
        if files[name] != submitted[name]:
            for row in edits(name, files[name].decode(), submitted[name].decode()):
                rows.append(row)
                if len(rows) > 60:
                    raise error(400, "Send up to sixty changed paragraphs at a time.")
    if not rows:
        raise error(400, "Change a paragraph before sending.")
    check_privacy(store, fields + [r[k] for r in rows for k in ("old_plain", "new_plain")], error)

    cache = store.review_dir.resolve() / "tex-cache"
    try:
        previews(cache, files, main, rows, "old")
        builds = previews(cache, submitted, main, rows, "new")
        checks = dict(build=builds, citations=citations(submitted), privacy=True)
    except tex_compile.Unavailable as exc:
        raise error(503, str(exc)) from None
    with store.lock, review._LOCK:
        if refresh:
            current = refresh()
            if not current or current["id"] != user["id"]:
                raise error(403, "Sign in again before sending.")
            user = current
        store.resolve(data["id"], user)
        _, _, latest = draft(store, user, label, snapshot(store, label, error), data, error)
        if latest != base:
            raise error(409, "The paper changed during checks. Please review it again.")
        threads = store.threads.load(fid)
        previous = next((t for t in threads.values() if t["kind"] == "change" and t["uid"] == user["id"]
                         and t["status"] in ("open", "returned")), None)
        if previous and previous["status"] != "returned":
            raise error(409, "Your proposal is still open. Wait for the author’s decision.")
        who, now = store.nm(user, fid), review.now()
        change = previous or dict(id="x"+secrets.token_hex(8), created=now, kind="change",
                                  author=who, uid=user["id"], messages=[], submissions=[], sent=0)
        change.update(summary=fields[1].strip(), status="open", sent=change["sent"]+1, sent_at=now,
                      head=tex_compile.digest(submitted, main), base=base, suggestions=[])
        comments = {}
        for n, row in enumerate(rows, 1):
            name = row["file"]
            if name not in comments:
                comments[name] = store.threads.load(label + "/" + name)
            row["source_hash"] = hashlib.sha256(files[name]).hexdigest()
            row["proposed_hash"] = hashlib.sha256(submitted[name]).hexdigest()
            links = []
            for t in comments[name].values():
                if t["kind"] == "comment" and "sourceVersion" in t:
                    proposed = t.get("shared_quote") and t["uid"] == user["id"]
                    pos = latex_write.locate(t, (submitted if proposed else files)[name].decode())
                    if overlaps(row, proposed, pos, t["quote"]):
                        links.append(t["id"])
            row.update(kind="suggestion", id="s"+secrets.token_hex(8), change=change["id"], status="open",
                       sent_n=change["sent"], para=n, author=who, uid=user["id"], created=now,
                       messages=[], editor_threads=links)
            threads[row["id"]] = row
            change["suggestions"].append(row["id"])
        change["submissions"].append(dict(n=change["sent"], at=now, checks=checks, summary=change["summary"],
                                          base=base, head=change["head"]))
        proposals.numbered(threads, change, previous, fields[0].strip())
        threads[change["id"]] = change
        store.threads.write(fid, threads, who, "Send proposal " + str(change["number"]))
        return dict(number=change["number"], slug=slug(store, label))


def accept(store, label, change, rows, selected, who, error):
    """Replay only the selected slices, in reverse order, against the exact reviewed tree."""
    files = snapshot(store, label, error)
    main, root = store.latex[label], store.roots[label]
    if tex_compile.digest(files, main) != change["base"]:
        raise error(409, "The paper changed. Ask for an updated proposal before accepting.")
    updated, paths = {}, []
    for row in reversed(selected):
        name = row["file"]
        if not latex_write.valid(name, (".tex",)) or name not in files:
            raise error(409, "A reviewed file changed.")
        text = updated.get(name, files[name].decode())
        pos, before, after = row["offset"], row["old_plain"], row["new_plain"]
        if not text.startswith(before, pos):
            raise error(409, "This passage changed.")
        updated[name] = text[:pos] + after + text[pos+len(before):]
        for other in rows:
            if other["file"] == name and other["para"] > row["para"]:
                other["offset"] += len(after) - len(before)
    check_privacy(store, updated.values(), error)
    for name in updated:
        paths.append(store.vcs(label, root / name)[2])
    def git(*args, **kw):
        return store.g(label, root / main, *args, **kw)
    if (git("diff", "--quiet", "HEAD", "--", *paths, check=False).returncode
            or git("diff", "--cached", "--quiet", "--", *paths, check=False).returncode):
        raise error(409, "Save any outstanding edits before accepting.")
    written = []
    try:
        for name, text in updated.items():
            dest = root / name
            marks.atomic(dest, text.encode(), dest.stat().st_mode & 0o777)
            written.append(name)
        author = change["author"]
        git("-c", "commit.gpgsign=false", "commit", "-q", "--only", "-m",
            f"Accept proposal {change['number']}\n\nChange: accept\nSuggested-by: {author}\nMade-by: person",
            "--", *paths, env=dict(GIT_AUTHOR_NAME=author, GIT_AUTHOR_EMAIL="editor@osos.local",
                                  GIT_COMMITTER_NAME=who, GIT_COMMITTER_EMAIL="editor@osos.local"))
    except Exception:
        for name in written:
            dest = root / name
            marks.atomic(dest, files[name], dest.stat().st_mode & 0o777)
        raise
    files.update({k: v.encode() for k, v in updated.items()})
    change["base"] = tex_compile.digest(files, main)


def decide(store, user, label, threads, change, data, error, require_decider):
    import proposal_page
    fid = review_id(label)
    store.scoped_user(user, label)
    require_decider(user, fid)
    if features.identity(user).role(label) != "author" or change["uid"] == user["id"]:
        raise error(403, "Only another human author can decide.")
    rows = proposals.parts(threads, change)
    expected = proposal_page.stamp(store, user, fid, change, rows)
    if (not rows or change["status"] != "open"
            or not hmac.compare_digest(expected.encode(), data.get("revision", "").encode())):
        raise error(409, "Reload the proposal.")
    action, reason = data.get("action", ""), data.get("reason", "").strip()
    if (not reason and action != "accept-all") or len(reason) > 300:
        raise error(400, "Give a short reason for this decision.")
    check_privacy(store, [reason], error)
    now, who = review.now(), store.nm(user, fid)
    if action == "return":
        if any(r["status"] != "open" for r in rows):
            raise error(409, "A paragraph has already been decided.")
        change["status"] = "returned"
        change["submissions"][-1]["returned"] = dict(at=now, by=who, reason=reason)
        for row in rows:
            row["status"] = "returned"
    else:
        match = re.fullmatch(r"(accept|decline)-(all|[0-9]{1,3})", action)
        if not match:
            raise error(400, "Choose a decision.")
        selected = rows if match[2] == "all" else rows[int(match[2]):int(match[2])+1]
        if not selected or any(r["status"] != "open" for r in selected):
            raise error(409, "Reload the proposal.")
        if match[1] == "accept":
            accept(store, label, change, rows, selected, who, error)
        for row in selected:
            row.update(status="accepted" if match[1] == "accept" else "rejected",
                       closed=now, closed_by=who, reason=reason)
        proposals.refresh(threads, change["id"])
    store.threads.write(fid, threads, who, "Review proposal " + str(change["number"]))


def discussion(store, label, threads, change):
    html = "<h2>Discussion</h2>"
    seen, comments = set(), {}
    for sub in reversed(change["submissions"]):
        for sid in sub["parts"]:
            row = threads[sid]
            name = row["file"]
            if name not in comments:
                comments[name] = store.threads.load(label + "/" + name)
            for tid, t in comments[name].items():
                if t["kind"] != "comment" or t["status"] not in ("open", "resolved") or (name, tid) in seen:
                    continue
                if tid not in row["editor_threads"]:
                    # Include later comments only on an exact reviewed revision.
                    version = t.get("sourceVersion")
                    if version not in (row["source_hash"], row["proposed_hash"]):
                        continue
                    if not overlaps(row, version == row["proposed_hash"], t["startAt"], t["quote"]):
                        continue
                seen.add((name, tid))
                state = "Resolved" if t["status"] == "resolved" else "Open"
                html += (f'<article><small>Round {sub["n"]} · Paragraph {row["para"]} · {state}</small>'
                         f'<blockquote>{escape(t["quote"])}</blockquote>')
                for message in t["messages"]:
                    html += f'<p><bdi>{escape(message["who"])}</bdi> · {escape(message["text"])}</p>'
                html += "</article>"
        if request := sub.get("returned"):
            html += f'<p>Changes requested by {escape(request["by"])} · {escape(request["reason"])}</p>'
    if not seen:
        html += "<p>No editor comments on these passages.</p>"
    return html


def passage(row, side):
    label = "Before" if side == "old" else "After"
    if not row[side+"_plain"]:
        return f"<p>{label} · No passage</p>"
    if not row.get(side+"_image"):
        return f"<p>{label} · No matching PDF passage.</p>"
    src = f'?image={row["sent_n"]}-{row["para"]}-{side}'
    return (f'<figure><figcaption>{label} · PDF</figcaption><a href="{src}" target="_blank" '
            f'rel="noopener" aria-label="Enlarge {label.lower()} passage"><img loading="lazy" src="{src}" '
            f'alt="{label} · Printed paragraph {row["para"]}"></a></figure>')


def render(store, user, label, threads, change, tab, back):
    import proposal_page as page
    tabs = ("overview", "changes", "discussion", "rounds", "checks")
    rows = proposals.parts(threads, change)
    state, accepted, count = proposals.outcome(threads, change)
    checks = change["submissions"][-1]["checks"]
    html, tab, _, _, words = page.heading("en", slug(store, label), change, state, accepted, count,
                                         tabs, tab, results=checks, paragraph_count=count, back_url=back)
    can = state == "open" and features.identity(user).role(label) == "author" and change["uid"] != user["id"]
    revision = page.stamp(store, user, review_id(label), change, rows) if can else None
    if user["id"] == change["uid"] and state == "returned":
        html += f'<a href="{escape(back.replace("#", "?suggesting=1#"))}">Revise your copy and send the next round</a>'
    if tab == "overview":
        html += page.opening_post(change, "")
        html += f'<a href="?tab=changes">Review {count} changed paragraph{"s" if count != 1 else ""} and PDF passages</a>'
        html += discussion(store, label, threads, change)
        if state == "open":
            html += page.decision_box(rows, None, checks, None, None, revision, False, latex=True)
    elif tab == "discussion":
        html += discussion(store, label, threads, change)
    elif tab == "checks":
        html += "<p>Privacy must pass before sending. The paper’s author weighs the other results.</p>"
        for sub in reversed(change["submissions"]):
            html += f'<article><h2>Round {sub["n"]} · {page.checks_summary(sub["checks"])}</h2>'
            for key, title in (("build", "It compiles"), ("citations", "Citations resolve against the .bib"),
                               ("privacy", "Nothing private found")):
                mark = "<strong>✓ Pass</strong>" if sub["checks"][key] else "<b>✗ Failed</b>"
                html += f'<p data-check="{key}">{mark} · {title}</p>'
            html += "</article>"
    else:
        for sub in reversed(change["submissions"] if tab == "rounds" else change["submissions"][-1:]):
            if tab == "rounds":
                html += f'<h2>Round {sub["n"]}</h2><p>{escape(sub["summary"])}</p>'
            for i, sid in enumerate(sub["parts"]):
                row = threads[sid]
                html += (f'<article><h2>Paragraph {row["para"]}</h2><small>{escape(row["file"])} · '
                         f'Line {row["line"]}</small>' + page.diff(row["old_plain"], row["new_plain"])
                         + passage(row, "old") + passage(row, "new"))
                if row.get("closed"):
                    status = words["accepted" if row["status"] == "accepted" else "declined"]
                    html += f'<p>{status} · {escape(row["closed_by"])} · {escape(row["reason"])}</p>'
                elif can and tab == "changes":
                    html += (f'<form method="post"><input type="hidden" name="revision" value="{revision}">'
                             + page.decisions_ui.reason(str, 300) + '<div class="actions">'
                             f'<button name="action" value="accept-{i}">Accept paragraph {i+1}</button>'
                             f'<button name="action" value="decline-{i}">Decline paragraph {i+1}</button></div></form>')
                html += "</article>"
    html += (f'</div><aside><h2>Round {change["sent"]}</h2><a href="?tab=checks">{page.checks_summary(checks)}</a>'
             '<h2>Who decides</h2><p>The paper’s author decides. Acceptance updates the shared paper.</p>')
    for row in rows:
        if row.get("closed"):
            result = "Accepted" if row["status"] == "accepted" else "Declined"
            html += f'<p>Paragraph {row["para"]} · {result}<br>{escape(row["reason"])}</p>'
    return html + "</aside></section></main></html>"


def handle(handler, store, label, number, user, data, error, require_decider):
    import proposal_page
    if (not user or not available(store, label) or not store.can_open(user, label)
            or auth.expired(user) or user.get("local")):
        raise error(404, "Not found")
    prefix = proposal_page.editor_url(handler, "/")
    main = label + "/" + store.latex[label]
    store.resolve(main, user)
    params = parse_qs(handler.path.partition("?")[2])
    with store.lock, review._LOCK:
        threads = store.threads.load(review_id(label))
        change = next((t for t in threads.values() if t.get("number") == number and t["kind"] == "change"), None)
        if not change:
            raise error(404, "Not found")
        if data is not None:
            decide(store, user, label, threads, change, data, error, require_decider)
            url = proposal_page.editor_url(handler, handler.path.split("?")[0])
            return handler.send(303, b"", "text/plain", [("Location", url)])
        if "image" in params:
            # Resolve a position within an authorized round, never a caller-provided cache key.
            match = re.fullmatch(r"([1-9]\d*)-([1-9]\d*)-(old|new)", params["image"][0])
            if match:
                for sub in change["submissions"]:
                    for sid in sub["parts"]:
                        row = threads[sid]
                        if str(sub["n"]) == match[1] and str(row["para"]) == match[2]:
                            key = row.get(match[3]+"_image")
                            if key and re.fullmatch("[a-f0-9]{64}", key):
                                file = store.review_dir / "tex-cache" / (key+".png")
                                if file.is_file():
                                    return handler.send(200, file.read_bytes(), "image/png")
            raise error(404, "Not found")
    tab = params.get("tab", ["overview"])[0]
    body = render(store, user, label, threads, change, tab, prefix+"#"+quote(main))
    return handler.send(200, body.encode(), "text/html; charset=utf-8", [
        ("Content-Security-Policy", "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'")])
