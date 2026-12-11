# Plan 2026-12-11 (pm): nothing specific in code; ids, projects and lists are data

Spec by claude-fable-5-2 (AI). Not built. Source, the author on 2026-12-11: "those ids stuff shouldn't be
hardcoded... dynamic, scalability". Follows DESIGN 2 (principle 5), 2a (new, this commit), 3, 4, 11a. **[decided]**
= the author can overrule. Counts: `grep` over the 225 code files (`py sh js mjs html astro`), 2026-12-11.

## 1. Inventory, ranked by harm

**H1. The build knows one external project by name.** A second project in its own repository cannot be built
without editing code: the opposite of "projects are packages in their own repos".
- `build-sites.sh:54`, `:67` rsync `/home/al/claude/osos-projects/wlf-propaganda/paper/`; `:158` `PAPER_COMMIT`
  (one commit for "the paper"); `:161` `paper_blocks.py` on the same path.
- `tools/versions.py:16` (path prefix → repository, one entry), `tools/doors.py:26` `EDITOR_PROJECTS`, `:65`,
  `:221`, `:255-256`, `:288`; `publish.sh:59-69`; `tools/build_version.sh:15`; `tools/review_sheet.py:23`.

**H2. One project's content is written into the programs.** 286 project-slug literals in code; the top five
files hold 154: `tools/variant_data.py` 54 (`:30-69` items, chapters, depth, `CASE_FILE`, `FIN_PROJECT`),
`tools/shell_docs.mjs` 34 (`:14-16`, `:30`, `:81` chapter maps), `shell/case.js` 29 (`:6` forge URL, `:42`,
`:128` `p.video === 'wlf-propaganda-en'`, `:261`, `:350`, `:394-396`, `:523`), `shell/shell.js` 20 (`:106-110`
aliases, `:154` chapters), `tools/review_sheet.py` 17 (`:24-26`, `:220-236`). Also `tools/paper_blocks.py:14-16`
(`wlf-paper-(\d)`, one digit: breaks at chapter 10), `tools/llms_txt.py:19-47`, `shell/paper.js:131`, `:177`,
`tools/nav_json.py:109`, `reader/src/pages/[lang]/index.astro:39-51`, `tools/deliverables.py:161`, `:467`,
`tools/check_project.py:177`, `tools/inject_topbar.py:66-67`, `shell/index.html:74`, `shell/case.html:26`.

**H3. Ids are typed by hand, and several schemes collide or have a ceiling.**
- Typed, no tool: deliverables (`D1…` in three projects, `F1…F6` in `video-explanations-farsi/deliverables.yml`),
  options `O-001…` (66 in `dev/options.yml`), questions `A-001…` (23), stories `S-01…` (14), decisions
  `D-001…D-024`, problems and issues `P-00n`, tickets `d1 m2 z8…` in `dashboard/plan.csv`.
- Counters from length: `dashboard/server.py:98` `E-%06d` (n+1), `:552` `V-%03d`, `:627/:649` `I-%03d`, `:227`
  `t<max+1>`. Two writers, or one deleted row, give the same id twice.
- A ceiling: `dashboard/server.py:852` `R-%04d` = crc32 mod 10,000, linear probing. Full at 10,000 results.
- Global in effect: `O-`, `A-`, `S-`, `R-`, tickets live in one `dev/` for all projects (`task-map.yml` maps them
  to a project afterwards). Records are already scoped (`osos/D-001`, `wlf-propaganda/P-001`): keep that.
- One letter, several meanings: `D` decision and deliverable; `P` problem, issue record and plan step (P1–P4);
  `F1` is a deliverable and a different step of PLAN-FARSI-VIDEO; `V0–V4` videos; `S` story and step; `K9` in
  code comments (`build-sites.sh:99`). Plan-step labels are local to one document and are cited bare elsewhere.
- Codes shown to people: `test.open: …/#try/O-017`, evidence "(O-017, A-023)" in deliverables.yml.

