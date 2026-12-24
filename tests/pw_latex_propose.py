"""Private loopback fixture. Run with the same cached dependencies as pw_latex_write."""
import json
import subprocess
import sys


def prepare(store, width):
    from test_latex_write import author, FID, LABEL
    import auth, accounts, account_ui, identity
    store.proposals = dict(dir=store.review_dir.parent / "copies", spaces={}, root=None, max=20)
    store.cfg["features"]["latex_import"] = True
    store.cfg["features"].update(proposal_pages=True, proposal_rounds=True, proposal_checks=True)
    path = store.roots[LABEL] / "main.tex"
    text = path.read_text().replace(r"\input{sections/results}", r"""\input{sections/results}

See our field notes \cite{fieldnotes}.
\bibliographystyle{plain}
\bibliography{refs}""")
    path.write_text(text)
    subprocess.run(["git", "commit", "-qam", "Add field notes"], cwd=path.parent, check=True)
    # Real scoped account sessions, entirely inside the disposable fixture.
    people = [auth.create("Dana Bell", "reviewer", [LABEL], start=FID)[0], author("Mira Chen")[0]["id"]]
    db = store.review_dir.parent / "fixture.db"
    accounts.migrate(auth.USERS, db, platform_accounts=True)
    accounts.DB = str(db)
    account_ui.SESSION, account_ui.CSRF = "fixture_session", "fixture_form"
    sessions = []
    with accounts.connect(write=True) as conn:
        for uid, name in zip(people, ("Dana Bell", "Mira Chen")):
            conn.execute("UPDATE accounts SET handle=?, display_name=?,pending=0 WHERE id=?",
                         (name.split()[0].lower(), name, uid))
            sessions.append(identity._session(conn, uid, "", False, None)[0])
    return [width, *sessions]


def verify(store):
    import accounts
    accounts.DB = None
    private, = store.tex_owners
    assert subprocess.check_output(["git", "rev-list", "--count", "HEAD"], cwd=store.roots[private]).strip() == b"1"
    from test_latex_write import LABEL
    root = store.roots[LABEL]
    text = (root / "main.tex").read_text()
    assert "at first light" in text and "four crossings" not in text
    assert "Dana Bell" in subprocess.check_output(["git", "log", "-1", "--format=%an"], cwd=root, text=True)
    assert not subprocess.check_output(["git", "status", "--porcelain"], cwd=root)


def proxy(base, origin):
    class Site(base):
        def do_GET(self):
            # Direct loopback uses the relay's own port. The account link uses the public mount.
            if self.path.startswith("/edit/"):
                return self.send(302, b"", "text/plain", [("Location", self.path[5:])])
            if self.path.startswith("/api/me"):
                self.headers["X-Forwarded-Prefix"] = "/edit"
            super().do_GET()

        def do_POST(self):
            if self.path.startswith(("/en/papers/", "/account/latex/")):
                assert self.headers["Origin"] == origin
                self.headers.replace_header("Origin", origin.replace("http:", "https:"))
                self.headers["X-Forwarded-Proto"] = "https"
            super().do_POST()
    return Site


