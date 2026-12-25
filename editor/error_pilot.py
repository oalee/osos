"""Member-only paragraph errors in the reader note queue.

One private row per receipt. Only the paper's human decision makers review
these rows. Never expose them through the anonymous receipt or group flows.
"""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from html import escape
import os
import re
import sqlite3
import time
import json
from pathlib import Path
import wlf
from urllib.parse import parse_qs

import accounts
import auth
import contributions
import features
import identity
from say import join_requests, note_form, notes, reader_reports, receipts, report_form

SLUG = reader_reports.PAPER
ROUTE = "/account/errors/"
ANCHOR = r"p-[a-z0-9-]{1,140}-[1-9][0-9]{0,5}"
DESTINATION = re.compile(ROUTE + r"(?:\?paragraph=" + ANCHOR + r"|\?paper=wlf-propaganda)?")


def paper_url(anchor):
    section = re.fullmatch(r"p-section-([0-8])-[1-9][0-9]*", anchor)
    return "/en/" + Path(wlf.DOCS[int(section[1])]).stem + "/" if section else notes.PAPER


def space(store, error, slug=SLUG):
    if features.enabled(store.cfg, "error_pilot"):
        eligible = [(label, sp) for label, sp in contributions.spaces(store) if sp["slug"] == slug and slug in (SLUG, wlf.SLUG)]
        if len(eligible) == 1:
            return eligible[0]
    raise error(404, "Reports are closed.")


@dataclass
class Release:
    version: int
    parts: dict
    passages: Counter

    def correction(self, row):
        # Paragraph numbers can be reused after an insertion. Never treat a
        # move or an ambiguous replacement as evidence of a correction.
        fixed = self.parts.get(row["anchor"])
        if (self.version > row["version"] and fixed and self.passages[fixed] == 1
                and row["quote"] not in self.passages):
            return fixed


def release(sp, error):
    """Read both artifacts from one resolved public release, never an editor buffer."""
    try:
        if sp["slug"] == wlf.SLUG:
            root = Path(os.environ["OSOS_NOTE_PUBLIC"]).resolve(strict=True)
            meta = root / "api/papers" / wlf.SLUG / "activity.json"
            if meta.resolve() != meta or meta.stat().st_size > 100_000:
                raise ValueError
            data = json.loads(meta.read_text(), object_pairs_hook=join_requests.unique)
            version = data["version"]["number"]
            if (data["slug"] != wlf.SLUG or data["tab_urls"]["read"] != wlf.URL
                    or type(version) is not int or version < 1):
                raise ValueError
            parts = {}
            for n in range(9):
                url = paper_url(f"p-section-{n}-1")
                if not (root / url.strip("/") / "index.html").is_file():
                    continue
                page = note_form.Reading(url, root=root)
                parts.update({k: v.strip() for k, v in page.parts.items()
                              if k not in page.duplicates and k.startswith(f"p-section-{n}-") and re.fullmatch(ANCHOR, k)
                              and 0 < len(v.strip()) <= 12000})
            return Release(version, parts, Counter(parts.values()))
        version, reading = report_form.release(sp)
    except (OSError, KeyError, TypeError, ValueError):
        raise error(503, "The released paper is unavailable.") from None
    parts = {k: v.strip() for k, v in reading.parts.items()
             if re.fullmatch(ANCHOR, k) and k not in reading.duplicates and 0 < len(v.strip()) <= 12000}
    return Release(version, parts, Counter(v.strip() for k, v in reading.parts.items() if k))


def fingerprint(text):
    return sha256(text.encode()).hexdigest()


def cleared(text):
    value = identity.public(text, 1000)
    if not value or re.search(r"[A-Za-z0-9_-]{32,}|\b[A-Z2-9]{4}(?:-[A-Z2-9]{4}){2}\b", value, re.I):
        raise ValueError
    notes.scan(dict(text=value))
    return value


