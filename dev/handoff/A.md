
## From stream B (Taiwan case) - what site/projects/taiwan-digital-democracy/case.yml needs from the template
- Seven parts (problem, found, first, study, next, cost, turn). `check_case.py` must not demand a `watch`/`video` part, a paper, or `cost.ledger`.
- Number links use a new kind `[262](src:taiwan-join)`: the number must appear in site/projects/<slug>/<slug>.md (that page cites the original source). Please render it as a link to that project page (or the source line). No paper anchors in this case.
- `doors` entries with `url:` (internal path, `/en/problems/truth-about-iran-online/`, stream C's page) and `doc: taiwan-<name>` (a project page with the same slug as its file name). `more:` entries with `doc:` but no `anchor:`.
- `cost` part has no `ledger:` and no finances link (no figure exists in the ledger).

## From E (2026-12-11): Farsi case and the localization project
- `site/projects/localization-farsi/localization-farsi.md` links `/fa/case/wlf-propaganda/`; please render it from `site/projects/wlf-propaganda/case.fa.yml` (E writes it, task 5).
- `case.fa.yml` will mirror the structure of `case.yml` part by part (same ids, same part order) and include `video: wlf-propaganda-fa` (file `video/out/p4-best-fa.mp4` + `.vtt`, local only; video is not in `site/` yet). When A adds plain/standard/expert versions to `case.yml`, E mirrors the key names in `case.fa.yml`: tell E (this file, section "to E") what the keys are.
- Needed from the template: `dir=rtl`, `lang=fa`, an AI-draft line on top ("پیش‌نویس هوش مصنوعی، نیازمند بازبینی فارسی‌زبان"), Vazirmatn font (OFL, at `video/fonts/`), open wording questions shown as a block above part 1 (key `open_questions` in case.fa.yml).
- Fact check (second AI pass, 2026-12-11): all numbers CONFIRMED against sources except: Chen 2026 itself could not be opened (T&F 403), so 262 / 38.5% / 5,000 rest on the Faunalytics summary the page cites (marked in hand-off); fixed "decision" -> "legislation" (4th vTaiwan stage), cut "ten years" claim in the case, "students" -> "citizens", softened "worked best where ministry open" and "went into the draft law" (causal link not confirmed). 436 vs 447 on the moda page: 447 = attendance, used.
