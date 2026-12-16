# People of science: profiles, the data, the pages

By claude-fable-5-2 (AI), designer and writer, 2026-12-16. **AI draft, not reviewed by a person.** Written today: the data
(`site/people-of-science.yml`, 45 people, 118 contributions, en and fa: 21 in the first round, 13 in the second, 11 in the third, section 2) and the `person` links in
`site/learn/history-of-science.yml`. Not built: every page below (section 4).

The author (2026-12-16): "Make profiles and go." This starts idea I-053 (scientists of the past on the platform; ideas are
not owned, people first proposed or recorded them; a flow of history where you pick a year) and ticket H7 of
`docs/DESIGN-2026-12-16-SCIENCE-HISTORY.md`.

## 1. The decision: two kinds of people, two homes

| | Platform member | Person of science |
|---|---|---|
| Who | The maintainer, later reviewers and contributors | People of the past, and a few living pioneers of open science |
| Subject | `platform` | `world`: true and worth reading if OSOS did not exist |
| Written by | The person (and generated from Git, records, ledger) | Others, from sources; every fact has a source read that day |
| Data | `site/people/<id>.yml`, `tools/people.py`, `api/people.json` | `site/people-of-science.yml` (one file, a list) |
| Names | Pseudonym allowed; the privacy gate blocks real names | Real public names; that is the point |

They do not share a folder: `tools/people.py` reads every `.yml` in `site/people/` as a member and needs `display_name`, and
the privacy rules of that folder (no real names) are the opposite of what a historical profile needs. One file, not 21: the
"pick a year" list reads all people at once, and one file is easy to review and translate. Split it when it passes about 60 people.

`schema/record.schema.json` already has kind `person` and `subject`. Each entry is a record of kind `person`, `subject: world`
(set once at the top of the file). Ticket P1 gives them record ids (`world/person/<id>`) when they enter `records.json`.

## 2. The data shape

```yaml
- id: ibn-sina                      # slug; the address /en/people/ibn-sina/
  name: {en: "Ibn Sina (Avicenna)", fa: "ابن سینا"}
  also: ["Avicenna"]                # other names, for search
  year: 1025                        # where the person sits on the "pick a year" list (main work)
  born: {year: 980, about: true, place: {en, fa}, note: {en, fa}}   # about: "about", "possibly" or sources disagree
  died: {year: 1037, about: false, place: {en, fa} | null, note}    # died: null and living: true for the living
  places: [{en, fa}]
  added: {en, fa}                   # the one plain line: what they added
  contributions:                    # in order of year; read as "first proposed or recorded by", never "owned by"
    - year: 1025
      about: true                   # not dated by the source; the year only places it in the working life
      work: {en, fa}                # the idea or the work
      text: {en, fa}                # one or two plain sentences
      wiki: [medicine]              # topic pages in site/wiki/
      step: al-biruni               # a step of site/learn/history-of-science.yml, or null
      src: [sep-ibnsina]            # keys of the top-level `sources` map
      disputed: true                # optional: the sources disagree, and the text says how
  sources: [sep-ibnsina, mt-avicenna]
  not_known: [{en, fa}]             # what the sources read did not give; shown on the profile, never hidden
  living: false
  portrait: null                    # always null today
```

Also in the file: `words` (every label of the pages, en and fa, so the builder writes no words), `sources` (key, title,
`https` address), `not_added` (what was asked and left out, with the reason). In the history file a step has `person` (one
profile id, or null when the step is not one person: the Royal Society, the replication crisis) and the new optional
`people_also` (profiles named inside the step: Ibn Sina in al-Biruni, Grosseteste in Roger Bacon, Oldenburg in the Royal
Society, Einstein in Popper).

**Who is in (21).** The 17 names of the timeline; al-Khwarizmi and Einstein (named by the author); Paul Ginsparg (arXiv says
it "was founded by Paul Ginsparg in 1991") and Brian Nosek (co-founder of the Center for Open Science, 2013). Merton was
already in. **Not in:** a person for the Budapest declaration of 2002 (sixteen signers, no one credited: a moment, not a
profile).

**Second round, the same day (13 more, 34 in all).** Asked by the author's brief: widen the selection (no women, nobody from
China or India) and add Bernays. Added, each from pages fetched that day: Zhang Heng, Hypatia, Aryabhata, Brahmagupta, Shen Kuo
(MacTutor); Ada Lovelace (MacTutor, Computer History Museum); Marie Curie and Elinor Ostrom (Nobel Foundation); Maria
Montessori (her association); Walter Lippmann (his book, a Yale library guide); Hannah Arendt (Stanford Encyclopedia); Rosalind
Franklin (King's College London, Nobel Foundation); **Edward Bernays** (his book Propaganda, an American Historical Association
article). Bernays's line says plainly that his contribution is to propaganda and public relations, not to science or its method.
Left out and why: `not_added` in the data file (John Dewey is the next candidate; "first" claims the sources do not make).

