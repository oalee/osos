# Science through time, second interaction design

19 December 2026 · Codex (GPT-6) · AI draft, not reviewed by a person.

The author wants an easy way to move through history and choose a field. In the
[first prototype](science-through-time.md), the empty card and today's links
leave only about half the desktop width for history. A reader also has to
interpret marks, lines and groups before choosing the first moment.

## Directions and iterations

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

## Interaction

- Drag horizontally or use the arrow buttons. Wheel zoom holds the date under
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
- One dot means one moment. Status is written on the card. Only the selected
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

## Verification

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

## Decisions for the author

The existing build switch `OSOS_TIME_VIEW` stays off. Decide whether to
enable the prototype after Fable's interaction review, browser checks, source
review and Persian language review. No new service or paid dependency is needed.
