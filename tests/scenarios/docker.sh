#!/bin/bash
# Export only committed fixture dependencies. Never mount working editor data.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
modules=$(realpath "${NODE_PATH:-editor/node_modules}")
test -x "$modules/.bin/esbuild"
yaml=$(python3 -B -c 'from pathlib import Path; import yaml; print(Path(yaml.__file__).parent)')
bs4=$(python3 -B -c 'from pathlib import Path; import bs4; print(Path(bs4.__file__).parent)')
soupsieve=$(python3 -B -c 'from pathlib import Path; import soupsieve; print(Path(soupsieve.__file__).parent)')
typing_extensions=$(python3 -B -c 'import typing_extensions; print(typing_extensions.__file__)')
source_dir=$(mktemp -d)
output=$(mktemp -d)
work=$(mktemp -d)
trap 'rm -rf -- "$source_dir" "$work"' EXIT
git archive HEAD editor tools tests/scenarios tests/pw_collab_journey.py tests/pw_write_collab.py \
    tests/{say_fixture,test_scenario_delivery,test_contribution_status,test_cjp1,test_cj19,test_cj1718}.py \
    tests/{test_fp1011,test_platform,test_open_signup,test_fp0304,test_contrib_kinds,test_support}.py \
    site/brand.yml site/people-of-science.yml site/code-guide.yml site/qa/qa \
    CONTRIBUTING.md docs/proposal-template.md docs/system/02-infrastructure.md \
    site/map/{graph,papers,areas,views,life-strip,ideas}.yml site/{ladder,reader-questions,chipin,about,problems-words}.yml \
    site/problems site/projects/open-science-civic-tech/paper.yml \
    shell/{contribute.js,contribute.css,shell.css,how.css,paper-versions.css,papers.css,paper-print.css} \
    site/people site/contribute.yml shell/paper-bar.js say |
    tar -xf - -C "$source_dir"
mkdir -p "$source_dir/editor/node_modules"
printf 'Screenshots on host in %s\n' "$output"
docker run --pull=never --rm --network none --user "$(id -u):$(id -g)" \
    -e HOME=/osos-scratch-pwfix -e TMPDIR=/osos-scratch-pwfix -e PYTHONPATH=/deps:/src -e SCENARIO_SHOTS=/shots \
    -v "$bs4:/deps/bs4:ro" -v "$soupsieve:/deps/soupsieve:ro" \
    -v "$typing_extensions:/deps/typing_extensions.py:ro" \
    -v "$yaml:/deps/yaml:ro" -v "$source_dir:/src:ro" -v "$modules:/src/editor/node_modules:ro" \
    -v "$output:/shots" -v "$work:/osos-scratch-pwfix" -w /src osos-pw python3 -B tests/scenarios/run.py "$@"
