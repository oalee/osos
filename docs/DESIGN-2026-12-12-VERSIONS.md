# Versions: switching between live, previous versions, experiments and suggestions

2026-12-12. AI draft (claude-fable-5-2), not reviewed by a person. Design only: nothing here is built or published.

What the author asked (in proper English, not word for word):

- On the platform I want to select different versions: the experiments you run, and a few older versions. Then I can switch, for
  example, the landing page to a previous version, or to the suggestions you made that need my approval. Each must be clearly
  tagged: experiment, what it is, and so on.
- Even the Git history can be displayed as a graph.

## 0. What exists, and what was measured today

- `tools/promote_staging.sh` copies staging to `site/_build/releases/<time>` (newest 3 kept) and flips the `live` symlink.
  `tools/snapshot.sh` freezes the same build as `snapshots/<name>/` with a `<name>.json` record (date, commit, message, keep).
- `/versions/` already lists every snapshot record and has a "View the site as it was" button. It sets the cookie
  `osos_version=<name>`; Caddy then serves the whole site from that snapshot, and `osos-version-bar.js` shows a brown bar with
  "back to today". `tools/build_version.sh <commit>` rebuilds any commit into a snapshot on the author's machine.
- `/variants/a|b|c/` (option O-001, closed) is the only path-served experiment. Landing V3's B and C previews were removed from the build.
- `dev/options.yml` plus the dev dashboard ("Try & compare") is where the author picks between options today.
- **Measured:** 59 snapshot records, 22 stored in full, 3.8 GB. Each stored copy costs 170 to 193 MB. Releases: 846 MB
  (3 x 210 MB, plus `pre-staging` 215 MB). The disk is 87% full, 40 GB free.
- **Two faults found** (tickets V0a, V0b): the hard-link saving in `snapshot.sh` does not work (the newest snapshot has 4,942
  files and none is linked to the previous one; likely cause, not verified: `rsync -a --link-dest` only links when the modification
  time also matches, and every build writes new times). And all 22 stored copies are marked `keep`, so nothing is ever pruned.
  There were 18 publishes in two days: at that rate the folder grows by about 1.7 GB a day.

So the request is mostly an extension of what exists: the whole-site switch is there. What is missing is experiments and
suggestions as first-class entries, tags, a switch per page, compare, approval, and a list a layman can read (59 rows of commit
messages is not that).

## 1. What a version is

One entry in one registry. Two fields carry the meaning, so the six tags never contradict each other:

| `kind` | Meaning | `state` values |
|---|---|---|
| `release` | The whole site as it went live at one time (a snapshot) | `live`, `previous` |
| `experiment` | A variant of one page or one feature, built to be tried | `open`, `awaiting`, `approved`, `rejected` |
| `suggestion` | A proposed change to words, data or media, with no page of its own (a wording fix, a voice, a script) | `awaiting`, `approved`, `rejected` |

Tags shown (always a word, never colour alone):

| Tag | When | Colour role |
|---|---|---|
| **Live** | the release the public sees now; also an experiment that was approved and published | green |
| **Previous** | an older release | grey |
| **Experiment** | every entry of kind `experiment`, in any state (the tag stays after a decision) | amber |
| **Awaiting your approval** | state `awaiting`. Public pages say "Awaiting the steward's approval" | blue |
| **Approved** | the steward said yes. It is not live until the next publish; then it also gets **Live** | green outline |
| **Rejected** | the steward said no. The reason is shown; the entry stays as a record | red outline |

An experiment therefore shows two tags, for example "Experiment · Awaiting your approval". "Approved" and "Live" are separate
on purpose: approval is a decision, publishing is a step with its own gate.

Fields of an entry (`site/versions.yml`):

