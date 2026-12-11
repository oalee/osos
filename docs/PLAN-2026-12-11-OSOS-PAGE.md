# The OSOS page: what opening "OSOS, the platform" says (design)

By claude-fable-5-2 (AI), product lead. Not reviewed by a person. Asked by the author: opening OSOS "should say vision, ideas, why, motivation, method, and show the ideas in a good UX way". Page: `/en/projects/osos/`. Research behind the structure: `site/projects/osos/research/explaining-open-science.md` (every source read on 2026-12-11).

## What the research says, and what the page does with it
1. More facts alone do not win people over (the "deficit model"; Simis et al. 2016). → The page starts from the reader's own question ("how do you know?") and ends with ways to take part, not with a lecture.
2. A story is understood and remembered better than a list of facts (Dahlstrom 2014). → One line of thought in a fixed order: vision, problem, motive, what is asked, how, ideas, where it stands, your turn.
3. Jargon lowers understanding and interest even when each term is defined (Bullock et al. 2019; Shulman et al. 2020). → The plain page has no terms at all. Terms, school names and sources sit behind one switch, not inline.
4. Short segments, words next to their picture (Mayer and Moreno 2003); help for beginners gets in the way of experts (Kalyuga et al. 2003). → Eight short sections, one small picture each; a separate expert layer.
5. Openness raises trust only when people can see it (Rosman et al. 2022; Song et al. 2022); saying what is uncertain costs little trust (van der Bles et al. 2020). → Every method step links to the live evidence; "where it stands" gives the real counts and says nobody outside has used it.
6. UNESCO, the Center for Open Science and Wikipedia all open with one plain sentence, then the reason, then a small fixed set of parts (COS: a five-step picture). → Same: one sentence, then five asks as one picture.

## Order of the page (a project that has a `story.yml`)
Title, one-sentence summary, status. The 30-second idea with its video. A quiet switch: "Show the terms and sources". Then:
1. **Vision**: one statement, large; the author's own words under it.
2. **Why**: closed science next to open science as two rows of the same six steps; in the first only the result is lit.
3. **Motivation**: access is not understanding; the author's words.
4. **What open science asks, and what OSOS does**: five rows, ask → here, each with a state chip (works / partly / planned) and links to the live feature. Expert layer: the school names and Fecher and Friesike (2014).
5. **Method**: open source plus open science as six joined steps, each linked to its evidence: kept in Git, every change and decision visible, two levels, AI marked with model and prompt, checked by a person.
6. **The ideas behind it**: a small tree, the vision → areas → lead ideas; each idea opens in the Explorer (`#/idea/<id>`), the root link opens `#/ideas`. Read from `api/ideas.json`; nothing copied.
7. **Where it stands**: one bar per goal, counted from `docs/FEATURES.md` (built, partial, planned, idea), and three honest lines.
8. **Take part**: three ways by who you are (read, check, build), each one link. Then the paper and the technical record (the existing depth steps), connected projects, the message box.

The "In 1 minute" and "In 5 minutes" steps are not drawn on a page that has a story: they would print the five asks twice.

## How it is built
- Content is data in the project's package: `site/projects/<slug>/story.yml` (sections with a `kind`: statement, contrast, text, pairs, flow, ideas, standing, ways). Any project may have one; none is named in code.
- `tools/project_story.py` renders the kinds; `tools/project_pages.py` calls it when the file exists. Styles in `shell/project.css`, the switch in `shell/project.js` (works without JavaScript through a checkbox).
- The landing gets one link to this page at the end of its five rows.

## What is weak, said now
- The five asks exist twice: in the landing's HTML and in this file. One source for both is a later change to the landing.
- The idea tree is a small picture of a list; the real connected view is the Explorer's.
- `story.yml` cannot be edited in the editor (Markdown only), and has no Farsi.
- Everything is an AI draft; the quotes are the author's logged words with spelling tidied.