def submit(db, user, label, form, publication, error, *, profiles=False):
    report_form.intake_days(error)
    version, parts = publication.version, publication.parts
    anchor = form["paragraph"]
    quote = parts.get(anchor)
    if not quote or form["version"] != str(version) or form["passage"] != fingerprint(quote):
        raise error(409, "The passage changed. Start again from the released paper.")
    fields = {k: v for k, v in form.items() if k not in ("op", "paragraph", "passage", "version", "byline")}
    choices = ("", "yes", "profile") if profiles else ("", "yes")
    if set(fields) - {"text", "source", "ai", "model", "website"} or form.get("byline", "") not in choices:
        raise ValueError
    values = notes.validate(fields)
    if form.get("byline"):
        values["credit"] = cleared(user["name"])
    if (label == wlf.LABEL) != (paper_url(anchor) != notes.PAPER):
        raise ValueError
    place = paper_url(anchor) + "#" + anchor
    notes.scan(dict(values, target=place))
    if form.get("byline") == "profile":
        values["profile_credit"] = True
    # Share the rolling member quota without copying any note into the editor inbox.
    contributions.admit(db, user, label, "error", {}, error)
    values.update(member_error=True, submitted_by=user["id"], status="sent", anchor=anchor,
                  version=version, quote=quote, test_account=features.identity(user).test)
    return notes.append_private(join_requests.DEFAULT_PENDING, "en", "error", place, values)


def reports(rows, slug=SLUG):
    return [r for r in rows if r.get("member_error") is True and r.get("project") == "note"
            and r.get("kind") == "error" and r.get("private") is True and r["lang"] == "en"
            and re.fullmatch(ANCHOR, r["anchor"]) and r["target"] == paper_url(r["anchor"]) + "#" + r["anchor"]
            and (slug == wlf.SLUG) == (paper_url(r["anchor"]) != notes.PAPER)]


def transition(user, author, form, sp, error):
    op = form["op"]
    expected = {"withdraw": set(), "spam": set(), "decline": {"answer"},
                "accept": {"answer", "version", "passage"}}
    if op not in expected or set(form) != expected[op] | {"op", "ticket"}:
        raise ValueError
    path = join_requests.DEFAULT_PENDING
    with notes.locked(path, write=True) as rows:
        prior = next((r for r in reports(rows, sp["slug"]) if r["id"] == form["ticket"]), None)
        if not prior or (prior["submitted_by"] != user["id"] if op == "withdraw"
                         else not author or prior["submitted_by"] == user["id"]):
            raise error(404, "Report unavailable.")
        if prior["status"] != "sent":
            raise error(409, "Already decided or withdrawn.")
        row = dict(prior)
        if op == "withdraw":
            for key in ("text", "source", "quote", "credit", "profile_credit", "ai_model"):
                row.pop(key, None)
            row["status"] = "withdrawn"
        else:
            if os.getenv("OSOS_MADE_BY", "person") != "person":
                raise error(403, "Human decision required.")
            row.update(reviewer=user["id"], status="declined")
            if op == "spam":
                row["spam"] = True
            else:
                row["answer"] = cleared(form["answer"])
            if op == "accept":
                # The release can change while waiting for either write lock.
                publication = release(sp, error)
                version = publication.version
                fixed = publication.correction(row)
                if (not fixed or str(version) != form["version"] or form["passage"] != fingerprint(fixed)):
                    raise error(409, "Check the changed paragraph in a newer release first.")
                if row["credit"]:
                    cleared(row["credit"])
                if row["answer"] in (row["text"], row["source"]):
                    raise ValueError
                row.update(status="accepted", fixed_version=version, fixed_passage=fingerprint(fixed))
        notes.persist(path, rows, row, prior)


def public(store, error, *, contributor=None, slug=SLUG):
    """Only cleared answers whose corrected paragraph is still in the release."""
    _, sp = space(store, error, slug)
    try:
        with notes.locked(join_requests.DEFAULT_PENDING) as rows:
            publication = release(sp, error)
            version = publication.version
            fixes = []
            for row in reports(rows, sp["slug"]):
                if (row["status"] != "accepted" or row["test_account"] or row["fixed_version"] > version
                        or fingerprint(publication.correction(row) or "") != row["fixed_passage"]):
                    continue
                answer = cleared(row["answer"])
                credit = cleared(row["credit"]) if row["credit"] else ""
                if contributor is not None:
                    if row.get("profile_credit") is True and credit and (row["submitted_by"], credit) == contributor:
                        fixes.append(dict(anchor=row["anchor"], version=row["fixed_version"],
                                          ai=bool(row.get("ai_model"))))
                    continue
                fixes.append(dict(anchor=row["anchor"], reported=row["version"], version=row["fixed_version"],
                                  answer=answer, credit=credit))
                if slug == wlf.SLUG:
                    fixes[-1]["url"] = paper_url(row["anchor"])
            return dict(version=version, fixes=fixes)
    except (OSError, KeyError, TypeError, ValueError):
        raise error(503, "Corrections unavailable.") from None


