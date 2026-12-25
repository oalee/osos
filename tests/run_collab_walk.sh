#!/usr/bin/env bash
# Offline release check. Optional argument names a new evidence directory.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
scratch=${COLLAB_SCRATCH:-${TMPDIR:-/tmp}/osos-collab-walk}
mkdir -p "$scratch"
work=$(mktemp -d "$scratch/walk.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
shots=$work/shots
if (($#)); then
    shots=$(realpath -m -- "$1")
    [[ $# == 1 && $shots == "$scratch/"* && $shots != *:* ]] || exit 2
fi
mkdir "$shots" "$work/src" "$work/state"
cache=editor/node_modules
if [[ ! -d $cache && -f .git ]]; then cache=$(git rev-parse --git-common-dir)/../editor/node_modules; fi
modules=$(realpath -e "${NODE_PATH:-$cache}")
test -x "$modules/.bin/esbuild"
yaml=$(python3 -B -c 'from pathlib import Path; import yaml; print(Path(yaml.__file__).parent)')
# Copy only tracked inputs. Never mount a checkout or editor state.
git ls-files -z -- editor tools say site/people site/{brand,people-of-science,code-guide,contribute,chipin}.yml \
    shell/{ds,look,papers,paper,paper-bar}.css shell/paper-bar.js tests/{pw_collab_journey,test_wlf_open,test_platform}.py |
    tar --null -T - -cf - | tar -xf - -C "$work/src"
mkdir -p "$work/src/editor/node_modules"
docker run --pull=never --rm --network none --user "$(id -u):$(id -g)" \
    -e HOME=/work -e TMPDIR=/work -e PYTHONPATH=/deps:/src \
    -v "$yaml:/deps/yaml:ro" -v "$modules:/src/editor/node_modules:ro" \
    -v "$work/src:/src:ro" -v "$work/state:/work" -v "$shots:/shots" -w /src \
    osos-pw sh -ec "OSOS_WLF_BROWSER=1 python3 -B tests/test_wlf_open.py && python3 -B tests/pw_collab_journey.py --shots /shots"
