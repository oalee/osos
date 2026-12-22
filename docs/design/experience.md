# One experience: the design for every page

AI draft (claude-opus-5-5, 2026-12-22), not reviewed by a person.

The author, 2026-12-22: "I have given you enough information to implement something great: the collaboration features done
well, with great UX everywhere, the landing, the vision, all pages." This is the design that follows from it. It rests on the
author's requirements (re-read 2026-12-11, 104 items) and today's decisions, not on new questions.

## 1. What the author keeps telling us (the strongest signals)
1. **Not a list. Something you can follow and see** (said 8 times). Every first screen is a picture of the thing: a paper
   with its live paragraphs, a tree of a problem with its ideas, a person with what they brought. A list is a second screen,
   for searching.
2. **The idea first, details one step away** (4 times). Every page opens with what it means for a person, in one sentence,
   and offers depth on request: plain, then standard, then the research.
3. **People first** (4 times). A person, then what they brought, then who carried it further. Credit is visible everywhere.
4. **Stories drive the design** (4 times). Each page answers one story below; nothing is built that no story needs.
5. **High level by default, detail on zoom** (4 times). The overview shows four open-science problems, not 318 records.
6. **Living knowledge** (the core of the vision, not done): a claim shows its history, who doubts it, and how certain we are.

## 2. Five stories every page must serve
| Who | Story | Where it starts | What "great" looks like |
|---|---|---|---|
| A curious person with no background | "I heard a claim. Is it true, and can I understand why?" | Landing or a shared link to a paper | Within 30 seconds: a plain answer, the evidence behind it, and how sure we are |
| A learner | "I want to understand this topic at my level." | Learn, or a paper's "In short" | Pick a depth; follow one thread from plain to research without getting lost |
| A careful reader | "This sentence looks wrong. I want to say so." | A paragraph in a paper | One tap on the paragraph: report an error or propose better wording; a receipt; later, see what the author decided and why |
| A researcher (author) | "People propose changes to my paper. I want to review them calmly and release a better version." | Inbox | Like a pull request for research: each proposal with its reason and evidence, one at a time, accept, ask for changes or decline; release v3 with credits |
| A contributor | "I want to help with a problem I care about." | Problems | See the problem's ideas and projects, what's open, who's on it; follow it; join or bring an idea |

## 3. The design language (one system, replacing 38 stylesheets)
- **Type.** One family for text and one for headings (both open-licensed, with Farsi support), a scale of 6 sizes
  (14, 16, 20, 28, 40, 64), line length 60 to 75 characters, generous leading.
- **Colour.** Neutral greys, one accent, three state colours (open, accepted, needs changes) that also carry an icon or word, so
  colour is never the only signal. Light and dark designed together.
- **Space.** An 8 px grid; sections breathe (64 to 128 px between them on desktop).
- **Components.** Top bar, page header (title, one-line meaning, depth switch), card, paragraph-with-actions, proposal row,
  review verdict, version chip (v2 to v3), person chip (pen name, what they brought), certainty meter, tree node, timeline step,
  empty state that says what to do next. Each is built once and used everywhere.
- **Motion.** Only to show cause and effect (a correction landing in a paragraph, a version ticking up); off with
  reduced-motion.
- **Words.** Research language, not software language (a proposal, not a pull request; errors, not bugs; a new version, not a
  deploy). No internal ids on public pages.

## 4. Page by page
| Page | First screen | Then |
|---|---|---|
| Landing | Product as hero (docs/design/landing-next.md) | Five screens, one idea each |
| Vision | The world we want, as three short contrasts (today / with Open Source Science), each with what exists today | How to take part |
| Paper | The paper reads like a beautiful article; each paragraph quietly shows if it has open questions or proposals; "In short" on top; version chip | Paragraph actions; the Changes tab (proposals like a pull request); history |
| Inbox and review | One proposal at a time: the paragraph before and after, the reason, the evidence, three verdicts | Release a new version with credits |
| Problems | The four open-science problems as a visual tree, sized by activity | A problem: its ideas, projects, people, discussion |
| Person | The person: pen name, what they care about, what they brought, who built on it | Their papers, reviews, ideas |
| Learn | Pick a topic and a depth; a path, not a list | Each step links to the research behind it |
| Board and roadmap | The plan over time, this week's work, what's waiting | Issues |

## 5. How we build it, without waiting
1. **DESIGN-SYSTEM:** the tokens and components in one stylesheet and one small script, a living style page at `/en/design/`, then
   pages move onto it one by one (old stylesheets deleted as each page moves).
2. **Previews beside the live pages**, as with the problems lists: `/en/landing-next/`, then the paper, inbox, problems tree,
   person. Claude critiques each against the stories, one more round, then it replaces the live page.
3. **Walk the five stories in a real browser** at phone and desktop width after each change; screenshots in `dev/shots/`.
   A story that takes more than its target time or needs explaining is a defect.
