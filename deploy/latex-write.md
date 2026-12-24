# LaTeX papers in the editor

The writing switch is off. This is separate from the private ZIP converter.
The editor, collaboration relay and PDF.js are served locally. No external
editor account or public PDF route is involved.

For an isolated rehearsal, use a dedicated, UTF-8 Git project with its main
document at the top level. Use a fresh private review directory outside the
project and any served tree. In the rehearsal configuration add a root like

```json
{"label":"River study","path":"paper","latex_main":"main.tex"}
```

Set `features.latex_write` to true only in the rehearsal. Use the existing
author grants and an editor link such as `/edit/#River%20study%2Fmain.tex`.
The grant covers the entire tree. Reviewers, guests and automated accounts
cannot open it. Keep this root out of the Markdown proposal and publication
lists. The configured entry file keeps its name. Renaming a dependency moves
its conversations and history. Update any references to the old name in TeX.
A project can contain 400 files and 40 MB in total, including PNG and JPEG
uploads up to 5 MB each.

Build the browser bundle with `sh editor/build.sh --offline` and keep
`editor/static/pdfjs/` alongside it. The two minified ES modules and Apache
license come from npm pdfjs-dist 4.10.38, verified against the package
SHA-512 integrity value. PDF.js renders a single page at a time with dynamic
code evaluation disabled.

The worker expects local Docker access and an existing `osos-tex` image
with TeX Live 2026, latexmk, pdfLaTeX, SyncTeX, tar and timeout. Use a dedicated
rootless worker environment. Never mount a Docker socket into a TeX job.
The editor process runs one queue with one worker per two available CPUs
and four waiting slots. Build inputs are allowlisted copies. Output is
temporary memory inside the container. Only the PDF, SyncTeX data and
short result survive in the private review directory under `tex-cache`.
Treat this cache as manuscript data and monitor free disk space. Change
the cache version in `tools/tex_compile.py` when changing the toolchain.
There is no automatic eviction.

Run `python3 -B tests/test_latex_write.py` for offline tests. Run
`python3 -B tests/pw_latex_write.py` with the two cached images, Node,
editor dependencies and a writable sibling scratch area. It starts an
ephemeral loopback editor and relay, uses synthetic credentials in separate
Chromium contexts, and writes the desktop and phone captures.
