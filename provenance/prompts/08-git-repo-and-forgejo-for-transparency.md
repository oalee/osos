---
timestamp: 2026-12-09T13:19:13
kind: task
description: Git repo and Forgejo for transparency
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Make the OSOS public content come from a Git repository, so every revision is transparent, browsable by anyone, and needs no GitHub account.

CONTEXT: <repo>/ holds: site/ (MyST public site; its _build/ is generated), learn/ (static Learn view), osos-project-0.md (design doc backup), dashboard/ (local tool), fiduswriter-docker/ (a separate upstream clone), sources/thesis/ (a downloaded thesis repo that contains the author's real name), test-accounts.txt (passwords). Another worker is editing files under site/ and learn/ at the same time: do NOT edit any file under site/ or learn/ except creating site/.gitignore is NOT allowed either — put ignore rules only in the repo-root .gitignore.

1. Initialise a Git repo at <repo>/ (branch main). Root .gitignore must exclude: test-accounts.txt, sources/, fiduswriter-docker/, dashboard/, **/_build/, **/node_modules/, *.log, .env*, and anything else that looks private. Repo-local identity ONLY (git config --local, never global): user.name "OSOS maintainer", user.email "maintainer@osos.local" (the author is pseudonymous; no real names anywhere). Before committing, run `git add -A --dry-run` and grep the staged content for: the surname "[redacted]", "[redacted]", "[email domain]", "password", "Username:" — all must be 0 hits (report counts). Then make an initial commit "Initial public record: design doc, public site, project #1 draft, Learn view" ending with the line: Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
   Add a short README.md at repo root (what OSOS is in 2 sentences, folder map, how to build the site, licence: text CC BY 4.0, code MIT — add LICENSE files accordingly) in a second commit.
2. Run a local Forgejo (self-hosted Git forge, login by email, no GitHub needed) in Docker: image codeberg.org/forgejo/forgejo:9 (or latest stable 1x tag that works), container name osos-forge, port 127.0.0.1:3000:3000, SSH disabled, named volume osos-forge-data, SQLite, INSTALL_LOCK=true via env (FORGEJO__security__INSTALL_LOCK=true, FORGEJO__server__ROOT_URL=http://127.0.0.1:3000/, FORGEJO__service__DISABLE_REGISTRATION=false, FORGEJO__service__REQUIRE_SIGNIN_VIEW=false). ALL docker commands must be wrapped as `sg docker -c "..."`. Never stop or remove other containers.
   Create an admin user "osos-admin" with a random password (generate with python secrets), append the credentials to <repo>/test-accounts.txt (keep chmod 600). Create a PUBLIC org "osos" and public repo "osos/osos" via the Forgejo CLI/API, add it as remote "forge" (http with the admin credentials via a credential passed on the command line only for the push, NOT stored in .git/config), push main.
3. Verify with curl: http://127.0.0.1:3000/osos/osos returns 200 without login, the commits page lists both commits, and a file history URL works, e.g. http://127.0.0.1:3000/osos/osos/commits/branch/main/site/projects/osos/osos-paper.md.
4. Write <repo>/publish.sh: commits all changes with a message given as $1 (refuses if the privacy grep above finds hits), pushes to forge (reading the password from test-accounts.txt at runtime), rebuilds the MyST site with: sg docker -c "docker run --rm --sysctl net.ipv6.conf.all.disable_ipv6=1 --user 1000:1000 -e HOME=/tmp -e npm_config_cache=/tmp/.npm -v <repo>/site:/site -w /site node:22-slim npx -y mystmd build --html" and restarts osos-site. Do not run publish.sh's build part now (the other worker is mid-edit); just test its privacy-check and commit/push with a dry run flag.

REPORT BACK concisely: repo size and file count committed, privacy grep counts, Forgejo URL and status, the exact URL pattern for "history of file X" and "edit file X", anything that failed.
