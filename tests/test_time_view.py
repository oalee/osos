"""Offline timeline geometry check. Requires the local osos-pw image."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[min(1, len(Path(__file__).resolve().parents) - 1)]


def build(dist):
    for lang in ("en", "fa"):
        (dist / lang).mkdir(parents=True)
    hook, = (ROOT / "tools/build_hooks").glob("*-time-view.sh")
    subprocess.run(["sh", hook], check=True, env=dict(
        os.environ, ROOT=str(ROOT), DIST=str(dist), OSOS_TIME_VIEW="1"))
    shutil.copy(ROOT / "shell/shell.css", dist / "en/_app")
    for name in ("vazirmatn.css", "fonts/Vazirmatn-Variable.woff2"):
        target = dist / "assets" / name
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy(ROOT / "assets" / name, target)


CHECK = """() => {
    const labels = [...document.querySelectorAll('.tv-lb, .tv-c, .tv-lname')]
        .filter(e => e.getClientRects().length);
    const errors = [];
    for (const [i, e] of labels.entries()) {
        const a = e.getBoundingClientRect();
        if ([e, ...e.children].some(n => n.scrollWidth > n.clientWidth + 1))
            errors.push('clipped ' + e.textContent);
        for (const other of labels.slice(i + 1)) {
            const b = other.getBoundingClientRect();
            if (a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom)
                errors.push(e.textContent + ' overlaps ' + other.textContent);
        }
    }
    return [labels.filter(e => e.matches('.tv-lb')).length, errors];
}"""


def check():
    from playwright.sync_api import sync_playwright
    failures = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        def local(route):
            path = Path("/site") / route.request.url.split("/", 3)[-1]
            if path.is_file():
                route.fulfill(path=path)
            else:
                route.abort()
        page.route("**/*", local)
        for lang in ("en", "fa"):
            for width in (375, 1366, 1920):
                page.set_viewport_size(dict(width=width, height=1000))
                page.goto(f"https://fixture.invalid/{lang}/science-through-time/index.html")
                page.wait_for_selector(".tv-n")
                page.evaluate("document.fonts.ready")
                count, errors = page.evaluate(CHECK)
                print(lang, width, count, errors)
                if Path("/shots").is_dir():
                    page.screenshot(path=f"/shots/{lang}-{width}.png")
                if count < 10 or errors:
                    failures.append((lang, width, count, errors))
        browser.close()
    assert not failures, failures


if __name__ == "__main__":
    if "--browser" in sys.argv:
        check()
    else:
        with tempfile.TemporaryDirectory() as tmp:
            build(Path(tmp))
            args = ["docker", "run", "--rm", "--pull=never", "--network=none",
                    "-v", f"{tmp}:/site:ro", "-v", f"{Path(__file__).resolve()}:/test.py:ro"]
            if os.environ.get("TIME_SHOTS"):
                args.extend(["-v", os.environ["TIME_SHOTS"] + ":/shots"])
            subprocess.run(args + ["osos-pw", "python3", "-B", "/test.py", "--browser"], check=True)