**H4. One fact in several places.** The list of projects exists five times: `site/map/graph.yml` `projects:`,
`projects/repos.yml` (21 entries), folders in `site/projects/` (18), `site/projects.md`, `site/myst.yml` (29
lines); `tools/new_project.py` writes four of them. The parts list exists twice by hand: `shell/topbar.js:31-42`
and `shell/index.html:51-60` (with the literal "96 science topics"). Display names: `tools/home_plots.py:59`.

**H5. Lists and numbers that should be queries.** `tools/variant_data.py:511` cost regex
`(six|seven|five|four|eight|…)( hours)` rewrites prose; `review_sheet.py:94` number words; `video/publish.txt`
(stems, no project); `site/finances/<slug>.yml` and `task-map.yml` outside the package; `settings.yml` is one
contract for every project; reader home `index.astro:39` a fixed set of core nodes.

**H6. Machine and deployment.** 25 `/home/al/…` literals in 12 code files (`build-sites.sh` 4, `versions.py` 3,
`finances.py` 3, `publish.sh` 3); 13 distinct ports typed 42 times (`:8094` 11, `:8130` 7, `:3001` 5); the site
host 70 times in 48 files although `SITE_URL` exists (`build-sites.sh:33-34`); `deliverables-actions.js:9`.

**H7. English text used as a key.** `shell/topbar.js:43` `FAPARTS['Basics']` (rename a label, lose the
translation); `task-map.yml` matches tasks by description sentence; `variant_data.py:711` Farsi keyed by a whole
English sentence. Not a fault: the seven doors, record kinds and statuses are fixed vocabulary (DESIGN 3, 4).

## 2. The rule

**R1. Code names kinds, never instances.** A program may say "project", "document", "deliverable", "video". It
may not contain a project slug, an item id, a title, a machine path, a port or the site's host name. Those come
from data files, the registry, or configuration. Tests use fixtures under `tests/fixtures/`.

**R2. Ids are minted, never typed [decided].**
- Form: `<kind>-<6 characters>` (lower-case Crockford base32, no i l o u), for example `dec-7k2q9x`. Kinds are
  words cut to three letters from a list in one file (`dec que pro ide del opt res sto tic`), so one letter never
  means two things again.
- Made by `tools/mint.py <project> <kind> --title "…"`: the first 30 bits of SHA-256 over project, kind, title,
  creation time and author. Deterministic, so a retry gives the same id; the tool checks the project's ids and
  takes two more characters on a clash. No counter, no lock, no clash between branches or forks. Written once
  into the record, never computed again: a new title keeps the id.
