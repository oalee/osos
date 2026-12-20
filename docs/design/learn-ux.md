# Finding a way into Learn

English walkthrough, 20 December 2026. AI draft, not reviewed by a person.

## What a newcomer can do

- **Find a topic.** Try “peer review” on `/en/learn/`. The lesson shows its course and position. The wiki result opens the topic directly. The same field on `/en/wiki/` searches wiki titles alone. Learn also includes subjects, levels, public science biographies and current playable videos. It uses local data. “Search all of OSOS” carries the query to the existing search page in the URL fragment.
- **Start without a search.** The first lesson comes from the course already marked as the starting point. The four course summaries stay together. The reading guide offers a different order by topic and experience, with unavailable material listed as text.
- **Keep your place.** A direct visit to a lesson offers the courses it belongs to. Within a course the page shows the current position and the adjacent steps, including on the film and case pages. Changing reading preferences preserves the course and passage. “Mark done” saves a tick in this browser. The course page resumes at the first unmarked lesson.
- **Check the evidence.** A tick records personal progress. Self-checks are exercises. Human review comes from the recorded review field. Wiki links lead to connections and citing problems where present. Science profiles put draft status near the claim and link to contributions and sources. The video list separates current films, earlier versions and drafts, and scripts without a current film.

## Two design passes

I walked the English pages in light and dark at 375 × 812 and 1366 × 800. The baseline covered Learn, two courses, a subject, the wiki index and an article, People and a profile, and the video index and a film.

1. The first screen on a phone gave little guidance on where to begin. Search missed wiki titles and scientists. A video and the case study broke the sequence. I added the four destinations, a direct first lesson, broader local results and course controls for both templates. I also separated film availability from review status.
2. The first revision separated the course choices and pushed the guide down on wide screens. A science profile rendered a multilingual field in place of its English text. I grouped the courses, placed the guide beside them on desktop and added a jump on mobile. I corrected the profile lookup and added direct links to open problems. The final pass included search results and an in-course wiki view. All 12 fixture views fit both widths in both themes. Search and the first lesson were visible together on the phone.

Automatic approval rejected creating the requested scratch directory and starting Qt WebEngine, with no reason supplied. The walkthrough used in-memory Qt WebKit screenshots of English fixtures with a substitute header, compatibility CSS, media placeholders and simulated interactive states. There were 40 baseline captures, 40 after the first pass and 48 after the second. No files were retained. These checks do not establish modern-browser layout, playback or how quickly a person can find a topic.

## Verification and integration

Run `python3 -B tests/test_learn_ux.py` with Node on PATH. It builds in memory twice, checks the course links and public directories, and exercises the JavaScript handlers including keyboard search, browser history and progress. The checkout lacks the separate study sources for two WLF chapters and the case. The test substitutes those source lookups and uses the case template. Standalone `tools/learn_pages.py --check` needs the study sources. The full site build and `tests/pw_learn.py` remain unverified.

Rebuild the reader, video and people pages, Learn pages and their assets together in the existing build order. The search service and progress storage format are unchanged. English copy uses the existing language tables. The existing language fallback remains in place. WLF stays outside collaborative editing.

## Decisions for the author

None added. No paid integrations or switches were enabled.
