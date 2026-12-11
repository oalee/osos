---
title: "Digital democracy for Iran: open science research (2023): details"
---

# Details: what the 2023 repository holds, its dates, and the reference check

**AI draft (claude-fable-5-2), written on 2026-12-11. Not reviewed by a person.**

## The repository

- Address: [https://github.com/oalee/os-digital-democracy-iran](https://github.com/oalee/os-digital-democracy-iran). Public. Licence: CC0 1.0 Universal, for the whole repository and again inside the `latex` folder.
- Files: `README.md`, `contributing.md`, `code-of-conduct.md`, `latex/os-research.tex`, `latex/ref.bib`, `os-research.pdf`.
- History: 13 commits by one author, from 2023-03-23 to 2023-04-04 (`git log --reverse --format=%ad` on a full clone, 2026-12-11).

| Date | What the commit history shows |
|---|---|
| 2023-03-23 | First version of the paper: motivation (democracy for people under a "totalitarian regime"), background on open source, open science and its five schools, transparency, digital democracy; Pol.is as related work; an "open source open science" method with knowledge "at various levels of complexity", including for children; a question-and-answer platform; trial zones for new technology |
| 2023-03-30 | The README lists three approaches: charters written in the open, systematic answers to public questions, and a wiki-like collaborative writing platform joined with Git, questions, discussions and Pol.is |
| 2023-03-31 | The research questions are rewritten as four questions; the three approaches become the answer to the first |
| 2023-04-04 | Last commit: references on civic technology and vTaiwan are added |

## The four research questions (2023)

1. Which digital democracy platforms and methods can give the people of Iran democratic processes now, while the regime restricts them?
2. How must such platforms and methods be adapted to Iran's cultural, social and political setting?
3. If Iran becomes a democracy, which scientific methods and digital tools can strengthen and keep its democratic processes?
4. What are the drawbacks and dangers of digital democracy, and how can they be reduced so that the process stays safe and honest?

Only question 1 has an answer in the draft. Questions 2 to 4 are open.

## Reference check, 2026-12-11

Method: every entry of `latex/ref.bib` was searched in Crossref by title and author; entries without a match there were searched on arXiv or in the Open Library catalogue. An entry counts as confirmed when a catalogue record matches the title and at least the first author or editor. Only the bibliographic data was checked. Whether the 2023 paper reports each work correctly was not checked.

**Result: 30 of 33 confirmed, 10 of them after a correction. 3 not confirmed.** The confirmed entries are in `references.bib` in this folder, each with a note.

### Not confirmed (left out)

| Key in the 2023 file | Cited as | What was found |
|---|---|---|
| `bennett2011opengovernment` | An article "Open government: Collaboration, transparency, and participation in practice" in Government Information Quarterly, 2011 | No such article in Crossref. A book with this title exists (O'Reilly, 2010) with other editors. The cited authors, journal, volume and pages match nothing found |
| `elstub2010handbook` | "The Handbook of Political, Social and Deliberative Decision Making", Oxford University Press, 2010 | No work with this title found. The two editors named did edit another book, "Deliberative Democracy: Issues and Cases" (Edinburgh University Press, 2014) |
| `fishkin2009virtual` | A chapter "Virtual public consultation: Prospects for internet deliberative democracy", pages 23 to 35 of the book Online Deliberation | The book is confirmed; the chapter is not in Crossref and the catalogue record lists no chapters. It may exist; it was not confirmed |

### Confirmed after a correction

| Key in the 2023 file | What was wrong |
|---|---|
| `nielsen2011reinventing` | Listed as a chapter in a book of the same name; it is the book |
| `florini2000democratizing` | Florini is the editor, not the sole author |
| `mansbridge1999everyday` | Listed as an article in a journal that does not exist; it is a chapter in the book Deliberative Politics |
| `bachtiger2018deliberative` | A book chapter, not an article; pages 1 to 32 |
| `cohen1997deliberation` | Cohen wrote one chapter of the edited book, not the book |
| `mansbridge2012systemic` | Five of the nine listed authors are not authors of the chapter, and four real authors were missing |
| `boulianne2011stimulating` | A journal article, listed as a book |
| `coleman2004democracy` | The book of this title is edited by another person; the two cited authors are not confirmed |
| `dahlberg2001extending` | A journal article, listed as a book |
| `davis2005online` | Editors' names misspelled; the year is 2008 or 2010 in the catalogue, not 2005 |

The rule OSOS uses now would have caught these: no reference without a check against the source.

## What was not done

- The PDF and the LaTeX source were not copied into OSOS.
- The repository was not mirrored into the OSOS Git host (reasons: proposal, section "Limits").
- No claim of the 2023 paper was checked against its source, except the ones used in the two research topics.
