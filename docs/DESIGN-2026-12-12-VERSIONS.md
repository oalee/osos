# Versions: switching each page between live, previous versions and experiments

2026-12-12. AI draft (claude-fable-5-2), not reviewed by a person. Design only: nothing here is built or published.

What the author asked (in proper English, not word for word):

- I want to select different versions on the platform: the experiments you run, and a few older versions. I can switch, for
  example, the landing page to a previous version, or to a suggestion that needs my approval. Each is clearly tagged.
- Versions work page by page (Knowledge, Projects, Landing, People, Platform, Ideas, the video pages), and can be mixed: the
  previous landing with the live Projects page. Whole-site versions stay as one option.
- The selection is on the live site too, for everyone, not only in the preview.
- Approvals stay in the dev dashboard, on my machine. The live site gets a read-only view of what is waiting and what was decided.
- Even the Git history can be displayed as a graph.

## 0. What exists, and what was measured today

- `promote_staging.sh` copies staging to `releases/<time>` (newest 3 kept) and flips the `live` symlink. `snapshot.sh` freezes
  the same build as `snapshots/<name>/` plus a `<name>.json` record (date, commit, message, keep).
- `/versions/` lists every record. "View the site as it was" sets the cookie `osos_version`; Caddy then serves the whole site
  from that snapshot and `osos-version-bar.js` shows a bar with "back to today". This is already public.
  `build_version.sh <commit>` rebuilds any commit into a snapshot on the author's machine.
- `/variants/a|b|c/` (option O-001, closed) is the only experiment served under a path.
- `dev/options.yml` and the dev dashboard (`dashboard/server.py`, local, no sign-in) are where the author picks today.
- **Measured.** Snapshots: 59 records, 22 stored, 3.8 GB, 170 to 193 MB each. Releases: 846 MB. Disk 87% full, 40 GB free.
  One page is small: the landing is 44 KB of HTML per language plus its own CSS and JS; Projects is 560 KB.
- **Two faults** (ticket V0). The hard-link saving in `snapshot.sh` does not work: the newest snapshot has 4,942 files and none
  is linked to the one before (likely cause, not verified: `rsync -a --link-dest` links only when modification times match).
  And all 22 stored copies are marked `keep`, so nothing is pruned. With 18 publishes in two days that is about 1.7 GB a day.

## 1. What a version is

**The unit is a page** (or a feature that is one page). The whole site is one more "page" in the same list.

| `kind` | Meaning | `state` |
|---|---|---|
| `release` | a page, or the whole site, as it was live at one time | `live`, `previous` |
| `experiment` | a variant of a page, built to be tried | `open`, `awaiting`, `approved`, `rejected` |

A proposed change with no page of its own (a wording fix, a voice, a script) is **not a version**. It is a decision waiting in the
dashboard (section 4). This keeps the switcher to things one can switch to.

Tags, always a word and never colour alone. An experiment shows two, for example "Experiment · Rejected":

| Tag | When |
|---|---|
| **Live** | what the public gets at the page's normal address |
| **Previous** | an older release of the page or site |
| **Experiment** | every entry of kind `experiment`, in any state; the tag stays after the decision |
| **Awaiting the steward's approval** | state `awaiting`; "Awaiting your approval" in the local dashboard. A link to its dashboard entry, not a button |
| **Approved** | the steward said yes. It becomes **Live** only at the next publish: deciding and publishing are two steps |
| **Rejected** | the steward said no; the reason is shown and the entry stays as a record |

Fields of an entry in `site/versions.yml` (experiments are written by hand; releases are added by the build):

