"""Private CriticMarkup working copies and offline migration for invited papers.

AI draft, not reviewed by a person.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import proposals
import review


class Conflict(Exception):
    pass


def papers(config, directory):
    settings = proposals.cfg_of(config, None, directory) or {}
    return {label: space for label, space in settings.get("spaces", {}).items()
            if space["kind"] in ("paper", "plain") and not proposals.forbidden(
                label, space["main"], space["slug"], *space["docs"])}


def clean(text):
    # A proposed paragraph owns its separator too (same renderer as decline).
    suggestions = {i for i in review.mark_ids(text) if i.startswith("s")}
    result = review.strip(proposals.unmark(text, suggestions))
    if re.search(r'\{(?:>>|~~|==|\+\+|--)|(?:<<|~~|==|\+\+|--)\}', result):
        raise Conflict("Incomplete or overlapping review marks. Check the source.")
    return result


def atomic(path, data, mode=0o600):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".edit-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


class Draft:
    def __init__(self, directory, fid, path):
        self.path = path
        self.file = Path(directory) / "marks" / (hashlib.sha256(fid.encode()).hexdigest() + ".json")
        for parent in path.parents:
            if (parent / ".git").exists():
                if self.file.resolve().is_relative_to(parent):
                    raise Conflict("Review storage must be outside the manuscript repository.")
                break

    def read(self, merge):
        disk = self.path.read_bytes().decode()
        if clean(disk) != disk:
            raise Conflict("Migrate the paper's existing review marks before editing.")
        if not self.file.exists():
            return disk
        state = json.loads(self.file.read_bytes())
        text = state["text"]
        base = clean(text)
        if base == disk:
            return text
        if "previous" in state and clean(state["previous"]) == disk:
            # Interrupted between the private write and the canonical replacement.
            return state["previous"]
        if base == text:
            return disk
        merged, conflicts = merge(base, text, disk)
        if conflicts or clean(merged) != disk or review.mark_parts(merged) != review.mark_parts(text):
            raise Conflict("The paper changed under pending reviews. Reconcile the private copy first.")
        return merged

    def write(self, old, text):
        before, after = clean(old), clean(text)
        if self.path.read_bytes() != before.encode():
            raise Conflict("The paper changed. Reload before saving.")
        if before == old and after == text:
            atomic(self.path, after.encode(), self.path.stat().st_mode & 0o777)
            self.file.unlink(missing_ok=True)
            return
        self.file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if after != before:
            self.snapshot(text, previous=old)
            atomic(self.path, after.encode(), self.path.stat().st_mode & 0o777)
        if text == after:
            self.file.unlink(missing_ok=True)
        else:
            self.snapshot(text)

    def snapshot(self, text, **extra):
        atomic(self.file, json.dumps(dict(text=text, **extra), ensure_ascii=False).encode())


def migrate(config, apply):
    directory = Path(config["review_dir"]).resolve()
    for label, space in papers(config, directory).items():
        root = space["main"].resolve()
        for path in sorted(root.rglob("*.md")):
            rel = path.relative_to(root)
            if any(part.startswith(".") for part in rel.parts) or path.resolve() != path:
                continue
            text = path.read_bytes().decode()
            result = clean(text)
            if result == text:
                continue
            def git(*args):
                return subprocess.check_output(["git", "-C", str(root), *args])
            top = Path(git("rev-parse", "--show-toplevel").decode().strip())
            if directory.is_relative_to(top):
                raise Conflict("Review storage must be outside the manuscript repository.")
            git("diff", "--quiet", "HEAD", "--", str(rel))
            git("diff", "--quiet", "--cached", "--", str(rel))
            git("ls-files", "--error-unmatch", "--", str(rel))
            draft = Draft(directory, label + "/" + rel.as_posix(), path)
            if draft.file.exists() and json.loads(draft.file.read_bytes())["text"] != text:
                raise Conflict("A different private copy already exists.")
            print("Migrating" if apply else "Would migrate", len(review.mark_ids(text)), "thread references")
            if apply:
                directory.mkdir(mode=0o700, parents=True, exist_ok=True)
                draft.file.parent.mkdir(mode=0o700, exist_ok=True)
                draft.snapshot(text)
                if path.read_bytes() != text.encode():
                    raise Conflict("The paper changed during migration.")
                atomic(path, result.encode(), path.stat().st_mode & 0o777)
                git("commit", "--only", "-m", "Move pending paper reviews to private storage",
                    "-m", "AI draft, not reviewed by a person.", "--", str(rel))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    migrate(json.loads(args.config.read_bytes()), args.apply)
