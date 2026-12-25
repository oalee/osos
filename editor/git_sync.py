"""Private, read-only intake from operator-bound bare paper mirrors."""
from editor_brand import brand
from pathlib import Path
import re
import subprocess
import time

import contributions
import copy_update
import features
import forge_receive as forge
import patch_mail
import proposals
import review


def binding(store, user, copy):
    if (not features.enabled(store.cfg, "git_sync") or copy.get("kind") != "paper"
            or copy.get("root") in proposals.wlf.SECTIONS
            or copy.get("uid") != user["id"] or not contributions.member(user)):
        return
    row = store.cfg.get("git_copies", {}).get(copy.get("id"))
    if not row or (row.get("uid"), row.get("slug")) != (user["id"], copy["slug"]):
        return
    space = dict(contributions.copy_spaces(store, user)).get(copy["root"])
    if not space or not proposals.paper_location(store.proposals, space, copy, released=True):
        return
    host = store.cfg.get("forge_host", "")
    if (not forge.HOST.fullmatch(host) or host == store.cfg.get("public_host")
            or not re.fullmatch("[a-z][a-z0-9-]*", copy["slug"])):
        return
    try:
        author = patch_mail.author(user)
    except ValueError:
        return
    url = f'https://{host}/{user["account"]}/{copy["slug"]}.git'
    return space, row, dict(url=url, author=author, external=bool(external_url(row)))


def external_url(row):
    remote = row.get("verified_external") or {}
    url = remote.get("url", "")
    match = re.fullmatch(r"https://([^/]+)/[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+\.git", url)
    if match and forge.HOST.fullmatch(match[1]) and not proposals.forbidden(url):
        return url


def manuscript(repo, rev, read):
    tree = read(repo, "ls-tree", rev)
    if not re.fullmatch(r"100644 blob " + forge.OID + r"\tpaper\.md\n", tree):
        raise ValueError()
    text = read(repo, "cat-file", "blob", rev + ":paper.md")
    copy_update.check(text)
    if len(text.encode()) > patch_mail.LIMIT or not text.strip() or review.strip(text) != text:
        raise ValueError()
    return text


def incoming(row, source, author):
    # No client-supplied paths, refs, credentials or network operations.
    if source == "copy":
        remote = row
    elif source and source == external_url(row):
        remote = row["verified_external"]
    else:
        raise ValueError()
    deadline = time.monotonic() + 15

    def read(directory, *args):
        if time.monotonic() >= deadline:
            raise ValueError()
        return forge.git(directory, *args)

    repo = Path(remote["repo"])
    if (not repo.is_absolute() or repo.resolve() != repo or proposals.forbidden(repo)
            or read(repo, "rev-parse", "--is-bare-repository") != "true\n"):
        raise ValueError()
    tip = read(repo, "rev-parse", "--verify", "refs/heads/main").strip()
    base = row["base"]
    if not re.fullmatch(forge.OID, base) or not re.fullmatch(forge.OID, tip):
        raise ValueError()
    if len(base) != len(tip) or read(repo, "cat-file", "-t", base) != "commit\n":
        raise ValueError()
    start = manuscript(repo, base, read)
    if tip == base:
        return start, [], tip
    texts = []

    def inspect(directory, rev):
        texts.append(manuscript(directory, rev, read))

    forge.series(repo, base, tip, author, check_tree=inspect, read=read)
    return start, texts, tip


def sync(store, user, data, lock, error):
    label = data.get("label")
    if not features.enabled(store.cfg, "git_sync") or not isinstance(label, str) or not label:
        raise error(404, "Copy unavailable.")
    _, copy = store.my_copy(user, label)
    link = binding(store, user, copy)
    if not link:
        raise error(404, "Copy unavailable.")
    space, row, public = link
    try:
        # Keep untrusted Git processing outside the editor's global save lock.
        source = data.get("source")
        if source != "copy" and (not source or source != external_url(row)):
            raise error(400, "Use the HTTPS clone URL of your verified repository.")
        base, texts, tip = incoming(row, source, public["author"])
        with lock, proposals.locked(store.review_dir):
            _, current = store.my_copy(user, label)
            if current != copy or binding(store, user, current) != link:
                raise error(409, "Your copy changed. Check again.")
            fid = label + "/" + copy["doc"]
            _, _, path = store.resolve(fid, user)
            mine = store.document(fid, path)
            if base != copy_update.read_revision(copy, copy["base"]):
                raise error(409, "Your copy now starts from a different edition. Ask for a fresh Git copy.")
            if not texts:
                return dict(count=0)
            if mine not in [base, *texts]:
                raise error(409, f"You also edited your {brand.EN} copy. Save that exact wording as a Git commit before adding more edits.")
            new = texts[-1]
            contributions.check_size(new)
            paper = proposals.released_text(space)
            plan = copy_update.Plan(base, new, paper)
            key = copy_update.fingerprint(copy, [source, tip], mine, paper)
            if "preview" not in data:
                return dict(count=len(texts), preview=key, **plan.report)
            if data["preview"] != key:
                raise error(409, "The Git branch, paper or copy changed. Check again.")
            saved = store.save(fid, new, data.get("version"), None, user)
            store.flush(fid)
            return dict(text=new, version=saved["version"], threads=store.thread_list(fid, new))
    except forge.WrongIdentity:
        raise error(400, "Use your displayed Git name and email for both author and committer.") from None
    except copy_update.Unmatched:
        raise error(409, "Some paragraphs moved or repeat. Compare them with the latest paper before trying again.") from None
    except (ValueError, KeyError, TypeError, proposals.Refused, OSError, RuntimeError, subprocess.SubprocessError):
        raise error(400, "Check the Git copy. Send up to 32 linear text commits changing only paper.md, within 200 KB.") from None
