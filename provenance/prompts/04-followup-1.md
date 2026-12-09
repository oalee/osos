---
timestamp: 2026-12-09T13:08:52
kind: follow-up
description: Include tweet table, lightly anonymised
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Change to the privacy rule for sections/tweets.tex (decided by the user): DO include the tweet tables, lightly anonymised, as MyST tables in the paper where the thesis inputs them. Per tweet keep: tweet text (Persian, as plain Unicode) + its English translation, Affiliation label, and Date Tweeted as the DAY only (YYYY-MM-DD, drop the time). Replace Followers with a range bucket: <1K, 1K–10K, 10K–100K, >100K. DROP entirely: Username (even masked), time of day, Date Joined, Total Tweets. Same treatment for any other table listing individual tweets. All other privacy rules stay (no author/supervisor/university names, no repo link, skip figures showing individual accounts). The final grep for "Username:" must still be 0.