```yaml
- id: landing-five-blocks            # slug; used in the address /try/<id>/
  kind: experiment                   # release | experiment | suggestion
  group: Landing page                # the page or feature it belongs to; the Versions page groups by this
  title: The landing page in five blocks
  what: One plain sentence saying what it is.
  changed: One or two plain sentences saying what differs from live.
  by: {kind: ai, name: claude-sonnet-5-5}      # or {kind: person, name: the author}
  date: 2026-12-12
  state: rejected                    # see the table above
  decided: {by: the author, date: 2026-12-12, reason: "It is terrible; the previous version was better."}
  try: /try/landing-five-blocks/     # or snapshot: <name> (whole-site switch), or media: <file>, or none
  live_page: /en/                    # the live page it is a variant of; drives the bar and Compare
  commits: {from: 5798567, tip: ac4696e, merged: null, ended: 83ee491}   # short hashes; drives the links and the graph
  shots: {desktop: versions/landing-five-blocks-1366.png, phone: versions/landing-five-blocks-375.png}
  public: true                       # false = listed and served on the preview site only
  option: null                       # an id in dev/options.yml when the decision is recorded there (never shown publicly)
```

Releases are not typed by hand: the build reads `snapshots/*.json` and adds them. An entry may add `label:` to a snapshot to
name a milestone ("Before the workspace"); only labelled and published releases are shown by default.

## 2. Where it lives and how it is served

**Registry.** `site/versions.yml` in Git: the single list. `tools/versions.py` (replaces `versions_page.py`) reads it together
with `snapshots/*.json` and `git log`, checks it (every `try` path exists, every commit resolves, every non-release entry has
`what`, `changed`, `by`, `date`, and screenshots when `kind: experiment`), and writes `/versions/index.html`,
`/osos-versions.json` (the same file as today, extended, so the bar keeps working) and `/api/versions-graph.json`.

**Three ways an entry is served**, chosen by how much it touches:

| Serve | For | Cost | Compare |
|---|---|---|---|
| `try: /try/<id>/` built into the main build | one page or a small set of pages (landing variants, a Projects grouping) | about nothing | two live panes |
| `snapshot: <name>`, whole site by cookie (exists) | a previous release; an experiment that changes shared parts (the workspace, the topbar) | 170 to 210 MB each | screenshots |
| `media:` or text only | a voice, a video, a wording fix | the file | before and after text, or the player |

`/try/` is added to Caddy's "always from the current build" list beside `/versions/`, so an experiment page never comes from
inside an old snapshot. Every `/try/` page carries `noindex`, a canonical link to its live page, the word "Experiment:" at the
start of its `<title>`, and is left out of the sitemap, the search index and the MCP data. `/variants/a|b|c/` keeps its address
and is listed with `try: /variants/a/`.

**Is every experiment a branch?** As the source, ideally yes; as the way it is served, not always. See section 4 for the
workflow cost. The rule proposed:

- An experiment that only adds pages under `/try/<id>/` is committed to main as today (cheap, no merge). The registry records
  its first and last commit.
- An experiment that changes pages people already use is made on a branch `exp/<id>` in a `git worktree`, and built with
  `tools/build_version.sh exp/<id>` into a snapshot named `exp-<id>`. It is tried with the cookie switch.

**How an experiment becomes live (the approve step in Git).** Two commits, both by the steward's action:

1. *Decision:* one commit that changes only `site/versions.yml`: `state: approved` and the `decided` block.
2. *Change:* for a branch, `git merge --no-ff exp/<id>` into main (the merge commit is what the graph draws as "merged back").
   For a `/try/` experiment, a commit that moves the variant onto the live address. Then the normal `./publish.sh` (privacy
   gate, build, promote). After that publish, the build marks the entry **Live**, and the old live page becomes reachable as
   a **Previous** release.

Rejected: one decision commit with the reason. A branch gets the tag `rejected/<id>` at its tip and is then deleted, so the
commits stay reachable and the graph can still draw the branch that ends.

**Rolling live back.** The switch exists: `live` is a symlink, flipped atomically. What is missing is a command, since only the
newest 3 releases are kept and a snapshot holds `html` but not `variants`. Ticket V7: `tools/promote_staging.sh --rollback
<release or snapshot name>` makes a new release folder from the stored copy and flips to it. A rollback does not change Git, so
the next publish would bring the change back: the rollback must be followed by a revert commit on main. The Versions page shows
the command to the author on the preview only (as `/versions/` already does for rebuilds); there is no public trigger.

