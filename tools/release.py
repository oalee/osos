"""INFRA-09. Private release rehearsal. AI draft, not reviewed by a person."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import uuid

import infra_check

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "site/_build/rehearsal"
POLICY = Path("/etc/osos/release")
NAMESPACE = "osos-release-v1"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return sp.check_output(["git", *args], cwd=ROOT, text=True).strip()


def tags():
    result = {}
    for ref in git("for-each-ref", "--format=%(refname)", "refs/tags/paper/").splitlines():
        name = ref.removeprefix("refs/tags/")
        if re.fullmatch(r"paper/(?!wlf-propaganda/)[a-z0-9-]+/v[1-9][0-9]*", name):
            result[name] = dict(object=git("rev-parse", ref), commit=git("rev-parse", ref+"^{commit}"))
    require(result, "missing paper tags")
    return result


def candidate(key):
    require(isinstance(key, str) and re.fullmatch("[0-9a-f]{32}", key), "invalid release id")
    path = STORE / key
    require(not path.is_symlink(), "linked release")
    return path


def current():
    link = STORE / "current"
    if link.is_symlink():
        key = os.readlink(link)
        require(candidate(key).is_dir(), "missing current release")
        return key
    require(not link.exists(), "unexpected current entry")
    return None


def regular(path):
    require(not path.is_symlink() and path.is_file() and path.stat().st_nlink == 1,
            "expected standalone regular file")
    return path


def inventory(stage):
    files, pdfs = {}, {}
    require(stage.is_dir() and not stage.is_symlink(), "missing output")
    for path in stage.iterdir():
        require(not path.is_symlink(), "linked output")
        if path.is_dir():
            child_files, child_pdfs = inventory(path)
            files.update({path.name+"/"+k: v for k, v in child_files.items()})
            pdfs.update({path.name+"/"+k: v for k, v in child_pdfs.items()})
            continue
        with regular(path).open("rb") as stream:
            files[path.name] = hashlib.file_digest(stream, "sha256").hexdigest()
        if path.suffix.lower() == ".pdf":
            data = sp.check_output(["pdftotext", "-layout", "-enc", "UTF-8", path, "-"])
            require(data.decode().strip(), "empty PDF")
            pdfs[path.name] = hashlib.sha256(data).hexdigest()
    return files, pdfs


def inspect(path, commit, refs, previous):
    stage = path / "output"
    files, pdfs = inventory(stage)
    require((stage / ".build-run").read_text().strip() == path.name and
            (stage / ".build-ok").is_file() and (stage / "variants").is_dir(), "unfinished build")
    html = stage / "html"
    problems = infra_check.release(html)
    require(not problems, ", ".join(problems))
    revision = json.loads((html / "api/graph.json").read_text())["commit"]
    require(len(revision) >= 7 and commit.startswith(revision), "wrong build commit")
    expected = json.loads((POLICY / "printed.json").read_text())
    latest = {}
    for tag, record in refs.items():
        _, slug, version = tag.split("/")
        prefix = "html/papers/" + slug
        require(f"{prefix}/{version}.pdf" in pdfs, "missing tagged PDF")
        latest[prefix] = max(latest.get(prefix, 0), int(version[1:]))
        api = json.loads((html / "api/papers" / slug / "versions.json").read_text())
        require([v["commit"] for v in api["versions"] if v["tag"] == tag] == [record["commit"]],
                "tag and published version disagree")
    aliases = {prefix+"/latest.pdf" for prefix in latest}
    for prefix, version in latest.items():
        require(files.get(prefix+"/latest.pdf") == files[f"{prefix}/v{version}.pdf"], "wrong latest PDF")
    for name, digest in pdfs.items():
        if name in aliases:
            continue  # already byte-identical to a checked version
        require(expected.get(name) == digest, "unexpected PDF printed text")
    return dict(id=path.name, previous=previous, commit=commit, paper_tags=refs,
                files=files, pdf_text_sha256=pdfs,
                extractor=sp.check_output(["pdftotext", "-v"], stderr=sp.STDOUT,
                                          text=True).splitlines()[0])


def prepare():
    require(not git("status", "--porcelain"), "clean checkout required")
    commit, refs = git("rev-parse", "HEAD"), tags()
    path = candidate(uuid.uuid4().hex)
    path.mkdir()
    stage = path / "output"
    sp.run([ROOT / "build-sites.sh"], cwd=ROOT, check=True,
           env=dict(os.environ, OSOS_STAGING=str(stage), OSOS_RUN_ID=path.name))
    require(not stage.is_symlink() and not any(p.is_symlink() for p in stage.rglob("*")),
            "linked build output")
    sp.run(["bash", ROOT / "tools/release_filter.sh", stage], cwd=ROOT, check=True)
    require(commit == git("rev-parse", "HEAD") and refs == tags(), "source changed")
    manifest = inspect(path, commit, refs, current())
    (path / "manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2)+"\n")
    print("Awaiting person approval", path.name)


def approve(path):
    require(os.getenv("OSOS_MADE_BY") == "person", "person required")
    # Signing key stays with the reviewer. Never use an inherited SSH agent.
    key = POLICY / "person.key"
    sp.run(["ssh-keygen", "-Y", "sign", "-f", key, "-n", NAMESPACE,
            regular(path / "manifest.json")], check=True,
           env={"PATH": os.environ["PATH"]})


def signed(path):
    data = regular(path / "manifest.json").read_bytes()
    sp.run(["ssh-keygen", "-Y", "verify", "-f", POLICY / "allowed_signers",
            "-I", "person", "-n", NAMESPACE, "-s", regular(path / "manifest.json.sig")],
           input=data, check=True)
    manifest = json.loads(data)
    require(manifest["id"] == path.name, "wrong release")
    return manifest


def verify(path, rollback=False):
    manifest = signed(path)
    refs, commit = manifest["paper_tags"], manifest["commit"]
    actual = tags()
    require(all(actual.get(k) == v for k, v in refs.items()), "paper tag changed")
    if not rollback:
        require(actual == refs and git("rev-parse", "HEAD") == commit, "stale source")
        require(current() == manifest["previous"], "stale predecessor")
    require(manifest == inspect(path, commit, refs, manifest["previous"]), "release changed")
    return manifest


def push(manifest):
    require(os.getenv("OSOS_RELEASE_GATE") == "1", "release gate off")
    commit = manifest["commit"]
    require(git("symbolic-ref", "HEAD") == "refs/heads/main" and
            git("rev-parse", "refs/heads/main") == commit, "main required")
    specs = [commit+":refs/heads/main"]
    specs.extend(value["object"]+":refs/tags/"+name for name, value in manifest["paper_tags"].items())
    for remote in ("forge", "github"):
        git("push", "--atomic", "--no-follow-tags", remote, *specs)


def promote(key=None, publish=False):
    rollback = key is None
    if rollback:
        key = signed(candidate(current()))["previous"]
    path = candidate(key)
    manifest = verify(path, rollback)
    if publish:
        require(not git("status", "--porcelain"), "clean checkout required")
        push(manifest)
        verify(path)
    link = STORE / uuid.uuid4().hex
    link.symlink_to(key)
    link.replace(STORE / "current")
    print("Rehearsal current", key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "approve", "promote", "rollback", "publish"])
    parser.add_argument("id", nargs="?")
    args = parser.parse_args()
    require(bool(args.id) == (args.action not in ("prepare", "rollback")), "check release id")
    STORE.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not STORE.is_symlink(), "linked store")
    with (STORE / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.action == "prepare":
            prepare()
        elif args.action == "approve":
            approve(candidate(args.id))
        else:
            promote(args.id, args.action == "publish")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, sp.CalledProcessError) as error:
        sys.exit(f"Release refused: {error}")
