# Reviewer tickets: build log (R1 to R19)

AI draft (Claude Sonnet 5.5, 2026-12-16), not reviewed by a person. Design: `docs/DESIGN-2026-12-16-REVIEWERS.md`.

## R1: rehearsal of the editor as a reviewer

Method: `python3 editor/test/live/run.py reviewer-rehearsal.js owner reviewer --dir DIR` runs a scratch editor (own ports 8230/8231,
own users, own review folder) on a copy of chapter 5 as a scratch chapter. Nothing of the real paper or the running editor is touched.
Desktop 1366 and phone 375. Screenshots: `dev/shots/2026-12-16/reviewers/r1-*.png`.

Works (checked): invite link lands a reviewer in Rich text with a pseudonym; select a paragraph, one click on Comment, type, Enter;
the author sees the card at once and replies, the reviewer sees the reply; the reviewer has no Editing/Suggesting switch and
everything typed is a suggestion; the author sees "X becomes Y", Accept changes the text with no leftover marks; History (author)
shows pseudonyms only, no real name; on the phone the Comment button sits in the bottom strip, the list of comments opens from
More, no sideways scroll.

What breaks or is rough (not fixed unless stated):
1. Citations written `[@key]` (the way chapter 5 writes them) showed as raw text. Fixed in R18.
2. `{table}` blocks showed as raw code, Persian paragraphs were left-aligned. Fixed in R18.
3. A MyST label line `(sec:snap)=` shows as plain text above the chapter heading in Rich text. Listed.
4. A reviewer cannot see History (hidden by design); the "Resolve" button is offered to reviewers, so a reviewer can close her
   own thread; the design wants Accepted/Declined by the author only (R6).
5. After Accept, the file on disk took more than 3 seconds to change, and a late extra commit "1 comment, 1 suggestion" appeared
   after the decision commit (the text was right). Listed, not investigated.
6. Phone: selected text is white on pale blue in the emulated browser (low contrast). Listed; may be the emulator.
7. The "Since ..." line on the phone says "resolved 1" for an accepted suggestion; wording belongs to R6.

## R18: what a paper needs in the editor

Method: `editor/test/live/paper-features.js` opens a scratch file with each feature in Rich, Source and on the phone, and types one
letter in Rich to see that nothing else changes on disk. Shots: `dev/shots/2026-12-16/reviewers/r18-*.png`.

