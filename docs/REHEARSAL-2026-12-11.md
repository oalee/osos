# Rehearsal by an AI playing a reader. Not a real person. Does not count as T7.

Date: 2026-12-11. Item 1 of `PLAN-2026-12-11-NIGHT.md`. Nothing was fixed, built, published or committed.

## How it was done

- **Reader.** One persona: retired, not an academic, English as a second language, on a phone, five minutes (about 1,000 words), nobody to ask.
- **What the agent knew.** Item 1 of the plan and its rules, and the preview address http://127.0.0.1:8094. No other document and no code was read.
- **How it looked.** Playwright, 375x667, touch, phone user agent. The agent read screenshots, scrolled and tapped. After each run it wrote its sentence from memory before looking at the page again.
- **Three checks per run.** Item 1 names "the three checks" without listing them. They are read here as: (1) watch: play is on the first screen, the video loads, captions exist and match the transcript; (2) understand: the reader's own sentence next to the case's; (3) say: the reader can leave a message.
- **Shots.** `dev/shots/2026-12-11/rehearsal/` (the plan says `night/rehearsal/`; the coordinator asked for this folder). Phone size and light theme only.

## Results at a glance

| Run | 1 Watch | 2 Understand | 3 Say |
|---|---|---|---|
| WLF (English) | **Fail.** Play is on the first screen of the home page, but on the second screen of the case page. Video loads. Captions match the transcript word for word, but are drawn twice in Firefox. | **Pass, weak.** Numbers remembered; what they mean was not understood. | **Not testable.** Box is closed. |
| Taiwan (English) | **Not testable.** The case has no video. | **Pass, weak.** The reader can list three tools; cannot answer the question in the title. | **Not testable.** Box is closed. |
| Farsi (WLF) | **Fail.** The part is called "Watch" and promises two minutes with captions; there is no video. The reader also cannot reach this page from the Farsi home. | **Not testable by this agent** beyond layout; a native speaker decides. | **Not testable.** Box is closed, and the notice is in English. |

## Run 1: WLF case

Path: home, tap play, tap "Follow the case", scroll all seven parts, open the transcript, tap the buttons. About 950 words read; the reader stopped part-way through the transcript.

**The reader's sentence, from memory:**

> "After Mahsa Amini died there were protests in Iran and people argued on Twitter. A computer sorted the users by their hashtags. Three political groups were found and all were small: Islamic Republic about 4%, Monarchy about 3.5%, and one called MEK 0.2%. Most people were in no group. But one slogan, 'Men Homeland Prosperity', came mostly from the Monarchy accounts at the start (75% of the first twenty tweets), and the name Reza Pahlavi was the top phrase for seven weeks among people in no group. I do not know if this means the monarchy group was doing propaganda, or who MEK and Reza Pahlavi are."

**The case's own words** (part 2, "What it found", `r-wlf-03-what-it-found.png`): three groups stood out, all small (Islamic Republic 4.1%, Monarchy 3.5%, MEK 0.2% of users; most users in no group); of the first twenty tweets with "Men Homeland Prosperity", 75% came from Monarchy accounts; after a petition began, "Reza Pahlavi" was the top phrase among users in no group for seven weeks.

The facts match. The meaning is missing: the page never says in one sentence who was pushing what, which is the question in its title. A reader who is not Iranian is given MEK ("an opposition group"), Monarchy, Reza Pahlavi, a petition and a slogan without one line on what each is.

**Check 1, watch: fail.**
- Home: play is on the first screen (`r-home-01-first-screen.png`). Pass.
- Case page: the first screen is the top bar, the project bar, the part counter, the title and the start of part 1 (`r-wlf-01-first-screen.png`). The top of the video sits 922 px down, on the second screen (`r-wlf-02-play-button.png`). Fail.
- Loads: in Firefox and WebKit the video was playing 9 seconds after the tap, length 147 s (`r-wlf-video-webkit.png`). The Chromium that Playwright ships has no H.264 decoder, so there the player shows 0:00 and never starts (`r-wlf-home-play-tapped-chromium-no-codec.png`); that is a limit of the test tool, not a site fault.
- Captions: 32 cues, 386 words, identical to the 32 transcript lines after removing punctuation and case. Pass.
- **Captions drawn twice in Firefox**, two layers over each other and hard to read (`r-wlf-video-firefox-captions-twice.png`). WebKit shows one layer while its caption track is switched off, so one layer does not come from the track. In Chromium the track was "showing" after the tap, so the same doubling is likely on an Android phone. Not confirmed, because Chromium could not play the file here.
- The slide text inside the video is very small at phone width.

