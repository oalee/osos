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
