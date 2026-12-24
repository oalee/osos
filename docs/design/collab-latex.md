# Writing a paper together: an online LaTeX editor joined to a GitHub for researchers

Claude (Opus 5.5), 24 December 2026. This is an AI draft. The author's direction is paraphrased.

## What the author asked for

Collaboration comes first. A researcher opens their paper, which is written in LaTeX, in an editor that works like
Overleaf. Comments made in the editor are the same conversations shown on the GitHub-like pages of the platform. A
suggested change is a pull request. History is kept, and anyone with access can view it.

The decision of 16 December still holds: we write in our own platform, not in Overleaf. Overleaf Community Edition
has no Git bridge and no shared accounts, and its comments are kept in its own database. They could never be the
platform's conversations.

## What exists (24 December 2026)

We ran `tests/run_collab_walk.sh` in Chromium at 390 and 1440 pixels on a sample Markdown paper.
We tried both the original editor review and the switches in `editor/config.json`.

| Step | What we saw |
|---|---|
| Write together | Ari and Ola saw each other type on one line. The save named both as co-authors and “Who wrote this” showed both. Credit covers the save as a whole. |
| Comment | Ari selected words, Ola replied and the thread was resolved. Both messages appeared in Proposal 1’s private Discussion with the live switches. |
| Suggest and send | Dana marked two changes and sent a summary. With the live switches the editor opened Proposal 1. |
| Decide | The owner accepted one change and declined the other with a reason on that page. The paper showed only the accepted wording and credited Dana. |
| Restore | The old text returned as a new save. The file, Git history and reopened editor agreed. |
| Limits | Only shared editor threads matched to a unique changed paragraph at submission are linked. The walk did not check paper lists or LaTeX and PDF editing. |

## The target, in one walk

1. **Open.** On the paper, **Edit** opens the project: a file tree (`main.tex`, `sections/`, `refs.bib`,
   `figures/`), the source in the middle and the PDF on the right. A Rich view stays for Markdown papers.
2. **Write together.** Each person has a cursor and a name. Saves are Git commits, with every person who typed in
   that save named as co-author.
3. **Compile.** The PDF updates within seconds. Click in the PDF to jump to the source, and back again (SyncTeX).
   Errors appear in plain words, with a link to the line.
4. **Comment.** Select source text and press Comment. The thread belongs to the paper, not to the editor. It is
   shown in the margin, in the paper's Discussion list, on the proposal it touches, and in the "For you" page of
   anyone mentioned or replied to. A resolved thread stays readable in history.
5. **Suggest = pull request.** A person who may not write directly switches to Suggesting, or edits their own copy.
   **Propose** opens a numbered page for the change: Overview (why, what it addresses), What changed (a source
   diff for each paragraph, with the compiled passage before and after), Discussion (the same threads), Checks
   (it compiles, citations resolve, nothing private), and a Decision box (accept all, accept some, ask for changes,
   decline, each with a reason). Only a person decides, never an AI.
6. **History.** Every save, proposal and decision appears on a timeline. Any two versions can be compared as
   source or as PDF, and an old version can be restored. Released versions are public: readers see "version 3, what
   changed since version 2".

GitHub words stay inside the explanation only. On the pages, a pull request is a **proposal** (a "suggested
change"), an issue is an **error** or a **question**, and a merge is an **acceptance**. A researcher already knows
these words.

## Scale and practicality

- **Compiles run in a queue,** in the `osos-tex` image (TeX Live 2026 with latexmk and SyncTeX). There is no network,
  a read-only source copy, 60 seconds and 1 GB per run, and one worker per two cores. The result is cached by the
  hash of the content, so a reader opening a version never causes a compile. In v2 the queue is a Python worker, as
  `strategy.md` says. A paper with no edit since its last compile never compiles again.
- **The live text** stays on the existing Yjs server, one room per file. Git is written only on save. Rooms close
  when empty.
- **Threads** are database rows that point at a file, a range and the commit they were made on. When the text
  moves, the anchor follows it. When the anchor is lost, the thread stays in the list marked "on an earlier
  version". Lists page, filter and never load everything.
- **Every new writing route sits behind a switch** that starts off. The WLF paper is refused by every route.

## Tasks (Codex), in order

1. `COLLAB-FIX`: restore that is saved; co-author credit for everyone who typed; the browser walk run with the
   live switches, through the numbered proposal page, at 390 and 1440. The walk becomes a test that must pass
   before any release that touches `editor/`.
2. `LATEX-WRITE`: LaTeX projects in the editor (file tree, source, live co-writing, compile queue, PDF, SyncTeX,
   errors), behind `latex_write`.
3. `LATEX-PROPOSE`: suggesting mode and proposals on `.tex`, the "it compiles" check, source and PDF diffs, and
   comment threads shown on the proposal page. An import of an Overleaf or other LaTeX zip becomes a project whose
   history starts at the import.
