#!/usr/bin/env python3
"""Local live dashboard for the OSOS MVP.

Serves index.html and /api/status on 127.0.0.1:8090.
Status combines the plan (plan.csv) with live checks:
the Fidus Writer container, its web page, and the build log.
"""
import csv
import json
import subprocess
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE / "plan.csv"
BUILD_LOG = Path("/tmp/claude-1000/s/999184848974/scratchpad/fw-build.log")
CONTAINER = "fiduswriter"
FW_URL = "http://127.0.0.1:8000/"
PORT = 8090


def read_plan():
    with PLAN.open(newline="") as f:
        return list(csv.DictReader(f))


def docker(args):
    # The login session may predate docker-group membership, so run via sg.
    cmd = "docker " + " ".join(args)
    try:
        out = subprocess.run(["sg", "docker", "-c", cmd], capture_output=True, text=True, timeout=10)
        return out.returncode, out.stdout.strip(), out.stderr.strip()
    except Exception as e:  # noqa: BLE001
        return 1, "", str(e)


def container_status():
    code, out, err = docker(["inspect", "--format", "'{{.State.Status}}|{{.State.StartedAt}}'", CONTAINER])
    if code != 0:
        return {"state": "not created", "detail": ""}
    state, _, started = out.partition("|")
    return {"state": state, "detail": started}


def web_status():
    try:
        with urllib.request.urlopen(FW_URL, timeout=3) as r:
            return {"ok": True, "code": r.status}
    except urllib.error.HTTPError as e:
        return {"ok": e.code < 500, "code": e.code}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "code": None, "error": type(e).__name__}


def build_log(n=12):
    if not BUILD_LOG.exists():
        return {"exists": False, "lines": [], "modified": None}
    lines = BUILD_LOG.read_text(errors="replace").splitlines()
    mtime = datetime.fromtimestamp(BUILD_LOG.stat().st_mtime, timezone.utc).isoformat()
    return {"exists": True, "lines": lines[-n:], "modified": mtime}


def status():
    return {
        "now": datetime.now(timezone.utc).isoformat(),
        "plan": read_plan(),
        "plan_modified": datetime.fromtimestamp(PLAN.stat().st_mtime, timezone.utc).isoformat(),
        "container": container_status(),
        "web": web_status(),
        "build": build_log(),
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/status":
            body = json.dumps(status()).encode()
            ctype = "application/json"
        elif self.path in ("/", "/index.html"):
            body = (HERE / "index.html").read_bytes()
            ctype = "text/html; charset=utf-8"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"OSOS dashboard on http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