**Check 3, say: not testable.** Every "Say something about this", "Make a remark", "Something is wrong", "Build on this" and "I can help" answers "Writing to the author opens soon." (`r-wlf-say.png`, `r-wlf-say-your-turn.png`). Behind it the page asks `/say` and gets a 404. The reader counted the invitation eleven times on this one page and was turned away each time. Part 7 says "Tell us ... The author reads every message"; the home page says "Corrections open soon; for now the author reads every message by hand." The reader could not tell whether writing is possible.

Other things met on this run:
- "Me too · 0" leaves the case and opens another page, "I can't tell what is true about Iran online", with a different button, "Me too · be the first" (`r-wlf-me-too-leaves-case.png`). The reader did not expect to leave.
- "Source" under parts 2 to 7 goes to the live code host and shows a 404 (`r-wlf-source-404.png`); the "History" link beside it is a 404 too. Checked against the live host: `.../wlf-propaganda/src/branch/main/paper/case.yml`. The Taiwan links work.
- Part 6 says "about six hours of work"; its own button opens "7.2 hours" (`r-wlf-cost-7-2-hours.png`). The same sheet says "Not given yet: 1 cost, never guessed", which the reader could not parse.
- Tapping a number opens the right paragraph of the paper, highlighted, with "Back to the case" (`r-wlf-number-to-paper.png`). This worked well; the paragraph itself is academic English.
- After tapping "More detail", both "Simpler" and "More detail" are blue links; nothing shows which one is on (`r-wlf-more-detail.png`). The choice also stays after a reload.
- "AI draft by claude-sonnet-5-5; no person has checked it yet" is the first line under the bars. The reader understood "no person checked this" and wondered why to read on.

## Run 2: Taiwan case

Path: home, tap "Can ordinary people really shape what a government decides?", scroll all seven parts, tap a number, a card and the buttons. About 700 words read.

**The reader's sentence, from memory:**

> "Since 2014 Taiwan tried ways to let citizens shape decisions. There is a petition website called Join; a study looked at 262 petitions but the page says it is not confirmed how many changed anything. In 2020 the government opened data about masks and people built 134 apps. In 2024, 447 people chosen by random text message met online and 85% said the big platforms should do more to control themselves. Some of it was never binding and much depended on one minister. So can ordinary people shape what a government decides? The page did not tell me yes or no."

**The case's own words** (part 2, `r-tw-02-what-it-found.png`): "Three tools, other people's work." Join: one study looked at 262 petitions; how many changed policy is not confirmed here. Open mask data in 2020, updated every 3 minutes: 134 apps. A 2024 online assembly: 447 people, invited by random text message; 85% said big platforms should do more to regulate themselves.

The facts match. The title asks a yes-or-no question and the page does not answer it. The one number that would answer it (how many petitions changed policy) is the one marked "not confirmed here". The reader who taps "262" finds 38.5% in the source sheet, described as unconfirmed (`r-tw-number-to-source.png`).

**Check 1, watch: not testable.** No video on this case; nothing says so. A reader coming from the home page, where the first case opens with a video, may look for one.

**Check 3, say: not testable.** Same closed notice (`r-tw-say.png`). Here "Me too" has no count and gives the same notice instead of opening a page: a third behaviour for the same words.

Other things met on this run:
- Part 5 "What comes next" ends: "The first problem is already open: who is behind what you read about Iran online." The card "See the problem and who answers for it" opens the Iran problem under the heading of the Twitter project (`r-tw-problem-is-iran.png`). The reader came for Taiwan and is now in Iran with no word of explanation.
- A source sheet shows "Status: case study, part of Taiwan's digital democracy · Slug: \`taiwan-join\`" with the backticks (`r-tw-card-slug.png`).
- Names without a gloss on the main page: Join, vTaiwan, Pol.is, g0v, Alignment Assemblies, "the finances ledger".
- "Simpler · More detail" appears on part 2 only; on WLF it is on every part.