def drive():
    from playwright.sync_api import sync_playwright, expect
    origin, (width, reviewer, owner) = json.load(sys.stdin)
    assert origin.startswith("http://127.0.0.1:")
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors = []

        def page(cookie):
            ctx = browser.new_context(viewport=dict(width=width, height=844 if width == 390 else 1000))
            ctx.route("**/*", lambda route: route.continue_()
                      if route.request.url.startswith(origin + "/") else route.abort())
            ctx.add_cookies([dict(name="fixture_session", value=cookie, url=origin),
                             dict(name="fixture_form", value="n"*43, url=origin)])
            p = ctx.new_page()
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.on("response", lambda r: print("HTTP", r.status, r.url.split("?")[0]) if r.status >= 400 else None)
            p.set_default_timeout(30000)
            p.goto(origin)
            try:
                p.locator("#tex .cm-content").wait_for(timeout=9000)
            except Exception:
                print(errors, p.locator("body").inner_text()[-500:])
                raise
            return p

        def shot(p, label):
            for image in p.locator("figure img").all():
                image.scroll_into_view_if_needed()
            p.wait_for_function("[...document.querySelectorAll('figure img')].every(i => i.complete && i.naturalWidth)")
            assert p.evaluate("""() => {
              const box = document.querySelector('#tex') || document.documentElement;
              return box.scrollWidth <= innerWidth && !document.body.innerText.includes('pull request')
            }""")
            p.screenshot(path=f"/shots/{width}-{label}.png", full_page=True)

        def click(p, name):
            p.get_by_role("button", name=name, exact=True).last.click()

        def select(p, fragment):
            line = p.locator("#tex .cm-line").filter(has_text=fragment).first
            line.click()
            p.keyboard.press("Home")
            p.keyboard.press("Shift+End")

        def tab(p, word):
            p.locator("nav a").filter(has_text=word).click()

        a, b = page(reviewer), page(owner)
        try:
            for p in (a, b):
                expect(p.locator("#tex-progress")).to_have_text("Up to date")
            select(a, "current at sunrise")
            click(a, "Comment")
            a.locator(".tex-dialog textarea").fill("What time did the measurements start?")
            click(a, "Send comment")
            expect(a.locator(".tex-dialog article")).to_contain_text("measurements")
            click(a, "Close")
            click(a, "Suggesting")
            expect(a.locator("#tex-modes")).to_contain_text("Shared paper")
            expect(a.locator("#tex-progress")).to_have_text("Up to date")
            select(a, "three crossings")
            a.keyboard.insert_text("footbridge. We compare four crossings")
            select(a, "current at sunrise")
            a.keyboard.insert_text("We measured the current at first light.")
            expect(a.locator("#tex-save")).to_have_text("Saved in your copy")
            expect(b.locator("#tex-source")).to_contain_text("at sunrise")
            a.reload()
            expect(a.locator("#tex-source")).to_contain_text("first light")
            expect(a.locator("#tex-progress")).to_have_text("Up to date")
            shot(a, "suggesting")
            click(a, "Propose")
            a.get_by_label("Proposal title").fill("Clarify when observations began")
            a.get_by_label("Why this change helps").fill("Match the timing and crossing count to the field notes.")
            shot(a, "send")
            click(a, "Send proposal")
            a.wait_for_url("**/en/papers/river-study/changes/1/")
            expect(a.locator("body")).to_contain_text("Proposal 1")
            assert not a.locator('button[value^="accept"]').count()
            click(b, "Comments")
            b.locator(".tex-dialog textarea").fill("Just before sunrise, at first light.")
            click(b, "Reply")
            expect(b.locator(".tex-dialog article")).to_contain_text("Just before")
            click(b, "Resolve")
            expect(b.locator(".tex-dialog article")).to_contain_text("Resolved")
            click(b, "Close")
            click(b, "Proposals")
            b.locator(".tex-dialog a").first.click()
            expect(b.locator("body")).to_contain_text("Proposal 1")
            shot(b, "overview")
            tab(b, "Discussion")
            for word in ("Just before", "measurements", "Resolved"):
                expect(b.locator("body")).to_contain_text(word)
            shot(b, "discussion")
            tab(b, "Checks")
            expect(b.locator("li[data-check],p[data-check]")).to_have_count(3)
            expect(b.locator("body")).to_contain_text("3 of 3")
            shot(b, "checks")
            tab(b, "Rounds")
            expect(b.locator("article")).to_have_count(2)
            shot(b, "rounds")
            tab(b, "What changed")
            expect(b.locator("article")).to_have_count(2)
            expect(b.locator("ins").last).to_contain_text("first light")
            expect(b.locator("img")).to_have_count(4)
            shot(b, "changes")
            b.locator("article").nth(1).locator("textarea").fill("The first observation preceded sunrise.")
            click(b, "Accept paragraph 2")
            tab(b, "What changed")
            b.locator("article").first.locator("textarea").fill("Only three crossings were measured.")
            click(b, "Decline paragraph 1")
            expect(b.locator("body")).to_contain_text("Accepted in part")
            shot(b, "decision")
            b.get_by_role("link", name="Paper", exact=True).click()
            expect(b.locator("#tex-source")).to_contain_text("first light")
            expect(b.locator("#tex-source")).to_contain_text("three crossings")
            if width == 390:
                click(b, "PDF")
            expect(b.locator("#tex canvas")).to_be_visible()
            # Read back the actual cached PDF, not the editor's status text.
            text = b.evaluate("""async () => {
                const js = await import('./pdfjs/pdf.min.mjs');
                const q = new URLSearchParams({action:'tree', id:'River study/main.tex'});
                const {hash} = await (await fetch('api/latex?' + q)).json();
                q.set('action','pdf'); q.set('hash',hash);
                const pdf = await js.getDocument({data: await (await fetch('api/latex?' + q)).arrayBuffer(),
                                                  isEvalSupported:false}).promise;
                const page = await pdf.getPage(1);
                return (await page.getTextContent()).items.map(x=>x.str).join(' ');
            }""")
            assert "first light" in text.replace("ﬁ", "fi") and "three crossings" in text, text
            shot(b, "accepted-pdf")
            import io, zipfile
            raw = io.BytesIO()
            with zipfile.ZipFile(raw, "w") as archive:
                archive.writestr("main.tex", r"""\documentclass{article}
\title{Field notebook}
\author{Mira Chen}
\begin{document}
\maketitle
\input{notes}
\end{document}""")
                archive.writestr("notes.tex", "Observations by the river.")
            b.goto(origin + "/account/latex/")
            b.locator('input[type="file"]').set_input_files(dict(name="notebook.zip",
                mimeType="application/zip", buffer=raw.getvalue()))
            shot(b, "import")
            click(b, "Import a private project")
            link = b.get_by_role("link", name="Open project")
            expect(link).to_be_visible()
            shot(b, "project")
            link.click()
            expect(b.locator("#tex-source")).to_contain_text("Field notebook")
            expect(b.locator("#tex-progress")).to_have_text("Up to date")
            assert not b.locator("#tex-modes").count()
            shot(b, "private")
            assert not errors, errors
            print(width, "private copy, checks, crops, resolved replies, partial decision and PDF passed")
        except Exception:
            print("errors", errors)
            for p in (a, b):
                print(p.locator("body").inner_text()[-900:])
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    if "--drive" in sys.argv:
        drive()
    else:
        import pw_latex_write
        for width in (1440, 390):
            pw_latex_write.run(scenario=sys.modules[__name__], width=width)
