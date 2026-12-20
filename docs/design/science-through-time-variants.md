# Science through time · comparing three designs

19 December 2026 · Codex. AI draft, not reviewed by a person.

In a build with `OSOS_TIME_VIEW=1`, open `/en/science-through-time/` or
`/fa/science-through-time/`. Use **Versions → Try another design** or the
disclosure above the title. The author chose Tree and Story on 20 December.
The English main page always opens Tree, even after a visit to a trial.
**Story** beside the title opens guided readings when `OSOS_TIME_STORY=1`.
**Back to Tree** returns to the current moment. **Dated list** on Tree and
**All dates** in Story lead to the chronological accounts. Lanes and Metro
remain design trials. For a direct link append `design/tree/`, `design/lanes/` or
`design/metro/` to either base address.

| Design | Try this | What you can see | Tradeoff |
| --- | --- | --- | --- |
| Tree | Select Sky & physics, then zoom near Copernicus. | Coloured field guides spread from a trunk. Curves connect ideas, including branches that converge. Zoom reveals finer branches. | Near a fork, some names wait for zoom or selection. |
| Lanes | Zoom in, then pan with ← and →. Select a moment to inspect its links. | The [TIME-UX-03 map](science-through-time-ux2.md) keeps six fields aligned and shows density between labels. | Links appear on selection. At whole time there is no further room to pan. |
| Metro | Follow the physics line to Einstein and change to mathematics at Noether. | Stations show moments. Double rings connect fields at the two documented interchanges. | The routes emphasise field continuity. Years in busy periods take more space. |

Tree and Metro open at the exchange between al-Biruni and Ibn Sina. Use
← and →, swipe across the plot or move the slider. Choosing a field limits
steps to that field. Use + and − to zoom around the selection. Lanes uses
arrow keys on the focused plot to pan or on a moment to move between
moments. Time runs to the right in both languages. **Today** leads to the
open problems, papers and questions at the end of the dated list.

All three read the same 65 moments and 23 links from `site/map/history.yml`.
The coloured field guides group work chronologically. Only the relationship
records supply historical connections. The reading panel and dated list give
the wording, qualifications and sources. Without scripts, every design retains
the switcher and complete dated list.

## Offline review

Run `python3 -B tests/test_time_variants.py` with Node available on PATH or
set `NODE` to its executable. This builds both languages in memory and checks
the menus, notes, controls and label placement. The optional `--browser` run
uses an existing Playwright Chromium with requests confined to public fixtures.
Set `TIME_SHOTS` to an output directory for captures.

The review set in the coordination folder uses
`timevariants-shots/<design>-<lang>-<width>.png`, at 1366 × 960 and 390 × 1040.
These captures used offscreen Qt WebKit 602.1 with transpiled scripts,
compatibility shims, system fonts and synthetic input. Check current Chromium,
native touch and the site's Farsi font separately before release.

## Decisions for the author

The choice of views is settled.
[Preference notes](variants.md#decisions-for-the-author) remain off.
