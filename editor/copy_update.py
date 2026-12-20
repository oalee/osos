"""Private copy updates. The browser chooses paragraphs, never a base or a document."""
from collections import Counter, defaultdict
import hashlib
import json
import re
import subprocess

import proposals


class Unmatched(Exception):
    pass


MARKER = re.compile(r"<{7,}|>{7,}|\|{7,}|(?m:^[ \t]*={7,}[ \t]*\r?$)")


def check(text):
    if MARKER.search(text) or "\0" in text:
        raise ValueError("Remove the lines that mark where the two versions differ.")
    text.encode("utf-8")


def split(text):
    check(text)
    normalized = text.replace("\r\n", "\n")
    body = normalized.removesuffix("\n")
    blocks, separators = proposals.blocks(body)
    return body, blocks, separators, normalized[len(body):]


def align(base, side):
    """Match exact Markdown units to base positions and insertions to gaps.
    Refuse ambiguous moves instead of counting one as a deletion and a new paragraph.
    """
    units = proposals.units(base[0], side[0], lambda x: x, exact=True)
    removed = {u["before"] for u in units if u["bi"] is not None}
    added = {u["after"] for u in units if u["cj"] is not None}
    kinds = {u["kind"] for u in units}
    if (removed & added) - {""} or {"add", "del"} <= kinds:
        raise Unmatched
    if kinds & {"add", "del"}:
        for paragraphs, changed in ((base[1], removed), (side[1], added)):
            if any(n > 1 and p in changed for p, n in Counter(paragraphs).items()):
                raise Unmatched
    gaps = defaultdict(list)
    positions = dict(enumerate(base[1]))
    for u in units:
        if u["bi"] is None:
            gaps[u["gap"]].append(u["after"])
        else:
            positions[u["bi"]] = None if u["cj"] is None else u["after"]
    # Preserve the actual separator following each matched paragraph.
    separators = iter(side[2])

    def entry(text):
        if text is None:
            return None
        return text, next(separators, "")

    out = {}
    for i in range(len(base[1]) + 1):
        for j, text in enumerate(gaps[i]):
            out[i, j] = entry(text)
        if i in positions:
            out[i, -1] = entry(positions[i])
    return out


def pick(base, mine, paper):
    return paper if mine == base else mine


class Plan:
    def __init__(self, base, mine, paper):
        b, m, p = map(split, (base, mine, paper))
        self.eol = "\r\n" if "\r\n" in mine else "\n"
        self.tail = pick(b[3], m[3], p[3])
        self.rows = []
        self.report = {"mine": [], "paper": [], "both": []}
        left, right = align(b, m), align(b, p)
        for i in range(len(b[1]) + 1):
            j = 0
            while (i, j) in left or (i, j) in right:
                self.row(None, left.get((i, j)), right.get((i, j)))
                j += 1
            if i < len(b[1]):
                self.row((b[1][i], b[2][i] if i < len(b[2]) else ""), left[i, -1], right[i, -1])

    def row(self, base, mine, paper):
        b, m, p = (item[0] if item else None for item in (base, mine, paper))
        sep = pick(*(item[1] if item else "" for item in (base, mine, paper)))
        n = len(self.rows) + 1
        conflict = m != b and p != b and m != p
        if conflict:
            self.report["both"].append(dict(n=n, mine=m, paper=p))
        elif p != b or m != b:
            key = "paper" if p != b else "mine"
            self.report[key].append(dict(n=n, before=b, after=p if p != b else m))
        self.rows.append((b, m, p, sep, conflict))

    def finish(self, choices, merge3):
        if not isinstance(choices, list) or len(choices) != len(self.report["both"]):
            raise ValueError("Choose each paragraph")
        answers = iter(choices)
        # One JSON line per paragraph, with a stable line between neighbours.
        # This lets merge-file combine adjacent edits without splitting a paragraph
        # on a soft line break. Its conflict output is never a document.
        inputs = [[], [], []]
        for n, (b, m, p, sep, conflict) in enumerate(self.rows):
            if conflict:
                choice = next(answers)
                if choice == "mine":
                    p = m
                elif choice == "paper":
                    m = p
                elif isinstance(choice, dict) and set(choice) == {"text"}:
                    text = choice["text"]
                    if not isinstance(text, str) or not text.strip() or proposals.SEP.search(text.replace("\r\n", "\n")):
                        raise ValueError("Write one paragraph")
                    check(text)
                    m = p = text.replace("\r\n", "\n").strip("\n")
                else:
                    raise ValueError("Choose each paragraph")
            for lines, text in zip(inputs, (b, m, p)):
                lines.append(f"#{n}\n{json.dumps([n, text], ensure_ascii=False)}\n")
        result, conflicts = merge3(*("".join(lines) for lines in inputs))
        if conflicts:
            raise Unmatched
        blocks, separators = [], []
        lines = result.split("\n")
        if len(lines) != 2 * len(self.rows) + 1:
            raise Unmatched
        for n, row in enumerate(self.rows):
            index, text = json.loads(lines[2*n + 1])
            if index != n:
                raise Unmatched
            if text is not None:
                blocks.append(text)
                separators.append(row[3] or "\n\n")
        text = proposals.join(blocks, separators[:-1]) + self.tail
        check(text)
        return text.replace("\n", self.eol)


def fingerprint(copy, version, mine, paper):
    parts = [copy["id"], copy["base"], version, mine, paper]
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def read_revision(copy, rev):
    # The proposal preview helper translates CRLF and treats missing files as
    # empty. Neither is safe for a reversible update.
    result = subprocess.run(["git", "-C", copy["dir"], "show", f"{rev}:{copy['doc']}"],
                            capture_output=True)
    if result.returncode:
        raise proposals.Refused("Save unavailable", 409)
    return result.stdout.decode("utf-8")


def saved_revision(copy, text):
    head = proposals._git(copy["dir"], "rev-parse", "HEAD").stdout.strip()
    if read_revision(copy, head) != text:
        raise proposals.Refused("Save the copy first", 409)
    return head
