# OSOS: Open Source Open Science

OSOS is a platform where research is written, reviewed, explained and reproduced in the open, so anyone can follow how a result came to be. This repository is its public record: every revision of every page is kept in Git, browsable by anyone without an account.

## Folder map

- `site/` - the public MyST Markdown site (projects, explainers, about, Persian pages in `site/fa/`)
- `learn/` - static Learn view (`index.html`, `app.js`, content in `learn/content/*.json`)
- `osos-project-0.md` - design document for the platform
- `provenance/` - every AI prompt used to make this project, verbatim
- `publish.sh` - commit, push and rebuild helper for maintainers

## Build the site

Node is not needed on the host; use Docker:

    docker run --rm --sysctl net.ipv6.conf.all.disable_ipv6=1 --user 1000:1000 \
      -e HOME=/tmp -e npm_config_cache=/tmp/.npm -v "$PWD/site:/site" -w /site \
      node:22-slim npx -y mystmd build --html

Output goes to `site/_build/html` (not committed).

## Licence

Text and figures: CC BY 4.0 (`LICENSE-CC-BY-4.0.txt`). Code: MIT (`LICENSE-MIT.txt`). See `LICENSE`.
