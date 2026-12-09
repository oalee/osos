---
timestamp: 2026-12-09T21:55:41
kind: follow-up
description: Add visualization strategy and goals
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Author added (verbatim): "that's good but also linear ways and other ways of visualizations are needed, the best possible for our goal (so we have a GOAL, something we want, and proposals and ways for that goal). Like it would be great to visualize the progression of different scientific ideas on a topic (current graph play doesn't do that)". Add a section to docs/UX.md: "Visualization strategy" — for each user need, the best view (not just the network graph), justified with sources where possible: e.g. LINEAR views (reading path / outline / learning sequence from basics to the topic; the proposal's overview → explanation → details path), a GOAL view (a new node kind `goal`: something we want; tree/flow from goal → ways/strategies → proposals → deliverables → status, like an objectives-and-key-results or theory-of-change diagram — cite theory-of-change literature), an IDEA-PROGRESSION TIMELINE per topic (how scientific ideas on a topic developed over time: when each theory/claim appeared, was challenged, revised, superseded or accepted, with consensus level over time — swimlanes per school of thought, like a history-of-science timeline; note that the current map "play" only shows OSOS's own commit history, which is not this), an argument view (claim ↔ counter-claim tree), comparison tables, and the network map for exploration. Specify interactions, when each is the default, how they link to each other for the same item, data each needs (e.g. dated claims/works with `year`, `introduced`, `challenged_by`, `superseded_by`), and mobile behaviour. Add user stories (US-x) for them with priorities. Flag DESIGN.md changes.
