"""One isolated browser walk per width. See docs/design/journeys-report.md."""
from contextlib import ExitStack
from functools import cache
import json
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
os.environ["OSOS_PRIVACY_LISTS"] = os.devnull
import open_step2_browser as review
import open_step4_browser as routes
import open_step5_browser as feed
from open_step5_browser import HTML, ORIGIN, START, button, visit
import test_paper_reading as reading
import test_err_pilot as pilot

PAPER = reading.PAPER
SHOTS = ROOT / "dev/shots/2026-12-22/journeys"
CONFIG = json.loads((ROOT / "editor/config.json").read_text())
FLAGS = CONFIG["features"]
ASSETS = {
    "/assets/osos-topbar.js": "topbar.js", "/assets/osos-topbar.css": "topbar.css",
    "/topbar.js": "topbar.js",
    **{"/en/_app/" + name: name for name in
       ("listings.js", "listings.css", "ds.css", "problem.css", "pcards.css", "projects.css", "shell.css", "say.js", "problem.js",
        "items.css", "items.js", "item-browse.js")},
}


def configure(f):
    """Only copy settings. Never import deployment roots, credentials or grants."""
    cfg = f.store.cfg
    cfg["signup"] = CONFIG["signup"]
    cfg["features"].clear()
    cfg["features"].update(FLAGS)
    f.store.paragraph_comments = FLAGS["paragraph_comments"]
    assert not CONFIG["proposals"]["wlf_text"]
    cfg["proposals"]["allow"] = ["First"]
    for key in list(f.store.review_papers):
        if key != "First":
            del f.store.review_papers[key]
    f.store.paper_labels = {"First"}


@cache
def paper():
    dist = reading.build(changed=False)
    html = reading.papers.path(dist, PAPER).read_text()
    html = reading.paper_workspace.copy_links(html, reading.SLUG, "en")
    return html.replace("</head>", """
<link rel="stylesheet" href="/look.css"><link rel="stylesheet" href="/topbar.css">
<link rel="stylesheet" href="/paper-bar.css"><script defer src="/topbar.js"></script>
<script defer src="/bar.js"></script></head>""")


def paper_fixture(stack):
    html = paper()
    f = pilot.Pilot()
    stack.callback(f.doCleanups)
    f.setUp()
    configure(f)
    f.article = html
    version = CONFIG["proposals"]["papers"]["Open science paper"]["released_version"]
    assert version == f.version == f.sp["released_version"]
    return f


def public(f, pages, path, req):
    if req.method == "GET":
        if path in pages:
            return 200, HTML, pages[path]
        if path == "/en/":  # CSP-safe auxiliary tab used by Step 5.
            return 200, HTML, START + "<body></body>"
        if path in ASSETS:
            asset = ROOT / "shell" / ASSETS[path]
            return 200, {"Content-Type": routes.TYPES[asset.suffix]}, asset.read_bytes()
        if path in ("/en/_app/problems-preview.js", "/en/_app/problems-preview.css"):
            asset = ROOT / "site/problems" / ("preview" + Path(path).suffix)
            return 200, {"Content-Type": routes.TYPES[asset.suffix]}, asset.read_bytes()
        if path == "/en/_app/paper-reading.css":
            css = "\n".join((ROOT / "shell" / name).read_text() for name in ("ds.css", "papers.css", "paper.css"))
            return 200, {"Content-Type": "text/css"}, css
        if path == "/bar.js":
            bar = (ROOT / "shell/paper-bar.js").read_text()
            words = (ROOT / "editor/writer.yml").read_text()
            return 200, {"Content-Type": routes.TYPES[".js"]}, bar.replace("/*WRITER_WORDS*/null", words)
        if path == "/say":
            return 200, {"Content-Type": "application/json"}, '{"ok":false}'
        if path == f"/api/papers/{reading.SLUG}/activity.json":
            data = dict(schema_version=1, version=dict(number=f.version), slug=reading.SLUG,
                        tab_urls=dict(read=PAPER), propose_url="/edit/#paper=" + reading.SLUG)
            return 200, {"Content-Type": "application/json"}, json.dumps(data)
    if path.startswith(("/account/", "/api/me", "/edit/api/", "/edit" + PAPER)):
        return routes.editor(f, path, req)
    return 404, {}, ""


class Walk:
    def __init__(self, story, width, stack, browser):
        self.story, self.width, self.stack, self.browser = story, width, stack, browser
        self.events, self.errors = [], []
        self.clicks = 0
        self.started = None
        self.excluded = 0

    def page(self, client, respond):
        def route(path, req):
            result = respond(path, req)
            if result[0] == 404 and not result[1]:
                self.errors.append("Unrouted " + path.split("?")[0])
            return result

        page = routes.participant(self.stack, self.browser, self.width, "light", route,
                                  step=self.story, json_api=True, redirects=("/account/", review.PROPOSAL))
        page.context.on("weberror", lambda e: self.errors.append(str(e.error)))
        page.context.add_cookies([dict(name=k, value=v, url=ORIGIN + "/", secure=True,
                                       httpOnly=True, sameSite="Lax") for k, v in client.jar.items() if v])
        return page

    def open(self, page, url, title):
        if self.started is None:
            self.started = perf_counter()
        visit(page, url)
        self.step(title)

    def click(self, locator, title, explanation=""):
        locator.click()
        self.clicks += 1
        self.step(title, explanation)

    def step(self, title, explanation=""):
        elapsed = round((perf_counter() - self.started - self.excluded) * 1000)
        self.events.append(dict(ms=elapsed, clicks=self.clicks, step=title, explanation=explanation))

    def capture(self, page, label, mask=()):
        routes.check(page, self.width)
        assert not self.errors, self.errors
        before = perf_counter()
        page.screenshot(path=SHOTS / f"{self.story}-{self.width}-{label}.png", mask=list(mask))
        self.excluded += perf_counter() - before

    def result(self):
        return dict(story=self.story, width=self.width, clicks=self.clicks, steps=self.events,
                    ms=self.events[-1]["ms"] if self.events else None, errors=self.errors)


def run(story, exercise):
    from playwright.sync_api import sync_playwright
    scratch = ROOT.parent / "osos-scratch-journeys"
    created = not scratch.exists()
    scratch.mkdir(exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=scratch) as tmp, patch.dict(os.environ, TMPDIR=tmp):
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                try:
                    for width in (375, 1366):
                        with ExitStack() as stack:
                            walk = Walk(story, width, stack, browser)
                            try:
                                exercise(walk)
                                assert not walk.errors, walk.errors
                                result = walk.result()
                                if story == "curious":
                                    assert result["ms"] <= 30000, "Claim walk exceeded 30 seconds"
                                (SHOTS / f"{story}-{width}.json").write_text(json.dumps(result, indent=2) + "\n")
                            finally:
                                print(json.dumps(walk.result()), flush=True)
                finally:
                    browser.close()
    finally:
        if created:
            scratch.rmdir()
