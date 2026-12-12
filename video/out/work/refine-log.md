# Refinement log: OSOS layman pilot (claude-sonnet-5-5, 2026-12-12)
Reviewer: the AI that made it, looking at contact sheets (video/common/cue_sheet.py: a frame 1.3 s after every cue, central square) and the speech check.
Nobody listened; nobody outside watched. The earlier rounds of 2026-12-11 are in video/out/work/osos-pilot-rounds/LOG.md (frame-by-frame drawing, pause 1.6 s, labels 27 to 36 px). Principles checked: dev/handoff/evidence-check-2026-12-11.md, docs/PLAN-2026-12-11-VIDEO-QUALITY.md.
Start (committed 4e95ad9): EN 3:42, WER 0.3%. FA 5:13, CER 6.3%.

## Round 1 (EN)
Found: (1) footer "AI draft..." 13 px (about 7 px on a phone) and light grey: illegible, low contrast. (2) Small labels in scene 10 (plain/full pill, 23 px) and scene 11 (amber note, 24 px). (3) Pace: scenes 1 and 4 at 3.3 words/s.
Fixed: footer 18 px, darker (#5d667c); labels 27 px; two sentences cut ("Is that true?", "the book is written in" -> "the words are ones you do not know"). Result: 603 words, 3:40, WER 0.3%.

## Round 2 (EN)
Found: (1) scene 11: four text lines in the amber box repeat the voice (redundant text, and small). (2) Pace: scenes 2 and 8 over 3.0 words/s. (3) Scene 2, scene 10: long scenes; not split (one idea per scene is kept by the script's eleven ideas; scene 10 carries three parts and is the first thing to test with viewers).
Fixed: note reduced to three short labels at 30 px ("early", "1 researcher + AI", "AI drafts are marked"; "by invitation" is only in the voice); cut "a headline, or a number" and "all of that work" -> "it". Result: 595 words, 3:37, WER 0.2%.

## Round 3 (EN)
Found: (1) scene 6: the first 5 s (the voice introduces the idea) showed an empty frame: the cooks and the time axis appeared only at "two cooks". (2) Overall pace still 2.6 to 3.3 words/s, about 180 a minute for a layman. (3) Checked and left: scene 7, 9, 1 sync (parts appear within 0.1 to 0.3 s after the phrase), contrast of labels (dark ink and saturated blue/green/red on near-white).
Fixed: cooks and axis drawn from 0.3 s (the words "hidden" still wait for their cue); Kokoro speed 0.92 -> 0.88. Result: 595 words, 3:44 (224.9 s), WER 0.3%, every scene under 10%.

## Farsi (the same picture fixes come with the shared drawing code; the text was tightened)
Script: 705 -> 670 words, plain written register unchanged. Cut: "آیا این درست است؟", the headline-or-number clause and the data gloss in scene 2, "چیزی را که می‌بینند بیاورند" in scene 5, "به همین شکل" in scene 7, "خب،" and "این روی هر صفحه نوشته شده است" in scene 11 (the last one is a content cut: the English keeps "Every page says so").
Pace: the brief said to consider length_scale 0.9; in Piper a higher number is SLOWER (0.8 is 25% faster), so 0.9 is slower than the 0.85 in use. Measured anyway: see the result lines below.
Measured on the whole tightened script (gate: CER <= 10% total, no scene > 15%): length_scale 0.9: CER 6.5%, 5:13 (slower than before, as expected). length_scale 0.8: CER 6.8%, WER-heard 21.4%, worst scene 9.1%, 4:47 (287 s), PASS. Kept 0.8 (fa-voice.yml). FA went 5:13 -> 4:47. It is still long for a layman: Farsi words are longer (2.3 words/s); the next cut has to come from the content, with the author.
Farsi picture: the shared drawing code carried all English fixes (footer, cooks from 0.3 s, shortened note). One bug found on the FA contact sheet: the new note label "AI drafts are marked" had no Farsi entry and showed in English; added, FA re-rendered with the same voice. Final: EN 3:44 WER 0.3%; FA 4:47 CER 6.8%.
Landing (staging, 375 px, dev/shots/2026-12-12/video/): both landings show their video with the "draft, not yet heard" label; the poster is scene 10 (busy; a plainer poster, e.g. scene 3, is an option). The FA label rounds 4:47 up to "5 minutes".
