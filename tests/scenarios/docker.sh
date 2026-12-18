#!/bin/bash
# Export only committed fixture dependencies. Never mount working editor data.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
modules=$(realpath editor/node_modules)
test -x "$modules/.bin/esbuild"
yaml=$(python3 -B -c 'from pathlib import Path; import yaml; print(Path(yaml.__file__).parent)')
source_dir=$(mktemp -d)
output=$(mktemp -d)
git archive HEAD editor tools tests/scenarios tests/pw_collab_journey.py \
    CONTRIBUTING.md docs/proposal-template.md docs/system/02-infrastructure.md \
    site/map/{graph,papers,areas,views,life-strip,ideas}.yml site/{ladder,reader-questions,chipin,about,problems-words}.yml \
    site/problems site/projects/open-science-civic-tech/paper.yml \
    shell/{contribute.js,contribute.css,shell.css,how.css} \
    site/people site/contribute.yml shell/paper-bar.js say/join_requests.py say/reader_reports.py say/join.json |
    tar -xf - -C "$source_dir"
mkdir -p "$source_dir/editor/node_modules"
printf 'Screenshots on host in %s\n' "$output"
docker run --pull=never --rm --network none --user "$(id -u):$(id -g)" \
    -e HOME=/tmp -e PYTHONPATH=/deps -e SCENARIO_SHOTS=/shots \
    -v "$yaml:/deps/yaml:ro" -v "$source_dir:/src:ro" -v "$modules:/src/editor/node_modules:ro" \
    -v "$output:/shots" -w /src osos-pw python3 -B tests/scenarios/run.py "$@"
