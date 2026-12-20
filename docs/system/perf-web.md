# Public page weight · PERF-WEB

2026-12-20 · AI draft, not reviewed by a person.

Explorer was the largest cold entry. Its default People list now uses 119,038 bytes instead of 239,319. The landing page drops from 136,766 to 69,135. Plain Ideas page two saves two data requests and 20,647 bytes. No production measurements or service changes.

## Local measurements

Each cell gives before → after, or one value when unchanged. Bytes are response bodies with gzip level 6 for text and original encoding for binary files. Requests count the document and unique static URLs. Cold cache, no snapshot cookie, English, mobile source selection at 360 CSS pixels and 2x. The model includes item labels, legacy paging requests, the Explorer graph and project strip. It excludes headers, account and service calls, clicks, media playback, lazy images and speculative fetches. The font column conservatively counts referenced first faces even if a browser chooses a system fallback. This estimates download work. It cannot measure elapsed load time, paint or cumulative layout shift.

| Route | HTML | CSS | JS | Fonts | Images | JSON | Total | Requests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| /explore/ | 1375 | 20983 → 19772 | 73717 → 69645 | 0 | 0 | 143244 → 28246 | 239319 → 119038 | 10 |
| /en/contribute/ | 6914 → 6907 | 15399 → 13395 | 19151 → 14926 | 111152 → 0 | 0 | 0 | 152616 → 35228 | 9 → 7 |
| /en/ | 4082 → 4090 | 18638 → 16826 | 17667 → 13442 | 0 | 96379 → 34777 | 0 | 136766 → 69135 | 9 |
| /en/science-through-time/ | 49886 | 16840 → 14874 | 30245 → 22254 | 0 | 0 | 0 | 96971 → 87014 | 7 |
| /en/finances/ | 34119 | 14089 → 12878 | 23037 → 18812 | 0 | 0 | 16017 | 87262 → 81826 | 11 |
| /en/people/ | 30079 | 19773 → 17817 | 31263 → 25165 | 0 | 0 | 469 | 81584 → 73530 | 11 |
| /en/search/ | 27884 | 17709 → 15753 | 31816 → 25718 | 0 | 0 | 0 | 77409 → 69355 | 9 |
| /en/ideas/page/2/ | 4350 | 17709 → 15753 | 30097 → 23999 | 0 | 0 | 15439 → 2846 | 67595 → 46948 | 11 → 9 |
| /en/decisions/ | 30758 | 12640 → 11429 | 19710 → 15485 | 0 | 0 | 0 | 63108 → 57672 | 7 |
| /en/ideas/ | 7059 | 17709 → 15753 | 30097 → 23999 | 0 | 0 | 2846 | 57711 → 49657 | 9 |
| /en/case/ | 6630 | 13461 → 11649 | 37149 → 32924 | 0 | 0 | 0 | 57240 → 51203 | 7 |
| /en/questions/ | 6241 | 17709 → 15753 | 30097 → 23999 | 0 | 0 | 2611 | 56658 → 48604 | 9 |
| /en/problems/ | 4713 | 17709 → 15753 | 30097 → 23999 | 0 | 0 | 3551 | 56070 → 48016 | 9 |
| /en/learn/ | 12240 | 9309 → 8098 | 22332 → 18107 | 0 | 0 | 0 | 43881 → 38445 | 7 |
| /en/projects/ | 5043 | 19275 → 17463 | 19429 → 15204 | 0 | 0 | 0 | 43747 → 37710 | 9 |
| /en/wiki/ | 9420 | 12941 → 11730 | 20896 → 16671 | 0 | 0 | 0 | 43257 → 37821 | 9 |
| /en/how-it-works/ | 7548 | 16951 → 15139 | 17667 → 13442 | 0 | 0 | 0 | 42166 → 36129 | 7 |
| /en/vision/ | 5714 | 17956 → 16144 | 18216 → 13991 | 0 | 0 | 0 | 41886 → 35849 | 8 |
| /en/provenance/ | 7913 | 12941 → 11730 | 20896 → 16671 | 0 | 0 | 0 | 41750 → 36314 | 9 |
| /en/roadmap/ | 4832 | 12941 → 11730 | 20896 → 16671 | 0 | 0 | 0 | 38669 → 33233 | 9 |
| /en/governance/ | 3796 | 12941 → 11730 | 20896 → 16671 | 0 | 0 | 0 | 37633 → 32197 | 9 |
| /en/about/ | 2085 | 16403 → 14591 | 17667 → 13442 | 0 | 0 | 0 | 36155 → 30118 | 7 |
| /en/dashboard/ | 11221 | 5642 → 4431 | 17667 → 13442 | 0 | 0 | 0 | 34530 → 29094 | 4 |
| /en/video/ | 2859 → 2863 | 9889 → 8678 | 17667 → 13442 | 0 | 0 | 0 | 30415 → 24983 | 5 |
| /en/papers/ | 1971 | 7460 → 6249 | 20671 → 16446 | 0 | 0 | 0 | 30102 → 24666 | 6 |

