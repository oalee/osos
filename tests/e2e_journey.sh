#!/usr/bin/env bash
# Run tests/e2e_journey.sh step1 run-one from the integrated checkout.
# Run tests/e2e_journey.sh step2 run-one for the private review queue.
# Run tests/e2e_journey.sh step4 run-one for the signed-in error pilot.
# Run tests/e2e_journey.sh step5 run-one for private follows.
# Run tests/e2e_journey.sh fp14 run-one for the English proposal and copy update loop.
# The second argument is a screenshot directory under the scratch root.
# Each run gets a new directory so earlier evidence survives reruns.
# Requires the cached osos-pw image, host Caddy, PyYAML and editor dependencies.
# Set NODE_PATH to a cached editor/node_modules when using a linked checkout.
# JOURNEY_REV can select a local review commit before integration.
set -euo pipefail
umask 077
cd "$(git rev-parse --show-toplevel)"
scratch=/home/al/claude/osos-scratch-e2ejourney
if [[ $# != 2 || ($1 != step1 && $1 != step2 && $1 != step4 && $1 != step5 && $1 != fp14) ]]; then
    echo "Usage: tests/e2e_journey.sh {step1|step2|step4|step5|fp14} SCREENSHOT_DIRECTORY" >&2
    exit 2
fi
if [[ $1 == step2 ]]; then scratch=/home/al/claude/osos-scratch-e2estep2; fi
if [[ $1 == step4 ]]; then scratch=/home/al/claude/osos-scratch-e2estep4; fi
if [[ $1 == step1 ]]; then scratch=/home/al/claude/osos-scratch-e2ekeys; fi
if [[ $1 == step5 ]]; then scratch=/home/al/claude/osos-scratch-e2estep5; fi
if [[ $1 == fp14 ]]; then scratch=/home/al/claude/osos-scratch-journeys-release; fi
shots=$2
[[ $shots == /* ]] || shots=$scratch/$shots
shots=$(realpath -m -- "$shots")
[[ $(realpath -m "$scratch") == "$scratch" && $shots == "$scratch/"* && $shots != *:* ]] || {
    echo "Choose a directory below $scratch" >&2
    exit 2
}
trap 'printf "Journey                Result\nsetup                  FAIL (line %s)\n" "$LINENO" >&2' ERR
cache=editor/node_modules
if [[ ! -d $cache && -f .git ]]; then
    cache=$(git rev-parse --git-common-dir)/../editor/node_modules
fi
modules=$(realpath -e "${NODE_PATH:-$cache}")
test -x "$modules/.bin/esbuild"
revision=$(git rev-parse --verify --end-of-options "${JOURNEY_REV:-HEAD}^{commit}")
caddy=$(command -v caddy)
yaml=$(python3 -B -c 'from pathlib import Path; import yaml; print(Path(yaml.__file__).parent)')
mkdir -p "$scratch"
work=$(mktemp -d "$scratch/fixture.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/src"
# Never mount a checkout, .git, editor user files or any service directories.
git archive "$revision" editor tools say site/people site/{brand,people-of-science,code-guide}.yml \
    site/{contribute,chipin}.yml shell/topbar.js shell/{topbar,look,papers,paper-print,paper-bar,paper-versions}.css shell/{paper-bar,paper-repo,papers}.js \
    docs/design/opening-plan.md tests/{pw_collab_journey,e2e_journey,e2e_step2,e2e_step5,journey_input}.py |
    tar -xf - -C "$work/src"
mkdir -p "$work/src/editor/node_modules" "$shots"
shots=$(mktemp -d "$shots/run.XXXXXXXX")
printf 'Testing commit %s\n' "$revision"
trap - ERR
failed=0
rows=()
cases=(375 1366)
if [[ $1 == step1 ]]; then cases+=(375-keys 1366-keys); fi
for cell in "${cases[@]}"; do
    width=${cell%%-*}
    mode=${cell#"$width"}
    for theme in light dark; do
        name=$1-$cell-$theme
        state=$work/$name
        result=FAIL
        if mkdir "$state" "$shots/$name" &&
            docker run --pull=never --rm --network none --user "$(id -u):$(id -g)" \
              -e HOME=/work -e TMPDIR=/work -e PYTHONPATH=/deps:/src \
              -v "$yaml:/deps/yaml:ro" -v "$caddy:/usr/local/bin/caddy:ro" \
              -v "$work/src:/src:ro" -v "$modules:/src/editor/node_modules:ro" \
              -v "$state:/work" -v "$shots/$name:/shots" -w /src \
              osos-pw python3 -B tests/e2e_journey.py "$1" "$width" "$theme" "${mode:1}"; then
            result=PASS
        else
            failed=1
        fi
        rows+=("$name" "$result")
    done
done
printf '\n%-22s %s\n' Journey Result
printf '%-22s %s\n' "${rows[@]}"
printf 'Screenshots in %s\n' "$shots"
exit "$failed"
