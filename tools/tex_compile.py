"""Private, content-addressed TeX builds. No Docker socket or host output mount in TeX."""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import secrets
import subprocess
import tarfile
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor

WORKERS = max(1, (len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1) // 2)
_POOL = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="latex")
_LOCK = threading.RLock()
_JOBS = {}


class Unavailable(Exception):
    pass


def digest(files, main):
    h = hashlib.sha256(b"osos-tex:2026-pdf-1\0" + main.encode() + b"\0")
    for name, data in sorted(files.items()):
        h.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def queued(key, fn, *args):
    with _LOCK:
        job = _JOBS.get(key)
        if job is None:
            if len(_JOBS) >= WORKERS + 4:
                raise Unavailable("The PDF queue is full. Try again shortly.")
            job = _JOBS[key] = _POOL.submit(fn, *args)
            def finished(_):
                with _LOCK:
                    _JOBS.pop(key, None)
            job.add_done_callback(finished)
    return job.result()


def container(src, command, build=None):
    name = "osos-tex-" + secrets.token_hex(10)
    args = ["docker", "run", "--pull", "never", "--rm", "--name", name,
            "--network", "none", "--memory", "1g", "--memory-swap", "1g", "--cpus", "2",
            "--pids-limit", "64", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--read-only", "--user", f"{os.getuid()}:{os.getgid()}",
            "--tmpfs", "/out:rw,noexec,nosuid,nodev,size=128m,mode=1777",
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=32m,mode=1777",
            "--env", "HOME=/tmp", "--env", "openin_any=p", "--env", "openout_any=p",
            "--env", "TEXMF_OUTPUT_DIRECTORY=/out", "--workdir", "/src",
            "--mount", f"type=bind,src={src},dst=/src,readonly"]
    if build:
        args += ["--mount", f"type=bind,src={build},dst=/build,readonly"]
    args += ["--entrypoint", "/usr/bin/timeout", "osos-tex", "-s", "KILL", "60", *command]
    try:
        proc = subprocess.run(args, capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True, timeout=5)
        raise Unavailable("The PDF took more than a minute. Check for a loop or a large figure.") from None
    except OSError:
        raise Unavailable("The PDF worker is unavailable.") from None
    if proc.returncode:
        raise Unavailable("The PDF worker stopped. Check the time and memory limits or try again.")
    return proc.stdout


# Capture only fixed names. latexmk startup files and TeX shell commands are disabled.
_SCRIPT = r"""
ulimit -f 32768
latexmk -norc -pdf -synctex=1 -no-shell-escape -interaction=nonstopmode -halt-on-error \
  -file-line-error -outdir=/out -jobname=paper "$1" >/out/report 2>&1
rc=$?
cd /out || exit 1
if [ "$rc" = 0 ] && [ -s paper.pdf ]; then
  tar cf - paper.pdf paper.synctex.gz
else
  head -c 262144 report > error
  tar cf - error
fi
"""


def diagnostic(report, main, files):
    match = re.search(r"^(?:/src/|\./)?([^:\n]+):(\d+):\s*(.*)", report, re.M)
    line = re.search(r"^l\.(\d+)\b", report, re.M)
    file = match[1] if match and match[1] in files else main
    detail = match[3] if match else report
    advice = "Check the commands and braces near this line."
    for key, hint in [
        ("Undefined control sequence", "LaTeX does not recognise a command. Check its spelling or add the package that defines it."),
        ("not found", "A file or package is missing. Check its name and folder."),
        ("Missing $", "A math symbol needs a pair of dollar signs around the formula."),
        ("Extra }", "There is an extra closing brace here."),
        ("Runaway argument", "A command is missing a closing brace."),
        ("Emergency stop", "Check for a missing file or an unfinished environment."),
    ]:
        if key in detail or key in report:
            advice = hint
            break
    return dict(file=file, line=int(match[2] if match else line[1] if line else 1), message=advice)


def snapshot(path, files):
    path.mkdir()
    for name, data in files.items():
        dest = path / name
        if not re.fullmatch(r"[\w][\w. -]*(?:/[\w][\w. -]*)*", name):
            raise ValueError("Invalid source name")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)


def _build(folder, files, main):
    folder.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        src = Path(tmp) / "src"
        snapshot(src, files)
        data = container(src, ["sh", "-c", _SCRIPT, "compile", main])
        out = Path(tmp) / "result"
        out.mkdir()
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
            for member in archive:
                if member.name not in ("paper.pdf", "paper.synctex.gz", "error") or not member.isfile() or member.size > 32 << 20:
                    raise Unavailable("The PDF output is too large or invalid.")
                (out / member.name).write_bytes(archive.extractfile(member).read())
        report = out / "error"
        result = dict(hash=folder.name)
        if report.exists():
            result["error"] = diagnostic(report.read_text(errors="replace"), main, files)
            report.unlink()
        elif not (out / "paper.pdf").is_file() or not (out / "paper.synctex.gz").is_file():
            raise Unavailable("LaTeX did not produce a PDF with source locations.")
        (out / "result.json").write_text(json.dumps(result))
        out.rename(folder)
        return result