- Scope: an id means something only inside its project. The full reference is `<project>/<id>`. Nothing is
  numbered across projects. The workbench's options, questions, results and tickets take a `project` field and the
  same form (today's files become the scope `osos`).
- Project slugs stay readable (DESIGN 3): `new_project.py` makes them from the title and adds `-<4 characters>`
  on a clash. A slug is unique per forge owner (`<owner>/<slug>`, today always `osos/`).
- **People see titles.** A code appears only in an address and under "Copy link". No page, button, plot label,
  video caption or status line shows an id alone. Plan documents cite a step as `<plan file> §<heading>`.
- **Old ids never die.** Every existing id (`osos/D-012`, `F1`, `O-017`, `R-6101`, `P-005`, `S-03`) stays valid as
  it is; nothing is renamed in bulk. A record may carry `aliases: [..]`; one resolver (`tools/ids.py`, used by
  `api.py`, the reader, the MCP server, the dashboard) maps id or alias to the record. When an id does change
  (record moved to another project, project renamed or merged), the old one becomes an alias and its address a
  redirect. Aliases are unique within a project; the build fails on a duplicate.

**R3. A project describes itself; the build loops [decided].** Each package has one `project.yml` at its root (in
its own repository when it has one). It replaces the `project:` front matter and every table in section 1:

```yaml
slug: wlf-propaganda            # with title, short_title ("Propaganda study"), status, part_of, topics
documents:                      # ordered; what the case, the shell, print and llms.txt list
  - {id: wlf-paper-1, file: wlf-paper-1-introduction.md, title: "1 Introduction", number: "1", editor: true}
case: {file: case.yml, langs: [en, fa]}
videos: [{stem: p4-best-en, lang: en, publish: true, part: explainer}]
build: [{step: paper-blocks}, {step: print}]          # named steps the platform offers; no shell text
mirror: {paths: [...], exclude: [...]}                # was projects/repos.yml
finances: {ledger: finances.yml, settings: {}}        # overrides of the platform defaults, per project
aliases: {terms: ["Woman Life Freedom"], addresses: ["/en/print/", "/en/history/propaganda/"]}
```

The registry is one small file, `projects/registry.yml`: slug → where the package is (a folder here, or a
repository, ref and folder, as `osos/wlf-propaganda`, `main`, `paper/`). It holds no other fact. `tools/registry.py` reads it and the manifests and is the only way
code learns which projects exist (`list`, `get <slug>`, `sync` for external sources, `where <path>`). At a
million projects the file becomes a query to the forge (repositories with a `project.yml`) and builds run per
project; the interface stays. A build step is a name from a fixed list of the platform, never shell text.

**R4. A list on a page is a query plus a limit.** Projects, parts, cases, videos, costs, "core" nodes: each comes
from the registry, the graph or a generated `api/*.json`, sorted by a stated rule, cut at a stated number, with
a way to the rest (search, topic, neighbours; PLAN-PROJECTS section 2). The fixed parts of the platform (the ten
rows of "All parts") are one data file, `site/parts.yml` (`id`, `href`, `count:` as a query); labels and their
translations are keyed by `id`. A number in prose is a placeholder (`{hours}`) filled and checked by the build.

**R5. One place for the machine.** `osos.env` (not in Git; `osos.env.example` is) holds `SITE_URL`, `FORGE_BASE`,
`PROJECTS_DIR`, ports. `tools/conf.py` and `tools/conf.sh` read it; defaults are relative to the repository.
Browser code uses `location.origin` and a generated `/api/site.json`.

## 3. Migration, safest first

One builder task per step. Common acceptance for M1–M5: `diff -r` of staging `html/` before and after shows only
timestamps and commit hashes; `check_case.py`, `check_project.py --all`, `doors.py`, `mcp/test_server.py` pass.

| Step | What | Acceptance |
|---|---|---|
| **M0 checker** | New `tools/check_hardcoding.py` and `tools/hardcoding-allow.txt`. Scans code files outside data folders (`site/ projects/ locales/ dev/*.yml docs/ tests/fixtures/`) for: registered slugs and document ids; id literals of every known scheme; `/home/`; `host:port`; the site host. Ratchet: today's count per file and rule is the baseline (`tools/hardcoding-baseline.json`); a higher count or a new file fails. Allow-list lines are `path  pattern  reason`. | Runs in `build-sites.sh` step 0 after `ux-lint`. Adding `'wlf-propaganda'` to any tool fails the build with file and line. The baseline may only shrink (the checker rejects a raised number). |
| **M1 configuration** | R5. Replace the 25 paths, the typed ports and the host in tools and scripts. | Rules `/home/`, `host:port`, host: baseline 0 outside `tools/conf.*`. A build with `PROJECTS_DIR` set to a copy elsewhere succeeds. |
| **M2 manifest and registry** | `project.yml` for the 18 folders and the external package, written by a one-off script from the graph, `repos.yml` and front matter. `registry.py`. First only a check: the five lists of H4 agree with it. Then `graph.yml projects:`, the `myst.yml` lines and `repos.yml` are generated (header "generated, do not edit"); `new_project.py` writes the manifest and one registry line. | `registry.py list` = the graph's projects today. `idea_map.py --check` unchanged. `check_project.py` requires `project.yml`. |
| **M3 build loop** | H1: `registry.py sync` replaces the rsync lines; commits per project go to `api/projects.json`; `versions.py`, `doors.py`, `publish.sh`, `build_version.sh` ask the registry. | A fixture project in a second repository (`tests/fixtures/ext-project`) builds, gets doors, history links and a push, with no code change. |
| **M4 documents, case, videos** | H2. (a) Python and `shell_docs.mjs` read `documents`, `case`, `videos` from manifests and put them in `content.json`; (b) `case.js`, `shell.js`, `paper.js` read them from `content.json`. `video/publish.txt` is generated from `videos[].publish`. | Slug rule: baseline 0 in the files of H2. The fixture project with a two-chapter paper and a case renders at `/en/case/<slug>/` with paragraph links. A tenth chapter works. |
| **M5 lists** | R4: `site/parts.yml` feeds the top bar and the home; `short_title` replaces `home_plots.py:59`; `{hours}` placeholders replace `variant_data.py:511`; Farsi labels keyed by id; `llms.txt` and the reader home from the registry and graph; ledgers move into packages (old path read as fallback for one release). | Changing a label in one file changes both places and keeps its Farsi text. The wiki count on the home equals the number of wiki pages. |
| **M6 ids** | R2: `mint.py`, `ids.py`, `aliases`. Dashboard and `deliverables.py` mint through it; `R-`, `E-`, `V-`, `I-`, `t` counters go. Pages and the dashboard show titles; `test.open` becomes a relative address. | 100,000 mints in one project: no clash, none typed. A recorded list of every id and address of today (`tests/ids-2026-12-11.txt`, written before the step) resolves, each to the same record. |
| **M7 strict** | The baseline file is deleted; only the allow-list remains (expected: `tests/`, `mcp/test_server.py`, `variants/` history, design vocabulary). | The checker fails on any slug, id, path, port or host in code. |

**What must not change for readers.** Every address that works today works after every step, as the same page
or a redirect: `/en/case/<slug>/` and its fragments (`#5.86`, `#doc:<id>`, `#cost`, `#say:<part>`),
`/en/projects/<slug>/`, `/en/<slug>/`, `/en/records/<scope>/<id>/`, decision anchors (`#d-001`),
`/en/print/#ch<n>`, `/en/history/…`, `/git/osos/<slug>`, `/variants/video/<stem>.mp4`, `/llms.txt`, the MCP ids.
Project slugs and existing record ids are not renamed. Texts on pages do not change in M0–M5.

## 4. Who is touched (for the coordinator)

| Running work | Its files this plan changes | Step | Sequence |
|---|---|---|---|
| Home builder (PLAN-HOME) | `shell/index.html` (`#parts`, case link `:74`), `tools/home_plots.py:59`, `shell/topbar.js:31-43`, `video/publish.txt` and `video/*/run*.sh` | M5, M4 | After the home builder has shipped. Until then it keeps the two parts lists equal by hand. |
| Deliverables builder | `tools/deliverables.py:161`, `:467`, `tools/deliverables-actions.js:9`, every `deliverables.yml` (ids, `test.open`), project pages | M1, M6 | M6 last of all. New deliverables keep the typed form until `mint.py` exists; no bulk rename ever. |
| Projects page (PLAN-PROJECTS P1–P3) | `tools/project_pages.py`, `reader/src/components/Article.astro`, `site/projects.md`, `site/myst.yml` | M2 | P1 first, then M2: P1 makes `projects.md` generated, M2 gives it the registry as its source. |
| Nobody now | `build-sites.sh`, `publish.sh`, `versions.py`, `doors.py`, `variant_data.py`, `shell_docs.mjs`, `case.js`, `shell.js`, `paper.js` | M0–M4 | Order M0 to M7. M0 (new files, one line in `build-sites.sh`) and M1 can start today beside the builders. M3 and M4 need a quiet build: one builder, no parallel edits of `shell/` or `variant_data.py`. |

## 5. Needs the author

(1) The id form of R2: codes stop being readable in order; accepted, since people see titles? (2) May a manifest
live only in the project's own repository, so a title change arrives at the next sync (a copy here = second source)?

Decided by the coordinator (2026-12-11, author's rule: non-blocking decisions are made, not asked; the author may override):
(1) yes, hash ids; people see titles, codes need not read in order. (2) yes, the manifest lives only in the project's
own repository; the build reads it from the synced copy, never from a second hand-kept file.