**Third round, the same day (11 more, 45 in all).** Asked after the People page was made compact (P8): nobody from Africa
beyond Hypatia's Alexandria, Latin America, Japan or Korea, and nobody from China or India after 1100. Added, each from pages
fetched that day and read as raw text (curl, not a summarising tool): **Ibn Khaldun** (his Muqaddimah in Rosenthal's translation,
the Routledge Encyclopedia of Philosophy; both as copies on muslimphilosophy.com); **Sejong the Great** (Asia Society, a
University of Hawaiʻi library page, UNESCO's literacy prizes page); **Seki Takakazu** and **Srinivasa Ramanujan** (MacTutor);
**Carlos Chagas** (Fiocruz, Pesquisa FAPESP); **John Dewey** (three Stanford Encyclopedia entries); **C. V. Raman**,
**Bernardo Houssay**, **Tu Youyou** (Nobel Foundation); **Paulo Freire** (Internet Encyclopedia of Philosophy);
**Wangari Maathai** (Nobel Foundation, London School of Economics). Chosen for how people come to know things and share it:
Ibn Khaldun on why historians go wrong, Sejong's script for ordinary people, Dewey's reflective thinking and his answer to
Lippmann, Freire's "banking" teaching, Ramanujan and the demand for proof, Houssay dismissed for speaking for democracy.
Disputes shown: who made Hangul and when (1443 or 1444); how to read Ibn Khaldun; the doubts about Chagas's disease (1919 to
1923); Dewey against Lippmann; the three counts of Maathai's trees. Tu Youyou is the third living person: professional facts
only, no birth year, and her profile says its sources are the prize-giver's pages and her own account. Left out: Cheikh Anta
Diop (contested; needs scholarly sources on both sides, none read), and the reasons in `not_added`.

**Rules kept.** Nothing from memory. Disagreement is shown, not smoothed: Ibn Sina born 980 (MacTutor) or in the 970s
(Stanford); Newton 1642 old calendar, 1643 new; Roger Bacon 1214 or 1220; Grosseteste's experiments (MacTutor yes, Stanford
no); how much of Lovelace's notes was hers; Arendt's Eichmann book; Bernays as manipulator or as publicist. No "father of", no nationality labels the sources do not give. No portraits. For the two living people: only public
professional facts from their own institutions, no birth year.

## 3. What the reader sees

**`/en/people/` (and `/fa/people/`).** Two sections under one heading, never mixed:

1. **People of science** first (it is the larger and the reason most readers come). Its first view is the chronological
   list: a row of "pick a year" chips (350 BCE, 800, 900, 1000, 1200, 1600, 1700, 1800, 1900, 2000: computed from the data,
   only periods that have someone), then one row per **contribution** sorted by year: year, the work, the plain sentence,
   the person's name as the link. Choosing a chip scrolls to that period (an anchor link: works without JavaScript). Gaps of
   more than 200 years get the same "about N years" line as the history timeline.
2. **People on this platform**: the members from `api/people.json`, as today, each linking to the existing profile
   (`/explore/#/people`). One short line says these are the people who work here.

**`/en/people/<id>/`.** Name (and other names); born, died with "about" and the note when uncertain; places; the one line;
contributions in order, each with year, work, sentence, topic links, "on the timeline" link to the step
(`/en/what-is-science/#h-<step>`), and its sources; "Not known from the sources read"; all sources; the lines "Written by
others from the sources below" and "AI draft"; "No picture" is said once, small. Previous and next person by year at the foot.

**375.** One column; the chips wrap to two or three lines (no sideways scroll), 44px targets; on a contribution row the year
sits above the text. **1366.** The 720px text column; year in a narrow column at the inline start, as on the history page.
**Farsi.** RTL with logical properties; Persian digits; "پیش از میلاد" for BCE; Latin titles in `bdi`; the AI-draft mark.

## 4. Tickets for a builder

Sizes: **S** up to half a day, **M** one to two days. Order: P1 first (it unblocks the build), then P2 to P6.

