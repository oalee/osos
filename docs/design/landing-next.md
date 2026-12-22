# Landing, next: one idea per screen, the product as the hero

AI draft (claude-opus-5-5, 2026-12-22), not reviewed by a person.

## The ask
The author, 2026-12-22: for the landing page and UX, think really high level, great work, like Apple's website and other big
websites.

## What we take from the best product sites, and why it works
| Principle | Why it works (psychology) | What it means here |
|---|---|---|
| **The product is the hero** (Apple shows the phone, not people smiling) | Seeing beats being told. Concrete pictures are remembered and believed | Show a real paragraph of the open paper being questioned, corrected and released as a new version. Built in HTML and CSS from real text, never a stock picture |
| **One idea per screen** | Working memory holds about four things. A screen with one message is understood in seconds | Five screens, each one sentence of headline, one line under it, one visual |
| **Huge type, few words** | Easy-to-read text feels true and trustworthy (processing fluency) | Headlines of 48 to 96 px, at most 8 words; body copy at most 25 words a screen |
| **Motion that explains** | Movement draws the eye. Movement that shows cause and effect teaches | Scroll-driven steps: a sentence is highlighted, a source opens, a correction slides in, the version number ticks from v2 to v3. Respects reduced-motion; works without scripts as still frames |
| **Generous space, one accent colour** | Calm signals quality and confidence; clutter signals cheapness | Wide margins, a single accent, dark and light themes both designed, not inverted |
| **One clear action** | Too many choices delay any choice (choice overload) | One primary button repeated at the end: "Try checking a claim". Secondary: "Start learning" |
| **Honesty in small print** | Overclaiming breaks trust the first time it's noticed | One quiet line: what works today, what is coming |

What we do not copy: product photography, autoplay video with sound, marketing superlatives, scroll-jacking that fights the user.

## The story, five screens
1. **Hero.** Headline: "Science you can check." Line: "Read the evidence behind a claim, find a mistake, and help fix it,
   in the open." Visual: a paper's paragraph, large, with one sentence softly highlighted. Button: Try checking a claim.
2. **The problem.** "Most science is a finished PDF." Line: when it's wrong, few people find out and it rarely gets fixed.
   Visual: a closed PDF icon fading to grey, a "Final" stamp.
3. **What changes.** "Here, papers are living." Line: anyone can question a sentence, propose a correction, and the author
   decides; every version is kept. Visual: the scroll-driven correction (highlight, source, suggested wording, author accepts,
   v2 to v3). This is the centre of the page.
4. **For everyone.** "Learn at your level." Line: start with a plain explanation, go as deep as you like, in your language.
   Visual: the same idea shown at three depths side by side (Easy, Standard, Research), real text from Learn.
5. **Together, over time.** "Ideas outlive the people who bring them." Line: who brought it, who doubted it, who carried it on,
   kept forever. Visual: a thin timeline of one real idea (Wegener's continental drift: 1912 lecture, doubt, 1960s evidence).
   Close: the button again, plus "See what we're working on" (the board) and one honest line about what works today.

The technical name (Open Source Open Science, papers in Git) is one link in the footer to How it works, not a block.

## Build rules
- A preview at `/en/landing-next/` (noindex, unlinked), beside the live page, separate files: `site/landing-next.yml`,
  `tools/landing_next.py`, `shell/landing-next.css` (+ a small `shell/landing-next.js` for scroll steps). No change to the live
  landing until the author compares.
- Brand "Open Science" (see BRAND-OPEN-SCIENCE). Real text only: the correction demo uses the open paper's actual paragraph and
  source, labelled as a demonstration.
- Performance: no framework; page weight under 300 KB before fonts; Largest Contentful Paint under 1.5 s on a mid phone.
- Accessibility: contrast AA in both themes, every step readable without motion and without scripts, keyboard order follows the
  story, headings in order.
- Screenshots at 375, 768, 1366 and 1920, light and dark, plus a short screen recording (WebM, no sound) of the scroll steps.

## How we decide
Codex builds; Claude critiques against this table; one more round; then the author compares the preview with the live page.
Then the five-second test with a newcomer: "What is this, and what could you do here?"
