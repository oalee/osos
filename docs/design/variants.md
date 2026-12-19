# Trying another page design

19 December 2026 · Codex. AI draft, not reviewed by a person.

Open **Versions → Try another design** on a participating page. Each link has
a short description. The tick marks the displayed design. The same links
appear under **Try another design** at the start of the page, including when
scripts are disabled or the versions feed is unavailable.

Each trial is an ordinary HTML directory at
`/<lang>/<page>/design/<name>/`. Copy that address to share a particular
design. The language control uses the corresponding trial in the other
language. Historical versions and Compare still refer to the parent page.
The archived site designs built by `variants/build.sh` and
`tools/variant_data.py` keep their own addresses under `/variants/`.

## Adding a page

1. Use one content source and give each design a stable, lowercase public slug.
   Supply short names and descriptions in the page language. Reserve
   `design/` below the page for these routes.
2. Run `tools.design_variants.pages` inside the page's build hook. Pass a render
   function that returns an HTML document with a title, a closing head,
   and one main element. Keep the existing top bar assets. Give each trial
   its own language alternates and use root-relative links for page assets.
3. Write each result under the build destination. Keep the page's existing
   publication switch. Leave the trials out of search, feeds, sitemaps and
   the historical version catalogue.

For example, a page builder with two render functions can use the following
pattern. The ordinary page keeps its own indexing policy.

```python
from pathlib import Path
from tools.design_variants import pages

designs = {
    None: ("Reading page", "Read the full explanation."),
    "outline": ("Outline", "Start with the headings and expand a section."),
}

def render(name, url):
    return outline_html(url) if name == "outline" else reading_html(url)

for url, document in pages("/en/example/", "en", designs, render):
    target = Path(dist) / url.strip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document, encoding="utf-8")
```

For a prototype with no ordinary page, omit the `None` entry and pass
`default="lanes"` or another named design. This marks the base page as a
trial too. See [the timeline builder](../../tools/time_variants.py) and
[the comparison](science-through-time-variants.md).

The helper adds **Design trial** to each trial's title and disclosure and
sets `robots` to `noindex`. The top bar copies the navigation into Versions
without an extra request. A normal click stores the public slug in
`localStorage` under `osos.design.` plus the page path without its language
prefix. Returning to the base page reopens the corresponding local link.
An explicit trial URL wins. Selecting the ordinary page clears the preference.
A removed design or blocked storage leaves plain links usable. No preference
is sent automatically. Removing a trial only requires removing its entry
and rebuilding from a clean output directory.

## Decisions for the author

- Preference notes are **off**. To offer them, approve the private note
  inbox for this use, its reviewer, response time and withdrawal process.
  The link requires `preference` in the enabled `note_kinds.live` list
  in `site/chipin.yml` at build time. The existing `reader_reports`,
  `receipt_withdraw`, response-time and pause checks still apply. The
  intake also requires its configured public reading tree and privacy
  scanner. Rebuild the pages after a change. WLF is excluded.
- When enabled, **Which do you prefer? Leave a note** opens the existing
  private `/say?note` form with the language and public trial address.
  The person writes and submits the note. Decide separately whether to
  adopt a design. The switcher collects no vote counts.
