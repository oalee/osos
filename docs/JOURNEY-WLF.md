# The first real thread: from a problem people have to a paper they understand (author, 2026-12-10)

The author's own work is the first case. Every layer of OSOS is tested on it. Built in English first, then Farsi.

## The thread
1. **Problem (democratic layer).** A regular person raises a problem in plain words, for example "I can't tell what's true about Iran online; the Islamic Republic and other bad actors spread propaganda." They see who else has the same problem ("me too", with a count) and the discussion around it (Pol.is statements: agree, disagree, pass). They also see the proposals that try to solve it.
2. **Proposal (solution).** A proposal answers the problem: "research propaganda openly and make it understandable to everyone." It shows the plan, what it needs (data, labels, people, money) and its status. Anyone can start from a bare idea, build on another idea ("builds on") or suggest a change.
3. **Education (for everyone, from grandma to expert).**
   - First a short **video**: what propaganda is and what the paper found. It is the main format; text and transcript always exist too.
   - **Prerequisites:** "What is propaganda?" and "How do you study it on Twitter?", explained plainly, with more depth on request.
   - **The paper itself** in OSOS format: overview → plain explanation → full paper → method, data and code. The reader picks the depth.
4. **Next step after the video.** "This research continues": the labelling proposal (analysis based on labels, using this methodology), with what it requires and how to help.
5. **Writing (the author and the supervisor).** The paper is written in an Overleaf-like editor. The supervisor mostly comments and sometimes rewrites sections. Comments, suggested changes and every version are kept in Git and visible in the paper's history.
6. **Finances (every project).** Public costs per project: subscriptions (AI), the server, the author's hours × rate. Each line has a date, an amount and a source. Totals per month and per project. Unknown amounts say "not given yet" and are never guessed.

## What exists already
- The WLF paper and overview pages.
- The propaganda wiki topic with a timeline and argument trees.
- The proposals `wlf-research-methodology` and `wlf-labelling`, and the `digital-democracy-iran` proposal.
- Claims and problems ("bugs") in the graph.
- Pol.is, running locally as a trial.
- The editor bake-off: Overleaf CE, Docmost, Nextcloud and Fidus Writer.

## What is missing (build order)
1. **Finances:** a ledger per project, a public page, the dashboard entry. Needs the author's numbers (rate, subscription, server cost) → dashboard "Needs you (money)".
2. **The thread page for WLF:** one page leading problem → proposal → video → prerequisites → paper → next proposal, with links to each layer. Video slot: script and storyboard first (AI draft), then the video pipeline options.
3. **Problems page (democratic layer):** raise a problem, "me too", see discussions and proposals. Public writing goes through the moderated queue (Fable item 12).
4. **Supervisor editing:** comments and suggested changes on the paper, saved to Git. Options to build and compare: Fidus Writer (has comments and tracked changes; no Git); Overleaf CE + Git sync (familiar; the Community Edition lacks comment and review features); the built-in editor with comments (CriticMarkup in Markdown, native to Git).
5. **Ideas that build on ideas:** "Build on this" and "Suggest a change" on every idea and proposal.