| Feature | Result |
|---|---|
| `{cite:p}`, `{cite:t}`, unknown key | Worked (unknown key shown in amber). |
| `[@key]`, `[@a; @b]` (chapter 5's style) | Was raw text. Fixed (`docmodel.js`, `render.js`), uses the reference file already wired in. |
| Inline `$x$`, display `$$..$$`, `{eq}` link | Worked. |
| `$$..$$ (label)` (numbered equation) | Was raw text. Fixed: renders, number shown at the right. |
| Figure with caption, label, `[](#fig:..)` link | Worked (image loads, "Figure 1"). |
| `{table}` with caption and label | Was raw code. Fixed: real table, "Table 1. caption". |
| Persian paragraph, Persian run in English, Persian in table cells | Was left-aligned. Fixed: each block takes its own direction (CSS `unicode-bidi: plaintext`). Persian fonts: only system fonts are used; a bundled Persian font is not added (list). |
| Round trip (type one letter in Rich) | Only that letter changed on disk, with all of the above present. |

Not done, listed: Rich text shows no list of references at the end (Source preview does); footnote definitions show as "1: text"
in place, not at the end; the MyST label line `(sec:x)=` is visible text in Rich; no insert-citation dialog (keys are typed).

## R19: export chapter 5 to LaTeX and PDF with the Persian text

Tool: `tools/paper_export.py CHAPTER.md OUTDIR`. It rewrites the MyST blocks for Pandoc (docker `pandoc/core`), wraps every run of
Persian letters in `\textpersian{}`, and runs XeLaTeX + BibTeX in a local docker image `osos-tex`. Run on chapter 5, it gives
`chapter.tex` and a 37-page `chapter.pdf` (kept in the scratchpad, not in the repository; it is the private paper). Screenshots of
PDF pages: `dev/shots/2026-12-16/reviewers/r19-pdf-*.png`. Persian text is set right to left in Amiri, with the English glosses in place.

Building `osos-tex`: the `sharelatex/sharelatex:6.3.4` image has XeLaTeX but not polyglossia, bidi or the Amiri font, and its
`tlmgr` must first update itself. Local Dockerfile (`FROM sharelatex/sharelatex:6.3.4`, then `tlmgr update --self` and
`tlmgr install collection-latexrecommended polyglossia bidi amiri fontspec natbib booktabs caption threeparttable zref oberdiek ...`).
Needs the network once. The thesis' own `latex/main.tex` (class `reportMaster`, polyglossia, font by name) was not tried: the class
file and the font by name would need the same image plus fontconfig.

What breaks or is not right (listed, not fixed):
1. Cross-references to labels in other chapters (appendices, 21 labels such as `fig:wordcloud-community-0`, `tab:mma`) show "??":
   a chapter cannot be exported alone with them. They need the whole paper.
2. 4 bibliography keys used in chapter 5 are not in `references.bib` ("no database entry"); a zero-width joiner next to a Latin
   letter has no glyph (2 places). `hyperref` is left out because with natbib it ran the memory out on a footnote.
3. Citations print as "[Kermani, 2023]" (plainnat, numeric-looking); the journal's style is not chosen. Chapter number is set by hand to 5.
4. Subfigure groups become one figure with the pictures stacked; the original sub-captions do not exist in the Markdown.
5. Wide tables with long Persian cells are cramped (pandoc column widths from the pipe table).
6. The editor has no "Export" button; the export is a command, not a click, for the author.

## R3: checks beside the text

The study register (`study/checks.yml` in the WLF repository) now has, for 9 open checks that touch chapter 5, a `paper:` place
(`file` and `anchor`, the first words of the paragraph) and `margin:`, one plain sentence for reviewers. Checks of kind `context`,
settled ones and ones without a margin are never shown. The editor reads the file (config.json `"checks"`, root label to path;
needs PyYAML) through `GET /api/checks?id=`, and in Rich text shows each as a yellow card in the margin beside its paragraph
("Open check: proof needed" / "Open check"). "Answer" puts the cursor in that paragraph and opens the comment box; what is sent
begins "On the check "...": " so the author sees which check it answers. On the phone the cards are in the Comments sheet.
Test: `editor/test/live/checks-beside.js` (all pass); shots `r3-*.png`.

Notes: the running editor on port 8130 must be restarted to read the new config key (not done: I did not start it). Paragraph
numbers (5.86) are not stored; the place is found by its first words, which survives edits above it but not a rewrite of that
sentence (then the card disappears; a check "lost its place" warning is not built). The remaining 7 open checks (chapters 3, 4,
7) have no place yet. Source view shows no check cards (reviewers use Rich text).

## R5: Ask the data

In the editor, a header button "Ask the data" (in More on a phone) opens a form: which claim (the margin checks, or another), the
table wanted, an optional program (pasted text; a file upload is not built), and the line "the data stays with the author;
answers are totals never below 10 accounts; published without your name". Send writes one Markdown file per request,
`requests/D-<day>-<4 hex>.md`, in the private folder `/home/al/claude/osos-review/wlf-data-requests` (a root "WLF data requests" in
`editor/config.json`, private, kept in the private history; reviewers cannot open it). The file holds the claim, the table, the
program, the pseudonym, an empty Answer and `status: asked`. The reviewer sees her own requests with their state (Asked, waiting;
Answered; Declined with reason) and the totals. The author answers by editing the file in the editor: set `status` to answered
or declined (with `reason`), write the Answer as totals, set `publish: "yes"`.
Public page: `tools/data_requests.py publish DIR OUT.md` writes `paper/wlf-data-requests.md` (in the WLF repository) from answered
or declined requests marked publish yes: claim, table, state, answer or reason; never the pseudonym, program or time. It runs the
word-list scan (R9) first and stops on a hit. The page exists now with no requests; it is not linked from `wlf-data.md` and has no
door (page map: a new page gets no door unless the author asks).
Limits: 20 requests per person, claim 200 characters, table 1500, program 8000. The "within N days" promise is a fixed 14 in the
code, not the author's choice (a setting is needed). The running editor needs a restart to read the new root. Test:
`editor/test/live/ask-data.js` (pass); shots `r5-*.png`.

## R6: thread states and "Since your last visit"

Server (`editor/server.py`): every thread now carries a `state`: a comment is Open, Answered (the last message is from somebody
else) or Closed; a suggestion is Open, Accepted or Declined. The author's Reject now asks for an optional reason (shown to the
reviewer, kept as `reason`, cleared on undo). `since()` also counts what happened to the threads a person started.
Editor: a small state chip on every thread card; the opening line for a person with threads of her own reads "Since your last
visit: 1 answered, 1 accepted, 1 declined" (Show steps through them); the Resolved list now also holds decided suggestions
("Accepted by X", "Declined by X · Reason: ...", no Reopen). Test: `editor/test/live/thread-states.js` (pass); shots `r6-*.png`.
Not done: the state words are English only; "Closed" for a comment the reviewer herself resolved is not worded as "Accepted";
the author's own line (what reviewers did) is unchanged and not reworded.

