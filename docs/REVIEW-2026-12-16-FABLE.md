# Review of today's builds against the designs

By claude-fable-5-2 (AI), design lead, 2026-12-16. **AI draft, not reviewed by a person.** No code was changed by this review.

Looked at: the live site (`ososcience.duckdns.org`) after the 18:06 publish, with Playwright (docker `osos-pw`) at 375 and 1366
(the bar also at 1024), English and Farsi where a Farsi page exists. 110 shots in `dev/shots/2026-12-16/fable-review/`
(`problems-*`, `bar-*`, `ideas-*`, `vision-*`, `landing-*`). The editor was judged from the builders' shots in
`dev/shots/2026-12-16/reviewers/` only, because it has not been restarted.
Measured on every shot: status 200, no sideways scroll, no script error. All passed.
Not done: no click-through of every link, no dark theme, no screen reader, no check of the sources behind the facts and positions,
no reading of the Farsi text by a Farsi reader. The test image has no Persian font, so Farsi letter shapes in the shots are the
image's, not the site's; only layout and direction can be judged from them. The editor was not run.

## Verdicts

| # | Item | Verdict |
|---|---|---|
| 1 | Problems pages | **Needs fixes.** The path is there and reads well; four things on it say more than is true |
| 2 | Top bar | **Pass at 1024 and 1366. Needs one fix on the phone** (half of the platforms cannot be found) |
| 3 | Ideas: categories, colours, filter, tags, `[[links]]` | **Needs fixes.** Filter and colours work; `[[links]]` cannot be seen anywhere, tags on 6 ideas of 59 |
| 4 | Vision page and landing vision | **Pass**, with three stale links |
| 5 | Editor reviewer features (from shots) | **Needs fixes before the first invite.** The flow works; three things would confuse a reviewer |

## 1. Problems (`/en/problems/`, `/propaganda/`, `/truth-about-iran-online/`, and `/fa/`)

Good: propaganda leads, the narrow problem sits inside it, five stations with a rail that works on the phone (five named marks,
better than my one-line rail), no dead button, facts with source and "Source read by a person: not yet", "What we do not know
yet", the three-state round card with the honest label, answers kept on the device, Farsi pages mirrored.

Fixes, ranked:

1. **"6 views" is not true.** The list card, the rail and the count line say "6 views" and "Views: partly filled". They are six
   positions an AI wrote from the sources; nobody has answered. Write "6 positions · nobody has answered yet", and mark station 3
   as part only when a person has answered. (`tools/problems.py`, counts and marks; both languages.)
2. **The marks carry no information.** Every station of both problems is a half circle, on the list and on the rail. Results is
   "partly filled" with nothing delivered and no answer. Rule: empty = nothing a person can read there yet; part = content but
   not closed; full = closed (answer given, round summarised). Today that gives: Problem full, Known part, Views empty or part
   (see 1), Proposals part, Results empty.
3. **The cost bar misleads.** It is filled to about half (minimum as a share of maximum) next to "Funded €0". A reader sees a
   proposal half funded. Draw the bar as funded of minimum, so today it is empty, with the two figures as text; or leave the bar
   out while nothing is funded. **This is my mistake**: my mockup in 3.4 drew exactly this bar.
4. **The problem page sits under the project's bar.** Above the title: the site bar, then "‹ Propaganda on Twitter around Woman
   Life Freedom · The story · Read · Write · Problems · Costs · History · Code", then the breadcrumb, then the rail. The model says
   the opposite: the study is a case inside the problem. On the phone the title starts at 175 px (234 px in Farsi). Take the
   project bar off the problems pages; the breadcrumb and the case study card are the way to the project.
5. **Four answer words look like buttons.** "Adopt · Partly adopt · Set aside · Reject" are pills in station 5; nothing happens
   on a tap. Make them a sentence.
6. **Builder's and designer's notes are on the page.** "Raised by: The author, 2026-12-16, twice (put into plain English)";
   "No opinion map is drawn until real people have answered: an empty map would be the thing the study warns about" (my design
   reason, not page copy); "Status and cost come from the project idea map". Cut or put behind "More detail".
