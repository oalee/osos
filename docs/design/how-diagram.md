# A question that leads to the next one

> Historical design. [How the parts of OSOS connect](how-system.md) supersedes this example on the English pages.
> The existing Farsi pages keep the example during the translation pause.

18 December 2026 · Codex (GPT-6) · AI draft, not reviewed by a person.

A new reader should be able to point to who found a problem, who decided, what changed and where to check it. The previous map repeated navigation and left the return arrow unexplained. The Wegener story immediately above already describes the life of an idea.

## Two directions

The screenshots live beside the checkout in the coordination folder under `howdiagram-shots/`. Compare `before/`, `a-loop/` and `b-log/` at the same width. These first two alternatives are visual prototypes with placeholder links.

- **A, a loop.** Across the top a question becomes a draft and someone challenges it. The answer comes back along the bottom, ending directly below the person who asked. At 1280 px the two rows keep cause and effect close. At 390 px the centred column leaves big gaps between symbols and answers. The Persian capture spans 1,496 px.
- **B, a change log.** Read down the people and across to each edit. It is easier to skim on the phone (1,138 px in Persian). On desktop the two ends are far apart and the next question feels like an appendix.
- **Choice.** Use A for wide layouts. Let its path unfold into B on small screens. Keep one ordered list so keyboard focus, spoken text and the printed sequence follow the same people.

I looked at how [GitHub diagrams changes returning to a shared branch](https://docs.github.com/en/get-started/using-github/hello-world), how [Wiley separates the reviewer's advice from the editor's decision](https://authors.wiley.com/Reviewers/journal-reviewers/what-is-peer-review/the-peer-review-process.html) and how [Wikipedia brings discussion back to a new edit](https://en.wikipedia.org/wiki/Wikipedia:BOLD,_revert,_discuss_cycle). Here the connecting thread is a specific change to a sentence.

The first fact in [the paywalls problem](../../site/problems/research-behind-paywalls.yml) cites [Piwowar and colleagues (2018)](https://pubmed.ncbi.nlm.nih.gov/29456894/). Their estimate was a lower bound. The page already includes “at least” and lists today's share as unknown. The example imagines how those two words could get there. It makes no claim that this exchange happened or that an invitation grants public write access.

## Screenshot iterations

1. In **`round-1/`** I replaced the generic icons with original line drawings of a reader asking, a contributor writing, a reviewer checking a source and an author replying. I moved the numbers off the linked titles and put them beside the drawings. The phone now uses the short vertical path. I moved the follow-up question beside the published answer and gave the AI draft its own label. The first wide captures exposed a broken return bend, a floating arrowhead and a missing arrow towards the draft. The return head depended on the second row having the same height as the first.
2. In **`round-2/`** I attached both bends to the upper row and mirrored their directions in Persian. I moved number badges off the faces, shortened the opening question and labelled the AI agent beside its draft. The return now reaches the reader in both languages. In the narrower How layout the Persian AI label stranded part of the statistic on the next line. On the phone, the final question looked like more body copy.
3. In **`round-3/`** I kept each short claim together when its label wraps, reserved the warm colour for the AI label, linked the reviewer directly to the evidence and added a mirrored return symbol to the question. I moved the explanation of what gets published and who maintains OSOS out of the steps. The phone captures showed the last word of the English maintenance link sitting alone. In English, “at least” also broke across lines in the review.
4. In **`final/` and `focus/`** I tightened the closing link, balanced short lines and kept “at least” together in the diagram. I added “Only people decide” at the top so this stays clear even on a quick scan. In a forced focus preview the wide outline crossed two arrows. Moving the icons above the links and giving the text and symbol their own focus outlines leaves the path clear.

## Implementation and review

The landing and How page use the same visible ordered list. There is no second hidden text, fixed SVG text, animation or new JavaScript. The CSS uses the shell palette and logical directions. The desktop order runs from the leading edge across to review, then back from the decision to publication. The mobile order runs straight down. The little loop beside the last question and the full sentence both work without colour. The marks and digits are decorative. Links have native keyboard behaviour and the shell still supplies its Git explanation outside the history link.

Edit `design.cycle` in both language blocks of [the How source](../../site/how-it-works.yml). Run `python3 -B tools/how_page.py --text` for the English text and Persian catalogue. The normal translation build reflows PO lines. Keep the existing catalogue entries outside this block. In the landing source, `home.en.system` and `home.fa.system` still own the heading and both exit links. No changes to the Wegener example, collaboration permissions or publication process.

Run `python3 -B tests/test_how_diagram.py` offline. It builds the pages in temporary storage and checks the links, evidence, reading order, digits, glossary, generated text, translations and size. For the browser check run `python3 -B tests/pw_how_diagram.py HTML_ROOT OUTPUT` with Playwright and a static build. Requests are served from disk. Check the first and last question, the words added to the claim, who decided and where the evidence link leads. A reader should be able to answer those after a short look. The ten-second target still needs a reader test.

I rendered the sections locally with headless Firefox using a temporary profile, generated HTML, local styles and the bundled Persian font. The Docker group switch was denied, approval requests failed and Chromium could not start in the sandbox. The captures isolate the section from surrounding navigation. The final set includes the shared glossary script. Each main folder has English and Persian at 390 and 1280 px in both themes. Files prefixed `how-` show the second page. Additional layouts in `extra/` check 320, 779, 780 and 960 px. I checked the order and dimensions of elements, programmatic focus and opening and closing the Git definition. The headless window never gained system focus. The `focus/` previews force the focus style for review. Actual Tab navigation and a screen reader still need a separate check.