## R9: scan reviewer comments against the private word list

`tools/privacy_scan.py` reads `.privacy-words.txt` (OSOS folder, git-ignored) and the WLF repository's `privacy-words.txt`
(10 entries together today), compares without regard to case, accents or the Persian/Arabic letter variants and the zero-width
joiner, and prints only file, thread id and a count, never a word. `--comments [--root LABEL]` walks every message, quote, old and
new text and decline reason the editor keeps (`threads/<root>/<file>.threads.jsonl` in the private review folder).
It is wired in at two places: `tools/invite.py reveal PROJECT` (publishing the project, which shows names and comments) stops
on any hit unless `--force`; `tools/data_requests.py publish` stops before it writes the public page.
Checked on a made-up review folder and word list (`OSOS_PRIVACY_LISTS` overrides the list): the two parts with a planted word
and a different letter case were found, the clean ones were not; the real review folder has no comments yet (0 scanned).
Not done: no scan of the editor's private Git history (older versions of a text), nor of the paper's text itself (that is
`privacy-check.sh` of the WLF repository); a reviewer who writes the name in another spelling or a translation is not caught.

## R4: one invite link for the paper, the ideas workspace and the data card

`tools/invite.py bundle [--roots "WLF paper"] [--question "..."]` makes one reviewer guest in the editor and, with the SAME token,
one invite in the file of `tools/chipin.py` (persona academic, the author's profile, the same pseudonym). Both systems store only
the SHA-256 of the token, so one token opens both; only ONE link is written, to `editor/invites.local.txt`. Revoking the editor
user (`tools/invite.py revoke ID`) now also revokes the ideas invite. Opening the link: the editor sets its cookie as before and
the redirect carries the token once in the address fragment (`#osos-i=...`, never sent to a server); the editor page keeps it under
the same key the site's reply box and the Explorer use (`osos.chipin`), removes it from the address, and shows two new links in
its top bar: Ideas (`/explore/?i=<token>#/ideas`) and Data (the project home, `#dataset`, where the data card is).
Test: `editor/test/live/one-link.js` with the editor behind a `/edit/` prefix (pass); `bundle` checked on temporary files:
hashes equal, one link written. Shot `r4-bar-1366.png`.
Limits: the token is also kept in the browser's localStorage (so the links work in a new tab); an invite from before this change
has no Ideas link. The reply box works only if the `say` service runs and the site's invites file is the one `chipin.py` writes
(default is the preview scratch folder: set OSOS_CHIPIN_INVITES to the live one). The Explorer's greeting for persona academic
was not looked at (the explorer folder is not mine). Not tested against the real site: the Ideas and Data pages themselves.

## Guest sandbox: "Try it as a guest" (author, 2026-12-16: "allow guests to make guest users for testing")

AI draft (Claude Sonnet 5.5), not reviewed by a person. The entry page of `/edit/` has one plain line and a button: "Try the editor in a
practice document; what you write is deleted within a day and never published." The button POSTs `/try` (server.py `try_guest`),
which makes a guest with a random pseudonym (`pseudonym.py`, shown as "Guest Quiet Heron"), signs the browser in and opens
`Sandbox/try-me.md`, a sample text that says what to try (write, comment, suggest, accept, History).

Safety: the guest has role author (so she can accept and see History) but `roots: ["Sandbox"]` only. The Sandbox root
(`/home/al/claude/osos-sandbox`, outside every repository, own local Git, no remote, never pushed or published) is neither private nor
blind (the server refuses to start otherwise). Other roots give 403 and are not listed; a guest cannot invite guests. Guests expire
(`expires`, 24 h; the session ends then, `auth.py`); live guests are capped (50, `sandbox.py`); guest creation is limited to 6 a
minute in memory, one counter for everybody, no address kept or logged. Config: `"sandbox"` in `editor/config.json`.

Reset: no timer exists for the editor, so run daily by hand (or add a timer if asked): `python3 editor/sandbox.py reset` (removes all guests,
the folder's files, comments and history, restores the sample). `cleanup` removes expired guests only (also done on each new guest);
`status` shows the count. Note: the running service must be restarted once to pick up the new root and the button.

Tests: `python3 editor/test/live/run.py guest-sandbox.js reviewer --dir DIR` (1366 and 375; entry line, button, write, comment, suggest, accept,
history, 403 on other roots, no inviting). Shots: `dev/shots/2026-12-16/guest/`. Cap (503), rate limit (429), expiry and reset were also run by hand.
Listed, not done: the editor opens a guest in Source view (the sample says to click Rich text); no in-app banner reminding that the text is deleted.
