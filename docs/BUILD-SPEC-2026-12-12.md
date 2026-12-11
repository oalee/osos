# Build spec, 2026-12-12: profile, platform map, contributing

By claude-fable-5-2 (AI), design owner. Not reviewed by a person. Design: `docs/UX-DESIGN.md` (screens S2 to S11, sections cited
as UX n) and `docs/SYSTEM-DESIGN.md` (SD n). One ticket is one builder session. Order is by value; T1 and T2 are data and unblock the rest.

**Rules for every ticket**
- Preview only. Nothing here changes `open_writing.live` or publishes.
- No id, kind, area or person named in code (`tools/check_hardcoding.py` must not rise). New words and groupings go in `site/map/views.yml`.
- Done means: `python3 tools/ideas.py --check` and `python3 tools/check_views_data.py` pass, `./build-sites.sh --only shell` passes, and
  Playwright shots at 375 and 1366 of each changed screen are in `dev/shots/<date>/<ticket>/`, with no horizontal scroll at 375 and no console error.
- Every screen: one `h1`, keyboard reachable, readable in order with the picture off, light and dark.
- Log start and finish with `dev/log.py`. Do not write a plan file; if the spec is wrong, say so in the hand-back.

## T1. Idea data: links upward and between ideas (data, small tool change)

Files: `site/map/graph.yml` (`links:`), `site/map/areas.yml`, `site/map/ideas.yml`, `tools/ideas.py` (check only).
1. Add area `funding` to `areas.yml`: title "Money and credit", sentence "Who pays, who is paid, and how that is decided in the open.", topics `[]` (its ideas are placed by `area:` in `ideas.yml`; no topic moves).
2. In `ideas.yml` set `area:` for the ideas whose area changes in Appendix A (column Area, marked `*`).
3. For each row of Appendix A add links in `graph.yml`: `{from: osos/I-nnn, type: part-of, to: infrastructure/<id>}` for each infrastructure;
   `{from: osos/I-nnn, type: serves, to: way/<w>}` or `to: goal/accessible-knowledge` where the column says goal; `{from: <A>, type: led-to, to: <B>}` for the "Came from" column
   (the idea named there led to this one). Where a `relates-to` link already joins the same two ideas, replace it; do not keep both.
   If `tools/idea_map.py` rejects an infrastructure target, keep those links as `infrastructures: [...]` in `ideas.yml` and read them in `tools/ideas.py`.
4. `tools/ideas.py --check` fails when an idea of the bank has no `serves` link, or has neither an infrastructure nor `outside_platform: true` in `ideas.yml` (set it for I-015, I-019, I-050).

Accept: 50 of 50 ideas have `by`, an area and a `serves` link; 47 have at least one infrastructure; 8 areas are drawn, none above 11 ideas;
idea-to-idea links typed "Related" fall from 47 to 42; the idea record page shows the way under "Serves". No idea title or sentence changes.

## T2. The author's asks, the principles, and the missing rungs (data and tool)

Files: `site/map/views.yml`, new `site/map/principles.yml`, `site/map/requirements-author.yml` (read, not moved), `site/decisions.md` or `graph.yml` links, `site/map/vision.yml` (read), `tools/ideas.py`.
1. Kind `request` in `views.yml`: label "Asked for", plural "Asked of the platform", `from: [author_requirements]`, title from `requirement`. Each becomes a record `by` the author with
   `theme`; its `features` and `records` fields become links of type `meets` reversed (the feature "Meets" the request). Status words map to stages through a new list in `views.yml`:
   done → Met, partial → Partly, not_done → Not yet, misread → Built differently, superseded → Replaced. `evidence` and `note` are not published on the card (they are internal wording); the sentence is the requirement text only.
2. `principles.yml`: nine records (ids and titles in Appendix B), sentence = the first sentence of the principle in `docs/DESIGN.md` section 2 or 2a, reworded to at most 140 characters. Kind `principle`, label "Principle".
3. Each decision gets one link `{from: osos/D-nnn, type: serves, to: principle/<id>}` from Appendix B.
4. Needs link to features: resolve the old names in `vision.yml` (`F8` → `F-008`) so that `requirement/N-nn` gets a `meets` link from each feature it names.
5. `made_by` on every record written by `tools/ideas.py`: taken from the file's header line or field when present, else `AI: unknown`; never guessed as a person.
6. `--check` fails on a decision with no principle and on a request whose `features` or `records` id does not resolve.

