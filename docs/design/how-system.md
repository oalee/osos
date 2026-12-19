# How the parts of OSOS connect

19 December 2026 · HOW-SYSTEM · GPT-6 · AI draft, not reviewed by a person.

**Use A.** A newcomer can follow the labels alone. People and open questions meet in a project. Contributors propose changes to papers. Reviewers check the evidence. Maintainers decide which words to accept. Readers can inspect the release and bring back new questions.

| Preview | A, two inputs into a project | B, folded pipeline |
| --- | --- | --- |
| Landing | `/en/#h-sys` | `/en/?how=b#h-sys` |
| How OSOS works | `/en/how-it-works/#design` | `/en/how-it-works/?how=b#design` |

## Before and after

[The old diagram](how-diagram.md) followed a hypothetical correction to a statistic about paywalls. It showed why two words mattered. It left out the project, the editor, the contributor’s copy and the difference between proposing a change and releasing it. The landing already has an example of an idea developing over time.

Both new layouts use the same seven linked boxes. In A, two arrows lead into the full-width project. Proposals, checks and decisions read across in that order. Only the decision leads to public releases. A labelled line returns to open questions. B follows one path across three boxes, back across three more and down to releases. It saves 38 pixels on the wide landing in the final captures. It also suggests that a question leads to an account, and the reader has to reverse direction to follow review. A shows the two inputs more accurately.

Below 780 CSS pixels both layouts unfold into a single ordered list. A uses centred arrows. B aligns the arrows with the text and emphasizes the top edge of each box. The text, links and keyboard order stay the same.

## What the links promise

- [Public lists](../system/items-index.md) support topic browsing. People can read without an account. [Accounts](../system/accounts.md) and [paper copies](fork-and-pr.md) have separate controls. Main commit `27ad895e` enables free signup by the author's decision, after this branch's base. The diagram targets that integration. It links to the existing signup page and says that writing requires an invitation. Opening submissions to everyone remains a goal.
- [Projects](../system/00-overview.md) use Git repositories. Several can share one. [Paper collaboration](collaboration-layer.md) uses the online editor. The copy starts private. The proposal link goes to the contribution guide for eligible papers. WLF stays excluded from collaborative editing.
- [Checks](contribution-journeys.md) link to the review options and their availability. Reviews inform a maintainer’s decision. AI may draft. Credit follows accepted text. The decision link opens the public decisions record. Private review threads stay private.
- Public releases link to Versions, the civic paper’s public Changes page as a concrete example of paragraph history, and the Git host for developers. The loop ends in a sentence that also works without the arrows.

## Two screenshot reviews

1. **First pass.** At 1366 the return line leaked into the gap between the top boxes. B’s second row placed Proposals on the wrong side, sending the project arrow to Decisions. At 375 the invitation limit came after a long scroll. I split the return stroke at the bottom, gave each box a named grid area, moved the writing limit above the list and shortened the phone gaps.
2. **Second pass.** B now followed the intended order. The narrower How column made the project heading wrap tight against B’s top rule. In A, the project arrow missed Proposals because the browser lost the nested calculation. I added room for two-line headings, positioned the shaft and tip directly over the first review box and shortened the captions. I linked a real paper history and kept the developer link together on the phone.

Final section heights in the offline browser, including both exit links on the landing and excluding the next section on How, in CSS pixels.

| Width | Landing A | Landing B | How A | How B |
| --- | ---: | ---: | ---: | ---: |
| 375 | 1201 | 1215 | 1167 | 1181 |
| 1366 | 698 | 660 | 744 | 698 |

## Build and verification

Edit `en.design.flow` in [the How source](../../site/how-it-works.yml). Each box has a key for layout, a linked name and a short caption. Caption links use Markdown syntax with site-relative destinations. Run `python3 -B tools/how_page.py --text` for the English search copy. The old diagram remains available to locales awaiting translation. The text generator skips their catalogues to avoid matching unrelated paragraphs by position. The new list inherits its language, direction and wording from the locale. The layout uses logical edges and shell theme colours.

All content is static HTML. The only added script reads `how=b` from the address and sets a layout attribute on that diagram. It stores nothing. With scripts disabled the default still presents all the links. The existing shell provides the Git definition.

Run `python3 -B tests/test_how_diagram.py` offline. With a static build and Playwright, `python3 -B tests/pw_how_diagram.py HTML_ROOT OUTPUT` checks both layouts, keyboard order, themes and script-disabled reading using local files.

Final PNGs are in `how-system-shots/` in coordination. The sandbox denied the requested scratch directory and Chromium startup. I rendered the generated sections in memory in Qt WebKit 602.1 with the local styles, system fonts and the shell’s glossary handler. The harness adapted grid prefixes, logical properties, heading sizes, flex gaps, query parsing and older DOM methods. It checked geometry, forward and reverse focus traversal and glossary expansion on both pages in both themes at 320, 375, 779, 780, 960 and 1366. These are section captures. Current Chromium, a screen reader and a timed test with a newcomer remain unverified.

For a 20-second reader check, hide the diagram after one look. Ask where a paper lives, what happens to a proposed change, who decides, and how someone can inspect the result or raise a new question.

## Decisions for the author

No new switch, purchase or access decision is needed. A is the proposed default for review. Existing public intake and copy permissions stay unchanged.
