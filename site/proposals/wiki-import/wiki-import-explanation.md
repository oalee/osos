---
title: "Import scientific knowledge from Wikipedia: plain explanation"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/40-opus-wiki-import-proposal-seed.md
    human_reviewed: false
---

# Why Open Science wants to bring Wikipedia's science in, explained simply

**This page explains, without jargon, what problem the Wikipedia import solves, what Open Science would add, and what could go wrong.** Numbers in brackets like (C1) point to the claims and their sources in the [details](wiki-import-details.md#claims).

## The problem

Open Science wants to be a place where anyone can read about science, see how ideas connect, and learn step by step. Today it has only a few pages. Its map shows a few dozen topics, so most ideas have nothing to connect to, and a learner who arrives finds little to read.

Writing thousands of good articles from scratch would take years. But a huge, free encyclopedia already exists: English Wikipedia has more than seven million articles (C3), and well over a million of them are about science, society, education or philosophy (C4).

## The idea

Use Wikipedia as the starting text, and add what Open Science is good at:

1. **The text, with credit.** Each topic page quotes Wikipedia's summary, says clearly that the text comes from Wikipedia and was not written by Open Science, and links the exact version that was copied. Wikipedia allows this as long as we credit it and share our changes under the same licence (C1, C2).
2. **A plain version.** A short explanation in everyday words, so that people without a science background can follow. Later the reader can choose a shorter or longer, easier or harder version of the same page.
3. **Connections.** Each topic sits on the Open Science map, under the broader field it belongs to (for example *cognitive bias* under *psychology*), and next to the Open Science projects, ideas, claims and proposals that are about it.
4. **Learning.** For the main topics, short lessons and quizzes, and later narrated videos.
5. **History.** Every page is kept in Git, so anyone can see when it was copied, what changed on Wikipedia since, and what Open Science changed.

## How big?

There are three sizes, from about 100 main topics to more than a million articles. Copying text is free; the costs come from computers writing the plain versions, from hosting, and from people checking the work. For the smallest size the computer cost is a few dollars; for the largest it could reach hundreds of thousands of dollars if everything were done at once, which is why the proposal suggests doing the largest size only on demand. The table is on the [overview](wiki-import.md#three-sizes-at-a-glance).

## What could go wrong

- **The plain version could be wrong.** AI can write fluent text that is not true to its source (C10). So every plain version is marked as an AI draft until a person has checked it, and Open Science still needs a way to verify content ([osos/Q-011](../../decisions.md#q-011)).
- **Wikipedia can be wrong too.** A well-known study found its science articles about as accurate as a traditional encyclopedia, but not error-free, and the method of that study was disputed (C11). Open Science links the exact version it copied so that anyone can check it.
- **Licence mistakes.** Wikipedia's licence is not the same as the one for Open Science's own writing. Imported pages must carry Wikipedia's licence, and Open Science must not mix the two by accident (C1).
- **Too big to build.** The tool that builds the Open Science site today was not made for a million pages. Larger sizes need a different engine.

## What has been done so far

A showcase of about 100 main topics and the disciplines they belong to is already on the [wiki](../../wiki.md). Nobody has reviewed it yet. The larger import is queued and has not started.

**Next:** read the [details](wiki-import-details.md): method, budget, risks and all claims with their sources.