```yaml
- page: landing                  # a key of site/pages.yml
  id: five-blocks                # with page, the address /v/landing/five-blocks/
  kind: experiment
  title: The landing page in five blocks
  what: One plain sentence saying what it is.
  changed: One or two plain sentences saying what differs from live.
  by: {kind: ai, name: claude-sonnet-5-5}            # or {kind: person, name: the author}
  date: 2026-12-12
  state: rejected
  decided: {by: the author, date: 2026-12-12, reason: "The previous version was better."}   # copied from the dashboard
  decision: O-018                # the dashboard item; never printed; becomes a link to /en/dashboard/#<slug>
  commits: {from: 5798567, tip: ac4696e, merged: null, ended: 83ee491}   # links and the graph
  shots: {desktop: ..., phone: ...}
  public: true                   # false = preview site only
```

## 2. Where versions live and how they are served (static, no writing)

**Pages.** `site/pages.yml` names the main pages: key, title, the addresses that make it up (English and Farsi), and its own
files (for the landing: `en/index.html`, `fa/index.html`, `_app/landing-v3.css`, `_app/landing-v3.js`, its pictures).

**Per-page store.** `site/_build/pages/<page>/<version>/`, served at **`/v/<page>/<version>/`** (one Caddy rule; outside
`releases/` so it is not copied at every publish, and never taken from inside an old snapshot).

- *Releases of a page:* at promote, `tools/page_versions.py freeze` hashes each page's files (build stamps removed). Only when
  the hash differs from the newest stored version does it store a new one, named `<date>-<commit>`. A page that did not change
  costs nothing. The first run back-fills from the stored snapshots, so each page starts with its real previous versions.
- *Experiments:* the same tool takes a folder or a build (`freeze --from <dir> --id five-blocks`). The source is a commit on
  main that adds the variant, or a branch (section 5).

**Assets: the page carries its own files, the shell stays live.**

- Copied into the version, and their addresses rewritten to the copy: the page's HTML, its own CSS and JS, its pictures.
- Left live, never copied: the topbar and version bar (`/assets/osos-topbar.*`, `/osos-version-bar.js`), so the control and the
  bar work the same on every version and a fix reaches all of them; and large shared media (the videos).
- Risk, accepted and stated: an old page meets today's topbar. The topbar is small and self-contained, so this is the safe side;
  the opposite (old shell, no Versions control) would trap a visitor in an old version.
- App pages are the exception. The Explorer workspace and the Knowledge reader need a script bundle and data (`api/*.json`,
  15 MB). Their versions carry both, and cost megabytes, not kilobytes. Until V8 they are offered as whole-site versions only.

**Mixing.** Links inside a stored page point to the normal addresses, so the rest of the site stays live: opening the previous
landing and clicking Projects gives the live Projects page. Nothing is remembered by default; the address says what you see, so
a shared link shows the same to everyone. For the author's use, the bar has "Keep this version for this page on this device":
the choice is stored in the browser (`localStorage`, one entry per page), and the topbar script on the live page then sends
that browser to the chosen version. The bar still shows on every such page, and "Back to live" clears the choice.

**Whole site.** Unchanged: the cookie switch to a snapshot, listed under the page "Whole site".

**On the live site, for everyone.** `/v/…` and the snapshots are plain files, so the switch works with writing off. Every
non-live view has: the bar, which cannot be dismissed; "Experiment:" or "Previous version:" at the start of `<title>`;
`<meta name="robots" content="noindex">`; `<link rel="canonical">` to the live page; no entry in the sitemap, the search index or
the MCP data. Snapshots served by cookie keep the live address, so they get a `X-Robots-Tag: noindex` header from Caddy when the
cookie is set. Entries with `public: false` are not copied to the live store.

## 3. The UX

**Topbar control.** "Versions" in the topbar of every page (`osos-topbar.js`; stays live, see above). The script finds the page
key from the address (live address or `/v/<page>/…`) and reads `/osos-versions.json`:

```
Versions of this page: Landing
  ● Live                                       you are here
  ○ Before the picture · 11 December           Previous
  ○ The landing page in five blocks            Experiment · Rejected
  ○ The video part by part                     Experiment · Awaiting the steward's approval
Whole site as it was…            All versions →
```

At 375 px it is an item in the existing menu and opens as a sheet. With JavaScript off it is a link to `/versions/`. A page
with no other version shows "Live · no other versions yet" and the two links.

