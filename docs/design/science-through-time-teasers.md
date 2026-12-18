# Science through time: two teasers (proposals only)

AI draft (claude-fable-5-2, 2026-12-18), not reviewed by a person. **Proposals. Nothing was applied.** The landing page changes
only when the author names it (`docs/PAGE-MAP.md`, rule 2), and the landing film belongs to Codex
(`../osos-coordination/CLAUDE.md`). Both teasers show a small piece of the time view and link to it; the full thing is
`docs/design/science-through-time.md`. Neither should go out before the time view itself is public and a person has reviewed
its moments.

## A. Landing: one strip inside block 3, not a new block

**Where.** Block 3 of the landing, "how an idea lives here", already shows the four steps on one real idea from history. The
strip goes under it, as the picture of that same idea, so nothing is said twice and no block is added.

**What.** One lane of the time view, about 110px high, not interactive except for one link:

```text
1912                                     1952            1962-66            Today
 ◌ Wegener  - - - - - - - - - - - - - - -  ◌ Tharp  ───▶  ● Sea-floor spreading  ····  Open questions
 proposed, not accepted                    "girl talk"     the mechanism he lacked
                                                    See science through time  →
```

- Three moments from `site/map/history.yml` (`wegener`, `tharp`, `seafloor`), drawn by the same marks: dashed ring, dashed
  line, filled dot. The names and years come from the file; no text is typed on the landing.
- About 25 words in all. One link, "See science through time", to the time view. On a phone the strip keeps its three dots
  and drops the second line of each.
- Farsi: same geometry, left to right, Farsi names and Persian digits.
- Why this idea: it is the one the vision page already tells (the dashed branch and the chain), so the three pages show one
  story at three sizes.

**How to try it without touching the landing.** As a preview beside the live page (`/en/landing-preview/`-style address, the
pattern of 2026-12-17), built from a copy of `site/landing.yml`. Not built.

**Smaller alternative.** No strip: only the link "See science through time" under the tree on the **vision** page, with the
caption Codex proposed for the tree: "A sketch: the spacing is illustrative." Choosing a moment on the tree adds a link
"See this moment in time" (`/en/science-through-time/#at=wegener`). This touches the vision page, not the landing, and is the
default I would pick first.

## B. Video: one moment of 6 to 7 seconds

**Where.** In the "What is OSOS" film, at the sentence about carrying an idea further (vision point 3). For Codex to place;
the script and the cut are Codex's.

**Picture, second by second** (one lane, the same marks as the page, left to right in both language versions):

| Time | On screen | Voice (English; Farsi version says the same) |
|---|---|---|
| 0.0 to 1.5 s | An empty line with years. A dashed ring appears at 1912: "Wegener". | "In 1912 one man said the continents move." |
| 1.5 to 3.5 s | A dashed line creeps right from the ring; the years tick past 1930, 1950. The ring stays hollow. | "For fifty years almost nobody believed him." |
| 3.5 to 5.0 s | A second ring at 1952 ("Tharp"), then a filled dot in the 1960s; the dashed line turns solid as it arrives. | "Then others measured the sea floor, and he was right." |
| 5.0 to 6.5 s | The camera pulls back: the one lane becomes six, dozens of dots, lines between them; the right edge glows: "Today: the open questions". | "Every idea here has a path like this. The next step can be yours." |

- No new facts: the three moments and their years are in `site/map/history.yml` with sources.
- The pull-back frame is the real whole-time view (a screen capture of the page, not a drawing), so the film does not promise
  more than exists.
- Reduced motion and silent viewing: the on-screen words carry it; no flash, no fast zoom.
- Length of the sentence pair in Farsi should be checked by the voice pipeline (`video/`), not here.

## What would have to be true first

1. The time view is public at an address (it is off in the build today).
2. A person has read the three moments and their sources.
3. The author names the landing (for A) and Codex accepts the insert (for B).
