# Landing V3: critique, research, three preview variants, recommendation

2026-12-12. AI draft (claude-fable-5-2), not reviewed by a person. Nothing here is the home page yet: the author chooses.

The author's words that this answers:

- on the five-block landing: "its terrible. prev version of landing page was even better lol"
- on the "Open science asks → Here" rows: "like list is not good UX for what open sciecne wnats"
- "also add visuals? like one is transarency, one is collaborative, one is education, etc"

## 1. Critique

Screenshots: `dev/shots/2026-12-12/landing-v3/prev-*.png` (the previous page, now the home page again) and
`dev/shots/2026-12-12/build-c/c4-landing-*.png`, `fix-1/landing-fa-*.png` (the rejected five blocks).

### The previous page (restored)

What works:

- The opening. The name, then four plain sentences: what science is, what is missing, what open science means, what OSOS is.
  A person with 30 seconds gets the idea. The video sits beside it.
- "Open science asks → Here" is the right content: the idea first, then what is done about it, with a link to the place.

What does not:

- After the opening, the page is lists all the way down: five rows, then five "Read:" links, then cases, the paper, six
  "technical record" rows. On a phone it is about five screens of boxes with text. No picture after the video.
- The five rows are a table. A table asks to be read line by line; it does not show what a school means.
- The why, the vision and the method are one small text link under the table. The author's ideas and "add yours" are not on
  the page at all (only "+ Add" in the header).
- Farsi: the same five boxes, and no way onward except one study and an English link.

By persona: mom (Farsi, phone) gets the opening and the video, then a wall of boxes. The contributor finds no door to the
ideas or to adding one. The supervisor finds the citation and the paper, but far down, after lists meant for other readers.

### The rejected five blocks

The coordinator's diagnosis holds, checked against the page:

- The first words were an abstract sentence ("Anyone, whatever their background, can find knowledge…") in a large heading.
  The concrete opening was gone, and the name moved to small grey text. This is the main loss.
- "Why this is needed" was three bullets: a list, and it repeated the opening it had replaced.
- Eight area tiles with two truncated idea titles each: a list drawn as a diagram. The lines to the centre carried no meaning.
  The tiles named project ideas, so the page advertised the project instead of explaining open science.
- Four "For researchers:" links plus a six-link "Also:" row: small links everywhere, no clear next step.
- The asks/here pairs were third on the page and cut down to fragments in five narrow cards.

One thing was better: three doors by what the visitor wants ("Just looking", "I have an idea or a doubt", "I research…").
That is kept in the variants.

It passed the checks (height per block, no counts) because the checks measured size, not whether a visitor understands
more after ten seconds. The variants below were judged by looking at them, not by those checks.

## 2. Research

Fetched and read on 2026-12-12. What each one says, and what is taken from it.

- Bret Victor, Explorable Explanations: https://worrydream.com/ExplorableExplanations/
  An explorable example "makes the abstract concrete"; a reactive document lets the reader "play with the author's
  assumptions". Taken: the five schools become one concrete study the reader can change (variant B: the same study,
  closed or open) or look into part by part (variant A).
- Hohman et al., Communicating with Interactive Articles (Distill): https://distill.pub/2020/communicating-with-interactive-articles/
  It reports the rule of thumb that "only a fraction of readers interact with non-static content", says "not everything
  needs to be interactive", recommends details on demand ("overview first, zoom and filter, then details-on-demand"), and
  names accessibility and phones as open problems. Taken: every variant is complete without a single tap (the default
  state already shows a whole school with its drawing and text); interaction only adds. Without scripts all panels show.
- Nielsen Norman Group, Progressive Disclosure: https://www.nngroup.com/articles/progressive-disclosure/
  Two things to get right: split what is needed first from what is rare, and make the way deeper obvious and well
  labelled. Taken: plain words first; the names of the schools and the longer sentences sit behind one "More detail"
  switch; the paper and the method are one quiet line.
- W3C WAI-ARIA Authoring Practices, Tabs: https://www.w3.org/WAI/ARIA/apg/patterns/tabs/
  Roles, arrow keys, Home and End, automatic activation when panels show at once. The pattern says nothing about
  right-to-left. Taken: the picture (A) and the parts of the video (C) follow this pattern; in Farsi the arrow keys are
  turned so that "forward" follows the reading direction (our decision, tested).
- Our World in Data: https://ourworldindata.org/
  One mission sentence, then real charts, each with a question and "Explore the data". Taken: the opening sentence is
  followed by the thing itself, not by a description of it.
