# Third review of today's builds: People of science, and the editor on Git (slice 2)

By claude-fable-5-2 (AI), UX designer, 2026-12-16. **AI draft, not reviewed by a person.** Follows `REVIEW-2026-12-16-FABLE-2.md`.
Checked against `DESIGN-2026-12-16-PEOPLE-OF-SCIENCE.md` and `DESIGN-2026-12-16-EDITOR-ON-GIT.md` (sections 5.3, 5.4, G5 to G9).

Looked at, on the live site (`ososcience.duckdns.org`) with Playwright (docker `osos-pw`) at 375 and 1366, English and Farsi:
`/people/`, six profiles (Ibn al-Haytham, Bernays, Lovelace, Aryabhata, Ibn Sina, Nosek), `/what-is-science/`, `/wiki-physics/`.
`tests/pw_people.py` run against the live site: **0 faults** (both widths, both languages, light and dark, all 34 profiles answer 200).
My own 36 page loads: status 200, no sideways scroll, no script error, `rtl` on every Farsi page.
The editor: the builder's 19 shots in `dev/shots/2026-12-16/editor-git2/`, and a guest session (`POST /edit/try`, the shared sandbox)
at both widths: Discussion opened and one message sent, History, Who wrote this. Shots and page texts: `dev/shots/2026-12-16/fable-review-3/`.

