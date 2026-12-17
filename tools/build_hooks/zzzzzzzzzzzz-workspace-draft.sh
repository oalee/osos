#!/bin/sh
# a clickable MOCK of the paper workspace for the author to judge (/en/workspace-draft/): invented text, noindex, linked from no page,
# nothing is stored or sent (docs/DESIGN-2026-12-17-PAPER-WORKSPACE.md). Copies three static files; touches no other page.
# ROOT and DIST come from build-sites.sh. AI draft, not reviewed by a person.
set -eu
mkdir -p "$DIST/en/workspace-draft"
cp "$ROOT/shell/workspace-draft/index.html" "$ROOT/shell/workspace-draft/workspace-draft.css" "$ROOT/shell/workspace-draft/workspace-draft.js" "$DIST/en/workspace-draft/"
