# Page audit, 24 December 2026

Claude Opus 5.5 read the live site on a phone (390 px), page by page, after the author said many pages don't make sense.
A browser crawl of 400 pages backed it up. Every page loaded (no 404s), and none scrolled sideways. The problems are in the
meaning and the layout. AI draft, not reviewed by a person.

## Everywhere
- **G1 Bottom bar overflows.** Eight items do not fit at phone width: "People" is cut to "Peo" and Contribute overlaps it.
  Every page.
- **G2 The top bar changes from page to page.** The Farsi switch is missing on Papers, project pages and the roadmap.
- **G3 Three different looks.** Papers uses the old serif style, the lists use the new system, and project pages use a
  third style.
- **G4 Mixed names.** "OSOS" appears in running text on 67 pages, for example "Started OSOS" and "What OSOS is for". The
  public name is Open Source Science. OSOS should appear only where the technical name is explained.
- **G5 Failed background requests** on the paper and contribute pages: first contributions (500), error fixes (503),
  `/say` (404) and the osos paper's versions file (404). These are being fixed separately.
- **G6 Farsi pages with English.** 26 Farsi pages carry untranslated titles.

## Lists: Problems, Ideas, Projects
- **L1 Three pages look the same.** Problems, Ideas and Projects all open with the same four "Why science is not open yet"
  cards, and Ideas and Projects are then organised by problem. The Projects page never shows projects as projects (name,
  question, state, people, what it needs). A visitor who taps Projects sees a list of problem titles.
- **L2 Layout glitches.** The heading runs into its link ("ProblemsSearch and all filters"), and so does "The platform
  (0)Open them in the platform project".
- **L3 Empty groups are shown,** for example "Education (0) No problems yet" and "The platform (0)".
- **L4 Jargon.** "Each card counts items with a public link to that problem or to a narrower problem…", "3 facts · 6
  positions · nobody has answered yet".

## Detail pages
- **D1 The project page contradicts the list.** It says "Problems: No problem linked", while the Projects list shows the
  same project under a problem.
- **D2 The project page is mostly about what is missing.** "No public credits yet", "Not written yet: 30-second
  explanation…", "Not yet: costs", "Writing to the author opens soon".
- **D3 The idea page repeats itself.** The overview repeats the summary word for word, then shows an old internal phrase
  ("problem research behind paywalls"). "People (0)" appears although someone brought the idea.
- **D4 The problem page is 6,000 px long.** Five numbered sections are mostly empty ("No facts listed yet", "No positions
  are written…"), and long lists of AI-proposed ideas sit in the middle.
- **D5 Learn repeats the whole problems list** at the bottom; that list belongs on Problems (PAGE-MAP). The page stacks
  courses, a reading guide, subjects, levels, videos and problems.
- **D6 People.** One active member sits among 56 historical scientists with no explanation. About calls the page "Who is
  here: the people on the platform".
- **D7 Home** is still the old landing (LANDING-LIVE is replacing it).
- **D8 Search** shows an empty page until its script runs.

## Fix tasks
- UX-NAV: G1, G2, G3 (bar and shared look)
- UX-LISTS: L1 to L4, D5, D6
- UX-DETAIL: D1 to D4, D8
- UX-WORDS: G4, G6
- G5: handled directly on the live editor

## The menu (decided after the author's note: "projects: why is science not open yet? that is problems")
The root cause is the menu. Seven sections overlap: Research, Papers and Projects; Ideas and Problems. New menu, five
sections plus Contribute:
- **Learn**: courses, articles, videos.
- **Problems**: what needs solving. Each problem shows the ideas proposed for it, so the separate Ideas section goes
  away (/en/ideas/ redirects to Problems, and its search stays available as a filter there).
- **Research**: work being done. Projects, each with its papers; Papers becomes a tab of Research (/en/papers/ stays as
  an address and is shown as the Papers tab).
- **People**: people active here first, people of science (history) after.
- **About**: how it works, roadmap, decisions, costs.
- **Contribute**: one button.
Each page answers one question: Learn "how do I understand this?", Problems "what needs solving?", Research "who is
working on what?", People "who is here?", About "how does this place work?".
