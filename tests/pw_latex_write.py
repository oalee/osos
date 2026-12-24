"""Loopback-only fixture. Uses cached editor modules, Node, osos-pw and osos-tex."""
import json
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer


def drive():
    from playwright.sync_api import sync_playwright, expect
    origin, sessions = json.load(sys.stdin)
    assert origin.startswith("http://127.0.0.1:")
    expect.set_options(timeout=18000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors = []

        def page(cookie):
            context = browser.new_context(viewport=dict(width=1440, height=940))
            context.route("**/*", lambda route: route.continue_()
                          if route.request.url.startswith(origin + "/") else route.abort())
            context.add_cookies([dict(name="osos_ed", value=cookie, url=origin)])
            p = context.new_page()
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.on("console", lambda m: print(m.text[:180]) if m.type == "error" else None)
            p.goto(origin + "/")
            p.set_default_timeout(18000)
            p.locator("#tex .cm-content").wait_for()
            return p

        def shot(p, label):
            assert p.evaluate("document.querySelector('#tex').scrollWidth <= innerWidth")
            p.screenshot(path="/shots/" + label + ".png")

        def click(p, name):
            p.locator("#tex").get_by_role("button", name=name, exact=True).last.click()

        def move(p, line):
            p.locator("#tex .cm-line").filter(has_text=line).first.click()
            p.keyboard.press("End")

        a, b = [page(s) for s in sessions]
        try:
            for p in (a, b):
                expect(p.locator("#tex-people")).to_contain_text("Alex Reed")
                expect(p.locator("#tex-people")).to_contain_text("Mira Chen")
                expect(p.locator("#tex .tk-heading").first).to_be_visible()
                expect(p.locator("#tex canvas")).to_be_visible()
            move(a, "current at sunrise")
            a.keyboard.type(" The sky was clear.")
            expect(b.locator("#tex-source")).to_contain_text("sky was clear")
            move(b, "length of riverbank")
            b.keyboard.type(" We repeated each trial.")
            expect(a.locator("#tex-source")).to_contain_text("repeated each trial")
            expect(a.locator("#tex-save")).to_contain_text("Saved")
            a.wait_for_timeout(3000)
            expect(a.locator("#tex-progress")).to_have_text("Up to date")
            shot(a, "1440-writing")
            shot(b, "1440-peer")
            move(a, "current at sunrise")
            click(a, "Find in PDF")
            spot = a.locator("#tex-spot")
            expect(spot).to_be_visible()
            location = spot.bounding_box()
            a.mouse.click(location["x"] + 12, location["y"] + 12)
            expect(a.locator("#tex .cm-selectionBackground").first).to_be_visible()
            move(a, "current at sunrise")
            a.keyboard.press("Shift+Home")
            click(a, "Comment")
            a.locator(".tex-dialog textarea").fill("Did we record the water level too?")
            click(a, "Send comment")
            expect(a.locator(".tex-dialog article")).to_contain_text("water level")
            shot(a, "1440-comment")
            click(a, "Close")
            click(b, "Comments")
            b.locator(".tex-dialog textarea").fill("Yes, in the field notes.")
            click(b, "Reply")
            expect(b.locator(".tex-dialog article")).to_contain_text("field notes")
            click(b, "Resolve")
            expect(b.locator(".tex-dialog article")).to_contain_text("Resolved")
            click(b, "Close")
            click(a, "History")
            expect(a.locator(".tex-dialog .tex-add").first).to_be_visible()
            shot(a, "1440-history")
            click(a, "Who wrote this?")
            expect(a.locator(".tex-dialog article").first).to_be_visible()
            expect(a.locator(".tex-dialog")).to_contain_text("Alex Reed")
            click(a, "Close")
            a.set_viewport_size(dict(width=390, height=844))
            shot(a, "390-source")
            click(a, "PDF")
            shot(a, "390-pdf")
            click(a, "Zoom")
            expect(a.locator("#tex-paper")).to_have_class("zoom")
            click(a, "Fit")
            click(a, "Files")
            shot(a, "390-files")
            import base64
            a.locator("#tex-files input").set_input_files(dict(name="leaf.png", mimeType="image/png",
                buffer=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")))
            a.locator(".tex-dialog .primary").click()
            expect(a.locator("#tex-tree")).to_contain_text("leaf.png")
            click(a, "refs.bib")
            expect(a.locator("#tex-source")).to_contain_text("@misc")
            expect(b.locator("#tex-source")).to_contain_text("current at sunrise")
            click(a, "Files")
            click(a, "+ Add file")
            a.locator(".tex-dialog input").fill("sections/method.tex")
            click(a, "Add file")
            expect(a.locator("#tex-filename")).to_have_text("sections/method.tex")
            a.locator("#tex .cm-content").click()
            a.keyboard.type("Notes")
            click(a, "Files")
            click(a, "Rename sections/method.tex")
            a.locator(".tex-dialog input").fill("sections/notes.tex")
            click(a, "Rename file")
            expect(a.locator("#tex-filename")).to_have_text("sections/notes.tex")
            expect(a.locator("#tex-source")).to_contain_text("Notes")
            click(a, "Files")
            click(a, "results.tex")
            expect(a.locator("#tex-source")).to_contain_text("Flow speed")
            move(a, "Flow speed")
            a.keyboard.insert_text(r"\undefinedriver")
            expect(a.locator("#tex-error")).to_contain_text("line 1")
            shot(a, "390-error")
            click(a, "sections/results.tex · line 1")
            expect(a.locator("#tex .cm-selectionBackground").first).to_be_visible()
            a.keyboard.insert_text(r"\section{Flow speed}")
            expect(a.locator("#tex-error")).to_be_empty()
            assert not errors, errors
            print("Two live authors, real PDF, two-way SyncTeX, threads, history, file rooms and recovery passed.")
        except Exception:
            print("Browser errors", errors)
            for p in (a, b):
                print(p.locator("#tex").inner_text()[:460])
            raise
        finally:
            browser.close()


def run(*, scenario=None, width=None):
    from test_latex_write import ROOT, SCRATCH, fixture, author
    SCRATCH.mkdir(exist_ok=True)
    editor = ROOT / "editor"
    modules = Path(os.environ.get("NODE_PATH", editor / "node_modules")).resolve()
    shots = ROOT / "dev/shots/2026-12-24" / ("LATEX-PROPOSE" if scenario else "LATEX-WRITE")
    shots = Path(os.environ.get("LATEX_SHOTS", shots))
    shots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SCRATCH) as scratch:
        work = Path(scratch)
        store = fixture(work)
        import server
        if scenario:
            sessions = scenario.prepare(store, width)
        else:
            sessions = [author(name)[1] for name in ("Mira Chen", "Alex Reed")]
        server.STATIC = work / "static"
        shutil.copytree(editor / "static", server.STATIC)
        args = shlex.split(json.loads((editor / "package.json").read_text())["scripts"]["build"])
        args[0] = str(modules / ".bin/esbuild")
        args[args.index("--outfile=static/app.js")] = "--outfile=" + str(server.STATIC / "app.js")
        subprocess.run(args, cwd=editor, check=True)
        shutil.copytree(editor / "collab", work / "collab")
        (work / "node_modules").symlink_to(modules)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            store.collab_port = sock.getsockname()[1]
        with ThreadingHTTPServer(("127.0.0.1", 0), None) as http:
            port = http.server_port
            origin = f"http://127.0.0.1:{port}"
            handler = server.make_handler(store, port, "fixture.invalid")
            if scenario:
                handler = scenario.proxy(handler, origin)
            http.RequestHandlerClass = handler
            threading.Thread(target=http.serve_forever, daemon=True).start()
            env = dict(os.environ, PORT=str(store.collab_port), PY=origin, SECRET_FILE=str(store.secret_file))
            with subprocess.Popen([os.environ.get("NODE", "node"), "collab/server.mjs"], cwd=work, env=env) as relay:
                try:
                    subprocess.run(["docker", "run", "--pull", "never", "--rm", "-i", "--network", "host",
                                    "--user", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp",
                                    "-v", f"{Path(scenario.__file__ if scenario else __file__).resolve()}:/walk.py:ro", "-v", f"{shots}:/shots",
                                    "osos-pw", "python3", "-B", "/walk.py", "--drive"],
                                   input=json.dumps([origin, sessions]), text=True, check=True, timeout=160)
                finally:
                    relay.terminate()
                    relay.wait(8)
                    http.shutdown()
            if scenario:
                scenario.verify(store)


if __name__ == "__main__":
    drive() if "--drive" in sys.argv else run()
