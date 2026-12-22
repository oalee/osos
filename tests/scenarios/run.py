"""One private scratch editor per case. No target URL or real credentials accepted."""
import argparse
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import pw_collab_journey as journey

CASES = ("two-users-live-edit", "suggest-and-accept", "suggest-and-decline-with-reason",
         "comment-thread", "report-error", "own-copy-proposal", "conflict", "permissions",
         "phone-suggest", "phone-comment", "farsi-ui", "write-collab")
PUBLIC = "https://ososcience.duckdns.org/en/papers/open-science-civic-tech/"


def cases():
    if not (HERE / "contrib/__init__.py").is_file():
        return CASES
    from contrib import CASES as extra
    return CASES + tuple("contrib." + name.removeprefix("contrib.") for name in extra)


def readonly(shots):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        page = pw.chromium.launch().new_page(java_script_enabled=False, service_workers="block")
        page.route("**/*", lambda r: r.abort())
        response = page.request.get(PUBLIC, max_redirects=0)
        assert response.ok
        page.set_content(response.text())
        page.wait_for_selector("#reading p[id]")
        page.screenshot(path=shots / "reading.png")


def scratch(name, shots):
    with tempfile.TemporaryDirectory() as work:
        slug = "open-science-civic-tech"
        f = journey.Fixture(Path(work), label="Open science paper", slug=slug,
                            doc=slug + "-paper.md", reports=name == "report-error")
        import common
        if f.store.reports:
            dist = f.repo / "site/_build/html"
            for rel, text in [(f"en/papers/{slug}/index.html", f.render()),
                              (f"api/papers/{slug}/activity.json",
                               json.dumps(dict(version=dict(number=1), propose_url="/edit/")))]:
                path = dist / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
        case = importlib.import_module(name.replace("-", "_"))

        def drive(pw, fixture, origin):
            ctx = common.Session(pw, fixture, origin, shots)
            try:
                case.run(ctx)
            finally:
                ctx.capture()
            from contrib import GAPS
            expected = GAPS.get(name.removeprefix('contrib.'))
            actual = [gap.split(' · ')[0] for gap in ctx.gaps]
            if actual != ([expected] if expected else []):
                raise AssertionError('Unexpected scenario gap or unreviewed pass')
            if ctx.gaps:
                print(", ".join(ctx.gaps))
                raise SystemExit(42)

        journey.browser(f, drive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live-readonly", action="store_true")
    available = CASES if "--live-readonly" in sys.argv else cases()
    parser.add_argument("--case", choices=available)
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        try:
            if args.live_readonly:
                readonly(args.worker)
            elif args.case == "write-collab":
                import pw_write_collab
                pw_write_collab.run()
            else:
                scratch(args.case, args.worker)
        except Exception as exc:
            # Browser exceptions can contain the invitation URL. Report code locations only.
            import traceback
            frames = traceback.extract_tb(exc.__traceback__)
            print(type(exc).__name__, *(f"{Path(x.filename).name}:{x.lineno}" for x in frames if
                                        Path(x.filename).resolve().is_relative_to(HERE.parent)))
            return 1
        return 0
    root = Path(tempfile.mkdtemp(prefix="scenario-shots-", dir=os.environ.get("SCENARIO_SHOTS")))
    failed = False
    print(f"{'scenario':34} result  time     screenshot dir", flush=True)
    for name in (["public-reading"] if args.live_readonly else [args.case] if args.case else available):
        directory = root / name
        directory.mkdir()
        start = time.monotonic()
        flags = ["--live-readonly"] if args.live_readonly else ["--case", name]
        proc = subprocess.run([sys.executable, "-B", __file__, *flags, "--worker", directory],
                              capture_output=True, text=True)
        detail = proc.stdout.strip().splitlines()
        result = {0: "pass", 42: "xfail"}.get(proc.returncode, "fail")
        failed |= result == "fail"
        print(f"{name:34} {result:6} {time.monotonic()-start:5.1f}s   {directory}", flush=True)
        if result != "pass":
            print("  ", detail[-1] if detail else "worker exited", flush=True)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
