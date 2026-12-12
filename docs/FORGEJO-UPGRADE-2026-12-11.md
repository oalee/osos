# Git host upgrade, 2026-12-11: Forgejo 9.0.3 to 15.0.13 (long-term support)

Infrastructure gap 3 of `docs/CRITIQUE-2026-12-11-B.md`. Written before anything was changed; the results are at the end.

## What runs where

- Container `osos-forge`, started by hand with `docker run` until today (no compose file). From now on: `deploy/run-forge.sh`, with the exact image tag pinned in it.
- Image before: `codeberg.org/forgejo/forgejo:9` = 9.0.3+gitea-1.22.0 (released 2024-12-12, out of support since early 2025). Kept locally under the extra tag `codeberg.org/forgejo/forgejo:9.0.3-pre-upgrade`.
- Data: the Docker named volume `osos-forge-data`, mounted at `/data`: repositories in `/data/git/repositories` (27), the SQLite database `/data/gitea/gitea.db` (schema version 303), settings `/data/gitea/conf/app.ini`, custom templates `/data/gitea/templates/custom/` (same files as `deploy/forgejo/templates/custom/`).
- Reachable at `127.0.0.1:3001` only; public read-only as `https://ososcience.duckdns.org/git/` through Caddy (`deploy/go-live.sh`). SSH is off. One user (the admin), one organisation, 27 repositories, 0 issues, no Forgejo-side push mirrors (the per-project mirrors are pushed by `tools/mirror_projects.py`).
- Login for pushes is the admin name and its secret over HTTP (publish.sh, mirror_projects.py). No access tokens are in use.

## Supported versions and upgrade path (fetched 2026-12-11)

Sources: <https://forgejo.org/releases/>, <https://codeberg.org/forgejo/forgejo/releases>, <https://forgejo.org/docs/latest/admin/upgrade/>, and the published release notes of 10.0.0 to 15.0.0 in the Forgejo repository (`release-notes-published/`).

- Supported today: **15.0.13** (long-term support, until 2027-07-15) and **17.0.3** (stable, until 2027-01-28). Both released 2026-12-10. Everything else is out of support, including v11 (the earlier long-term version) and v16.
- Target chosen: **15.0.13**. It is supported seven months longer than 17, and it gets only critical and security fixes, which suits a small read-mostly Git record. Going to 17 later is one more step of the same procedure; v18 is due about January 2027.
- Required intermediate versions: **none**. The upgrade guide says to "upgrade straight to the latest released Forgejo version"; the only two-step path is for instances coming from Gitea, which this one is not. Its section "known problematic versions" lists only optional clean-ups for 16 and 17.
- Path taken anyway, as the guide advises for narrowing a failure down: the last release of each series, one at a time, with all checks after each: **9.0.3 → 10.0.3 → 11.0.16 → 12.0.4 → 13.0.5 → 14.0.5 → 15.0.13**.
- Database: Forgejo migrates on start, forward only. An older version refuses to start on a migrated database. Hence rollback = restore the volume.
- Breaking changes in 10 to 15, checked against this instance:

| Version | Breaking change | Here |
|---|---|---|
| 10 | `source_id` filter of the admin users API | not used |
| 11 | SSPI login and Windows files dropped | not used |
| 12 | API login through the URL query removed; `POST .../contents` needs `sha`; command-line errors go to stderr; `TEST_CONFLICTING_PATCHES_WITH_GIT_APPLY` removed | none set or used |
| 13 | Git 2.34.1 or newer needed; Actions workflows checked against a schema; artifact URLs changed | Git is inside the image; Actions not used |
| 14 | start refuses on unexpected SSH `authorized_keys`; stateless CSRF check (an instance on a subpath is no longer protected against other services on the same origin); `admin/hooks` API paginated; commands refuse extra arguments | SSH is off; the origin's other paths are the static site and local-only services, and only the admin can log in; note kept in "Open points" |
| 15 | cookie names changed: everybody logs in again; admin rights removed from repository-specific and public-only tokens; container backward compatibility for `/etc/gitea/app.ini` (rootless images) removed; `ADD_CO_COMMITTER_TRAILERS` removed | one admin logs in again; no tokens; this is the rootful image with `/data/gitea/conf/app.ini` |

- Custom templates (`body_inner_pre.tmpl`, `body_outer_pre.tmpl`): checked after each step that the "‹ OSOS" line and the project line still appear on a repository page.

## Backups made before the upgrade

All in the private backup folder `../osos-backup/` (next to this repository, mode 700, same disk; see `deploy/backup.sh` for what that does and does not protect against).