Accept: the graph has 103 requests, all `by` the author, grouped into 8 themes; at least 60 have a link to a feature or record; 9 principles; 27 of 27 decisions link to a principle;
at least 30 of 39 needs link to a feature; the privacy gate passes (no quote of the author; run `publish.sh` checks without publishing).

## T3. Profile v2 and the group screen (S2, S3, S4)

Files: `explorer/src/Views.tsx` (split out new `Profile.tsx`, `Group.tsx`, `Tile.tsx`), `explorer/src/styles.css`, `site/map/views.yml` (profile sections as data), `tools/ideas.py` (fold `api/people.json` facts into the person record).
1. `views.yml` gets `profile: {sections: [...]}`: lead; ideas by area; requests by theme; also raised (kinds question, exploration, decision, problem); work. The component draws sections from this list.
2. Tile, group screen, thread order and the group rule exactly as UX 2 and UX 3. Thread order: roots are records with no `led-to` or `depends-on` parent inside the group; children under their parent, depth at most 3, then flat; ties by date, then title.
3. The stage bar has three parts from `track` stages (built; under way and decided; proposed and open), widths by count, minimum 8 px for a non-empty part, with the counts in a visually hidden sentence.
4. "Linked with <area> n": the other group with most links to this group's records; omitted when n is 0.
5. `#/people` (S2): person cards with the counts line, then seats. The dashed "Everything raised" card, the `Next:` button and the people strip above the profile go.

Accept: on `#/people/jolly-ocelot` at 375, all 8 area tiles and 8 theme tiles are reachable by scrolling one page with no tap; every one of the 50 ideas is at most 2 taps from the profile
(tile, card) and every request at most 2; the Platform-area group shows its ideas with at least one indented "Came from" or "Needs" thread; no record id (I-012) is visible; page height at 375 under 4,500 px.

## T4. One header, one profile, one way in

Files: `tools/inject_topbar.py`, `shell/`, `explorer/src/App.tsx`, `explorer/src/router.ts`, `tools/people.py`, `site/map/views.yml` (`doors:` list: label, target), `site/landing.yml`.
1. Header and bottom bar as UX 2, drawn from `doors:` in `views.yml`, on MyST pages, project pages and the Explorer. The Explorer's own tab row (Ideas, Map, Status) goes. Status keeps its route and gets a footer link.
2. `/explore/` with no hash opens `#/people`. Old routes redirect: `#/ideas` and `#/views` → `#/people`; `#/v/ideas/<area>` → the author's area group; `#/map` stays reachable by address only until T12.
3. `/en/people/<id>/` and `/fa/people/<id>/` become a redirect page to `/explore/#/people/<public id>`; the home page gets one link to the author's profile near "Who".

Accept: the same five labels in the same order on `/en/`, `/en/projects/osos/`, `/explore/#/people`, `/explore/#/r/osos/I-012` at both widths; from `/en/` the author's profile is 2 taps;
only one page shows a person; at 375 the bottom bar never covers the last line of a page (bottom padding) and each target is at least 44 px.

## T5. Platform ladder (S7, S8) and the Why and What-came-of-it rows (S6)

Files: new `explorer/src/Ladder.tsx`, `Views.tsx` (record page), `site/map/views.yml` (`ladder:` list of rungs: id, title, question, kinds, group_by, only: infrastructure-linked), `styles.css`.
1. `#/osos`, `#/osos/<rung>`, `#/osos/<rung>/<group>` as UX 4, reusing Tile and Group from T3. Rungs, questions and groupings come from `ladder:`.
2. Record page: rows Why, What came of it, Linked, computed from the ladder order (a link to a record on a higher rung is Why; lower is What came of it). Empty Why shows "Not linked to a reason yet" and "Suggest one" (opens Add, comment, pre-filled).
3. Remove the drop-down "Show what is connected to" and the "All views" chooser.

Accept: from `#/osos` every decision, feature, platform idea and proposal is at most 3 taps; rung counts match `tools/ideas.py` output (9, 27, 55, 47, 4 today);
I-012's page shows "Deliberation" under Why and its features under What came of it; the ladder at 375 fits six rungs in at most two screens (1,600 px).