## Run 3: Farsi

Scope as the plan sets it: right to left and leftovers. Whether the Farsi reads right stays with a native speaker.

**The reader cannot get there.**
- With the phone set to Farsi, the home address opens `/fa/`. That page looks like a different, older site: a long page of cards, an extra row of links, a top bar in English (`r-fa-00-home.png`).
- Its one large button is in English: "The first case: from a problem to a paper". It leaves the preview for the live address `/variants/a/`, an English page headed "This became the site — see /en/. This copy is kept as an archive and no longer changes." (`r-fa-00-first-case-button-lands-on-english-archive.png`).
- No link on `/fa/` leads to `/fa/case/wlf-propaganda/`. No link on the English home or the English case leads to any Farsi page. There is no language switch.
- The rest of this run used the address typed by hand, which the persona could not do.

**The reader's sentence, from memory, translated from what was read in Farsi:**

> "After Mahsa Amini's death, the argument was on Twitter and everyone used the same hashtags. Three groups stood out, all small: Islamic Republic 4.1%, monarchy 3.5%, MEK 0.2%; most users were in no group. 75% of the first twenty tweets with the slogan 'Man, Homeland, Prosperity' came from monarchy accounts, and after a petition began 'Reza Pahlavi' was the most repeated phrase among users in no group for seven weeks."

Same three findings as the English case (`r-fa-02-watch-no-video.png`). An AI reading Farsi proves nothing about how it sounds.

**Check 1, watch: fail.** Part 2 is headed "تماشا" (Watch) with the line "دو دقیقه، با زیرنویس" (two minutes, with captions). There is no video, no picture and no transcript link below it; the findings follow directly (`r-fa-02-watch-no-video.png`).

**Check 3, say: not testable.** The notice is in English inside the Farsi page, with its full stop on the wrong side: ".Writing to the author opens soon" (`r-fa-say.png`).

**Right to left.** Body text, headings, numbered list, cards and their arrows, and the buttons are mirrored correctly; no sideways scrolling (page width 375). Faults seen:
- Project bar: the English project title wraps over two lines around the Farsi word "پرونده", and the small menu arrow sits on top of the text at the left edge (`r-fa-01-first-screen.png`). A tap on it opened nothing.
- The full stop of the English notice, as above.
- For a native speaker to judge: Latin digits throughout ("1 از 7", "233", "4.1") and the percent sign drawn to the left of the number ("%4.1").

**English leftovers on the Farsi case page:**
- Top bar: "Projects", "Problems", "Map", "Dark", "Search ideas and projects".
- Project title: "Propaganda on Twitter around Woman Life Freedom".
- "History · Source" under each of the seven parts.
- The button "See what the cost is made of" (`r-fa-06-your-turn.png`).
- The closed-box notice.
- Footer: "Projects", "Problems", "Costs", "About OSOS", "Code".
- "MEK" and "PropagandaTeacherGPT" in Latin letters, probably on purpose.
- **Everything behind every card is English**: the plain explanation, the overview, the paper paragraph and the cost sheet, with only "بازگشت به پرونده" in Farsi (`r-fa-card-english.png`, `r-fa-card-overview-english.png`, `r-fa-cost-english.png`). The Farsi reader gets about 430 words of Farsi and then a wall of English at the first tap.

## Bytes and seconds to the play button (WLF)

Cold cache, phone viewport, Chromium throttled through the DevTools protocol, CPU slowed four times. "Play button" means the button exists and is drawn; on the case page it is still below the first screen at that moment.

| Page | Profile | Seconds to play button | Bytes before it | Seconds to network quiet | Bytes in all |
|---|---|---|---|---|---|
| Case `/en/case/wlf-propaganda/` | Slow 4G (1.6 Mbit/s, 562 ms) | **3.45** | **191,854** | 4.49 | 218,403 |
| Case | Slow 3G (400 kbit/s, 2,000 ms) | **11.94** | 191,854 | 14.65 | 218,403 |
| Case | No throttle | 0.13 | 218,403 | 0.63 | 218,403 |
| Home `/en/` | Slow 4G | 1.44 | 43,148 | 3.66 | 192,572 |
| Home | Slow 3G | 4.89 | 21,489 | 11.66 | 192,572 |