def screen(store, user, session, query, form, t, wrap, error):
    study = (query.startswith("paragraph=p-section-") or query == "paper=" + wlf.SLUG
             or form is not None and form.pop("paper", "") == wlf.SLUG)
    label, sp = space(store, error, wlf.SLUG if study else SLUG)
    if study:
        original = wrap
        def wrap(path, content, button):
            return original(path, note_form.hidden(paper=wlf.SLUG) + content, button)
        if query == "paper=" + wlf.SLUG:
            query = ""
    if not isinstance(user, auth.PersonSession) or label not in dict(contributions.papers(store, user)):
        raise error(403, "Sign in with an eligible member account.")
    author = label in contributions.moderators(store, user)
    profiles = features.enabled(store.cfg, "profile_credits") and not features.identity(user).test
    try:
        code = key = None
        anchor = ""
        if query:
            if form is not None or not DESTINATION.fullmatch(ROUTE + "?" + query):
                raise ValueError
            anchor = parse_qs(query)["paragraph"][0]
        if form is not None:
            op = form["op"]
            if op == "lookup" and set(form) == {"op", "code"}:
                key = receipts.digest(form["code"])
                if not key:
                    raise error(404, "Report unavailable.")
            else:
                with accounts.connect(write=True) as db:
                    if not db.execute("""SELECT 1 FROM sessions JOIN accounts ON uid=id
                            WHERE digest=? AND uid=? AND expires>? AND NOT pending""",
                            (identity.digest(session), user["id"], time.time())).fetchone():
                        raise error(403, "Sign in again.")
                    fresh = auth.PersonSession(identity.person(db, user["id"]) or {})
                    if label not in dict(contributions.papers(store, fresh)):
                        raise error(403, "Account unavailable.")
                    if op == "submit":
                        code = submit(db, fresh, label, form, release(sp, error), error, profiles=profiles)
                        key = receipts.digest(code)
                    else:
                        transition(fresh, label in contributions.moderators(store, fresh), form, sp, error)
        if anchor:
            days = report_form.intake_days(error)
            publication = release(sp, error)
            if anchor not in publication.parts:
                raise error(404, "Paragraph unavailable.")
            return compose(user, anchor, publication.parts[anchor], publication.version, days, t, wrap, profiles=profiles)
        with notes.locked(join_requests.DEFAULT_PENDING) as rows:
            items = [r for r in reports(rows, sp["slug"]) if r["submitted_by"] == user["id"] or author and r["status"] == "sent"]
        if key:
            items = [r for r in items if r["receipt_hash"] == key and r["submitted_by"] == user["id"]]
            if not items:
                raise error(404, "Report unavailable.")
        publication = None
        if any(r["submitted_by"] != user["id"] for r in items):
            try:
                publication = release(sp, error)
            except (OSError, KeyError, TypeError, ValueError, error):
                pass  # Keep private triage available even if a release is missing.
        return dashboard(user, items, publication, code, t, wrap, study=study)
    except OverflowError:
        raise error(429, "The note queue is full. Please try later.") from None
    except (OSError, sqlite3.Error):
        raise error(503, "The private queue or privacy check is unavailable.") from None
    except (ValueError, KeyError, TypeError):
        raise error(400, "Check the paragraph, duplicate reports, disclosure and private details.") from None


def compose(user, anchor, quote, version, days, t, wrap, *, profiles=False):
    hidden = note_form.hidden(op="submit", paragraph=anchor, version=str(version), passage=fingerprint(quote))
    fields = (hidden + '<input hidden name="website"><label>' + t("What is wrong and how can we check it?") +
              '<textarea name="text" dir="auto" required minlength="2" maxlength="2000"></textarea></label>'
              '<label>' + t("Source or evidence (optional)") + '<input name="source" dir="auto" maxlength="1000"></label>'
              '<label><input type="checkbox" name="ai" value="yes">' + t("I used AI") + '</label>'
              '<label>' + t("Model, required if you used AI") + '<input name="model" dir="auto" maxlength="80"></label>')
    name = ' <bdi>' + escape(user["name"]) + '</bdi>'
    if profiles:
        fields += ('<fieldset><legend>' + t("Credit if the paper is corrected") + '</legend>'
                   '<label><input type="radio" name="byline" value="" checked>' + t("Credit a reader") + '</label>'
                   '<label><input type="radio" name="byline" value="yes">' + t("On the paper only as") + name + '</label>'
                   '<label><input type="radio" name="byline" value="profile">' +
                   t("On the paper and my public profile as") + name + '</label></fieldset>')
    else:
        fields += ('<label><input type="checkbox" name="byline" value="yes">' +
                   t("If accepted, credit me publicly as") + name + '</label>')
    return (f'<p><a href="{paper_url(anchor)}#{anchor}">' + t("Back to the paragraph") + '</a> · ' +
            t("Version") + f' {version}</p><blockquote dir="auto">{escape(quote)}</blockquote><p>' +
            t("Only you and the paper’s authors or maintainers can read a pending report. Leave out personal details. "
              "You can withdraw until a decision. We aim to reply within {days} days.").format(days=days) +
            '</p><p>' + t("If accepted, the author’s answer appears with the fix. Credit defaults to “a reader”.") +
            '</p>' + wrap("errors", fields, t("Send privately")))


