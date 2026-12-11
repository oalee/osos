# Pre-publish review, 2026-12-11 (claude-fable-5-2)

Scope: what could embarrass or harm on the live site. Staging http://127.0.0.1:8094 (build 15:30Z, --only shell) against live 20261211-144449.

Verdict: PUBLISH (one fix already committed, 1cc9986).

Checked and fine
- Five schools: the names, the citation (Fecher and Friesike 2014, Opening Science, Springer, doi:10.1007/978-3-319-00026-8_2) and the "asks" lines match the source; the page says the wording is ours. Small note, not a blocker: "and understand it" in the Democratic row is closer to the Public school in the source.
- Costs: api/finances.json total 385.29 EUR; home bars 344 / 21 / 14 / 4 / 3 (sum 386 by rounding); the case says about 4 euros.
- Links: all 27 landing links and assets and the 17 top bar links answer 200 on staging. /edit/ and /git/osos/osos are 403 / 404 on staging only (not served there); both are 200 on live.
- Approve / Request changes: not in any HTML. /_deliv/actions.js is shipped and returns at once unless the host is 127.0.0.1 or localhost. It names the local endpoint (127.0.0.1:8090) in its text; harmless, but leave it out of the release if "must not appear" is meant strictly.
- Privacy: 0 hits of the private word list in tracked files, untracked files and the staging pages; no email addresses.
- Farsi media: staging still holds fa-sample-* and p4-best-fa* because the fast build does not clean variants/. The full build of publish.sh starts from an empty folder and copies only video/publish.txt, so they leave. After publishing, check that /variants/video/p4-best-fa.mp4 answers 404. No page embeds a video that leaves (only file names in text on the finances and localization-farsi pages).
- Review marks: pages say "not yet reviewed by a person"; nothing claims a review.
- Phone 375: dev/shots/2026-12-11/pm/home/r3/home-375-full.png (16:30, same build) reads well, no overflow. I could not take a fresh shot (no browser for this user).

Fixed
- The public Farsi video project page had a "Test it" link to http://127.0.0.1:8090/#try/O-017. tools/deliverables.py now writes "in the workbench on the author's computer (not on the public site)" for local addresses, in the HTML and the Markdown block; the page was rendered again; render --check, check and tests pass. The staging page shows the fix only after the next build.

Left for later
- The same deliverable's steps on that public page still tell the reader to restart the workbench (python3 dashboard/server.py): author instructions on a public page.
- publish.sh commits with git add -A: the untracked *.lock files and dev/events.jsonl, dev/seen.json would enter the public repository unless ignored.
