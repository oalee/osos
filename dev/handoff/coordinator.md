
## From E
- projects/repos.yml, entry `localization-farsi`: its paths list still names `site/projects/wlf-propaganda/case.fa.yml`, which is now at `osos-projects/wlf-propaganda/paper/case.fa.yml` (a different repo, wlf-propaganda's own). Please drop that path from the entry (E may not edit the file again). The stale copy in site/projects/wlf-propaganda/ can be deleted; E was not allowed to delete it.
- Chatterbox-Persian (CrispASR prebuilt binary) was not run: the permission system refused to run a downloaded third-party binary. MOSS-TTS-Nano-Persian was run; results in RESULTS.md. No more new voices per course correction.

## From builder-k678 (K6, K7, K8)
- K7, `/versions/` top bar: NOT done (tools/versions_page.py belongs to another builder). Needed: the shared top bar (assets/osos-topbar.*, as on the other English pages) on `/en/versions/`, same as the history and print pages. Also the title text "OSOS ›" on that page should be the top bar, not a bare link.
- K8, Forgejo restart (lead): copy `deploy/forgejo/templates/custom/` to the Forgejo custom directory as `custom/templates/custom/`, then restart the Git service. Until then the "‹ OSOS" strip and project line do not show. Check after restart on one repo page (`/git/osos/wlf-propaganda`) and one commit page.
- K8, mirrors (lead): nothing was pushed. The README of each mirror now starts with its doors line, which is read from `site/_build/html/api/doors.json` (tools/doors.py, K1). Run `tools/mirror_projects.py` after the next build to refresh the READMEs; without doors.json the line shows only the project home link.
- K6/K8 dependency: the people page and the Forgejo project line link to `/en/projects/<slug>/` (K2). Until K2 is live those links do not work yet.
- K6/K7 verification: the reader was not built (no reader build run; build.lock was present and reader/build.sh uses docker and deletes its output dir). Needs one reader build by the lead to check: record and question pages' Home link (no `/en//`), proposal "Answers the problem" line, people page links, chapter 5 title. The history site build was run into a scratch folder and checked; the print page fix was checked on a scratch copy.
- K7 "Part of" points to `/en/projects/wlf-propaganda/` for all history pages; if the history of ideas should belong to another project, change `variants/history/build-en.sh` only.
- Print page: the "Online: https://…/en/#/osos/wlf-propaganda" line in the printed header still names the old shell address; only the "Read online" link was changed (tools/inject_topbar.py). The print page source is tools/shell_docs.mjs, not touched.

## Deliverables (B4, from the deliverables builder, 2026-12-11)
- Each cycle, before new work: `python3 tools/deliverables.py list --status sent_back` (same list in `/api/status` under `project_deliverables.sent_back`; the To do tickets are in plan.csv). After rework the agent runs `tools/deliverables.py ready ...` again with new evidence. Agents never approve; the verifier does on `http://127.0.0.1:8094/en/projects/<slug>/#deliverables`. Needs a `./build-sites.sh --only shell` to refresh the page.
- Hand-off for the finance owner: `site/finances/video-explanations.yml` does not exist, so `tools/check_project.py video-explanations` reports Finances missing (I may not touch site/finances/**).
