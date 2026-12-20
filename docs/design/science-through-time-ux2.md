# Science through time, interaction design

[Jump to the latest review and screenshots](#first-visit-with-157-moments--time-polish)

19–20 December 2026 · Codex (GPT-6) · AI draft, not reviewed by a person.

The author wants an easy way to move through history and choose a field. In the
[first prototype](science-through-time.md), the empty card and today's links
leave only about half the desktop width for history. A reader also has to
interpret marks, lines and groups before choosing the first moment.

## First directions and iterations · TIME-UX-02

The review folder is `ux-codex-shots/time-ux-02/` in the coordination workspace.
These PNGs are rendered layout studies. The first pair uses the same nine
examples. Later panels use the running JavaScript's coordinates, Pango text
measurements and an SVG drawing of the plot. They approximate the controls and
fonts and omit the surrounding page and detail sheet. Docker access was denied
and Firefox could not create a profile in the requested scratch location.
Browser screenshots and real input checks are outstanding.

| Pass | What the image showed | Design response |
| --- | --- | --- |
| A · `lanes.png` | On six thin rows, a reader can scan one field across centuries and compare dates vertically. The subject name appears once per row. | Use this for All. Give the plot the whole width until a reader opens a card. Link Today to the existing open questions at the end of the list. |
| B · `spine.png` | Alternating cards make a clear reading sequence, but repeat the field nine times. Late dates quickly run into one another. | Use one horizontal guide only when a subject is chosen. Put names above and below it without boxes or repeated subject names. |
| 1 · `round1.png`, `round1-earth.png`, `round1-fa.png` | On the 375 px Earth view, all six era names were too wide. One unhelpful midpoint year, 1356, remained. Grid lines crossed the phone's subject headings. A short Persian label had a target under 44 px. | Use spaced boundary years and short ticks on narrow plots. Reserve the full hit rectangle and enforce a minimum size in both languages. |
| 2 · `round2.png`, `round2-fa.png`, `round2-zoom.png` | The small axis reads more clearly. The Earth overview puts most work near the right edge. Zooming into empty space loses that work. Some new dates are entire phrases and a pair of connected moments can be closer than a fingertip. | Keep an active moment in place on button zoom. When a centered zoom would go empty, anchor the closest visible moment. Keep the date qualification intact on the card. Separate close related targets vertically without moving either year. |
| 3 · `round3-desktop.png`, `round3-linked.png`, `round3-zoom.png`, `round3-farsi.png` | Wegener and sea-floor spreading can both be reached on the same narrow row. The dashed link appears only on selection. Late dates stay to the right in dark Farsi. | Keep this version for browser and Fable review. Verify the bottom sheet leaves the selected point in sight on short phones. |

The full offline review pages are `base-en.html` and `base-fa.html`. The
`extended-` pair also includes TIME-DATA-02. They use a simple language link
in place of site navigation. The client and historical text are embedded.
Site links outside the timeline need a built site.

## Fable review follow-up · TIME-UX-03

On 19 December I merged TIME-UX-02 and TIME-DATA-02. The combined fixture has
65 dated moments and 23 links. The opening still has six lanes and a short
list of names. The dated list retains the full accounts, sources and links
without JavaScript.

| Finding | Change |
| --- | --- |
| T1 · First gesture | The lead explains zooming first and changes to dragging once the map can move. A double click or double tap on the map doubles the scale around the pointer. A single click on an era or empty lane fits that era. |
| T2 · Missing moments | A canvas shows the remaining moments as faint dots. Tap one to zoom and bring its name into focus. Above 30 visible records in one lane, a band shows counts in four-pixel columns. The subject view fits as many names as its hit targets allow. |
| T3 · Page scrolling | Clicking or focusing the map enables plain wheel zoom until the pointer leaves. A first unclaimed wheel shows a hint for two seconds. Ctrl or Command with the wheel and two-finger pinch work immediately. |
| T4 · Gaps | The median positive gap between consecutive dates sets the minimum span, 20 years here. The 4,000-point fixture supports a finer scale. Zoom keeps a record in view. Panning through a gap leaves the guides and offers jumps to the nearest earlier and later records in the chosen subject. A long centered name can wrap onto two lines. |
| T5 · Plot width | The desktop card opens below the map at full width. The phone keeps its bottom sheet. Opening a card leaves the available axis width unchanged. |
| T6 · Card identity | The clicked label is the heading. The full name and place appear just below it. |
| T7 · Subjects | Phone chips retain their width and scroll sideways. The fade follows the reading direction. |
| T8 · Related moments | If the visible group is crowded, frame it once with 12% of its span on each side. Respect reduced motion and explicit saved windows. Keep the chosen point on its guide, move related points to spare rows and route the links clear of the names. |

## Earlier interaction · TIME-UX-03

- Zoom first, then drag horizontally or use the arrow buttons. Wheel zoom holds the date under
  the pointer. Two fingers can move and zoom around their midpoint. Vertical
  swipes remain available for scrolling the page. Whole time clears selection
  and restores the span, keeping the subject. Drag or tap the overview to move
  the window. Its marks include contributions omitted at this zoom.
- The first written record anchors the left end. Each era has evenly spaced
  years. The default width combines its share of years (25%), share of records
  (50%) and an equal allowance (25%). This preserves space for early periods
  while giving busy periods room. The scale stays fixed across subjects.
  How to read it offers evenly spaced years across the entire span.
- Landmarks get first choice of space. Among equal weights, prefer records with
  sourced connections. The next weights appear as the window narrows. A name
  that cannot fit on either side waits. The complete dated list, sources,
  disputed qualifications, later recognition and today's links remain available
  with scripting off. No historical text or weights were edited here.
- One dot means one moment. A band shows many moments. Status is written on the card. Only the selected
  moment's sourced links can appear on the map. A line needs two visible
  endpoints. The card gives every relationship as a sentence with a link,
  including those outside the window or field. Following one can change fields.
- Tab visits visible buttons in date order. Left and Right on a moment can
  reveal hidden neighbors in the same field. Up and Down move to the nearest
  date in the adjacent lane. Enter opens the card. Escape returns focus.
  On the plot and overview, arrows pan. Plus and minus zoom. The sheet and
  scrolling respect reduced motion. Text follows the page language and
  Gregorian dates use Persian digits in Farsi.
- Example fragment `#subject=earth&z=4&x=0.75&at=wegener`. The magnification
  and fractional left edge survive changes in screen size. `v=list` and
  `scale=even` preserve the alternate view and spacing. Motion updates the
  current address without adding a Back entry for every frame.

## Earlier verification · TIME-UX-03

Run `python3 -B tools/time_view.py --check` and
`python3 -B tests/test_time_view.py` with Node on PATH or set `NODE`.
The offline harness runs the client with simulated DOM events and checks
placement, focus, selection, related links, pan, pinch, wheel, ruler, URL
restoration and the 4,000-moment fixture. It runs both languages at six
plot widths. Data from both branches was also checked in memory with Pango
measurements. The script orders records once, measures strings on demand,
coalesces continuous input to animation frames and emits only visible buttons.
SVG draws the selected links and canvas draws the overview. No library is added.

Run `python3 -B tests/test_time_view.py --browser` with the local
`osos-pw` image. It uses public fixtures, no network and no image pull.
Set `TIME_SHOTS` to an absolute output directory for captures. This checks
browser boxes, native Tab and Enter, touch, mouse, restored state, dark mode
and frame timing. Simulated timings exclude browser layout and paint.

### TIME-UX-03 checks

The offline browser suite also runs `tests/time_view_browser.js` on English and
Farsi fixtures at 390 and 1366 pixels. It checks T1–T8, including canvas pixels,
the wheel timeout, gap navigation, chip overflow, card geometry, the selected
dot and sampled SVG paths. The Playwright driver also sends native double
clicks and double taps.

The sandbox denied Chromium process communication and Docker access. Headless
Firefox 9036 started but could not create a profile in the designated scratch
directory. I ran the browser assertions in an in-memory Qt WebKit 602.1 page
with transpiled JavaScript, legacy DOM and CSS compatibility shims, system
fonts and synthetic events. This also exposed inaccurate text measurements
in older browsers, which now use a hidden text span when variable weights
are unsupported. The additional layout checks covered 320, 375, 390, 768,
1024, 1366 and 1920 pixels. Native touch, the complete site shell and modern
browser paint timings still need Fable’s browser pass.

## Free exploration · TIME-UX-04 with TIME-DATA-03

Start at [/en/science-through-time/](/en/science-through-time/) for Lanes.
**Try another design** and **Versions** still offer Tree, Lanes and Metro.
The same controller handles all three maps. The design links carry the
subject, window, spacing and open record so you can compare the same example.
The dated list still contains every account, source and link without JavaScript.

### A short walk through the map

1. At **All time**, find the Uruk tablets on the left and **An early galaxy**
   on the right. **Today** leads to work and questions that are still open.
   The English graph now has 157 dated moments and 111 documented connections.
2. The opening example highlights al-Biruni and his connection to Ibn Sina.
   Choose the name or the date below the strip to read the account. The card
   puts links and qualifications just after the name and place. Follow a
   linked name to move to its account. The subject changes if needed.
3. Pick **Earth** from the subject menu. Use **Latest** to find magnetic
   north. Press Enter to open it and follow its connection to Gilbert.
   **Earliest** and **Latest** work within the selected subject. **All time**
   resets the window and closes the card while keeping the subject.
4. Use **+** and **−** to change the scale. The date range above the plot,
   ticks and outlined window on the full timeline move together. The vertical
   marker follows the active moment, or the middle of the window when there
   is no active moment. Tap or drag the strip to jump in time. Busy eras have
   extra room by default. **How to read it** offers even year spacing.

### What changes with scale and focus

- Each overview starts with six names. Each doubling makes room for one
  more label per subject, subject to space for a 44 px target. Dates appear
  on the map from 2× and in single-subject views. The full date wording
  stays on the card. A single subject starts with up to three names on a
  narrow plot and five on a wider one.
- Tree curves and Metro lines group moments by subject. Double rings on
  Metro identify named moments with cross-subject links. Only the active
  moment's documented relationships get connecting lines. When reading
  a linked moment, other names give way to dots. Links outside the window
  or subject remain available in the card.
- The example in focus and its neighbors get space first. Crowded points on
  the same subject can trigger one framing zoom. Two moments at the same
  date on separate rows already have room. Opening that pair leaves the
  scale alone.
- Left and Right on the page or plot move through time. At full extent
  the first arrow opens the earlier or later half. The buttons pan half a
  window and keys pan a quarter once zoomed. A horizontal drag at full
  extent pulls in one boundary. Subsequent drags pan. Pinch around the
  midpoint of two fingers, or double tap to zoom. Vertical swipes scroll.
- Tab visits labels in date order. Left and Right on a name step through
  its subject. Up and Down visit the nearest date in an adjacent subject.
  Home and End find the first and last records. On the overview slider
  they move the window to its limits. Enter opens the focused moment.
  In the card, arrows visit the preceding or following account. Escape
  closes the card and returns focus. The native subject menu keeps its
  own keyboard behavior.

### Screenshot review

I captured the English fixtures at 375 and 1366 px for all three designs
before editing and after each of two iterations. The requested sibling
scratch directory was read-only and its creation was denied. I used
in-memory Qt WebKit screenshots and kept no images on disk. The older
engine needed transpiled JavaScript, system fonts and shims for CSS,
history, DOM methods and the header's ResizeObserver. The initial captures
omitted the header. The second revision included the offline header.

| Pass | What the screenshots showed | Change or check |
| --- | --- | --- |
| Baseline | At 1366 px Lanes showed 12 names, Tree 23 and Metro 33. Several subjects were offscreen on the phone. The Lanes strip was below the first screen. | Use one subject menu, a shared date range and zoom controls. Give the first and latest records priority and budget one name per subject. |
| First revision | The wide map was quieter. At 375 px the first Tree label obscured the trunk. Converging branches and Metro steps could squeeze out Ibn Sina, hiding the only highlighted link. The toolbar wrapped. | Lift the first Tree label above its dot, spread the branches earlier, and reduce the Metro step. Shorten the phone tabs and keep the range beside the picker. |
| Second revision | Both widths showed the first and last records, six names and the example link. At 375 px the full strip fit on an 812 px screen. Opening a pair with the same date could still jump to 225×. | Restrict automatic framing to crowded names in the same subject. Test that opening the example keeps the full span. Check single subjects, zoomed windows and crowded selections separately. |

### Offline verification

With Node on PATH or the NODE environment variable set, run

```sh
python3 -B tools/time_view.py --check
python3 -B tests/test_time_data.py
python3 -B tests/test_time_view.py
python3 -B tests/test_time_variants.py
```

All eight tests and the data check passed. The Node fixtures exercise all
65 selections in each design at five widths and five scales, simulated
touch, keyboard, subject changes, restoration, and the 4,000-point Lanes
stress test. English WebKit checks passed for the three trials and the
Lanes T1–T8 interactions at both review widths. Additional box checks
covered all selections at 320, 375, 768 and 1366 px.

Native device gestures, Chromium paint timing and a fully integrated site
build remain unverified. The opt-in Playwright drivers are
`python3 -B tests/test_time_variants.py --browser` and
`python3 -B tests/test_time_view.py --browser`. The latter uses the
existing offline Docker image. Set TIME_SHOTS to a writable review
directory to save screenshots. No new translations were added.

## Guided reading · TIME-STORY

On an English trial build, select **Story** next to **Map** and **List**.
The same reading is available in **Try another design** and **Versions**
at `/en/science-through-time/design/story/`. It starts with a question
about a circle. On a wide screen choose another story from the left.
On a phone tap the story title to see the choices.

| Story | What the reader follows |
| --- | --- |
| From counting to computers | Five steps from an Egyptian rule for area through bounds for π to the problem of storing 100 trillion digits. |
| How we learned the Earth moves | Four steps from Ptolemy’s successful predictions to a moving Earth, the orbit of Mars and Newton’s explanation. |
| Germs and medicine | Three steps from the risks of variolation to Jenner’s use of cowpox and the campaign to eradicate smallpox. |
| How science learned to check itself | Five steps from publishing reports to choosing papers, asking specialists, reviewing plans and trying to repeat experiments. |

Try **How we learned the Earth moves**. Choose **Next** twice. At Kepler,
the paragraph explains what he did with Brahe’s observations. Open
**Sources and connections** for the evidence about Kepler and his connection
to Copernicus. Choose **Explore map** to open Kepler’s ordinary card. From
there follow a different connection, close the card, zoom or change subject.
The explicit Lanes address works even if the design switcher remembers Story.

### Reading the path

- Dates run left to right. Each pair of consecutive stops gets equal room,
  even across very different time gaps. Within each gap, the grey dots are
  other dated moments, placed by year on the same six subject rows as Lanes.
  The compact view keeps the dates. Full names on the buttons remain
  available to assistive technology. A ring marks the current step. The
  line fills in behind it and stays dashed ahead.
- Select a stop or use **Back**, **Next**, Left and Right. Home and End go
  to the limits of this story. The final step offers **Replay**. Escape
  closes an open story chooser or follows **Explore map**. Shortcuts leave
  the site header and evidence disclosure alone. A status region announces
  the step, date, heading and paragraph.
- The address follows the selection without adding a browser history entry
  per step. A shared moment such as `#at=kepler` opens at that step. A
  moment outside the four readings opens the first story. The design
  switcher carries the active moment back to any free map.
- Without scripts the four ordered readings, disclosures, links to the
  corresponding dated entries and **All dates** still work. The free maps
  retain their complete list. Story loads its own small client and styles
  only on its route. It needs no new service, storage or account.

### Editing and verification

`site/map/history.yml` holds the English headings and paragraphs under
`stories.en`. Each step points to an existing moment. The builder checks
strictly increasing dates and a direct, sourced graph link for each move.
Dates, places, names, link notes and source addresses come from the graph.
The first step cites its moment. Later steps combine the moment and incoming
link sources. A shared problem across centuries does not establish that one
author read another. The English build has no alternate link to an
untranslated Story. The other language retains its existing three trials.

With Node on PATH or set in `NODE`, run the four commands under **Offline
verification** above, then `python3 -B tests/test_time_story.py` and
`python3 -B tests/test_a11y_keyboard.py`. The story tests exercise both
switch states, missing links and dates, escaped text, source access without
scripts, keyboard navigation, focus, URL restoration and all 17 exits to
Lanes at two widths.

### Screenshot critique and revisions

I reviewed English screenshots at 375 × 812 and 1366 × 900 in memory.
The sandbox blocked creation of the sibling scratch directory. The captures
used Qt WebKit with local fonts, transpiled JavaScript, an offline header
and compatibility shims for newer CSS, DOM and browser APIs.

| Pass | Finding and response |
| --- | --- |
| Baseline | The phone repeated the title. The first marker covered part of BCE, and Next fell below the screen. The desktop controls moved as the paragraph changed length. |
| First revision | Giving dates their own space and putting the controls directly under the map fixed the collision and the moving controls. A highlight layer hid the active point. The longest title clipped in a narrow native selector. |
| Second revision | The tint now sits behind the ring, the phone chooser wraps, and the final button reads Replay. Both widths showed the controls and current stop. Layout checks covered all 17 steps in light and dark at 320, 375, 768, 980, 981, 1024 and 1366 px. |

For the remaining Chromium check, `python3 -B tests/test_time_story.py --browser`
uses existing Playwright, intercepts requests with local fixtures and writes
the first and last steps at both review widths to the sibling
`osos-scratch-time-story` directory. No screenshots are retained from this
review. Native touch and screen reader behavior still need review.

## First visit with 157 moments · TIME-POLISH

20 December 2026 · Codex (GPT-6) · AI draft, not reviewed by a person.

**Keep Lanes as the starting map.** It is easiest to see how far apart
two dates are there. Tree gives the strongest first impression of growth.
The impression becomes convincing when I can pick one name and see which
ideas came next. Story does the best job of explaining why the next step
mattered. Metro is most useful when I already know which subject to follow.

I started with the Uruk tablets, tried to follow an idea forward and then
looked for work at the right edge. These are observations from an offline
walk through the English interface. No visitors took part.

| View | At 375 px | At 1366 px | What changed |
| --- | --- | --- | --- |
| Lanes | Dots fell between rows, sometimes beside the next subject heading. I could miss the short dotted link or mistake it for a tick. | Six labels were easy to scan. In dark mode the faint displaced dots were hard to associate with their fields. It looked like six separate histories. | Keep nearby marks together on their guide. Spell out the opening link, “Ibn Sina challenged al-Biruni”, under the strip. Open a name to isolate its branch. |
| Tree | The fan made the direction obvious. At its root I could lose one of the two links from the tablets. | In both themes the curves flatten into long rows. Several tips ran past the last dated point, implying all fields ended together. | Give the two successors separate rows on selection. Stop the quieter subject curves at their last records and give those dots more weight. |
| Metro | In dark mode the station rings and arrowheads merged at the right. A thick coloured line carried more weight than the historical link. | Subject lines were easy to follow but a double ring alone gave me no way to choose the next idea. | Thin the guides and remove the end arrows. The selected branch shows dated connections, including those across subjects. |
| Story | The dates fit but grey dots crowded the numbered route. Swiping the chart did nothing. | The grey grid competed with the dashed path, particularly in dark mode. The paragraphs made this the calmest way to follow a question. | Leave the active segment clear, sample the other dots, soften the grid and allow a horizontal swipe. **Explore map** still opens the step on Lanes. |

### Following one idea

Choose **Mendeleev**. In the old card, Marie Curie and Dalton appeared
together before I could see the other choices. The first is a later
connection and the second an earlier one. Now **Follow this idea** offers
Gallium, Marie Curie and Moseley in date order. **Earlier connections**
leads to Dalton. The card separates same-year links and flags disputed
ones. The full sentences and sources remain below.

| Before | After |
| --- | --- |
| ![Mendeleev with mixed earlier and later links](shots/time-polish/lanes-375-light-branch-before.png) | ![Mendeleev with dated choices and arrows above the sheet](shots/time-polish/lanes-375-light-branch-after.png) |

The branch shows one documented step in either direction. Follow another
name to see its own neighbors. Try Copernicus → Kepler → Newton → Einstein.
A link may record a challenge, application or later confirmation. The
curves in the overview simply group subjects. They cannot establish who
read whose work.

The map keeps each year on the same horizontal scale and fits the current
group when needed. It gives each connected name its own row and runs lines
between labels. On phones the sheet leaves room for the branch when it fits,
otherwise the chosen name stays in view. Closing the sheet restores the field
guides and focus. This last change followed a second check that found lines
crossing unrelated names after closing. A saved window and a manual zoom
still take precedence. The card keeps links outside the window or subject.

### Finding the newest work

With **All subjects**, choose **Latest**. This used to select one sky record
amid the entire history. Now the range fits the newest record from each
subject. Here the six labels span 2021–2026. **Magnetic north** leads back
to Gilbert. **All time** restores the overview. **Today** still goes to
current work and open questions.

| Example | Before | After |
| --- | --- | --- |
| Metro, phone | [All time with one record selected](shots/time-polish/metro-375-dark-latest-before.png) | [Six dated tips](shots/time-polish/metro-375-dark-latest-after.png) |
| Tree, desktop | [Arrowheads on the last stations](shots/time-polish/tree-1366-dark-latest-before.png) | [Branches ending at different dates](shots/time-polish/tree-1366-dark-latest-after.png) |

The zoomed-out plots keep representative dots at actual dates. Zooming
reveals more. The lower strip still counts all moments and the dated list
keeps all 157 accounts and 111 links. A vertical swipe on the map or
strip leaves the page free to scroll. A horizontal drag moves the window.
The strip waits for a tap or deliberate drag before moving. Pinching uses
the midpoint and lifting one finger lets the other continue panning.

### First-screen comparisons

Each pair uses the same fixture and viewport, starting at All time or the
first Story step. The baseline is `88acebce`. The English fixtures include
Story and omit the global navigation. The screenshots use in-memory Qt
WebKit 602.1, system fonts, transpiled JavaScript and compatibility
substitutions for newer CSS, DOM and history APIs. These checks cover
layout and simulated input. Chromium, native phone gestures, screen readers
and a full staged build remain unverified.

| View | 375 × 812 light | 375 × 812 dark | 1366 × 900 light | 1366 × 900 dark |
| --- | --- | --- | --- | --- |
| Lanes | [Before](shots/time-polish/lanes-375-light-before.png) · [After](shots/time-polish/lanes-375-light-after.png) | [Before](shots/time-polish/lanes-375-dark-before.png) · [After](shots/time-polish/lanes-375-dark-after.png) | [Before](shots/time-polish/lanes-1366-light-before.png) · [After](shots/time-polish/lanes-1366-light-after.png) | [Before](shots/time-polish/lanes-1366-dark-before.png) · [After](shots/time-polish/lanes-1366-dark-after.png) |
| Tree | [Before](shots/time-polish/tree-375-light-before.png) · [After](shots/time-polish/tree-375-light-after.png) | [Before](shots/time-polish/tree-375-dark-before.png) · [After](shots/time-polish/tree-375-dark-after.png) | [Before](shots/time-polish/tree-1366-light-before.png) · [After](shots/time-polish/tree-1366-light-after.png) | [Before](shots/time-polish/tree-1366-dark-before.png) · [After](shots/time-polish/tree-1366-dark-after.png) |
| Metro | [Before](shots/time-polish/metro-375-light-before.png) · [After](shots/time-polish/metro-375-light-after.png) | [Before](shots/time-polish/metro-375-dark-before.png) · [After](shots/time-polish/metro-375-dark-after.png) | [Before](shots/time-polish/metro-1366-light-before.png) · [After](shots/time-polish/metro-1366-light-after.png) | [Before](shots/time-polish/metro-1366-dark-before.png) · [After](shots/time-polish/metro-1366-dark-after.png) |
| Story | [Before](shots/time-polish/story-375-light-before.png) · [After](shots/time-polish/story-375-light-after.png) | [Before](shots/time-polish/story-375-dark-before.png) · [After](shots/time-polish/story-375-dark-after.png) | [Before](shots/time-polish/story-1366-light-before.png) · [After](shots/time-polish/story-1366-light-after.png) | [Before](shots/time-polish/story-1366-dark-before.png) · [After](shots/time-polish/story-1366-dark-after.png) |

### Regression checks

Run the offline commands below with Node on PATH or set `NODE` to an
existing executable. The client tests cover branch links, dates, crowded
targets, a multi-step walk, scroll intent, cancellation, pinch handoff,
Story swipes and the 4,000-point stress fixture. The separate WebKit
layout pass opened and closed each English moment in each free map at
320, 375 and 1366 px. It checked the labels, sampled the connecting lines
and checked that all direct neighbors appeared on opening.

```sh
python3 -B tools/time_view.py --check
python3 -B tests/test_time_view.py
python3 -B tests/test_time_variants.py
python3 -B tests/test_time_story.py
python3 -B tests/test_time_data.py
python3 -B tests/test_sci_people.py
python3 -B tests/test_a11y_keyboard.py
python3 -B tests/test_dark_pass.py
python3 -B tests/test_perf_web.py
```

Regenerate the timeline HTML and assets together. All three maps now load
`time-explorer.js` before `timeview.js`. Story keeps its separate client.

## Decisions for the author

No new decision, expense or service. Lanes remains the default. Timeline
and Story are already live per the author. This pass leaves build and
release settings unchanged.
