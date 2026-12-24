"""Offline Playwright pass. See docs/design/access-audit.md for the osos-pw command.

Default: prepare the synthetic HTTP responses and render them in the same process.
--prepare | --stdin also works with a browser image missing the Python test dependencies.
"""
import json
import sys
from contextlib import ExitStack
from urllib.parse import urlsplit

ORIGIN = "https://test.invalid"


def prepare():
    from test_access_audit import (Audit, COPY_FILE, DRAFT, FID, INBOX, MENTION, PAGE,
                                   STATUS, SUMMARY, TITLE, errors, feed, request, roles)

    def visit(role, client, path, status, visible=(), hidden=()):
        code, headers, body = request(client, path)
        assert code == status and "no-store" in headers["Cache-Control"], (path, code)
        for word in visible:
            assert word in body, (role, path, word)
        for word in hidden:
            assert word not in body, (role, path, word)
        url = path if path.startswith("/account/") else "/edit" + path
        return dict(role=role, path=url, status=code, body=body, visible=visible, hidden=hidden,
                    content=headers["Content-Type"])

    cases = []
    for area in ("admitted", "report", "following"):
        audit = Audit()
        try:
            x = getattr(audit, area)()
            if area == "admitted":
                people = roles(x.db, x.ash, x.guest, x.writer, x.other, x.first)
            elif area == "report":
                people = roles(x.db, x.ash, x.b, x.reader, x.other, x.first)
            else:
                people = roles(x.x.db, x.ash, x.guest, x.reader, x.other, x.first)
            for role, client in people:
                member, reviewer = role == "member", role == "invited"
                visitor = role == "visitor"
                if area == "admitted":
                    granted = member or reviewer
                    cases.append(visit(role, client, PAGE, 200 if granted else 404,
                                       (TITLE,) if granted else ("Not found",),
                                       (DRAFT,) if granted else (TITLE, SUMMARY, DRAFT)))
                    cases.append(visit(role, client, COPY_FILE, 401 if visitor else 200 if member else 403,
                                       (DRAFT,) if member else (), () if member else (DRAFT,)))
                    cases.append(visit(role, client, "/api/file?id=" + FID,
                                       401 if visitor else 200 if reviewer else 403,
                                       (MENTION,) if reviewer else (), () if reviewer else (MENTION, TITLE)))
                    cases.append(visit(role, client, INBOX, 401 if visitor else 200,
                                       ("mention", "asked") if reviewer else (),
                                       () if reviewer else ("mention", "asked", TITLE)))
                    if not visitor:
                        cases.append(visit(role, client, "/account/inbox/", 200, (SUMMARY,) if member else (),
                                           () if member else (SUMMARY,)))
                elif area == "report" and not visitor:
                    cases.append(visit(role, client, errors.URL, 200,
                                       (errors.SECRET,) if member else ("No reports here yet.",),
                                       () if member else (errors.SECRET,)))
                elif area == "following":
                    cases.append(visit(role, client, STATUS, 401 if visitor else 200,
                                       () if visitor else ('"following": ' + str(member).lower(),)))
                    if not visitor:
                        cases.append(visit(role, client, feed.BASE + "?view=saved", 200,
                                           ("Paper title",) if member else (), () if member else ("Paper title",)))
        finally:
            audit.doCleanups()
    return cases


def render(browser, width, cases):
    # Same reviewer tab before and after the role deletion. Intercept every request.
    pages, active = {}, {}
    with ExitStack() as stack:
        for case in cases:
            person = "invited" if case["role"] == "revoked" else case["role"]
            if person not in pages:
                context = browser.new_context(viewport=dict(width=width, height=850),
                                              service_workers="block", java_script_enabled=False)
                stack.callback(context.close)

                def serve(route, who=person):
                    current = active[who]
                    if route.request.url != ORIGIN + current["path"]:
                        return route.abort()
                    route.fulfill(status=current["status"], body=current["body"],
                                  content_type=current["content"], headers={"Cache-Control": "no-store"})

                context.route("**/*", serve)
                pages[person] = context.new_page()
            active[person] = case
            page = pages[person]
            response = page.goto(ORIGIN + case["path"], timeout=10000)
            key = width, case["role"], urlsplit(case["path"]).path
            assert response.status == case["status"], key
            text = page.locator("body").inner_text()
            assert all(word in text for word in case["visible"]), key
            assert all(word not in text for word in case["hidden"]), key
    print(f"{width}px passed {len(cases)} responses")


if __name__ == "__main__":
    if sys.argv[1:] == ["--prepare"]:
        print(json.dumps(prepare()))
    else:
        from playwright.sync_api import sync_playwright
        cases = json.load(sys.stdin) if sys.argv[1:] == ["--stdin"] else prepare()
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for width in (375, 1366):
                render(browser, width, cases)
            browser.close()
