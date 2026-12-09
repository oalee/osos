# Translating the OSOS site

The English MyST pages in `site/` are the source of truth. Translations are standard gettext
PO files in Git, one per page and language:

    locales/fa/LC_MESSAGES/<page path without .md>.po      e.g. locales/fa/LC_MESSAGES/how-it-works.po
    locales/fa/LC_MESSAGES/_site.po                        site title, menu entries, the site-wide notice
    locales/fa/glossary.csv                                agreed terms (English, Farsi, note)

The built site has `/en/<path>/` and `/fa/<path>/` with identical paths. `/` picks a language
(remembered choice, then the browser language, default English).

## How a page is translated

1. `i18n/i18n.py update` cuts each English page into segments (a paragraph, a heading, a list item,
   a table row, a figure caption, a tab title, a card text, an image `alt`) and writes them to the PO file.
   Directive syntax, `[@citations]`, roles, links, math and frontmatter keys are not segments; they are
   copied from the English page, so a translation cannot break them. Keep Markdown inside a segment
   (`**bold**`, `[text](link)`, `$math$`) exactly as in the English text; only change the words.
2. A translator fills `msgstr` for each `msgid`. Edit the PO file in any editor (Poedit, Lokalize,
   Weblate later) or by hand in Git.
3. `build-sites.sh` runs `i18n/i18n.py build`: English page + PO = Farsi page.

## Outdated text (fuzzy) and fallback

- When an English segment changes, `update` marks its translation **fuzzy** (gettext does this, the old
  English is kept in a `#|` comment). A fuzzy entry means "outdated or uncertain, please check".
  After checking and editing, remove the `fuzzy` flag.
- Untranslated and fuzzy segments are **shown in English** on the Farsi page (standard gettext fallback).
  A page with any fallback segment shows a small notice in Farsi with a link to the English page.
- Segments with no words (only markup, comments, links) are copied automatically and not counted.

## AI drafts and review

- A translation made by an AI model carries a translator comment above the entry:
  `# AI draft: claude-sonnet-5-5 ...`. The header field `X-OSOS-AI-Prompt` names the prompt that produced it.
- **Review convention:** a person who has checked an entry deletes the `AI draft` line and (optional but
  recommended) writes `# Reviewed: <name or pseudonym>, <date>`. Entries with no `AI draft` comment count as
  reviewed. The page frontmatter `options.provenance` stays on the English page.
- Fuzzy = not up to date. AI draft = not yet read by a person. A translation can be neither, either or both.
- Weblate mapping (later): fuzzy = "Needs editing"; a reviewed entry = "Approved" when its review workflow is on.

## Statistics

`check-translations.py` writes the public page `site/translations.md` on every build: per page, translated /
fuzzy / untranslated sentences, AI drafts and reviewed. You can also run `msgfmt --statistics file.po`.

## Commands (Docker only, nothing is installed on the host)

    ./build-sites.sh                                   # everything: update, build, merge, restart preview
    docker build -t osos-i18n i18n                     # the tooling image: po4a, gettext, polib, PyYAML
    docker run --rm --user 1000:1000 -v "$PWD:/osos" -w /osos osos-i18n python3 i18n/i18n.py update
    ... python3 i18n/i18n.py lint                      # English -> PO -> English must be lossless

## Limits to know

- po4a's Markdown module cuts tables into rows (done by our pre-processing) but not into cells: a row is one
  segment. Keep the `|` separators.
- Pages built from other repositories (project pages under `site/projects/wlf-propaganda`) are copied in
  before extraction; their PO files are in the same tree.
- Media: in the Farsi build, `media/x-en.png` is replaced by `media/x-fa.png` when that file exists.
- The generated pages `translations.md` and `provenance.md` have no PO and show in English.

## Adding a language

Add the code to `LANGS` in `i18n/i18n.py` and to `LANGS`/`NAV_NAME` in `postbuild.py` (with `dir`), run
`update`, and translate. Right-to-left fixes go in `assets/i18n.css` under `html[dir="rtl"]`.

## Weblate (planned, not installed)

The layout is Weblate-compatible: standard PO headers (`Language`, `Plural-Forms`), one PO per page, UTF-8.
When setting it up: create a project, add the Git repository (read-only mirror of the public record, with a push
branch for translators), add the "Component discovery" add-on with file mask
`locales/*/LC_MESSAGES/**/*.po` and a regular expression such as
`locales/(?P<language>[^/]*)/LC_MESSAGES/(?P<component>.*)\.po`, set the file format to "gettext PO file",
import `glossary.csv` as the project glossary, enable the review workflow, and let it push to a branch that is
merged after `i18n.py update` has run. Weblate edits the same files, so the pipeline needs no change.
This has not been tried yet.

## Page bar strings

The bar under every page title (breadcrumb, project tabs, "Versions", "Questions & decisions about this page") is
drawn by `assets/i18n.js`. Its English and Farsi labels are a small dictionary (`UI`) at the top of that block.
The Farsi labels are an AI draft and have not been reviewed by a person; edit them in place. Page titles in the
bar come from the translated table of contents; record titles from `decisions.md`.