- g0v: https://g0v.tw/intl/en/
  One sentence on what it is, a "What is g0v?" section, then how to join (events, a newcomers' guide). Taken: the page
  ends with what to do next, by what the visitor wants.
- Code for America: https://codeforamerica.org/
  Leads with one current piece of work and a picture of it, mission lower. Not taken: the author has ruled that the
  landing explains the ideas and does not lead with a project.
- Polis (https://pol.is/home) returned no readable page to the fetch, so nothing is claimed about it. Wikipedia, Khan
  Academy and mozilla.org were not fetched.

## 3. What all three variants share

- The opening of the previous page, word for word: the name, the four sentences, the video.
- One quiet link under it to the why, the motivation and the method (the page of the OSOS project).
- Six drawings in one style, hand-made for this page (`tools/landing_art.py`, SVG, no outside source). They repeat the
  scenes of the layman video (the building, the gate, the homes that send counts, the shared road, the scales), so the
  page and the video show the same pictures. Each explains one thing and exists in two states, open and closed. They
  follow light and dark, carry a text alternative, and the three with a direction are mirrored in Farsi (the tick is not).
- The five schools in the order of the video, plus transparency as the word that ties them (as the video says).
- "Watch this part": each school opens the video at its own scene. The times are read from the captions.
- "More detail": the name of each school after Fecher and Friesike. The citation is always shown, small.
- "Where next": three doors (one real study; the ideas and who has them; add your idea or doubt), then one quiet line:
  the paper, the method, the source of the page in Git.
- No list of documents, no technical record rows, no counts, no ids. The phone page is about a third shorter than the
  previous one (A and C).

One point for the author. The author's five words are transparency, collaboration, education/access, infrastructure,
measurement. The source the page cites has five schools: access (democratic), citizens taking part (public),
collaboration (pragmatic), infrastructure, measurement. Transparency is not one of its schools. The variants keep the
five of the source and show transparency as the sixth drawing that ties them, as the video does. If the author wants
exactly their five words, "Take part" would merge into "Read it" or "Work together"; that is a change of content, so it
was not done silently.

## 4. The three directions

Preview paths (English and Farsi): `/en/landing-a/`, `/en/landing-b/`, `/en/landing-c/`, `/fa/landing-a/` and so on.
The home page `/en/` and `/fa/` is unchanged.

### A. The picture

The study with a glass wall in the middle, the five schools around it, each a drawing with two words. Choosing one shows
its large drawing, what open science asks, what is done here, where to see it, and its part of the video.

- Why: it answers "not a list" most directly. The whole of open science is one picture that fits a phone screen, and it
  shows that the five belong to one thing. It opens on transparency, so the page says something before any tap.
- Weak point: the small drawings in the ring are about 90 px wide on a phone; they work as signs, the large one explains.
- Non-visual form: a tab list with six tabs and panels; arrow keys, Home, End; without scripts all six panels show.

### B. The same study, done two ways

A Closed / Open switch. Closed: the wall is covered, the gate asks for money, each team repeats the same mistake, each
house has its own dead-end road, one number is weighed. Open: every drawing and every line changes to what open science
asks and what OSOS does.

- Why: it is the one variant that shows the why. The reader changes one thing and sees the consequence five times; this
  is the explorable in the strict sense.
- Weak point, said plainly: on a phone the five steps stand under each other, each a drawing with a text beside it. It is
  the longest of the three and still reads partly as a list. On a wide screen the five stand in a row and it works well.
  The video is lower on the phone.
- Non-visual form: two radio buttons in a named group; the texts and the drawings' descriptions of the unchosen state
  are removed, not only hidden from sight. It works without scripts.

### C. The video, part by part

The video large, with a strip of seven drawn parts under it (the problem, the five, transparency) and the chosen part's
text beside it. Choosing a part moves the video there; while the video plays, the part on screen is the chosen one.

- Why: the author prefers great videos, and this makes the video the page. A viewer can stop at any part and read what
  OSOS does about it.
- Weak point: it rests on a video that is still an AI draft nobody has heard. If the video is weak, the page is weak. On a
  phone the strip scrolls sideways, so only three and a half parts show at once.
- Non-visual form: the same tab pattern as A; the captions stay on.

## 5. Recommendation

A, with the Farsi page built from the same file.

- It keeps what the author liked (the opening and the video on the first screen) and replaces the list with one picture.
- It is the shortest and the most even across phone, wide screen and Farsi.
- It does not depend on the video being good, but uses it ("Watch this part").

Second step, only if the author wants it: B's Closed / Open switch can be added to A's large drawing later (the closed
drawings already exist). C is worth returning to when a person has watched and approved the video.

## 6. What was checked, and what was not

- Looked at every variant at 375 and 1366, light and dark, English; A also in Farsi in all four; B and C in Farsi, light.
  Shots and two contact sheets: `dev/shots/2026-12-12/landing-v3/` (`sheet-375.png`, `sheet-1366.png`).
- No sideways scrolling at either width. In A (English and Farsi) every link and button of the page body is at least 40 px high, the small print (citation, "built by") aside.
- Keyboard: arrow keys, Home, End on the picture in English and Farsi; the switch of B by arrow key; "More detail".
- Not checked: playing the video. The test browser cannot play this video format, so "Watch this part" and the following
  of parts in C were not seen running. Not checked with a screen reader. The Farsi is an AI translation, not read by a
  native speaker. No real visitor has seen any of this.
- The preview pages are marked "noindex" and say "Design preview, not the home page" in the foot. They are built by the
  landing's build hook, so a publish would put them on the live site at their own paths. Remove the two losing variants
  (or the call at the end of `tools/landing.py`) before the next publish.

## 7. Files

- `site/landing.yml` (block `v3`): every word of the variants, English and Farsi
- `tools/landing_art.py`: the drawings
- `tools/landing_v3.py`: the three pages; called at the end of `tools/landing.py`
- `shell/landing-v3.css`, `shell/landing-v3.js`