7. **"Needs: your view"** on the project card in station 5, while writing is off. Hide the need until it can be given.
8. **The lead text is too long.** The design asked for three sentences; the propaganda card on the list has seven (about 130
   words, 500 px on a phone before the path shows). Add a short `summary` to the file for the list; keep `plain` on the page.
9. Small: station titles ("Views", "Proposals") are the size of body text, with the number on its own line above, so the five
   stations do not stand out when scrolling: one line "3 Views" at heading size. A list bullet shows before the child card.
   Propaganda's one proposal is still the narrow problem's method proposal (W14).

Design points of my own that the build exposes: the bar in fix 3; and I let "views" name both the station and the count, which
invited fix 1. The station can keep its name; the count must say "positions".

Open point, not a builder's fault: the design said Farsi text is published only after a Farsi reader has read it. The Farsi
pages are live as machine drafts and say so at the top. The author decides whether that is enough.

## 2. Top bar

Good: eight platforms in one row at 1366 and at 1024 (search becomes an icon, "more" menu), the current one marked, "invite"
under Writing, Farsi order from the right, a way back from Git ("‹ OSOS") and from the editor's entry page. The door is named
"Git", not "Code" as I proposed; that is the author's word and fine.

Fixes, ranked:

1. **Phone: four of eight platforms are invisible.** At 375 the bottom strip shows Education, Knowledge, Ideas, Problems and
   "+". Each item is 76 px, so the fifth starts exactly under the "+": no cut-off word, no visible fade, nothing says the row
   scrolls. Projects, Writing, Git and People cannot be found. Make the items about 66 px so the fifth is cut in half, and show
   the fade. (`shell/topbar.css`; add to `tests/pw_bar.py`: the fifth item is partly visible at 375.)
2. **Farsi: "English" under مسئله‌ها is now false**, and the door, the Farsi landing and the Farsi vision page still link to
   `/en/problems/`. `/fa/problems/` exists. (`views.yml` doors: a Farsi target, drop `note_fa`; `site/landing.yml`, `site/vision.yml`.)
3. **Old second navigation under the bar.** Basics and wiki pages show the bar, then "Start here · Explore · Progress · Records ·
   Take part", then a third row of page names: three rows of navigation, two of them older than the bar. Remove the "Start
   here…" row now that the bar exists (its items are in the bar or the footer).
4. **No language button inside `/explore/`** although `?lang=fa` works there. Either show it or (better, see 3.5) not yet.

Note: a red "JavaScript error: Incorrect locale" banner on `/git/` in my first shots came from the test browser's locale, not
from the site. With a normal locale it is gone; the saved `bar-git-*` shots are the clean ones.

## 3. Ideas workspace (`/explore/#/ideas`, `#/graph`, a note)

Good: five categories with name, colour dot and count in the navigator and in the graph view; one click filters; the graph is
coloured by category with a legend and a "No category" grey; tags are chips on the note; `#tag` in the graph search rings the
matches; all of it works at 375.

Fixes, ranked:

1. **`[[links]]` are built but no note uses them.** No record in the live data has a `body`, so the feature cannot be seen or
   checked by anyone. Either write bodies for a first handful of ideas (content, AI draft) or say in the build log that R12 is
   half done. Tags: 6 of 59 ideas have any.
2. **Counts in the graph filter do not match what it shows.** "The platform 67" filters to 15 dots, because the count is over
   all kinds and the picture over the ticked kinds. Count what the filter will show.