**The bar on any non-live view** (the existing script, extended):

```
You are viewing: Experiment: The landing page in five blocks · Rejected · not the live site   [Back to live] [Compare] [All versions]
```

**Compare.** `/versions/compare/?page=landing&a=live&b=five-blocks`: the two names with tags and the `changed` sentence; two
panes side by side at the same width, with a 375 / 1366 switch; on a phone two tabs, not two columns. Whole-site snapshots
cannot be shown in two live panes (one cookie per browser), so they are compared by stored screenshots. The screenshots also
serve the rule that the author sees a first-impression change before it is published.

**The Versions page** (`/versions/`), tabs **List** and **History**.

*List.* One block per page, in the topbar's order, then "Whole site". In each: Live, Awaiting, open Experiments, Approved,
Rejected, Previous. A row has the tags, title, `what`, "Changed: …", "Made by … (AI) · date", the decision and reason, a
thumbnail, and Try, Compare, "The change in Git". "Whole site" shows published and labelled releases; "Show every build" opens
the other records. Filter chips for the tags. No ids, no counts.

*History, the graph.*

```
  ●  12 Dec  Published: the workspace for ideas, knowledge and projects      Live
  ●──╮  Landing: the picture of open science                                 Experiment · Approved   (returns to the line)
  ●──╯
  ●──✕  Landing: five blocks                                                 Experiment · Rejected   (ends)
  ●  11 Dec  Published                                                       Previous
```

- One line, time running down, newest first, also on a phone. Releases are points on the line; a ring means "stored, can be
  opened". An experiment leaves the line and returns (approved and merged) or ends at a cross (rejected). A filter by page.
- **For a layman:** releases and experiments only, each with words. A switch, "Show every commit", adds every commit as a small
  point with its subject. A click opens a card: the List row, with Try and "The change in Git". The List is the text equivalent;
  arrow keys move between points; no animation.
- **Where:** the static Versions page, not the Explorer workspace. The workspace is for ideas, knowledge and projects, and
  answer 4 in `docs/ANSWERS-2026-12-12.md` records that the old map's commit timeline was judged to miss the point there. No d3
  is needed: the history is nearly a straight line (407 commits, 3 merges), so the summary is an SVG written at build, and the
  commit view is a short script drawing the same shapes. If it is wanted in the workspace later, the JSON is ready.
- **Data:** `/api/versions-graph.json`, written at build from `git log --first-parent` (hash, date, subject, parents; **no author
  names or e-mail addresses**), the snapshot records and the registry.

## 4. Approval: in the dev dashboard only, with a public read-only view

**The author's decision.** Approve and reject happen in the local dev dashboard, in the `dev/options.yml` pattern. The switcher
has no approve buttons anywhere; a pending entry links to its dashboard item.

