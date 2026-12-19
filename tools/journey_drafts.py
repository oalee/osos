"""One private candidate commit. The editor never writes the release checkout."""
import hashlib
import os
from pathlib import Path
import re
import subprocess

import yaml


class Draft:
    """Flat, operator-provisioned bare repository. Compare and swap the reviewed ref."""
    ref = "refs/heads/reviewed"

    def __init__(self):
        if os.getenv("OSOS_MADE_BY") != "person" or not os.getenv("OSOS_JOURNEY_DRAFT"):
            raise PermissionError
        self.root = Path(os.environ["OSOS_JOURNEY_DRAFT"])
        if (self.root.resolve() != self.root or "wlf" in str(self.root).lower()
                or self.git("rev-parse", "--is-bare-repository").strip() != "true"):
            raise PermissionError
        self.head = self.git("rev-parse", self.ref).strip()
        self.files = {}
        self.changes = {}

    def git(self, *args, data=None):
        env = dict(PATH=os.defpath, GIT_CONFIG_NOSYSTEM="1", HOME="/nonexistent",
                   GIT_AUTHOR_NAME="OSOS review", GIT_COMMITTER_NAME="OSOS review",
                   GIT_AUTHOR_EMAIL="review@invalid", GIT_COMMITTER_EMAIL="review@invalid")
        result = subprocess.run(["git", "-C", str(self.root), "-c", "core.hooksPath=/dev/null", *args],
                                input=data, text=True, capture_output=True, env=env)
        if result.returncode:
            raise ValueError("Check the private review branch")
        return result.stdout

    def read(self, name):
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*\.(?:md|bib|yml)", name) or "wlf" in name:
            raise ValueError
        if name not in self.files:
            self.files[name] = self.git("show", self.head + ":" + name)
        return self.changes.get(name, self.files[name])

    def commit(self, message):
        if not self.changes:
            return
        tree = {line.split("\t", 1)[1]: line for line in self.git("ls-tree", self.head).splitlines()}
        for name, value in self.changes.items():
            if name not in self.files or not tree[name].startswith("100644 blob "):
                raise ValueError
            blob = self.git("hash-object", "-w", "--stdin", data=value).strip()
            tree[name] = f"100644 blob {blob}\t{name}"
        root = self.git("mktree", data="".join(line + "\n" for line in tree.values())).strip()
        new = self.git("commit-tree", root, "-p", self.head, "-m", message).strip()
        self.git("update-ref", self.ref, new, self.head)


def credit(row):
    return row.get("credit") or row.get("pseudonym") or "a reader"


def edit(draft, rows, targets):
    """Match all ranges against the same base. Reject ambiguous, overlapping or stale edits."""
    replacements = {}
    for row in rows:
        if row.get("metoo"):
            continue
        target = targets[row["part"]]
        name = target["file"]
        draft.read(name)
        text = draft.files[name]
        old = row["old"]
        if not name.endswith(".md") or not old or text.count(old) != 1:
            raise ValueError
        start = text.index(old)
        replacement = row["new"]
        ranges = replacements.setdefault(name, {})
        end = start + len(old)
        if ranges.get((start, end)) == replacement:
            continue
        if any(start < b and end > a for a, b in ranges):
            raise ValueError
        ranges[start, end] = replacement
    for name, ranges in replacements.items():
        text = draft.files[name]
        for (start, end), value in sorted(ranges.items(), reverse=True):
            text = text[:start] + value + text[end:]
        draft.changes[name] = text


def cite(draft, row, target):
    sentence = row["sentence"]
    name, bib = target["file"], target["bib"]
    text, entries = draft.read(name), draft.read(bib)
    reference = row["source"]
    if (not name.endswith(".md") or not bib.endswith(".bib") or not sentence
            or text.count(sentence) != 1 or not row["quote"].strip() or not row["location"].strip()
            or row.get("relation", "supports") not in ("supports", "detail")
            or not reference.strip() or re.search(r"[{}\\\r\n%]", reference)):
        raise ValueError
    key = "source" + hashlib.sha256(reference.encode()).hexdigest()[:12]
    entry = "@misc{" + key + ",\n  title = {" + reference + "}\n}"
    if re.search(r"@\w+\s*[{(]\s*" + key + r"\s*,", entries, re.I):
        if entry not in entries:
            raise ValueError
    else:
        draft.changes[bib] = entries.rstrip() + "\n\n" + entry + "\n"
    cited = sentence + " [@" + key + "]"
    if cited not in text:
        draft.changes[name] = text.replace(sentence, cited)
    return key