def dashboard(user, items, publication, code, t, wrap, *, study=False):
    route = ROUTE + ("?paper=" + wlf.SLUG if study else "")
    home = wlf.URL if study else notes.PAPER
    hidden = note_form.hidden
    result = ('<p role="status">' + t("Report sent. Keep your receipt.") +
              f' <strong dir="ltr">{code}</strong></p>') if code else ""
    if not items:
        result += ('<p>' + t("No reports here yet.") + ' ' +
                   f'<a href="{home}#reading">' + t("Open the paper") + '</a> ' +
                   t("and choose Contribute beside a paragraph, then Report an error.") + '</p>')
    result += ('<p>' + t("Return to All my reports to see decisions or withdraw a waiting report. "
                         "Use a receipt to find one report.") + '</p>' +
               wrap("errors", hidden(op="lookup") + '<label>' + t("Receipt") +
                    '<input name="code" dir="ltr" autocomplete="off" required></label>', t("Check status")))
    labels = {"sent": t("Waiting for review"), "withdrawn": t("Withdrawn"),
              "declined": t("Declined"), "accepted": t("Accepted")}
    for row in reversed(items):
        mine = row["submitted_by"] == user["id"]
        result += ('<article><h2>' + (t("Your report") if mine else t("For your review")) +
                   ' · ' + labels[row["status"]] + '</h2>' +
                   f'<a href="{row["target"]}">' + t("Paragraph") + '</a> · ' +
                   t("Reported on version") + f' {row["version"]} · {row["time"]}')
        if row.get("test_account"):
            result += " · " + t("Test account")
        for field, label in (("quote", t("Original passage")), ("text", t("Report")), ("source", t("Evidence")),
                             ("ai_model", t("AI model")), ("answer", t("Author’s answer"))):
            if row.get(field):
                result += f'<p>{label}</p><blockquote dir="auto">{escape(row[field])}</blockquote>'
        if row["status"] in ("sent", "accepted"):
            result += '<p>' + t("Credit if accepted") + ' · <bdi>' + escape(row["credit"] or t("a reader")) + '</bdi></p>'
        ticket = hidden(ticket=row["id"])
        if row["status"] == "accepted":
            result += '<p>' + t("Fixed in version") + f' {row["fixed_version"]}</p>'
        elif row["status"] == "sent" and mine:
            result += wrap("errors", ticket + hidden(op="withdraw"), t("Withdraw report"))
        elif row["status"] == "sent":
            fixed = publication and publication.correction(row)
            if fixed:
                version = publication.version
                result += ('<p>' + t("Check the corrected passage in version") + f' {version}</p>' +
                           f'<blockquote dir="auto">{escape(fixed)}</blockquote>' +
                           wrap("errors", ticket + hidden(op="accept", version=str(version), passage=fingerprint(fixed)) +
                                '<label>' + t("Public answer in your own words. Leave out private details.") +
                                '<textarea name="answer" required maxlength="1000"></textarea></label>',
                                t("Confirm fix and publish answer with credit")))
            else:
                result += '<p>' + t("Acceptance needs a changed paragraph at the same place in a newer release.") + '</p>'
            result += wrap("errors", ticket + hidden(op="decline") + '<label>' + t("Private reason") +
                           '<textarea name="answer" required maxlength="1000"></textarea></label>', t("Decline"))
            result += wrap("errors", ticket + hidden(op="spam"), t("Dismiss as spam"))
        result += '</article>'
    return result + f'<p><a href="{route}">' + t("All my reports") + '</a> · <a href="/account/">' + t("Your account") + '</a></p>'
