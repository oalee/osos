# Core experience: T6 screenshot review

Written by claude-fable-5-2 (AI), 2026-12-10. Not reviewed by a person. One pass, as T6 of `CORE-EXPERIENCE.md`.
Evidence: 12 screenshots of the live site in `/tmp/claude-1000/s/999184848974/scratchpad/fable-t6/` (`S/` below), six at 1366×768 (`01`–`06`), six at 375×667 (`07`–`12`).
Not checked: video playback and sound (no H.264 in my browser), the working message box (not public yet), any code.

## Verdict per moment

| Moment | Verdict | Why |
|---|---|---|
| 1. First 10 seconds | **Pass** | Desktop: name, one sentence, three lines left; "First case", the question, a 600 px poster with play button and "Follow the case" right; nothing else above the fold (`S/01-d-home.png`). Phone: question, play button and the button all on the first screen (`S/07-m-home.png`). No step list, no record card. |
| 2. The case | **Pass, with defects 2–4** | One page, seven parts, rail on desktop, "1 of 7" bar on phone, 3.4 phone screens high. Part 1 and the video top are on the first desktop screen (`S/02-d-case-top.png`). No tabs, no "Next step", no counted rows. Four doors (`S/03-d-study.png`). A number opens one panel on the right and the story does not move (`S/04-d-depth.png`); on the phone it is a sheet with "‹ Back to the case" (`S/11-m-sheet.png`). Dark mode is readable (`S/12-m-dark.png`). |
| 3. Speaking back | **Fail** | Live, "Say something about this" opens no box, only "Writing to the author opens soon. Nothing was sent." (`S/05-d-say-open.png`). Expected while `/say` awaits the author's yes, but nobody can send anything today. Also missing from what is visible: `Me too` on the problem, `Build on this` / `I can help` on part 5, and the three actions in part 7 (`S/10-m-yourturn.png`). |

## Top 5 remaining defects, by harm

1. **Nobody can speak back.** T7 needs "they sent one message"; the live site cannot receive one.
   Fix: the author says yes (T0), then switch the public `/say` route on and retake `m-say-open`, `m-say-received`. Model: Sonnet (deploy only).
2. **"What it found" is not findable.** The findings are one unlabelled 70-word paragraph under the video, with five numbers and "MEK" in it (`S/04-d-depth.png`, `S/12-m-dark.png`). T7 asks the person to say what the study found; this is the sentence they must be able to repeat.
   Fix: add the sub-heading "What it found" and set the three findings as three short numbered lines; the text and links stay as signed. Model: Sonnet.
3. **Depth is the raw paper paragraph.** Tapping "4.1%" gives a fully highlighted 200-word academic paragraph with six figure links; the number sits in the middle (`S/11-m-sheet.png`).
   Fix: highlight only the sentence that holds the number, and put one plain line above it ("This is where the number comes from in the paper"). Model: Sonnet.
4. **The case page ends in nothing, and part 7 is thin.** No footer on the case page at either size (`S/06-d-footer.png`, `S/10-m-yourturn.png`); part 7 has one generic button instead of three actions; the phone bar still says "6 of 7 · What it cost" while part 7 is being read.
   Fix: the three actions in part 7 open the same box with the choice preselected; add the five-link footer to the case page; mark the last part as current at the end of the page. Model: Sonnet.
5. **Small noise around the story.** The search field takes a full row on the phone on every page (`S/08-m-case-top.png`). The home has "About OSOS · All projects" twice, and its footer reads "The first case · All projects · Map · Costs · About OSOS", not the five in the spec (no "Source code") (`S/01-d-home.png`). The "opens soon" line says "Nothing was sent" before anyone typed. The cost part is five sentences of caveats around one number (`S/09-m-cost.png`).
   Fix: hide search behind an icon on the phone; remove the duplicate line; footer as in section 3; shorten the notice to "Writing to the author opens soon."; cut the cost text to the number, who paid and the link. Model: Haiku.

## Ready for T7?

**No.** Two of T7's three tests can be tried today (pressed play, can say what was found); the third (sent one message) cannot pass.

Must change first, in this order:
1. The author's yes to the public, moderated `/say`, and the route switched on. A message sent from a phone on the live site must show "Received at …" and appear in the dashboard queue.
2. Defect 2 ("What it found" as a labelled three-line block), because it decides whether the person can answer the first T7 question.
3. One check by the author that the video plays with captions on a real phone; I could not test it.

Defects 3 to 5 do not block T7. Fix them in the same single Sonnet round if cheap; otherwise after T7, and only if the person stumbled on them.