3. **The Ideas page ignores the categories it just got.** Its headings carry no colour dot, its side graph is grey ("Written /
   Not written yet") with labels on top of each other, and the list is alphabetical with questions and verdicts mixed in as if
   they were ideas ("Name", "Citations", "Identity", "ORCID login", "The WLF tweet data are not labelled"). Dot on each
   heading, graph coloured by category, and a kind mark (or a separate short list) for what is not an idea.
4. **A note's title starts at 311 px (1366) and 426 px (375)**, under the "Why" cards. The category is not in the note's head
   (my screen 3 had "Idea · Proposed · The platform"). Title first, the category chip beside the kind, "Why" below. On the
   phone a fixed line "Writing opens soon." takes 40 px on every note; drop it.
5. **Farsi is half done here:** the workspace's own words are Farsi, but the site bar, categories, kinds and every title stay
   English, and one kind label is cut off ("nfrastructure"). Do not offer Farsi in the workspace until the category and kind
   names are translated.

My own mistake here: section 5 gave colour by category as "a one-word switch", and did not say that 397 of the other 576
records have no category. With more kinds ticked, the picture is mostly grey. Category colour is honest only for ideas.

## 4. Vision page and landing vision

Live is the corrected text: "The open knowledge base of humanity, built together as open science", three points, the five
schools, "Take part". The page reads well at both widths and in Farsi; the tree of six moments works; each point says what
exists today. Pass.

Small fixes: (1) the first vision link on the landing and "Start with the basics" go to `/en/what-is-science/`, while the bar's
Education now goes to `/en/learn/`; the Farsi landing sends the first and third point to English pages though `/fa/learn/` and
`/fa/problems/` exist. (2) "The ideas for it" is the same link three times (`/explore/#/ideas`); each should open its
category. (3) "Take part" cards are whole sentences as links; a short link under a plain sentence reads better. The landing's
"Add your idea or doubt · Sending opens soon" is the last "opens soon" on these pages; it changes only if the author says so.

## 5. Editor reviewer features (builders' shots only)

Good: one link lands a reviewer under a pen name; "Your typing is recorded as suggestions for the author" is said plainly;
open checks sit as cards beside their paragraph with one "Answer" button; "Ask the data" says what happens to the request;
"Since your last visit: 1 answered, 1 accepted, 1 declined" with the reason for a decline; the phone has the list in a sheet.

Fixes, ranked (before the first real invite):

1. **A green line runs down the whole text and touches the first letter of every line** (all `r1`, `r3`, `r6` desktop shots).
   A reviewer reads it as "all of this was changed". If it marks changes since her last visit, it must not show on a first
   visit, and it needs 12 px of space from the text.
2. **`(sec:snap)=` is the first line a reviewer sees**, above the chapter title. Hide MyST label lines in Rich text.
3. **Phone: selected text is white on pale blue** (`r1-14`), unreadable at the moment she is asked to comment. Set the
   selection colours in the editor's CSS; do not leave it to the browser.
4. **Words:** the panel "Resolved comments" holds accepted and declined suggestions: call it "Decided". "Open check: proof
   needed" is our register's word: "The author asks". The phone sheet is titled "Comments and suggestions" but opens with the
   checks. The build log says a reviewer can still press Resolve on her own thread; the design gives closing to the author.
5. The links "Ideas · Data · The paper on the site" are small text in the corner (`r4-bar`); no phone shot shows them, so I could not see where they are on a phone.
   They are the only way from the paper to the other two things she was invited to.

Not judged: anything after the restart. One real walk as a reviewer on the restarted editor is still needed before an invite goes out.

## Top tickets for the builder

| # | Ticket | Where | Size |
|---|---|---|---|
| V1 | Problems: "positions", not "views", in every count; station marks by the rule in 1.2; cost bar = funded of minimum | `tools/problems.py`, `shell/problem.css`, test | S |
| V2 | Bar on the phone: fifth platform half visible and a fade; test for it | `shell/topbar.css`, `tests/pw_bar.py` | S |
| V3 | Problems pages without the project bar; answer words as a sentence; notes in 1.6 and "Needs: your view" removed; `summary` for the list card | `tools/problems.py`, `site/problems/*.yml` | S |
| V4 | Farsi links: problems door, landing and vision point to `/fa/problems/` and `/fa/learn/`; drop the "English" note; Education links to `/en/learn/` | `views.yml`, `site/landing.yml`, `site/vision.yml` | S |
| V5 | Editor: no change line on a first visit and space beside it; hide label lines; selection colours; "Decided" | `editor/` | S |
| V6 | Ideas: filter counts match the picture; dots and category colours on the Ideas page; title first on a note with its category; no Farsi switch until names are translated | `explorer/src/Workspace.tsx`, `Views.tsx` | M |
| V7 | `[[links]]`: bodies for five ideas so the feature can be seen, as an AI draft | `site/map/ideas.yml` | S |
| V8 | Remove the old "Start here…" row under the bar | `shell/` | S |