1. `deploy/backup.sh` run at 2026-12-11 19:39 UTC: `osos-backup-2026-12-11T193935Z.tar` (522 MB; Forgejo's own dump with 27 repositories and the database, plus this repository as a bundle). Its restore test passed: 27 repositories pass `git fsck`, 0 differ from live.
2. Full copy of the volume with the container stopped (19:39:56 to 19:40:06 UTC, ten seconds): `forgejo-upgrade-2026-12-11/forge-volume-9.0.3.tar` (337 MB, 7194 entries), SHA-256 `59c55b1af6b22d7fa806c0c2d95559465b3b54c85bf52e642b6226cb0bc64a12` (also in the `.sha256` file beside it).
3. `forgejo-upgrade-2026-12-11/container-inspect-9.0.3.json`: the full definition of the old container.
4. The old container itself, stopped, as `osos-forge-old-9.0.3` (its definition only; it shares the volume, so it is not a data backup).

The volume copy was opened before the upgrade: unpacked into a scratch volume, started with the 9.0.3 image on another local port, API answered 9.0.3 with 27 repositories, all 27 pass `git fsck`, SQLite `integrity_check` ok, `osos/osos` cloned with the expected last commit. The scratch container and volume were then removed.

Before stopping: `forgejo manager flush-queues` (Flushed) and `forgejo doctor check --all` (28 checks, all OK).

## Rollback, exact steps

Use when a check fails and cannot be fixed, at any step. It returns to 9.0.3 exactly as it was at 19:40 UTC. Anything pushed to the Git host after that moment is lost on the host (it is still in this repository; publish again afterwards).

```sh
cd ../osos-backup/forgejo-upgrade-2026-12-11
sha256sum -c forge-volume-9.0.3.tar.sha256                      # must say OK; stop if not

# 1. stop the upgraded container and keep it aside (do not remove yet)
docker stop -t 60 osos-forge
docker rename osos-forge osos-forge-failed-upgrade

# 2. keep the migrated data too, then empty the volume and put the copy back
docker run --rm --network none --entrypoint tar -v osos-forge-data:/data:ro \
  codeberg.org/forgejo/forgejo:9.0.3-pre-upgrade -C /data --numeric-owner -cf - . > forge-volume-failed-upgrade.tar
docker run --rm --network none --entrypoint sh -v osos-forge-data:/data \
  codeberg.org/forgejo/forgejo:9.0.3-pre-upgrade -c 'find /data -mindepth 1 -delete'
docker run --rm -i --network none --entrypoint tar -v osos-forge-data:/data \
  codeberg.org/forgejo/forgejo:9.0.3-pre-upgrade -C /data --numeric-owner -xpf - < forge-volume-9.0.3.tar

# 3. start the old version again
#    either the kept container (same definition as before):
docker rename osos-forge-old-9.0.3 osos-forge && docker update --restart unless-stopped osos-forge && docker start osos-forge
#    or, if it is gone, a new one from the pinned old image (9.0.3 can also be pulled from codeberg.org):
#    FORGE_TAG=9.0.3-pre-upgrade deploy/run-forge.sh

# 4. check
curl -s http://127.0.0.1:3001/api/v1/version                     # {"version":"9.0.3+gitea-1.22.0"}
curl -s https://ososcience.duckdns.org/git/api/v1/version         # the same
git ls-remote http://127.0.0.1:3001/osos/osos.git refs/heads/main # ad2b968249dce07dc148de3dcd721a2ebd269429 at backup time
docker exec -u git osos-forge forgejo doctor check --all         # all OK
deploy/backup.sh --restore-test
```

If the volume copy is unusable, the second source is Forgejo's own dump inside `osos-backup-2026-12-11T193935Z.tar` (`forge-dump.zip`: `repos/`, `forgejo-db.sql`, `app.ini`, `data/`); restoring from it follows <https://forgejo.org/docs/latest/admin/setup/backup/> and must be done with a 9.0.3 container.

Then set the default tag in `deploy/run-forge.sh` back to `9.0.3` and commit, with the reason.

## Checks after every step

1. API version, local and through the public `/git/` path, equals the step's version.
2. 27 repositories, same names, same visibility; for each, `HEAD` and the hash of all refs equal the values recorded before the upgrade.
3. `git clone` of `osos/osos` and `osos/wlf-propaganda` works; the last commit equals the recorded one; the host's `main` is an ancestor of the local `HEAD` (the local repository has commits that are not published yet).
4. Issues: count and titles per repository equal the record (0 issues exist; the issues page answers 200).
5. `tools/mirror_projects.py --run <one slug>` succeeds.
6. Public path: `https://ososcience.duckdns.org/git/`, a repository page, the issues page and a stylesheet answer 200; `git ls-remote` through it works.
7. The push address of `publish.sh` (admin name and its secret over HTTP to `127.0.0.1:3001`) answers `git ls-remote` for both repositories. Nothing is pushed by the check except the one mirror of check 5.
8. The custom "‹ OSOS" header and project line appear; the container log has no error line; at the end `forgejo doctor check --all`.

## Result (2026-12-11, 19:42 to 19:46 UTC)

**9.0.3 → 15.0.13, done; no rollback was needed.** The Git host was down for about ten seconds for the volume copy and a few seconds at each of the six restarts.

| Step | Version | Started | Checks 1 to 8 |
|---|---|---|---|
| 1 | 10.0.3 | yes, database migrations ran | all pass |
| 2 | 11.0.16 | yes | all pass |
| 3 | 12.0.4 | yes | all pass |
| 4 | 13.0.5 | yes | all pass |
| 5 | 14.0.5 | yes | all pass |
| 6 | 15.0.13 | yes | all pass |

At 15.0.13:

- API version `15.0.13+gitea-1.22.0`, local and through `https://ososcience.duckdns.org/git/`.
- 27 repositories, same names and visibility; `HEAD` and the hash of all refs of every repository equal the record made on 9.0.3. `osos/osos` clones at `ad2b9682`, `osos/wlf-propaganda` at `f319b181`; the host's `main` is an ancestor of the local `HEAD`.
- Issues: 0 before, 0 after; the issues page answers 200. With no issue on the host, this check proves little; the first real issue will be the real test.
- `tools/mirror_projects.py --run taiwan-mask-map`: succeeded ("unchanged": repository found and its description updated through the API with the admin login; no new commit was needed, so no Git push happened).
- Push address of `publish.sh`: `git ls-remote` with the admin login answers for both repositories; `git push --dry-run` is accepted (login for writing works, nothing sent); a wrong secret is refused. **No real push has been made on 15.0.13 yet**: the next `./publish.sh` is the first.
- Public path through Caddy: start page, repository page, issues page, login page and stylesheet answer 200; `git ls-remote` works. Caddy was not touched.
- The "‹ OSOS" header and the project line still appear (custom templates work unchanged).
- `forgejo doctor check --all`: 28 checks, no warning, no error. SQLite `integrity_check` ok; database schema version 303 → 305 (plus Forgejo's own migration table). Container log: no error line; one notice that the old issue search index was rebuilt.
- `deploy/backup.sh` run on 15.0.13 (19:46 UTC): dump made, restore test passed with 27 repositories.

## What changed in the repository

- `deploy/run-forge.sh` (new): starts the container with the tag pinned to `15.0.13`; refuses `latest` and bare major tags; keeps the previous container stopped under `osos-forge-old-<version>`.
- `deploy/backup.sh`, one line: Forgejo 15 prints "forgejo version" in lower case, so the script recorded an empty version; the pattern now accepts both. (Found by the backup run after the upgrade.)
- `deploy/backup/status.yml`: written by the backup run.

## State left behind

- Running: `osos-forge` from `codeberg.org/forgejo/forgejo:15.0.13`, same port, volume and settings as before.
- Stopped and kept: `osos-forge-old-9.0.3` (restart policy "no"). The stopped containers of the intermediate steps were removed. Images 9.0.3 (also tagged `9.0.3-pre-upgrade`) to 14.0.5 are still on the disk.
- Backups: see above. The volume copy in `forgejo-upgrade-2026-12-11/` is outside the rotation of `deploy/backup.sh` and stays until somebody deletes it. `osos-backup-2026-12-11T193935Z.tar` (the last dump from 9.0.3) will be rotated out after two more backup runs.

## Open points for the author

1. When 15.0.13 has worked for a week or two (including one real publish): remove `osos-forge-old-9.0.3`, the images 9 to 14 and the folder `forgejo-upgrade-2026-12-11/`. Until then rollback stays possible; after a real publish, a rollback loses what was pushed to the host since 19:40 UTC (publish again to restore it).
2. Nothing checks for new Forgejo releases. Patch releases of 15 appear about monthly, often with security fixes; support for 15 ends 2027-07-15 (by the pattern of 11 and 15, the next long-term version should be 19, about April 2027; not announced yet). `site/map/vision.yml` holds the supported majors by hand. A small check against the releases feed would close this.
3. From 14 on, a Forgejo on a subpath is not protected against forged requests from other services on the same origin. Here the origin serves the static site and `/git/`; if a service that accepts user content is ever put on the same domain, move the Git host to its own name first.
4. The admin's browser session ended with 15 (cookie names changed): log in again.
5. Backups are still on the same disk only (gap noted by `deploy/backup.sh`).
