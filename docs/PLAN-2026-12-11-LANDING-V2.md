# Plan 2026-12-11 (night): landing v2, one opening, in English and Farsi

By claude-fable-5-2 (AI), UX owner. Not reviewed by a person. Fixes three findings at once: "explain the idea first" (re-evaluation, said four times), the Farsi reader landing on the old `/fa/` site (critique B, UX 2), and half of the first phone screen being site chrome (critique B, UX 3; UX pass 1.5).

## 1. The layman's flow (stories U-001, U-016; the same flow in both languages)

Who: a reader with no background, on her phone (375×667), in English or in Farsi. She was sent a link.

1. **First screen.** One thin bar (the name, All parts, search as an icon, the other language by its own name, light or dark). Under it, in this order: the name of the site; four plain sentences that are the idea; the video; one button.
2. **The idea, the only opening.** "Science is how we find out what is true. Most of the time we only get the result, not the work behind it. Open science means the work is open too: everyone can see it, check it and add to it. OSOS is a place to do science this way." No case, no project names, no numbers, no codes.
3. **The one action.** She taps play. The video says the same idea with pictures. If the video of her language is not ready, she sees one line that says so ("the Farsi video is not ready yet"), never an empty player, and the one action is the button below.
4. **What comes next.** One button under the video: "Go deeper: what open science asks for · 1 minute". It scrolls to five short rows: what open science asks, and what OSOS does about it. Each row is two sentences.
5. **After the five rows.** One button, "The five, one at a time · 5 minutes", and one quiet link, "Why OSOS exists". In Farsi, where the deeper parts are not translated, the page ends with one quiet link to the one study told in Farsi and one to the English page, marked as English.
6. **A Farsi reader who lands on the English page** sees the word «فارسی» in the bar on the first screen, in her script. One tap brings her to the same page in Farsi. On the Farsi page the same place says "English".
7. **Honesty.** The Farsi page says under the idea, in Farsi, that an AI translated it and no native speaker has checked it. The English page says the video is a draft that no person has heard.

After the first screen she can say: "This is a place where the work of science is open, not only the result." Next she taps: play.

## 2. What changes

| Where | Before | After |
|---|---|---|
| The opening | "Someone tells you: this is true…" (the fourth opening in three days), with a heading "The idea · 30 seconds" above it | The four sentences above, directly under the name. The same sentences in Farsi. |
| The video | The 30-second video about OSOS | The first video of a list per language that is allowed on the site (`site/landing.yml`, checked against `video/publish.txt`). English: the layman pilot when it is published, until then the 30-second one. Farsi: the layman pilot when it is published, until then the "not ready yet" line. |
| `/fa/` | The old reader home: a second menu row, 100 links, no video | The mirror of `/en/`: right to left, Persian digits, plain Farsi, marked as an unchecked AI translation. The old page moves to `/fa/about-osos/` and is not linked from the landing. |
| Phone bar | 97 px: a row of buttons and an always-open search box | 52 px: one row. Search is an icon that opens the box. Buttons are 44 px high. |
| Language | No switch on the landing | The other language by its own name, in the bar, on every page that has a mirror. |
| Lower page (English) | A second video player for the case, the list "All of OSOS" (ten parts, the same list as "All parts" in the bar), two small plots with counts | One row that leads to the case. The list and the plots are gone from the landing; "All parts" in the bar stays. The five rows no longer print the school names (they are in the source line) or the word Git. |
| Page bar of reader pages | "Changes (N) ▾" with dates and "Compare with current" | One quiet link "Source in Git" (the author, 2026-12-11: two versions, plain and expert, not a list of changes). |

## 3. Files

`shell/index.html` (English), `shell/index.fa.html` (Farsi), `shell/landing.css`, `site/landing.yml` (which video, the labels), `tools/landing.py` run by `tools/build_hooks/zzzzzzz-landing.sh`, `shell/topbar.js` and `shell/topbar.css` (the bar), `shell/ladder.css` (where "Go deeper" lands under the thinner bar), `reader/src/components/Article.astro` (the page bar, takes effect at the next full build; until then the bar hides the menu).

## 4. Not done here

The Farsi text is an AI translation; U-016 stays "partial" until a native speaker has read it. "All parts" on the Farsi page has Farsi labels but opens English pages. The Farsi case page it links to is the existing one. The plain/expert switch is not moved: the landing has one version only.