## 3. The UX

**Topbar control.** A small "Versions" item in the topbar on every page (in `osos-topbar.js`, so all page types get it). It
opens a short menu, not a page:

```
Versions of this page                      (only when the page has entries)
  ● Live                                   you are here
  ○ Previous: before the picture           Previous
  ○ The landing page in five blocks        Experiment · Rejected
Whole site
  ○ As it was on 11 December               Previous
All versions →
```

At 375 px the control is an item in the existing topbar menu, and the list opens as a sheet. When the page has an entry that
awaits approval, the control shows a dot and the words "1 awaiting" on the preview site only.

**The bar on a non-live view.** One bar, the existing `osos-version-bar.js`, extended; it cannot be dismissed:

```
You are viewing: Experiment: The landing page in five blocks · Rejected · not the live site     [Back to live] [Compare] [All versions]
```

The bar's colour follows the tag, and the words say the same. For a whole-site snapshot it keeps today's text ("You are viewing
the site as it was on …"). On the preview site, an entry awaiting approval adds two buttons: [Approve] [Reject] (see below).

**Compare.** `/versions/compare/?a=live&b=<id>`. The top shows the two names with their tags and the `changed` sentence.

- When both sides have a path address: two panes side by side, each an iframe at the same width, with a 375 / 1366 width switch
  and "open alone" links. On a phone the panes become two tabs (A | B), not two columns.
- When one side is a whole-site snapshot (the cookie applies to the whole browser, so two panes cannot show two versions): the
  stored screenshots side by side, phone and desktop, with "Switch to this version" under each.
- For text suggestions: before and after as two columns with the changed words marked, and the file and line named.

The stored screenshots also satisfy the rule that the author sees screenshots before a first-impression change is published.

**The Versions page** (`/versions/`), two tabs: **List** and **History**.

*List.* Grouped by `group` (Landing page, Projects page, Explorer, Core experience, Videos, Paper and study, Whole site). In each
group: Live first, then Awaiting, then open Experiments, then Approved, Rejected, Previous. Each row: tags, title, the `what`
sentence, "Changed: …", "Made by … (AI) · date", the decision and its reason, a screenshot thumbnail, and the actions Try,
Compare, "The change in Git". The "Whole site" group shows published and labelled releases only; "Show every build" opens the
rest (today's 59 rows). Filter chips for the six tags. No ids, no counts.

*History (the graph).* A picture of how the platform got here, readable without knowing Git:

```
  ●  12 Dec  Live: the workspace for ideas, knowledge and projects            [Live]
  │
  ●──╮  Landing page: the picture of open science                             [Experiment · Approved]  merged back
  │  ○
  ●──╯
  │
  ●──╮  The landing page in five blocks                                       [Experiment · Rejected]  ends
  │  ✕
  ●  11 Dec  Published                                                        [Previous]
```

- One main line, time running down, newest at the top (the same on a phone; no sideways scrolling). Releases are filled points
  on the line; frozen versions that can be opened have a ring. An experiment leaves the line at its first commit and either
  returns (approved and merged) or stops at a cross (rejected). Suggestions are small diamonds beside the line.
- Default view: releases and experiments only, a few dozen points. A switch, "Show every commit", adds all commits as small
  points with their subject line. A click on a point opens a card: the entry's row from the List, with Try and "The change in Git".
- Under the picture, "The same as a list" is the List tab: the picture is never the only way to the content. Keyboard: arrow
  keys move between points. No animation.
- **Where:** on the static Versions page, not in the Explorer workspace. The workspace is for ideas, knowledge and projects, and
  `docs/ANSWERS-2026-12-12.md` (answer 4) records that the old map's commit timeline was judged to miss the point there. This is
  a different question (how the platform changed), asked in a different place. It needs no d3: the history is almost a straight
  line (407 commits, 3 merges), so the summary is an SVG written at build time and "every commit" is a short script that draws
  the same shapes from JSON. If the author later wants it inside the workspace, the JSON is already there.
- **Data:** `/api/versions-graph.json`, written at build by `tools/versions.py` from `git log --first-parent main` (hash, date,
  subject, parents: **no author names or e-mail addresses**), the snapshot records (which commits are releases) and the registry
  (which commits start and end an experiment).

**How the author approves while live writing is off. Choice: the decision is a commit, and the dev dashboard is the button.**

- The dashboard gets a list "Waiting for you", read from `site/versions.yml`: screenshots, Try, Compare, then Approve, Reject or
  Not yet, with a reason (required for Reject). The dashboard runs on the author's machine, so the click is the steward's
  (D-040). It writes `state` and `decided` and makes one commit that touches only `site/versions.yml`.
- On the preview site (127.0.0.1:8094) the bar's Approve and Reject buttons call the same dashboard endpoint. On the public
  site the buttons do not exist; it is static.
- Not the `say/` service: it accepts anonymous messages and cannot know that a message comes from the steward.
- Entries with `option:` set (the Farsi voice, O-017) are decided in `dev/options.yml` as today; the registry reads the state
  from there. One decision is never stored in two places.
- **When writing opens:** readers can leave a reason for or against on an experiment through `say/` (moderated like every other
  contribution, shown under the entry). That is input. The decision stays a commit by whoever D-040 names; when D-040 changes
  to consent, the last-call period and objections are shown on the entry. The registry gains `last_call:`; nothing else changes.

**What the public sees. Position: public and labelled, with exceptions.** OSOS says it shows all the work, and a rejected
variant with its reason is exactly that. So experiments on the site's own pages are public once the author has seen them. But:

- **Default `public: false` for anything awaiting approval.** Public by default would publish first-impression changes before
  the author has seen them, which breaks a standing rule. The author sets `public: true` when approving or rejecting, or earlier
  if he wants readers to see a choice in progress.
- **Never public before approval:** media not cleared for publication (the propaganda preview video, audition voices whose
  licence forbids it), and suggestions whose "before" must not be repeated. The Appendix D paraphrase is the clear case: a
  before-and-after view would publish the original posts again, which is the thing the suggestion removes.
- Protection against mistaking an experiment for the site: the bar that cannot be dismissed, "Experiment:" in the title,
  `noindex` and a canonical link, no entry in the sitemap, search or MCP data, and the address under `/try/`.

## 4. Experiments as real Git branches: needed for the graph? and the cost

**Not needed for the graph.** The registry's `commits` block (from, tip, merged or ended) is enough to draw a branch that splits
and returns or ends, also for experiments that were committed to main in sequence, which is every experiment so far. Past
experiments cannot be turned into branches without rewriting public history, so the registry has to be the source for them anyway.

**Worth it for some experiments, not all.** Today several agents commit to main in one working folder. Moving every experiment
to a branch costs: one `git worktree` per experiment; a full build per branch (and 170 to 210 MB when stored); merge conflicts
in generated files (`locales/*.po`, `site/finances/*.yml` are changed by almost every run); the privacy gate on every branch
pushed, since the repository is public; and a rule for who merges. The gain is real when an experiment changes pages in use:
main stays publishable, and "reject" is deleting a branch instead of a revert commit (the five-block landing needed 83ee491 to
undo it). Hence the rule in section 2: branch when it touches shared pages, main under `/try/` when it only adds pages.

## 5. Retention and disk

| What | Keep in full | Cost at 190 MB each |
|---|---|---|
| Releases (`releases/`) | newest 3, as now (this is the fast rollback) | 0.6 GB |
| Published snapshots | the newest 5; then one per week; after two months one per month | about 2 GB in the first year |
| Labelled milestones | all, at most 6 at a time | 1.1 GB |
| Experiment builds (`exp-<id>`) | at most 3 at a time; open and awaiting only | 0.6 GB |
| Decided experiments | screenshots and the record only; `/try/` pages stay (small); a full build is deleted | about 1 MB each |
| Everything else | the `.json` record; rebuildable with `build_version.sh` | nothing |

Target: under 4.5 GB, warning at 4 GB (today's warning is at 10 GB). If the hard-link fault is fixed, unchanged files cost
nothing and the same budget holds several times more; the numbers above assume it is not. `keep` stops meaning "published" (that
is why nothing is pruned) and means "labelled by hand". Applying this today removes about 12 of 22 stored copies, about 2 GB.
`releases/pre-staging` (215 MB) can be deleted by hand; that is the author's call.

## 6. Seed list for day one

| Group | Entry | Kind · state | Served | Public |
|---|---|---|---|---|
| Landing page | The picture of open science (Landing V3, 430c9db) | release part · Live | `/en/` | yes |
| Landing page | The landing before the picture | Previous | snapshot from before 5798567 | yes |
| Landing page | Five blocks (5798567, ac4696e; undone by 83ee491) | Experiment · Rejected, reason quoted | `/try/landing-five-blocks/` from `dev/landing-rejected-2026-12-12/` | yes |
| Landing page | V3 previews B (Closed/Open) and C (the video part by part), 4156b64 | Experiment · Rejected (A was chosen) | screenshots; rebuildable | yes |
| Explorer | The workspace like Obsidian's (98c30fb; D-041 is "proposed") | Experiment · Awaiting your approval, although it is live: see pushback 3 | live address; previous = snapshot before 36721e5 | yes |
| Projects page | Five topic groups (75fa31f) | Experiment · Awaiting your approval | live address; previous = snapshot | yes |
| Core experience | Variants A side by side, B map, C workbench (O-001, closed) | Experiment · A Approved as the base, B and C Rejected | `/variants/a|b|c/` | yes |
| Videos | Propaganda series: three layman scripts and the preview of part A (127ef4b) | Suggestion · Awaiting | scripts as text; the video on the preview only | no |
| Videos | Farsi voice: the audition of 2026-12-12 (88cd488); current pick in O-017 | Suggestion · Awaiting | `video/voice-audition/2026-12-12/` player, preview only | no |
| Paper and study | Causal words in the thesis: ten sentences, before and after (answer 6) | Suggestion · Awaiting | before and after text | no (the author's own text) |
| Paper and study | The page's title question, "shape" reworded (answer 6) | Suggestion · Awaiting | before and after text | no |
| Principles | Three wrong and four weak principle assignments; merge two principles (answer 7) | Suggestion · Awaiting | before and after text | no |
| Principles | The vision's title and sentence (answer 7) | Suggestion · Awaiting | before and after text | no |
| Paper and study | Appendix D: the quoted posts replaced by paraphrase (or removed, or a composite) | Suggestion · Awaiting | "after" only | no |
| Whole site | Published releases of 9 to 12 December (labelled ones) | Previous | snapshot switch | yes |

The coordinator checks this list against what it holds before V1 is built; the entries applied "as defaults" in 18f6be5 (the
Farsi term, the Science area) are listed as Approved only if the author did approve them, otherwise as Awaiting.

## 7. Pushback

1. **Do not build a second system.** `/versions/`, the cookie switch and the bar exist. This design extends them; the builder
   must not write a parallel page.
2. **Fix retention before adding experiment builds** (V0a, V0b). Otherwise every stored experiment adds 190 MB to a folder that
   already grows by more than a gigabyte a day on a disk that is 87% full.
3. **"Live" and "approved" have drifted apart.** The workspace and the Projects grouping are live, but their decisions are
   "proposed" and nobody approved them on screenshots. The registry will show that honestly ("Live · Awaiting your approval").
   That is uncomfortable and correct; the better fix is the process, not the label: awaiting entries should not be published.
4. **Six tags on one axis would contradict each other** ("Experiment" or "Rejected"?). Hence kind plus state, two tags shown.
5. **Suggestions are not versions of the site.** A voice or a wording fix has no page to switch to. They are listed because the
   author wants one place for everything waiting for him, but they are tried as before-and-after text or a player, and their
   decision stays where it is recorded now.
6. **Whole-site compare in two live panes is not possible with the cookie switch.** Serving snapshots under a path would break
   their absolute links. Screenshots are the honest answer for now.
7. **The graph must not become the main way in.** It is a second tab with the list beside it. A commit graph impresses
   developers and loses everyone else; the summarised line with words on every point is the layman's view.
8. **Not every experiment should be a branch** (section 4).

## 8. Tickets for a Sonnet builder

Rules for every ticket: preview only, no publish; screenshots at 375 and 1366, light and dark, English and Farsi, shown to the
author first; no internal ids or counts on public pages; commit only the files named.

**Before the first slice**

- **V0a. Retention.** `snapshot.sh` and `snapshot_prune.py`: `keep` means labelled by hand; apply the table in section 5;
  warning at 4 GB. Dry run first (`--dry-run` prints what would go); the author confirms before anything is deleted.
- **V0b. Hard links.** Find why `--link-dest` links nothing (test: two builds of the same commit must share nearly all files);
  fix; report the saving. Do not rewrite existing snapshots.

**First slice (V1 to V4): the landing page with live, previous and one experiment**

- **V1. Registry and checker.** `site/versions.yml` with the Landing page rows of section 6 and the labelled releases.
  `tools/versions.py --check` enforces the field rules of section 2. Done when a missing `what` or a dead `try` path fails the build.
- **V2. Versions page, List tab.** `tools/versions.py` writes `/versions/index.html` and the extended `/osos-versions.json` and
  replaces `versions_page.py` in `snapshot.sh` and `build_version.sh`. Groups, tags, filter chips, "Show every build". The old
  button and the cookie switch keep working. Farsi page included, RTL.
- **V3. The experiment page and the bar.** Build `dev/landing-rejected-2026-12-12/` into `/try/landing-five-blocks/` (EN, FA)
  with `noindex`, canonical and the title prefix; check that it needs nothing outside its folder. Add `/try/` to Caddy's
  always-current list. Extend `osos-version-bar.js`: the text of section 3 for `/try/` pages and for snapshots, the tag
  colours, Back to live, All versions. Compare is a link that V5 fills; hide it until then.
- **V4. Topbar control.** "Versions" in `osos-topbar.js`: the menu of section 3, fed by `/osos-versions.json`, "Versions of
  this page" matched on `live_page`. Sheet at 375. Works with JavaScript off as a plain link to `/versions/`.

Done for the slice: from `/en/` the author opens Versions, switches to the previous landing (snapshot), to the five-block
experiment, and back to live, and at every step a bar says where he is.

**Later slices**

- **V5. Compare.** `/versions/compare/`: two panes for path entries, screenshots for snapshots, before and after for text.
  A script that takes the screenshots for an entry into `site/assets/versions/`.
- **V6. Approval.** Dashboard list "Waiting for you" and the endpoint that writes `state` and `decided` and commits only
  `site/versions.yml`; the bar's Approve and Reject on the preview; `public: false` entries left out of the live release in
  `promote_staging.sh`. Then the remaining rows of section 6, after the coordinator has checked them.
- **V7. Rollback.** `promote_staging.sh --rollback <name>`, with the reminder to revert in Git; tested on the preview layout.
- **V8. History tab.** `/api/versions-graph.json` (no author names), the SVG summary at build, the "Show every commit" switch,
  cards, keyboard, the list as the equivalent.
- **V9. Branch experiments.** `tools/experiment.sh start|build|approve|reject <id>`: worktree, `build_version.sh exp/<id>`,
  the merge or the `rejected/<id>` tag, the registry commits filled in. The privacy gate runs before a branch is pushed.
- **V10. When writing opens.** Reasons for and against on an entry through `say/`; `last_call:` shown.