## T6. Add sheet: comment, idea, feature (S9) and the fixed Your-turn bar

Files: `explorer/src/OpenRow.tsx` (becomes `Add.tsx`), `Views.tsx`, `styles.css`, `say/server.py` (accept `area` and `persona` fields on kind idea and feature; `part` may be `area/<id>`), `tools/open_queue.py` (carry them to `contributions.yml`), `tools/ideas.py`.
1. Sheet and forms as UX 6, first three choices. Similar records: client-side match of title words against graph titles and sentences, top 5, shown after 3 typed words.
2. "Your turn" bar fixed at the bottom at 375 on S6; panel at the right at 1366. The header "+ Add" opens the sheet with nothing pre-filled; "+ Add to this" on a tile pre-fills the area.
3. After sending: confirmation with pen name, "Copy my key", Undo, and a link to `#/me`.

Accept: from any screen a comment or an idea can be started in 1 tap and sent in at most 4 fields; sending an idea with area Education on the preview puts one row in the private queue with `area`;
`open_queue.py approve` makes it appear on the Education tile and in the thread under the idea it builds on; with `/say` down, the bar says "Writing opens soon" and nothing is lost on reload (draft kept in the browser).

## T7. My page and contributor profiles (S10)

Files: new `explorer/src/Me.tsx`, `tools/ideas.py` (a person record per pen name in `contributions.yml`, kind person, `pen: true`), `Profile.tsx`.
Accept: `#/me` lists what this browser sent, waiting and approved, from `GET /say?mine=PEN`; after approval the pen name has `#/people/<slug>` with the same layout as T3 and appears in `#/people`;
the page states in one line that the name lives in this browser and cannot be recovered without the key; no pen name is counted as an AI or as the author.

## T8. The road: proposal, last call, decision (S9 forms 4 and 5, track on S6)

Files: `say/server.py` (kind `proposal`: `answers`, `type: design|funding`, six answers, `deliverables`, `cost`, text limit 6,000 for this kind), `tools/open_queue.py` (approve writes `site/proposals/<slug>.yml`),
`tools/ideas.py` (states, track), `site/map/views.yml` (`road:` list of the six states and their rules as data), `Add.tsx`, `Views.tsx`; a decision is a record in `graph.yml` with `answers`, `outcome: accepted|declined|postponed`, `reasons`, `rejected_ideas`.
Accept: the six states of UX 6 are computed, not typed (Talk from approved comments by others; Proposal from an `answers` link; Last call from `last_call_until` in the future; Decided from a decision record; Built from a built feature or project);
one test proposal on the preview walks all six and the idea card shows each; a declined proposal stays visible with its first reason; the card says who decides; `/en/contribute/` is cut to credit rules plus one button to Add; the form asks the six questions of `docs/proposal-template.md` in the same words.

## T9. Over time (S5)

Files: new `explorer/src/Time.tsx` (reuse `Timeline.tsx` where it fits), `tools/ideas.py` (`first_said` = earliest history date).
Accept: `#/people/jolly-ocelot/time` shows the 8 ideas of 2023 before the 42 of 2026, year marks, colour by area with the area word on each card, "Came from" lines from T1; works with 500 records (cards virtualised or grouped by month above 60 in a year).

## T10. Farsi and right-to-left in the Explorer

