"""Review data of the OSOS editor: CriticMarkup helpers and the private thread sidecar (stdlib only).

Marks in the Markdown carry only a short id: {==text==}{>>c7k2m<<} (comment), {~~old~>new~~}{>>s4x9q<<} (suggestion).
Everything else (who, when, the messages, status, the quoted text) lives in a sidecar, one JSON line per thread:
    <review_dir>/threads/<root label>/<path>.threads.jsonl
The review_dir is OUTSIDE every public repository and the site folder; it has its own local Git history and no remote.
"""
import json, os, re, subprocess, threading, time
from pathlib import Path

NB = r'(?:(?!\n[ \t]*\n)[\s\S])*?'
CAP = '(' + NB + ')'
RE = re.compile(r'\{\+\+' + CAP + r'\+\+\}|\{--' + CAP + r'--\}|\{~~' + CAP + '~>' + CAP + r'~~\}|\{==' + CAP + r'==\}((?:\{>>' + NB + r'<<\})*)|\{>>' + CAP + r'<<\}')
ID = re.compile(r'^[cs][a-z0-9]{4,8}$')
ID_MARK = re.compile(r'\{>>([cs][a-z0-9]{4,8})<<\}')
_LOCK = threading.Lock()


def strip(text, accept=False):
    """Text without review marks. Suggestions are rejected (or accepted), comments removed, highlighted text kept."""
    def rep(m):
        if m.group(1) is not None: return m.group(1) if accept else ''
        if m.group(2) is not None: return '' if accept else m.group(2)
        if m.group(3) is not None: return m.group(4) if accept else m.group(3)
        if m.group(5) is not None: return strip(m.group(5), accept)
        return ''
    return RE.sub(rep, text)


def mark_ids(text):
    """ids present in the text: {id: kind}"""
    return {i: ('suggestion' if i[0] == 's' else 'comment') for i in ID_MARK.findall(text)}


def suggestion_count(text):
    return sum(1 for m in RE.finditer(text) if m.group(5) is None and m.group(7) is None)


class Threads:
    def __init__(self, review_dir):
        self.base = Path(review_dir) / "threads"
        self.base.mkdir(parents=True, exist_ok=True)
        os.chmod(self.base, 0o700)
        if not (self.base / ".git").exists():
            subprocess.run(["git", "init", "-q", str(self.base)], capture_output=True)

    def path(self, fid):
        return self.base / (fid + ".threads.jsonl")

    def load(self, fid):
        p = self.path(fid)
        if not p.exists():
            return {}
        out = {}
        for line in p.read_text("utf-8").splitlines():
            if line.strip():
                t = json.loads(line); out[t["id"]] = t
        return out

    def write(self, fid, threads, who, msg, trailers=()):
        p = self.path(fid)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(threads[k], ensure_ascii=False, sort_keys=True) + "\n" for k in sorted(threads)), "utf-8")
        os.replace(tmp, p)
        env = {**os.environ, "GIT_AUTHOR_NAME": who, "GIT_COMMITTER_NAME": "OSOS editor",
               "GIT_AUTHOR_EMAIL": "editor@osos.local", "GIT_COMMITTER_EMAIL": "editor@osos.local"}
        if trailers:
            msg += "\n\n" + "\n".join(trailers)
        subprocess.run(["git", "-C", str(self.base), "add", "-A"], capture_output=True)
        subprocess.run(["git", "-C", str(self.base), "-c", "commit.gpgsign=false", "commit", "-q", "-m", msg], capture_output=True, env=env)

    def update(self, fid, fn, who, msg, trailers=()):
        with _LOCK:
            th = self.load(fid)
            r = fn(th)
            self.write(fid, th, who, msg, trailers)
            return r


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")