I used the existing local HTML and variants build as a read-only fixture. In memory I rendered the 157-moment TIME-DATA-03 timeline inside its existing navigation and version wrapper on both sides. I overlaid the changed assets, poster URLs, English font link removal and Explorer Vite output on those pages. This isolates the optimizations from unrelated content changes. It is a partial rebuild. The optional timeline stays off by default.

## Findings and checks

* Explorer fetched 667,628 bytes of graph JSON, 127,227 compressed. The directory now keeps public profiles, biographies and the edges needed for counts. Opening a record or map loads the complete graph once. Missing directory data falls back to the full file. Opening both views costs an extra directory request compared with going straight to a detail.
* The complete items export is 179,501 bytes or 32,858 compressed. Lists already have static 50-row slices. Plain paging uses those links directly. It avoids fetching the idea index and summaries (6,803 and 5,790 compressed bytes) on page two. Filter, sort, search and following still need global results. A page click now uses ordinary navigation with a new document.
* The timeline script goes from 39,339 to 20,508 source bytes and 12,578 to 8,812 compressed. Its dated HTML list still works without scripts. The final hook minifies selected generated scripts and styles with the reader's existing esbuild. Missing esbuild leaves original assets. English Contribute drops a 111,152-byte font reference. Its language link uses the existing fallback stack. Farsi pages retain the font.
* At 375 pixels the player has up to 343 CSS pixels after padding. At 1366 the two-column layout gives it about 416. A 960 × 540 JPEG covers both at 2x with room to spare. The poster shrinks from 96,379 to 34,777 bytes. The film keeps preload none and the existing 16∶9 space. The wide single-column layout below 960 may look softer at high density.
* A second pass counted all seven lazy video thumbnails since browsers can load them near the viewport. The index used full frames for 112 or 200 CSS pixels. A 400-pixel derivative keeps width and height attributes and reduces images from 240,030 to 64,636 bytes. With all thumbnails the page totals 270,445 → 89,619 bytes across 12 requests. Pillow generates smaller copies only when useful. Original posters remain available.
* Screenshots and two visual iterations remain outstanding. The scratch path was read-only, browser startup failed and approval requests were rejected. Check 375 and 1366 in a browser before release, including language link wrapping, poster sharpness, page two focus and Explorer directory-to-profile navigation. No measured layout shift or timing claim.

## Repeat offline

Use the same content and feature settings on both builds. Rebuild the graph and Explorer together. Supply paths to local HTML directories with sibling variants directories.

```sh
python3 -B tools/page_weights.py "$BEFORE_HTML" --before
python3 -B tools/page_weights.py "$AFTER_HTML"
python3 -B tools/page_weights.py "$AFTER_HTML" --include-lazy
PERF_HTML="$AFTER_HTML" python3 -B tests/test_perf_web.py
```

Without PERF_HTML the suite runs in-memory fixtures and source budgets. Set NODE if Node is outside PATH. The staged test caps cold requests at 12 and bodies at 100,000 bytes for most pages, 135,000 for Explorer, 80,000 for home, 50,000 for Contribute and 55,000 for Ideas page two. It checks missing resources and separate poster and data limits. The optional timeline is checked when present.

## Decisions for the author

Keep the proposed Caddy settings off pending deployment review. Default compression remains gzip. To evaluate the proposal separately, set SITE_ENCODINGS to `zstd gzip` and SITE_ASSET_CACHE to `on` in an isolated preview. The current static handler then allows private storage with revalidation on every use. Check conditional requests, a changed asset and snapshot cookie transitions before deciding. Mutable public paths cannot safely use immutable caching. No paid dependency or new service.