- Every pending approval is one item in `dev/options.yml` (the choices are the real alternatives, or "approve", "reject", "not
  yet"). The dashboard writes the pick as it does now. A version's `state` and `decided` are read from its item at build, so no
  decision is stored twice. New field on an item: `version: landing/five-blocks`.
- Not the `say/` service: it takes anonymous messages and cannot know one comes from the steward (D-040).
- **When writing opens:** readers add reasons for or against through `say/`, moderated, shown under the item. The decision
  stays with whoever D-040 names; if that becomes consent, the item shows the last-call date. Nothing else changes.

**The public view is feasible, as a separate static export.** The dashboard page itself cannot be published: it is one local
application that calls its own write API and mixes in tickets, questions, costs and instructions. But its data is YAML, so
`tools/dashboard_export.py` writes a static page at build: **`/en/dashboard/`** and `/fa/dashboard/`, linked from Versions and Platform.

- First line: "Only the steward decides, on his own machine. This page shows what is waiting and what was decided. Nothing here
  can be clicked to decide."
- Two lists: **Waiting** and **Decided** (newest first). Per item: title, the goal sentence, the choices (name, summary, pros,
  cons), which choice work proceeds on meanwhile and that it is an AI default, who made it (AI model or person), the date; once
  decided: the choice, the date, "the author", and a reason. Links: Try and Compare when the item has a public version.
- **Shown only by allow-list** (a new field is hidden until added to the list). **Hidden:** item ids, the account name on
  picks (printed as "the author"), raw feedback notes (unedited words; only an edited `reason_public` is printed), local paths
  and `127.0.0.1` addresses, audio and video not cleared for publication, and every other dashboard file (tickets, questions,
  instructions, activity, costs, events). `publish: title-only` on an item prints the title and state alone; `publish: false`
  leaves it out. The privacy gate runs on the written page.
- Listing an item is not publishing its content: a pending first-impression change is listed with words, and its Try link and
  screenshots appear once the author has seen them (`public: true`).

## 5. Git: how an experiment becomes live, rollback, and branches

**Becoming live.** (1) The author picks "approve" in the dashboard: one commit to `dev/options.yml`. (2) The change: for a
branch, `git merge --no-ff exp/<id>` into main; for a variant on main, a commit that moves it to the page's live address. (3)
The normal `./publish.sh`. At that promote the freezer stores the old page as **Previous** and the entry shows **Live**.
Rejected: the pick with its reason; a branch gets the tag `rejected/<id>` and is deleted, so the graph can still draw it.

**Rolling back.** One page: a revert commit, then publish (the previous version stays viewable meanwhile at `/v/…`). The whole
site: the switch exists (the `live` symlink) but not the command, since only 3 releases are kept and a snapshot has no
`variants/`. Ticket V9: `promote_staging.sh --rollback <name>`. A rollback does not change Git, so a revert must follow or the
next publish brings the change back. Shown to the author on the preview only; no public trigger.

**Real branches: not needed for the graph, worth it for some experiments.** The registry's `commits` block draws a branch that
splits and returns or ends, also for experiments committed to main in sequence (every one so far; they cannot become branches
without rewriting public history). Moving all work to branches would cost: a `git worktree` per experiment, a build per branch,
merge conflicts in generated files that nearly every run touches (`locales/*.po`, `site/finances/*.yml`), the privacy gate on
every pushed branch, and a rule for who merges. Rule proposed: a variant that only adds files stays on main; an experiment that
changes a page in use goes on `exp/<id>`, so main stays publishable and rejecting is deleting a branch (the five-block landing
needed the revert 83ee491).

## 6. Retention and disk

| What is kept viewable on the live site | Number | Cost |
|---|---|---|
| Page versions, ordinary pages | 10 per page, plus every experiment | under 1 MB each; 7 pages x 10 is under 70 MB |
| Page versions, app pages (Explorer, Knowledge) | 5 per page | about 15 to 45 MB each until unchanged files are shared; measure in V8 |
| Whole-site versions | newest 3 published, 1 per week for two months, then 1 per month, up to 6 labelled | 170 to 210 MB each: N cost N x 0.19 GB; about 10 is 2 GB |
| Whole-site experiment builds | 2 at a time, while open | 0.4 GB |
| Releases for rollback | newest 3, as now | 0.6 GB |

Target under 3.5 GB (3.8 GB plus 0.85 GB now), warning at 4 GB (now 10). Everything else keeps its record and is rebuildable
from Git. Page versions make most whole-site copies unnecessary: that is the main saving. `keep` stops meaning "published" and
means "labelled by hand". If the hard-link fault is fixed, unchanged files cost nothing and the budget holds several times more.

## 7. Seed list for day one

**Versions** (`site/versions.yml`):

| Page | Entry | Tags | Served |
|---|---|---|---|
| Landing | The picture of open science (430c9db) | Live | `/en/` |
| Landing | The landing before the picture | Previous | `/v/landing/…` from the snapshot before 5798567 |
| Landing | Five blocks (5798567, ac4696e; undone by 83ee491) | Experiment · Rejected, reason given | `/v/landing/five-blocks/` from `dev/landing-rejected-2026-12-12/` |
| Landing | V3 previews B (Closed/Open) and C (the video part by part), 4156b64 | Experiment · Rejected (A was chosen) | screenshots; rebuildable |
| Ideas / Explore | The workspace like Obsidian's (98c30fb; D-041 is "proposed") | Live · Awaiting approval | live; previous = whole site before 36721e5 |
| Projects | Five topic groups (75fa31f) | Live · Awaiting approval | live; previous Projects page from a snapshot |
| Core experience | A side by side, B map, C workbench (O-001) | Experiment · A Approved as base, B and C Rejected | `/variants/a|b|c/` |
| Whole site | Labelled published releases, 9 to 12 December | Previous | cookie switch |

**Waiting in the dashboard** (items in `dev/options.yml`, shown on `/en/dashboard/`; not versions):

| Item | Public view |
|---|---|
| Propaganda series: three layman scripts and the preview of part A (127ef4b) | listed; scripts as text; the video stays on the preview |
| Farsi voice: the audition of 2026-12-12 (88cd488), beside the current pick O-017 | listed; clips only for voices that may be published |
| Causal words in the thesis: ten sentences, before and after; the page's title question (answer 6) | listed, title only until the author agrees (his own text) |
| Principles: three wrong and four weak assignments, merging two principles, the vision's title (answer 7) | listed with before and after |
| Appendix D: the quoted posts replaced by paraphrase, removed, or a composite | title only. A before-and-after would publish the posts again |

The coordinator checks both lists against what it holds. Answers applied "as defaults" in 18f6be5 are Decided only if the author
did decide them; otherwise Waiting, marked as an AI default.

## 8. Pushback

1. **Extend, do not rebuild**: `/versions/`, the cookie switch and the bar exist and are public. **Fix retention first** (V0).
2. **Live and approved have drifted apart.** The workspace and the Projects grouping are live while their decisions are
   "proposed". The page will say "Live · Awaiting approval". The fix is the process: do not publish what awaits approval.
3. **The public dashboard is the riskiest part.** `dev/options.yml` was written as a private working file (account name, raw
   notes). Hence the allow-list, `reason_public` and the privacy gate; every existing item needs one read before the first export.
4. **Page versions with a live shell can look slightly wrong** when the shell changes. Accepted: the alternative costs 190 MB a
   version or traps visitors. App pages do not fit the page model cheaply and come later.
5. **Remembered choices are off by default**: a visitor who forgets a stored choice would take an old page for the site.
6. **The graph is a second tab, not the way in**, and **not every experiment should be a branch** (section 5).
7. **The first slice doubled** with page versions, the live switch and the public dashboard. It is still one page end to end.

## 9. Tickets for a Sonnet builder

Every ticket: preview first, no publish; screenshots at 375 and 1366, light and dark, English and Farsi, shown to the author;
no internal ids or counts on public pages; commit only the files named.

**First slice: the Landing page, on the live site**

- **V0. Retention and hard links.** Find why `--link-dest` links nothing and fix it (two builds of one commit must share nearly
  all files). `keep` = labelled by hand; the table in section 6; warning at 4 GB. `--dry-run` first; the author confirms deletions.
- **V1. Registry and pages.** `site/pages.yml` (all main pages; own files filled for Landing) and `site/versions.yml` with the
  Landing rows of section 7. `tools/versions.py --check`: required fields, every address exists, every commit resolves.
- **V2. Page store.** `tools/page_versions.py freeze` (hash, store on change, rewrite own-asset addresses, add title prefix,
  `noindex`, canonical), called from `promote_staging.sh`; back-fill Landing from the stored snapshots; the five-block
  experiment from `dev/landing-rejected-2026-12-12/`. Caddy: `/v/*` from `_build/pages`; `X-Robots-Tag: noindex` when the
  version cookie is set. Done when a stored landing opens with no request to a missing file.
- **V3. Versions page, List tab.** `tools/versions.py` writes `/versions/` (EN, FA) and the extended `/osos-versions.json`, and
  replaces `versions_page.py`. Blocks per page, tags, chips, "Show every build". The cookie switch keeps working.
- **V4. Bar and topbar control.** The bar text and tag colours of section 3 on `/v/` pages and snapshots; "Versions" in the
  topbar with the menu for the current page; sheet at 375; plain link without JavaScript. Compare hidden until V6.
- **V5. Public dashboard, read-only.** `tools/dashboard_export.py`: allow-list, `publish`, `reason_public`, `/en/dashboard/` and
  `/fa/dashboard/`, the first line of section 4, the privacy gate on the output. Pending versions link to their item. The
  builder lists every field it prints for each existing item; the coordinator reads that list before the page is shown.

Done for the slice: on the live site anyone opens Versions on the landing, switches to the previous landing and to the
five-block experiment and back, a bar says where they are at every step, and `/en/dashboard/` shows what waits for the author.

**Later**

- **V6. Compare** page and the screenshot script. **V7. The other ordinary pages** (Projects, People, Platform, video pages) and
  "Keep this version for this page on this device". **V8. App pages** (Explorer, Knowledge) with bundle and data; measure first.
- **V9. Rollback** command. **V10. History tab:** graph JSON (no author names), SVG summary, "Show every commit", cards, keyboard.
- **V11. Branch experiments:** `tools/experiment.sh start|build|approve|reject <id>`. **V12. When writing opens:** reasons for
  and against on a dashboard item through `say/`; the last-call date.

## 10. What V7 and V8 built, and what it cost (measured 2026-12-13)

Every page of `site/pages.yml` now has its own files, so every page has versions: Landing, People, Platform, Projects, Knowledge,
Ideas and the Video pages. Nothing depends on MyST: the store works on the built HTML, scripts and data only.

- **Ordinary pages** (Projects, Video pages): the HTML, its page style and script, and the data file the page reads
  (`api/projects-rows.json`). Under 150 KB a version.
- **App pages** (People, Platform, Knowledge, Ideas: one Explorer app, four pages): the script bundle, the style, the HTML and
  `api/*.json` are stored per version under `/v/<page>/<version>/explore/` and `/v/<page>/<version>/api/`. The bundle's
  `"/api/..."` addresses are rewritten to the copy, so each version reads its own data (checked in a browser: no request goes to the
  live `/api/`, except the top bar's own `doors.json`, which stays live on purpose). `api/versions/` (15 MB, the per-publish history
  that the app does not read) is left out.
- **Hard links.** A stored file of 1 KB or more whose content is already in the newest stored version of any page is a hard link,
  not a copy. The four app pages share one set of data files, and so do successive versions. Only the rewritten bundle (150 KB)
  and the HTML are always new.
- **Retention.** At most 5 unlabelled releases per page; a version named in `site/versions.yml` and every experiment stay. The
  freezer prunes automatically after each freeze (`page_versions.py prune`), without asking.

| Stored per version | Measured |
|---|---|
| Ordinary page (Projects, Video pages, Landing) | 50 to 130 KB |
| App page, data unchanged since the last stored version | about 150 KB (the bundle with the copy's data address) |
| App page, all data files changed | about 2.3 MB |
| Four app pages x 5 versions each (20 versions) | 12.8 MB in all, about 0.65 MB a version |
| Whole page store now (7 pages, 5 versions each, plus the landing's named ones) | 14 MB |

So the "15 to 45 MB each" guessed in section 6 is wrong: with `api/versions/` left out and unchanged files linked, an app version
costs 0.15 to 2.3 MB. Seeded from the five snapshots that still exist (12 December); older whole-site copies are gone, so
earlier history exists only for the landing. Project records and ladders now exist for Landing, Platform (OSOS platform),
Knowledge (Human knowledge tree) and Ideas (OSOS ideas). **Follow-up:** People, Projects and Video pages have no project record
yet; each needs a Git repository and a README (rule: every project has Git).
