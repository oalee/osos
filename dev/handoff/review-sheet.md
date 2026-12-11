# Hand-off: review sheet (afternoon 2026-12-11, item 3, exploration)

Written by a Sonnet worker (AI). Not reviewed by a person. Nothing committed or published.

## What exists

- `tools/review_sheet.py <project>` writes `dev/review/<project>.html` (local only; `dev/review/` added to `.gitignore`). Sheets exist for `wlf-propaganda` and `taiwan-digital-democracy`.
- It reads `case.yml` and the paper Markdown / project pages from source, not staging. It imports `LINK`, `versions`, `plain` from `tools/check_case.py` (that file runs its checks on import, so the import is wrapped to keep it to one file; if item 1 adds a `__main__` guard it still works).
- Paper paragraph numbers are counted from the Markdown the way `shell_docs.mjs` does. Checked against the built print page: chapters 5 and 7 agree paragraph for paragraph at every anchor the cases use. Chapter 1 does not (list and cross-reference handling), but no case links there.
- Part 7 ("Your turn") is left out of the unlinked list: it is an invitation, not a claim.
- Shots: `dev/shots/2026-12-11/pm/review/` (r-wlf-sheet-375, r-wlf-sheet-1366, r-wlf-unlinked-375, r-taiwan-sheet-375, two dark).

## Result of the exploration (can one person check the WLF case in ten minutes?)

Yes for the linked rows, with the cut below for the rest.

| | WLF | Taiwan |
|---|---|---|
| Linked rows (one per claim; same claim at several levels is one row with level chips) | 19 (33 link occurrences) | 10 |
| Words to read, rows only (case sentence + target sentence) | 943 | 472 |
| Sentences with no link, Simple level | 15 (173 words) | 15 (205 words) |
| Total at Simple-level unlinked + all rows | 1,116 | 677 |
| Further unlinked sentences at Standard/Expert | 31 (412 words) | 7 (99 words) |
| Rows an honest reader cannot judge from the two sentences | 8 of 19 | 0 (but see below) |
| Rows with "keep in mind" | 4 | 2 |
| Rows where the number is not found in the target | 0 | 0 |

Under 1,500 words, so no cut is forced. If the author reads the Standard/Expert unlinked sentences too, it is 1,528 words: then cut those (they repeat the Simple ones in longer words). Reading a whole paragraph for rows 1, 3, 7 to 9 and 11 to 12 (paragraphs 5.86 and 5.138 are 181 and 198 words) is not counted and adds about 600 words if all are opened. Ten minutes is plausible for a person who trusts the text match and opens paragraphs only for the marked rows; it is tight if every paragraph is opened.

Rows that cannot be judged from the two sentences (WLF; numbers as on the sheet):
- 1 and 3: "travel furthest" / "shift what those users talked about" against "seemed to be [the strategies that] exerted the most significant influence". Needs the method: reach, or terms side by side.
- 7, 8, 9: 4.1 / 3.5 / 0.2%: "of the dataset" (paper) against "of users" (case). A-020 was saved with an empty note, so this stays open.
- 10: 75% at 5.127: the paragraph carries a hand correction of 2026-12-09 (from "0.75%"); only the thesis conclusion can show it is right.
- 11: seven weeks at 5.135: the figure the paragraph points to covers 15 to 29 January, so "seven weeks" cannot be read off; the paper says "correlates", the Simple case says "After a petition".
- 19: the 191 euros: a ledger figure, not a paper sentence.
Judgeable: 5.86 threshold of 5, 5.122 MEK left out, 7.7, 7.8 (both), 7.9, "seemed to be" (row 5), "appeared to have little influence" at 7.8 (row 6: matches the paper's hedge, but the paragraph gives no evidence for "minimal influence").

The five claims named in the plan are all on the WLF sheet with their paragraph beside them: 4.1 / 3.5 / 0.2% (rows 7 to 9, 5.86), 75% (row 10, 5.127), seven weeks (row 11, 5.135), "seemed to be" (row 5, 5.138), "minimal influence" (row 6, 7.8).

Things the sheet showed that nobody had written down:
- Sentence U2 of the Simple level ("three small political groups each pushed their own cause") has no link; its Standard version links 5.120. Simple states it without a source.
- "Most users belonged to no group" is unlinked at all three levels; 5.86 gives group sizes (4.1 + 3.5 + 0.2 = 7.8%) and the shift table, but nothing in the sentence says what the rest is.
- Taiwan: every row compares the case with our own earlier AI page, not with the original. The sheet gives the original's address where our page names one: 7 of 10 rows have one (a link in the line, the citation named in the line, or the first link of the same section); rows 2016, 447 and 200,000 (intro lines of the pages) have none and say so. So for Taiwan the ten minutes check the case against the page; a second step (the address) is the real source check. Absence claims ("no outside count was found", "we could not open it") cannot be shown by any sentence.

## Hand-written parts of the tool

The "cannot be judged" and "keep in mind" notes are hand-written in `NOTES` inside `review_sheet.py` (per project, per row), by an AI. They say what is missing from the page, not whether the fact is right. If a case changes, notes keyed by number or label stay; the tool does not infer them.

## Question for the coordinator to add to `dev/questions.yml`

Not added by this item. Proposed wording:

- area: Case review
- question: "I read the WLF case against the paper (the review sheet): all right / wrong rows in my note."
- context: "The sheet lists 19 linked rows and 15 sentences with no link. Write the numbers of rows that are wrong (for example 'all right except 4 and 9'), the rows you could not judge, and the unlinked sentences that need a source. About ten minutes."
- options: "All right as it stands" / "All right except the rows in my note" / "Not right, I need to read more (note)"
- multi: false

## What setting `human_reviewed` would then change

Only the author's answer sets it. In `case.yml`, `human_reviewed: true` plus a `reviewed_by` line. The one place the page changes is the line under the case label in `shell/case.js` (`cmeta`): "AI draft by claude-sonnet-5-5; no person has checked it yet." becomes "Checked by a person." In `tools/variant_data.py` (lines 316 and 475) the provenance note reads "checked by a person." instead of "not yet checked by a person." A "checked" line over a case with rows marked "cannot be judged" overstates what was read, so the answer should say which rows were left out; the line has no way to say "except rows 7 to 11". Suggest the author's answer is "all right except" and the unchecked claims get hedged in the case text, rather than flipping the flag for the whole case.

## Not checked

The sheets were looked at in Chromium at 375 and 1366 (light and dark), not on a phone. Taiwan's addresses were not opened. Paragraph numbering was verified against staging's print page, which item 1 may rebuild.
