# OSOS · Open Source Open Science

[Explore OSOS](https://ososcience.duckdns.org/en/) · [Platform project](https://ososcience.duckdns.org/en/projects/osos/) · [All projects](https://ososcience.duckdns.org/en/projects/) · [System design](docs/system/)

This is [osos/osos](https://ososcience.duckdns.org/git/osos/osos), the main repository for the OSOS platform. Project mirrors show selected files from here.

## Propose a code change

1. [Pick a task](https://ososcience.duckdns.org/en/contribute/tasks/) and follow the [developer guide](https://ososcience.duckdns.org/en/contribute/code/) to clone this repository and run a local preview.
2. Follow [CONTRIBUTING.md](CONTRIBUTING.md) to test and commit on a local branch. Run `git format-patch main --stdout > change.patch` and check the file for personal information.
3. **Patch upload and push-to-propose are off.** Keep the patch locally. Check the [submission guide](https://ososcience.duckdns.org/en/contribute/tasks/send/) for review options.

Anyone with a free account can copy an eligible paper and propose changes for review.

## Local development

Use a fresh disposable clone on Linux. Start in its root with Git, Python 3.11+, PyYAML, Beautiful Soup, jsonschema and Node 22 with npm. Use separate terminals for servers, bind only to loopback and use synthetic data. No production config, credentials or invitations are needed.

    export WEB=18094 EDIT=18130 SAY=18140 DASH=18090 MCP=18000
    export DEV=$(mktemp -d)

Share those values (including the same DEV directory) between terminals.

**Static site and preview.** Build a small bilingual preview offline from a standalone clone. Visit `/en/contribute/tasks/` or `/fa/how-it-works/` on the preview port. Links outside these two sections require the full build.

    python3 -B tools/tasks.py "$DEV/html"
    python3 -B tools/how_page.py "$DEV/html"
    cp shell/shell.css "$DEV/html/en/_app/"
    cp -R assets "$DEV/html/"
    python3 -m http.server "$WEB" --bind 127.0.0.1 --directory "$DEV/html"

For the full bilingual MyST and Astro build, the build host also needs Docker, registry access, Docker group access via sg, uid 1000, flock, rsync and the separate paper and study checkouts referenced in build-sites.sh. A standalone clone lacks those inputs. Use an unused staging directory in the clone. Visit /en/ or /fa/ on the preview port. Explorer is built into /explore/.

    OSOS_STAGING="$PWD/site/_build/local" ./build-sites.sh
    python3 -m http.server "$WEB" --bind 127.0.0.1 --directory site/_build/local/html

**Editor.** Start just the practice room. The live typing sidecar is disabled. Never add WLF to collaborative editing.

    (cd editor && npm ci && npm run build)
    printf '{"roots":[{"label":"Sandbox","path":"%s/practice"}],"sandbox":{"root":"Sandbox"},"review_dir":"%s/review","collab_start":false}\n' "$DEV" "$DEV" > "$DEV/editor.json"
    env -u OSOS_EDITOR_DB OSOS_EDITOR_USERS="$DEV/users.json" python3 -B editor/server.py --port "$EDIT" --config "$DEV/editor.json"

**Message box.** Check GET /say directly on the SAY port. The static server does not proxy requests.

    python3 -B say/server.py --site preview --port "$SAY" --pending "$DEV/pending.jsonl" --invites "$DEV/invites.json"

**Dashboard.** Point the queue at the same scratch file. Dashboard actions can change the clone.

    python3 -c 'import json,os; c=json.load(open("dashboard/config.json")); c.update(repo_root=os.getcwd(),port=int(os.environ["DASH"]),say_pending=os.environ["DEV"]+"/pending.jsonl"); print(json.dumps(c))' > "$DEV/dashboard.json"
    python3 -B dashboard/server.py "$DEV/dashboard.json"

**Read-only MCP** needs [its Python dependencies](mcp/requirements.txt) and the bilingual output.

    DATA_DIR="$PWD/site/_build/local/html" python3 -m uvicorn server:app --app-dir mcp --host 127.0.0.1 --port "$MCP"

**Offline checks** from the repository root

    python3 -B tests/test_tasks.py
    python3 -B tests/test_site_search.py
    python3 -B tools/records.py check

[MIT for code](LICENSE-MIT.txt) · [CC BY 4.0 for text and figures](LICENSE-CC-BY-4.0.txt) · [Licence scope](LICENSE)

AI draft, not reviewed by a person.