| # | Size | What | Done when |
|---|---|---|---|
| P1 | S | **The check, first.** `tools/history_timeline.py` (line 96) looks for `site/people/<id>.yml`; make it look up the id in `site/people-of-science.yml`, also for `people_also`. `learn_pages.py --check` validates the new file: unique ids; `name`, `added`, every `work` and `text` in en and fa; integer years; every `src` key in `sources` and in the person's `sources`; `https` addresses; `wiki` pages exist; `step` exists; `portrait` null; `living: true` has no birth year. `tools/privacy_scan.py` allows this file by path (public names of public figures) and nothing else new | `learn_pages.py --check` gives 0 faults (today: 14, all "has no file in site/people/"); a missing `fa` or an unknown source key stops the build with the person id |
| P2 | M | `/en/people/` and `/fa/people/`: server-rendered, two sections (section 3), words from `words` in the data file, members from `api/people.json`. The People door of the top bar keeps its address until the author says otherwise; the Explorer People screen gets one link "People of science" | With JavaScript off: every contribution in year order, chips jump, members listed apart; a second build gives the same HTML |
| P3 | M | `/en/people/<id>/` and `/fa/...`: one page per person (section 3). `api/people-of-science.json` written from the file for the Explorer and search | 21 pages per language; every source link is an `https` link; "about" and notes show for the uncertain dates |
| P4 | S | Timeline card to profile: on `/en/what-is-science/` the name on a card links to `person`; inside "More", `people_also` are listed as links; the "no profile yet" note shows only when both are empty | 14 cards link to a profile; the al-Biruni card links Ibn Sina; no dead link |
| P5 | S | Wiki topic and person, both ways: a profile lists its topics (from `contributions[].wiki`); each wiki topic page gets a short "People" line listing the people whose contributions name it (computed, not typed), linking to the profile | `/en/wiki-physics/` lists Ibn al-Haytham, Galileo, Newton, Einstein and others; removing a `wiki` entry removes the line on the next build |
| P6 | S | Tests and shots: `tests/pw_people.py` at 375 and 1366, en and fa, light and dark: direction, no sideways scroll, 44px targets, contrast 4.5 to 1, no English sentence inside a Farsi profile, all internal links answer 200. **The shots go to the author before the first publish** (a new main page is shown first) | Test passes; preview seen by the author |
| P7 | S | **A person**: a reader of Farsi checks the 21 names, lines and contributions; a historian of science reviews the selection and the "about" years; someone with library access checks the `not_known` items | `fa_checked` and `reviewed` set with the checker's name |

## 5. Not done, not checked, and where I push back

- **The build check fails until P1** (14 faults): the old check wants member files; the profiles are not members.
- **Years marked `about: true` are placements, not facts** (al-Khwarizmi's books, al-Razi's, Ibn al-Haytham's, al-Biruni's,
  Ibn Sina's, and in the second round Hypatia's, Shen Kuo's book, Arendt's essay and others). The pages must show "about".
  82 of 118 contributions have a firm year.
- **Thin sourcing.** al-Khwarizmi and al-Biruni rest on MacTutor alone; Kuhn, Popper and al-Razi on one Stanford entry each.
  Britannica, Columbia and the Institute for Advanced Study refused the automated fetch. Merton's medal year and his places
  were not on the pages read.
- **Grosseteste's birth year, settled from the sources:** his own Stanford entry ("possibly around 1168"), the Stanford entry
  on Roger Bacon ("c. 1168") and MacTutor (1168) agree; the Stanford entry on scientific method gives 1175, which is where the
  step had it from. The Roger Bacon step now says "about 1168 to 1253" and names the 1175 reading; the profile note says the same.
- **The selection is wider, not wide:** after the third round nine women; two people from Africa, three from Latin America, one
  each from Korea and Japan, one from modern China, two from modern India. Five of the eleven new people are Nobel laureates:
  the list follows what the Nobel Foundation and English-language reference sites cover. Adding famous names quickly is easy
  and is exactly the myth-making to avoid; each needs its sources read.
- **Second-round sourcing is thinner than the first:** five profiles rest on MacTutor alone, Arendt on one Stanford entry,
  Montessori on her own association, Curie and Ostrom on the Nobel Foundation's pages, Franklin on her college. Two quotations
  in the Bernays profile come from an article read through a summarising fetch tool, not as raw text: a person should check
  them against the page. `tests/pw_people.py` now expects 45 profiles and 118 rows; after the third round it was not run (it needs a preview).
- **Third-round sourcing:** Seki, Ramanujan and Freire rest on one page each; Raman and Houssay on Nobel Foundation pages written
  in their lifetimes; Sejong on two pages that are not works of history and that disagree; Ibn Khaldun's texts were read as
  copies on a teacher's site, not the publishers'. UNESCO's register page, the Green Belt Movement and Korean heritage sites did
  not answer the fetch. Each profile says this under "Not known".
- **Living people** are a different risk from dead ones. Three are in (Tu Youyou since the third round), with only what their institutions or the prize-giving body publish. I would
  not add more living people without a rule the author agrees to (suggestion: only founders of open infrastructure, only
  institution pages, and the person may ask for removal).
- **Farsi** names and sentences are AI drafts. Titles of Arabic works are given in their usual Arabic form.
