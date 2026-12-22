---
title: "Collaborative writing and review editor: explanation"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/35-opus-write-real-project-proposals.md
    human_reviewed: false
---

# Collaborative writing and review editor: the problem, the idea and how it would work

**This page explains in plain language why the proposal exists and how it would work.** Numbers in brackets like (C1) point to the claims in the [details](collaborative-editor-details.md).

## Summary

Papers on this site are written and reviewed in the open, so Open Science needs a writing tool that feels like "GitHub plus Overleaf": easy enough for a supervisor with no technical background, but with full version history underneath. Four self-hosted open-source editors were installed side by side and tested with the same sample chapter. No editor does everything; the choice is still open.

## Problem

Social and computer scientists write together with co-authors, supervisors and reviewers. They need to:

- write at the same time, with citations, equations, figures and footnotes;
- comment on a sentence and suggest a change that the author accepts or rejects (Open Science decided that comments live inside the editor, [D-002](../../decisions.md#d-002));
- keep every version, and export to Git and to journal formats;
- write in Farsi and English, including mixed paragraphs;
- take part without a GitHub account ([D-003](../../decisions.md#d-003)).

The author asked for an "overleaf like ui so easy to write and collaborate, but under the hood git version controlled" and for an unbiased comparison ([Q-002](../../decisions.md#q-002)). Fidus Writer was the first candidate ([D-010](../../decisions.md#d-010)), but the author was not convinced.

## What was compared

All four ran on one home server, with the same part of Chapter 1 of the author's paper: a title, two headings, citations, a labelled equation, a footnote and a chart.

- **Fidus Writer 4.1** (already running before the test)
- **Nextcloud 35 with Collectives 4.8 and Text 9.0**
- **Docmost** (AGPL community edition)
- **Overleaf Community Edition 6.3.4**

## Criteria

Real-time editing; comments; suggestions (track changes with accept and reject); citations (BibTeX or Zotero); math; version history and restore; Word (DOCX) round trip; export to journal formats; a path into Git; Farsi right-to-left and mixed text; how hard it is for a non-technical supervisor to learn. How well each tool imported the sample was reported separately, because each tool got a different input format.

**Next:** the [details](collaborative-editor-details.md): deliverables with measures, cost, risks, open questions and claims. Or go back to the [overview](collaborative-editor.md).