def record(data, row, action, day, destination=""):
    """Build only reviewed public fields. Reports and receipt capabilities never cross."""
    kind = row["kind"]
    if kind == "report":
        if action not in ("removed", "kept"):
            raise ValueError
        if action == "removed":
            target = row["part"].removeprefix("open/")
            matches = [(group, r) for group in ("records", "comments") for r in data.get(group, [])
                       if str(r["id"]) == target]
            if len(matches) != 1:
                raise ValueError
            group, removed = matches[0]
            data[group].remove(removed)
        return
    if action == "merge":
        target = destination.removeprefix("open/")
        if destination.startswith("open/"):
            surviving = next((r for r in data.get("records", []) if r["id"] == target
                              and r["kind"] == kind), None)
            if not surviving:
                raise ValueError
        elif (kind == "problem" and re.fullmatch("problem/[a-z0-9-]+", destination)
              and (Path(__file__).resolve().parents[1] / "site/problems" / (destination.split("/")[1]+".yml")).is_file()):
            surviving = data.setdefault("merged", {}).setdefault(destination, {})
        else:
            raise ValueError
        names = surviving.setdefault("raised_by", [])
        if credit(row) not in names:
            names.append(credit(row))
        return
    if action != "publish":
        raise ValueError
    item = dict(id=row["id"], by=credit(row), date=day, text=row["text"], kind=kind)
    if row["part"] != "new":
        item["parent"] = row["part"]
    if kind in ("problem", "idea"):
        item.update(title=row["title"], link="relates-to")
        group = "records"
    elif kind in ("reason", "metoo"):
        group = "comments"
        if kind == "reason":
            if row["side"] not in ("for", "against", "depends"):
                raise ValueError
            item.update(side=row["side"], source=row.get("source", ""))
        else:
            item["text"] = "I have seen this too."
    else:
        raise ValueError
    data.setdefault(group, []).append(item)


def stage(rows, action, note, day, targets, reviewer, factory=Draft):
    if os.getenv("OSOS_MADE_BY") != "person":
        raise PermissionError
    kind = rows[0]["kind"]
    if action in ("decline", "return", "already", "kept"):
        return
    if action == "accept" and all(r.get("metoo") or r["kind"] in ("check","unclear","error","fault") for r in rows):
        return
    draft = factory()
    result = None
    if action in ("publish", "merge", "removed"):
        file = "contributions.yml"
        data = yaml.safe_load(draft.read(file)) or {}
        for row in rows:
            record(data, row, action, day, note)
        draft.changes[file] = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
    elif action == "answer" or kind == "answer":
        file = "answers.yml"
        data = yaml.safe_load(draft.read(file)) or []
        data.append(dict(question=rows[0].get("question", rows[0]["text"]),
                         answer=note if action == "answer" else rows[0]["text"],
                         source=rows[0].get("source", ""), reviewed_by=reviewer,
                         by=[credit(r) for r in rows], date=day))
        draft.changes[file] = yaml.safe_dump(data, allow_unicode=True)
    elif kind == "source":
        result = cite(draft, rows[0], targets[rows[0]["part"]])
    elif action == "accept":
        edit(draft, [r for r in rows if r["kind"] != "check"], targets)
    names = list(dict.fromkeys(credit(r) for r in rows))
    if any(re.search(r"[\r\n<>@]", n) for n in names + [reviewer]):
        raise ValueError
    draft.commit("Review contributions\n\n" + "".join("Suggested-by: " + n + "\n" for n in names)
                 + "Reviewed-by: " + reviewer + "\n\nAI draft, not reviewed by a person.")
    return result


def credit_projection(db, data):
    """Refresh credit in a candidate copy. Never introduce an unpublished item."""
    from copy import deepcopy
    from say import journeys
    projected = deepcopy(data)
    by_id = {r["id"]:r for group in ("records", "comments") for r in projected.get(group, ())}
    credits = []
    for row, name in journeys.accepted_credits(db):
        if row["project"] == "open" and row["id"] in by_id:
            by_id[row["id"]]["by"] = name
        elif row["project"] == "note":
            try:
                place, = journeys.pages(row["part"])
            except ValueError:
                continue
            credits.append(dict(kind=row["kind"], page=place, by=name))
    return projected, credits