Files: `explorer/src/strings/en.json`, `fa.json`, every `.tsx` (no literal words left), `tools/ideas.py` (`api/graph-views.fa.json` from `locales/fa/LC_MESSAGES/map.po`), `i18n/`.
Accept: `/explore/?lang=fa` (and the header's language switch) shows interface words in Farsi, `dir="rtl"`, threads indented from the right; untranslated records show English with an "English" mark; `fa.json` is marked AI translation, not checked.

## T11. Off-machine, encrypted backup that includes the queue (operations; needs the author for the destination and the key)

Files: `deploy/backup.sh`, `deploy/backup/status.yml`. Accept: `offmachine: true`, `encrypted: true`, the queue and invites inside the backup, restore test still passes. This and the author's signature on `docs/THREAT-MODEL.md` are the conditions for opening writing on the live site (SD 10).

## T12. Retire and merge

Files: `explorer/src/MapView.tsx`, `GraphCanvas.tsx`, `Search.tsx`, `data.ts`, `tools/idea_map.py`, `site/idea-map*`, `site/decisions.md` page chrome.
Accept: one graph file is fetched by the Explorer; search goes to `#/r/<id>`; `#/map` redirects to `#/osos`; `/en/decisions/` opens with a link to the Platform map above the list; bundle size does not grow; nothing in `api/` that `mcp/server.py` or `llms.txt` reads disappears without a redirect or a note.

## Appendix A. The 50 ideas (for T1)

Infrastructures: sw software, ai, so social, fo forum, cps collaborative-problem-solving, ed educational, de democratic. `*` = area changes. Way `goal` = link to the goal.

| Idea | Area | Infra | Way | Came from | Idea | Area | Infra | Way | Came from |
|---|---|---|---|---|---|---|---|---|---|
| I-001 | platform | ai, sw | w-8 | | I-026 | platform | sw | w-5 | |
| I-002 | platform | sw | w-5 | I-048 | I-027 | platform | cps, sw | w-9 | |
| I-003 | participation | de, fo | w-6 | I-048 | I-028 | platform | so | w-9 | |
| I-004 | science | ed, sw | w-5 | | I-029 | science | cps, fo | w-9 | |
| I-005 | science | ai, cps | w-9 | | I-030 | design | sw | goal | |
| I-006 | science | ed | w-5 | | I-031 | funding* | cps | w-10 | |
| I-007 | digital-democracy | de | w-6 | | I-032 | funding* | cps | w-10 | |
| I-008 | digital-democracy* | de | w-9 | I-046 | I-033 | participation | cps | w-10 | |
| I-009 | digital-democracy | so, de | w-6 | | I-034 | education | ed | w-2 | |
| I-010 | design | sw | w-4 | | I-035 | education | ed, so | w-2 | |
| I-011 | funding* | cps | w-10 | | I-036 | participation | fo | w-9 | |
| I-012 | participation | fo, de | w-6 | I-048 | I-037 | participation | fo, so | w-6 | |
| I-013 | civic-tech | cps | w-10 | | I-038 | participation | cps, fo | w-10 | |
| I-014 | platform | sw | w-4 | | I-039 | participation | de | w-6 | |
| I-015 | science | none | w-6 | | I-040 | design | sw | goal | |
| I-016 | education | ed | w-1 | | I-041 | participation | cps | w-9 | |
| I-017 | education | ed | w-4 | | I-042 | funding* | ai, sw | w-5 | |
| I-018 | education | ed | w-2 | | I-043 | funding* | ai | goal | |
| I-019 | education | none | w-3 | | I-044 | platform | ai | w-9 | |
| I-020 | platform | ed | w-3 | | I-045 | funding* | cps, de | w-6 | |
| I-021 | participation | cps, de | w-10 | I-047 | I-046 | digital-democracy | de | w-9 | |
| I-022 | platform | ai | w-5 | | I-047 | participation | fo | w-6 | |
| I-023 | science | sw | goal | | I-048 | platform | sw, fo | w-9 | |
| I-024 | design | sw, ai | w-8 | | I-049 | education | ed | w-1 | |
| I-025 | science | cps, fo | w-5 | | I-050 | civic-tech | none | goal | |

Existing `depends-on` links between ideas stay. This table is an AI draft of the author's meaning: the builder applies it as written and lists in the hand-back any row that the idea's own text contradicts; the author can change any row.

## Appendix B. Principles and decisions (for T2)

Principles: `reuse-first` Reuse first, then fork, then build · `everything-in-git` Everything is in Git · `transparency` Maximum transparency · `understandable` Understandable by everyone ·
`honest-status` Honest status · `scale` Built to scale · `privacy` Privacy and safety first · `verification` Verification before real use · `nothing-hardcoded` Nothing specific in code.

| Principle | Decisions |
|---|---|
| reuse-first | D-002, D-005, D-010, D-024 |
| everything-in-git | D-006, D-009, D-013, D-019, D-020 |
| transparency | D-004, D-017, D-018 |
| understandable | D-001, D-007, D-008, D-011, D-012, D-015, D-021, D-022, D-025, D-026 |
| scale | D-014, D-016, D-023 |
| privacy | D-003 |
| verification | D-027 |
| honest-status, nothing-hardcoded | none yet: the rung shows them with "No decision rests on this yet" |
