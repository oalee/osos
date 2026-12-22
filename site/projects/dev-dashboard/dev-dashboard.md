---
title: "AI dev workbench: keep an AI agent building, with a person in charge"
options:
  provenance:
    made_by: "AI: claude-opus-5-5, from the author's direction of 2026-12-10"
    human_reviewed: false
---

# AI dev workbench

Software that helps people use AI to build software. An AI agent does the building work. A person stays in charge from one dashboard. The agent never has to stop and wait in a chat window. It leaves questions on the dashboard and keeps working on the next thing it can do. The person answers by clicking, whenever they have time.

**Status:** being built, first version for Open Science itself · **Cost:** none beyond the existing home server · **Licence:** open source (MIT)

**Slug:** `dev-dashboard` · **Repository:** [osos/dev-dashboard](https://ososcience.duckdns.org/git/osos/dev-dashboard) (mirrored from osos/osos) · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=dev-dashboard)

This is an AI draft. Nothing here is final.

## What the person sees

- **Overview:** the system architecture, the roadmap, ticket counts and the latest activity on one screen.
- **Ask me:** the agent's open questions, each with options and a recommended choice. One click answers.
- **Instructions:** standing instructions the agent reads before each work cycle.
- **Tickets and roadmap:** the plan as a board and as phases over time.
- **Activity:** what the agent and its helpers are doing now, and recent changes.

## How the agent uses it

Before each work cycle the agent reads the answers and instructions. It acts on them, updates the tickets and activity, and adds new questions instead of stopping. Everything is stored as plain files in Git, so every answer and every change has a history.

## Why

Today an AI agent stops whenever it needs a decision, and the work waits until the person reads the chat. Questions also get lost in long conversations. This workbench separates the two: the agent keeps working, and decisions collect in one place.

## Deliverables

<!-- deliverables:table -->
| ID | Deliverable | Acceptance criterion | Meets | Status |
|---|---|---|---|---|
| D1 | Local dashboard with overview, questions, instructions, tickets, roadmap, architecture and activity |  | not linked yet | In progress, AI draft |
| D2 | Used to build Open Science itself, with a record of which questions were asked and how long they waited |  | not linked yet | Planned |
| D3 | Own repository, setup guide and example configuration so any project can use it |  | not linked yet | Planned |

0 of 3 approved by a person.
<!-- /deliverables -->