def compile_project(cache, files, main):
    folder = Path(cache) / digest(files, main)
    def run():
        if (folder / "result.json").is_file():
            return json.loads((folder / "result.json").read_text())
        return _build(folder, files, main)
    return queued(folder, run)


def sync(cache, files, main, request):
    folder = Path(cache) / digest(files, main)
    if request.get("hash") != folder.name or not (folder / "paper.pdf").is_file():
        raise Unavailable("The source changed. Update the PDF first.")
    file = request.get("file")
    def number(key, maximum):
        n = request.get(key)
        if type(n) not in (int, float) or not 0 <= n <= maximum:
            raise Unavailable("Invalid location.")
        return n
    if file is not None:
        if not isinstance(file, str) or file not in files:
            raise Unavailable("Unknown file.")
        args = ["view", "-i", f"{int(number('line', 5000001))}:0:{file}"]
    else:
        args = ["edit", "-o", f"{int(number('page', 100000))}:{number('x', 100000)}:{number('y', 100000)}:/build/paper.pdf"]
    def run():
        with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
            src = Path(tmp) / "src"
            snapshot(src, files)
            cmd = ["synctex", *args] + (["-o", "/build/paper.pdf"] if file else [])
            raw = container(src, cmd, folder).decode(errors="replace")
        values = {}
        for row in raw.splitlines():
            key, _, val = row.partition(":")
            values.setdefault(key, val)
        try:
            if file:
                x, y = float(values["x"]), float(values["y"])
                if math.isfinite(x) and math.isfinite(y):
                    return dict(page=int(values["Page"]), x=x, y=y)
            else:
                target = values["Input"].removeprefix("/src/").removeprefix("./")
                if target in files:
                    return dict(file=target, line=int(values["Line"]))
        except (ValueError, KeyError):
            pass
        raise Unavailable("No matching location. Try a line of printed text.")
    return queued((folder, *args), run)


# Batch all ranges for one immutable build in the same sandbox as SyncTeX.
# Neither PDF nor SyncTeX data is parsed by a process on the host.
_CROPS = r"""
import base64, json, math, re, subprocess, sys
pdf = "/build/paper.pdf"
def read(*args):
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout

def location(name, line):
    raw = read("synctex", "view", "-i", f"{line}:0:{name}", "-o", pdf)
    cols = {}
    for key, value in re.findall(rb"^(Page|y|v|H):([^\n]+)", raw, re.M):
        cols.setdefault(key, float(value))
    return int(cols[b"Page"]), cols[b"y"]

def crop(name, first, last):
    page, top = location(name, first)
    end, bottom = location(name, last)
    if not 0 < page <= 100000 or not all(math.isfinite(x) and 0 <= x < 10000 for x in (top, bottom)):
        return None
    y = max(0, int(2 * top) - 48)
    h = min(1600, max(110, int(2 * bottom) + 60 - y)) if page == end else 1600
    data = read("pdftoppm", "-png", "-singlefile", "-f", str(page), "-r", "144",
                "-x", "0", "-y", str(y), "-W", "1800", "-H", str(h), pdf)
    if data.startswith(b"\x89PNG") and len(data) < 1000000:
        return base64.b64encode(data).decode()

for item in json.loads(sys.argv[1]):
    try:
        print(json.dumps(crop(*item)))
    except (ValueError, KeyError, OverflowError):
        print("null")
"""


def passages(cache, files, main, ranges):
    """Save PNGs under private content keys. Page reads never start workers."""
    import base64
    folder = Path(cache) / digest(files, main)
    def run():
        with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
            src = Path(tmp) / "src"
            snapshot(src, files)
            output = container(src, ["python3", "-I", "-c", _CROPS, json.dumps(ranges, ensure_ascii=False)], folder)
        images = []
        for line in output.splitlines():
            encoded = json.loads(line)
            if not encoded:
                images.append(None)
                continue
            data = base64.b64decode(encoded, validate=True)
            key = hashlib.sha256(data).hexdigest()
            dest = folder.parent / (key + ".png")
            if not dest.exists():
                with tempfile.NamedTemporaryFile(dir=folder.parent, delete=False) as f:
                    f.write(data)
                os.replace(f.name, dest)
            images.append(key)
        return images
    return queued((folder, "passages", tuple(ranges)), run) if ranges else []
