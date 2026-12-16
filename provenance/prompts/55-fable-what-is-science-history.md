---
timestamp: 2026-12-16T23:00:00
kind: task
description: "What is science?" told as history: how the idea of science grew, in order, through the people who shaped it; the timeline data and the design for its component
worker_model: claude-fable-5-2
coordinator_model: claude-fable-5-2
redactions: local paths; personal names and identifying words
---

The author (2026-12-16), in plain English: "The definition and idea of what science is should be told chronologically, historically. Many people before that had ideas that contributed to this evolution of understanding what science is."

Task: rewrite site/what-is-science.md so that it shows how humanity's understanding of science grew, in order, through the people who shaped it, and ends with the definition the history arrives at (claim, evidence, doubt, test, others check openly, correction) and the bridge to open science. Plain B1 English. A visual timeline (eras, people, the idea each added), each step one or two plain sentences with a fold for detail. Include contributors from outside Europe fairly, and Persian ones where truly relevant; no national myth-making. Verify every date, quotation and attribution from sources fetched the same day; leave out what cannot be confirmed. Keep the Semmelweis case short. Update the check questions (en and a Farsi draft) and mark the Farsi page as outdated. No publishing.

Format chosen: the page text stays within the 600-word limit of tools/ux-lint.py (586 words) and tells the history in five eras; the people, details, quotations and sources live in site/learn/history-of-science.yml (16 steps, en and fa), to be drawn as a timeline by a builder (docs/DESIGN-2026-12-16-SCIENCE-HISTORY.md). The timeline is not built: until then the page shows its own text only.

Sources read on 2026-12-16 (each step in the data file names its own):

- Stanford Encyclopedia of Philosophy, entries: Scientific Method; Aristotle; Abu Bakr al-Razi; Ibn Sina; Roger Bacon; Francis Bacon; Galileo Galilei; Newton's Philosophy; Newton's Philosophiae Naturalis Principia Mathematica; The Problem of Induction; William Whewell; Karl Popper; Thomas Kuhn; Reproducibility of Scientific Results (https://plato.stanford.edu/entries/...).
- A. I. Sabra, "Ibn al-Haytham", Harvard Magazine, September 2003, https://www.harvardmagazine.com/2003/09/ibn-al-haytham-html : the quotation on the seeker after the truth, from the Aporias (Doubts) against Ptolemy, and the description of the Optics.
- MacTutor History of Mathematics (University of St Andrews): Ibn al-Haytham, Al-Biruni.
- The Royal Society: "History of the Royal Society" and "History of Philosophical Transactions" (royalsociety.org): 28 November 1660, the motto and the charter of 1662, the journal of March 1665, refereeing from 1832.
- Open Science Collaboration (2015), "Estimating the reproducibility of psychological science", Science 349, https://doi.org/10.1126/science.aac4716 (abstract read through Europe PMC): 100 studies, 97% and 36%.
- Berkeley Initiative for Transparency in the Social Sciences, "Merton's norms and the scientific ethos", https://www.bitss.org/?p=6596 : the essay of 1942 and the four norms.
- Semmelweis: the two sources of prompt 54 (Science History Institute; Stang, Standl and Poole 2022), read earlier the same day.

Not confirmed and left out (full list with reasons: `left_out` in the data file): a date for Ibn al-Haytham's Optics; the quotation as a line of the Optics (it is from the later book on Ptolemy); Ibn Sina's rules for testing drugs; Descartes; Philosophical Transactions of 1665 as the first peer review (the Royal Society dates refereeing to 1832); Popper's book as 1934 (the Stanford entry dates it 1935); Merton's own wording (the essay was found only as a scanned image). Britannica, Encyclopaedia Iranica and unesco.org refused or did not answer the automated fetch on this day.

The ulcer story (Warren and Marshall) of the earlier version is no longer on the page.