What the numbers say:
- `content.json` is 469,225 bytes on disk and **128,931 bytes on the wire** (gzip; the live host sends 128,244). It is 59% of everything the case page transfers.
- On the case page the HTML is 1,142 bytes and holds no content. Nothing can be drawn, the play button included, until `content.json` has arrived; it finished at 3.26 s of the 3.45 s on slow 4G. On the home page the button is in the HTML and appears at 1.44 s, before `content.json` (3.16 s).
- `/api/doors.json` (8,221 bytes) is fetched twice on the case page.
- The poster picture is 21,659 bytes. The video is not fetched before the tap. It is 7,449,196 bytes for 147 s (405 kbit/s, 1920x1080, H.264 High, AAC), its index is at the front of the file, and the server answers range requests. At 1.6 Mbit/s that should start quickly; at 400 kbit/s the line is as slow as the video and it will stall.
- Not measured: seconds from the tap to the first moving picture under throttling (no decoder in the throttled browser). Compression and caching headers of the local preview may differ from the live host; only the size of `content.json` was compared.

## Top five defects, ranked

1. **A Farsi reader cannot reach the Farsi case.** The Farsi home's only big button is in English and leads to an archived English page on the live address; nothing links to `/fa/case/wlf-propaganda/`; there is no language switch anywhere. `r-fa-00-home.png`, `r-fa-00-first-case-button-lands-on-english-archive.png`.
2. **Captions are drawn twice over each other in Firefox, and probably in Chrome on Android.** A reader on a bus without sound depends on them. Needs one look on a real Android phone. `r-wlf-video-firefox-captions-twice.png`.
3. **The Farsi case promises a video that is not there and turns English at the first tap.** "Watch, two minutes, with captions" has no player; every card, the cost sheet, the top bar, the footer, "History · Source" and the closed-box notice are English. `r-fa-02-watch-no-video.png`, `r-fa-card-english.png`, `r-fa-say.png`.
4. **Neither case answers the question in its own title.** WLF gives three numbers and five unexplained names and no sentence on who was pushing what; Taiwan asks yes or no and marks the deciding number "not confirmed here". `r-wlf-03-what-it-found.png`, `r-tw-02-what-it-found.png`.
5. **The page invites the reader to write about eleven times and refuses every time, and "Me too" does three different things.** WLF: leaves the case for another page; Taiwan and Farsi: the closed notice; labels "Me too · 0", "Me too", "Me too · be the first". The home page says both "open soon" and "the author reads every message". `r-wlf-say.png`, `r-wlf-me-too-leaves-case.png`, `r-tw-say.png`.

Which of these live in `shell/` the agent cannot say; it did not read the code. By what was seen, 2, 3 (leftovers, missing player), 5 and the routing half of 1 look like shell work; 4 is the text of the cases.

Seen but not ranked: play on the second screen of the case page; "Source" and "History" 404 for the WLF case on the live host; six hours against 7.2 hours; the backticked slug; the Taiwan case sending the reader to the Iran problem; no mark on the chosen reading level; `content.json` blocking the first draw of the case page.

## What this rehearsal cannot show

- It cannot hear the video. Sound, voice and pace are unchecked.
- An AI reads faster and forgives more than a tired person on a bus. Both "pass, weak" marks would likely be worse with a real reader, above all for the meaning of the WLF findings.
- The message box is closed on this preview and on live, so check 3 could not be tried at all. It can be tried once the preview has a scratch box.
- Whether the Farsi reads or sounds right: a native speaker.
- Playback in Chrome on Android, and whether captions show by default on an iPhone (in the WebKit test build the caption track was off, yet one caption layer was drawn).
- A page without JavaScript, the dark theme, and 1366x768 were not looked at.

## Not done, on purpose

- The second pass against `case.yml` in the repository. The agent was told to read nothing but item 1, so the reader's sentences stand next to the case's own "What it found" as shown on the page. The coordinator can put the `case.yml` wording beside them.
- No entry in `dev/log.py` or `dev/results.yml`, no commit: this run was told to write this page and the shots only.
- One step left the preview: the Farsi home's button and the "Source" links point at the live address, and the agent followed them as a reader would. Ten plain page requests went to the live host to confirm status codes and one file size.