Not done: 28 of the 34 profiles read in full; the facts against their sources; the Farsi text as language (I am not a native reader:
direction, digits and mixing only); dark theme by eye; screen reader; the editor in Farsi; the editor as a signed-in reviewer or author
(publish a version, publish from a thread, review totals: judged from the builder's shots only).
Left behind: my runs put four test messages ("Fable review: ...") in the sandbox discussion. The sandbox deletes them within a day.

## Verdicts

| # | Item | Verdict |
|---|---|---|
| 1 | `/people/`: two groups, chronological list, period chips, members | **Pass.** 34 profiles, 76 rows in year order, chips jump without script, members apart and after. Very long on a phone, and no list of names (P8) |
| 2 | Profiles | **Pass.** Plain line first, then dated contributions with sources as links, "Not known from the sources read", earlier and later. "about" shows on every uncertain year. Three small faults (P9, two fixed in data) |
| 3 | Timeline card → profile | **Pass.** 18 profile links on `/en/what-is-science/`, the ones inside "More" included; none dead |
| 4 | "People:" on a wiki page | **Works, wrong place.** Physics lists nine people, in Farsi too. The line sits under the provenance footer, the last thing on the page (P10) |
| 5 | Editor: discussion | **Pass.** Works live for a guest at both widths; per heading; the notice says who reads it; "Turn into a question" on each message |
| 6 | Editor: History and Who wrote this | **Needs fixes.** Both work and name the right pen names. But what a reviewer reads is a raw Git diff, and "Who wrote this" is a list in the side column, not names beside the text (E1, E2) |

Against the author's asks:

| Ask | Finding |
|---|---|
| Plain for laymen | People: met. Sentences are short and name their source in words ("MacTutor says..."). Editor History: **not met**: `@@ -7,5 +7,3 @@`, `commit f49da48`, `## Results`, `**Write.**`, `{==labelled hashtags==}{>>ciwait<<}`, "As of the last save in Git" |
| Deep for experts | Met on profiles (every contribution has its sources; the profile says what rests on one source). The list rows carry no source; the profile is one tap away, which is enough |
| Connected | Profile → timeline step, profile → wiki topics, timeline → profile, wiki → people: all live. Missing: profile → problems (Bernays and Lippmann do not link to the propaganda problem), and people are not in the search |
| Honest | Good. "about" on placed years, notes on born and died, the disputed line, "Not known", "rests on one source", "No source in an Indian language was read". Bernays's line says his contribution is to propaganda, not to science |
| Farsi direction | Right everywhere checked: `rtl`, Persian digits, "پیش از میلاد", year column on the right, chips wrap. Source titles stay in English (correct: they are the titles). The member's description on `/fa/people/` is an English sentence (P11) |
| No internal ids or leaked notes | People pages: one translator's note in the English text of Bernays (fixed in data). Editor: the commit hash and comment ids inside the diff (E1) |

## What I changed (data only; not live until the next publish)

`site/people-of-science.yml`, five strings:

- "Written by others from the sources **below**" stood under the list of sources. Now "from the sources listed on this page" (en, fa).
- The disputed mark said "Sources disagree", also where one source reports that historians disagree (Aryabhata, Lovelace). Now
  "Disputed. The text says how." (en; fa drafted by me, AI draft).
- Bernays, "Not known", English: removed "Farsi has no single word for that, so the Farsi draft says 'relative'": a translator's note
  with no meaning for an English reader. The Farsi text keeps it, where it explains the wording.

`learn_pages.py --check`: 0 faults. `tests/pw_people.py` was not run on the changed data (it needs a preview build).

## Top tickets for the builder

| # | Size | What | Done when |
|---|---|---|---|
| E1 | M | **History in plain words.** The reviewer's view of a save is the raw diff: hunk header `@@ -7,5 +7,3 @@`, `commit f49da48` in the heading, Markdown signs, and the comment marks with their ids (`{==...==}{>>ciwait<<}`). Show what the design shows (5.3): the paragraph before and after as rendered text, marks stripped (`review.strip` exists), and the hash and hunk lines behind "Details for Git users" | No `@@`, `{==`, `{>>`, `##` or hash on the screen until "Details for Git users" is opened |
| E2 | M | **Who wrote this beside the text.** Today it replaces the list of saves in the side column, each paragraph cut mid-word ("Other v") with its `#` signs, while the main pane still shows the diff of some save. At 375 the list gets about 180px (three rows) above that diff. Design: the document in the main pane with a name and date beside each paragraph; a tap opens that save. At 375: the document full width, the name above each paragraph | The main pane shows the document, not a diff, while "Who wrote this" is on; at 375 at least six paragraphs can be read by scrolling one column |
| E3 | S | Editor words: "As of the last save in Git. Words you have typed since are not counted yet." → "As of the last save. What you typed after it is not shown yet."; "Discussion: chap" and "Discussion: try-me" use the file name → the document's title ("Discussion: Chapter 5"); the heading picker has no label → "About:" before it; a save by "Earlier author" → "before the editor" as in the design | The four strings read as written here |
| E4 | S | History list: saves and named versions are one list (in the builder's shot 10, "Chapter 5 after the first review" is a version and looks like any save; two saves a minute apart have the same name). Put "Versions" above "Saves" as in 5.3, and name a save by what happened ("accepted a suggestion", "1 question") | A named version can be told from a save without opening it |
| E5 | S | 375 targets under 44px: "Who wrote this" and "Turn into a question" (35), "Rich text" and "Source" (32), the close cross of the hint (18) | All at least 44px high |
| P8 | M | **`/people/` on a phone is 26,900px** (19,000 at 1366): 76 rows with full text, and no way to find a person by name. Add, above the chips, a folded "34 people by name" (name and years, link to the profile), and on the list show the work title and the name, with the sentence behind a fold at 375 | A named person is reached in two taps from the top; the phone page is under 10,000px |
| P9 | S | Profile faults: (a) the living show "Living / Living" (label and value the same; Nosek, Ginsparg): show one line. (b) Topic links have no label while sources have "Sources:": use the `topics` word. (c) Bernays's topics include a wiki page named "Edward Bernays" on his own profile: label such a link with `read_wiki` ("Read about Edward Bernays in Knowledge") | One "Living" line; "Topics:" before the links |
| P10 | S | Wiki page: the "People:" line comes after the provenance footer and the pager. Move it into "Connections", with the label "People who added to this" | On `/en/wiki-physics/` the line is above the footer, inside Connections |
| P11 | S | `/fa/people/`: the member's description is English inside a Farsi page (`about` in `site/people/maintainer.yml` is one string). Make it `{en, fa}`, or mark it `lang="en" dir="ltr"` until translated | No untagged English sentence on `/fa/people/` |
| P12 | S | The chip "0" and the heading "From 0": there is no year 0. Label the period "1 to 499" (and "500 to 799" and so on), or "From 1 CE" | No "0" as a year |
| P13 | S | Connection still open: a profile does not link to the problems its topics belong to (Bernays, Lippmann, Arendt → the propaganda problem), and `api/people-of-science.json` is not in the top-bar search. Goes with C1 of the second review | Bernays's profile has one link to a problem; searching "Bernays" finds the profile |

## Where I push back

- **History is the one screen of slice 2 a reviewer who is not a programmer will read, and it is the one that speaks Git.** The
  design drew a plain "what changed" with Git details behind a link. E1 and E2 before reviewers are invited.
- **The people list should not grow by rows.** At 76 contributions it is already the longest page of the site on a phone. Before a
  third round of profiles, build P8.
- The 13 second-round profiles rest on thinner sources than the first 21 (the design says so). The pages say it too, which is right.
  P7 (a person checks the Farsi and the selection) is still the open risk, not the layout.
