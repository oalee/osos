# Plan 2026-12-11: the Farsi video pipeline, critical path

By claude-fable-5-2 (AI). Not built. Source: the author, 2026-12-11: "prioritize video pipeline farsi".
Scope: Farsi for the videos and the case; site-wide translation stays stopped (VISION, principle 12).
Paths are as in this repo today; after the move, the same paths inside the `video-explanations-farsi` repo.

## 1. Diagnosis

- **Exists:** one Farsi video (WLF, 3:00, `video/p4-best/run-fa.sh`), RTL scenes and captions, 9 voices compared
  with licences, vowel-mark dictionary (`common/pronounce-fa-v2.json`), a listening page, the Farsi case page.
- **Blocks real use:** nobody has listened. The listening page is a local file with 8 voices and about 30 answer
  lines; it is not on the dashboard. `run-fa.sh` renders one hard-wired script with hand-made scenes
  (`visuals4_fa.py`); it cannot render the depth-ladder videos. No page plays any Farsi video.
- **Untested:** how any voice sounds; names, numbers, short vowels; the translation; captions outside Chromium.
- **Found now, fix first:** `build-sites.sh` step 5c copies every `video/out/*.mp4` to the live site. Live today:
  `/variants/video/fa-sample-*.mp4` (also the unclear-licence, unsafe-chain and non-commercial voices) and
  `p4-best-fa*.mp4`. The project page says "Nothing has been published in Farsi audio". That is false.

## 2. Critical path, in order

Each item is one builder task. F0 and F1 can start at once; F2 does not wait for F1; nothing waits for the author.

### F0. Publish only what is meant to be public (30 minutes)
- `build-sites.sh` 5c copies from an allow-list file `video/publish.txt` (one file stem per line), not `*.mp4`.
  First list: the English files the site plays, and nothing Farsi until F4.
- **Accept:** after a build every `/variants/video/fa-sample-*.mp4` (the MMS, gyro and reza_ibrahim ones too)
  returns 404; the home and case videos still play; the sentence on the project page is true again.

### F1. Listening: one page, one decision, two minutes
- New item **O-017 "Farsi voice for the videos"** in `dev/options.yml`, status exploring, `current: ganji_adabi`.
  Three options only, the voices that may be published: `ganji_adabi` (CC0), `alifthi-spk2` (CC-BY-4.0),
  `ganji` (CC0). Voices that can never be published are not offered. A fourth tile, no audio:
  "None is good enough" (then F6).
- Every voice reads the **same text: the Farsi V0 script** (about 30 s, includes the word OSOS), at the default
  pace. Clips: `dashboard/audio/fa-voice/<option>.mp3` (mono, 56k, about 200 KB each, committed).
- Dashboard: a tile may carry `audio:`; it then shows a native `<audio controls preload="none">` where the
  screenshot would be, with the Farsi text under it (`dir="rtl"`, Vazirmatn). "Use this" is the decision; undo
  works as for every option. One optional note box, with the hint "anything that sounded wrong (a name, a
  number, too fast, too slow)". No other fields.
- Now, under "Needs you": one row **"Listen: pick the Farsi voice · 2 minutes ›"** to `#try/O-017`, on top while
  O-017 is exploring. Question A-023 (section 4) links to the same place. No file path is shown anywhere.
- **Accept:** from the dashboard's first screen, two taps reach a playing clip, also on a phone at 375px; all
  three play in Chromium and Firefox; a pick writes `current` (`by: author`) in `dev/options.yml`; undo works.
  Shots: `dev/shots/2026-12-11/farsi/d-listen.png`, `m-listen.png`, `m-listen-picked.png`.

### F2. One command renders any ladder video in Farsi
- `video/run-fa.sh <stem>`, for example `video/run-fa.sh osos-0-idea`. Reads `video/scripts-fa/<stem>-fa.md`,
  writes `video/out/<stem>-fa.mp4`, `.vtt`, `.jpg` (poster) and `<stem>-fa.check.json`. Voice, pace and dictionary
  come from one file, `video/fa-voice.yml`, which F1's pick rewrites; env can override.
- **Scenes are the English ones.** No per-video Farsi scene file. `common/visuals.py` (the P1 slides the English
  V0 to V4 use) gets a language switch: `dir="rtl"`, Vazirmatn embedded, mirrored layout, Persian digits, texts
  from the Farsi script. The scene ids and order in the Farsi script must equal the English script; the run
  fails with a clear message if they differ. `visuals4_fa.py` stays for the WLF video only.
- **Speech check, in the run:** Whisper medium transcribes the audio (`align_fa.py`). Report WER and CER after
  normalising spelling variants (ZWNJ or space, ی/ي, ک/ك, ٔ, digits to words), so WER means words heard wrongly.
  Gate: total CER at most 10% and no scene above 15%; above that the run exits non-zero and prints the words
  heard wrongly, as candidates for the dictionary. The numbers go into `check.json` and onto the page (F4).
- **Pronunciation dictionary:** one file, `common/pronounce-fa.json` (merge v2 into it). Each entry: written
  form, spoken form, why, `reviewed: false`. Add OSOS (spoken as four letters, "او اس او اس") and the four
  Basics names. Used for the voice only; captions and transcript keep the plain spelling.
- **Accept:** `video/run-fa.sh osos-0-idea` on a warm cache finishes in under 3 minutes and passes the gate;
  the video is 25 to 40 s; frames read right to left, letters joined; a voice change is one edit in
  `fa-voice.yml`. Shots: `dev/shots/2026-12-11/farsi/v0-fa-scene1.png` to `scene3.png`,
  `v0-fa-t10.png` (frame with caption). Report WER, CER and render time in `video/RESULTS.md`.
- If the English V0 script and scenes are not in yet, build the switch against `wlf-propaganda-en.md` in P1.

### F3. Farsi scripts: AI draft now, a native speaker is the gate
- `video/scripts-fa/osos-0-idea-fa.md` first, then `basics-1-science-fa.md` to `basics-4-both-fa.md` as each
  English script lands. Drafted by an AI builder from the English script, sentence by sentence, in plain
  spoken Persian for everyone ("a child or a grandmother"): short sentences, no borrowed terms where a common
  Persian word exists, ZWNJ written as `_`, Persian digits.
- Header of every Farsi script (provenance): source file and its commit, translator model and date,
  `status: ai-draft`, `reviewed_by: none`, and the open wording questions (at most five, each with the choice
  made). The same fields go into `<stem>-fa.check.json`, so the page reads its label from the file.
- **The gate:** `status` becomes `reviewed` only by a commit that names a native speaker's review (a pseudonym
  is enough) and its date. No AI and no program may set it. Until then every surface says "not reviewed".
- **Accept:** V0 Farsi script exists with the header; at most 70 Persian words; `run-fa.sh` passes on it.

### F4. Where Farsi videos are seen
- **One Farsi ladder page, `/fa/video/`** (`dir="rtl"`, Vazirmatn, built from the files of F2 and F3): V0 on top
  with its words beside it, then V1 to V4 as they come, then the WLF video with a link to the Farsi case.
  This is the Farsi home rung. It is not a translated site: no other Farsi page is added.
- **Farsi case page** `/fa/case/wlf-propaganda/`: its player plays `wlf-propaganda-fa` (today `shell/case.js`
  plays only the English file).
- **Links** to `/fa/video/`: one small "فارسی" under the V0 player on the English home, the Farsi case page, the project page.
- **Label, on every Farsi player, above it and never hidden:** "ترجمه و صدای ماشینی؛ هنوز هیچ فارسی‌زبانی آن را
  بازبینی نکرده است" (machine translation and machine voice; no Persian speaker has reviewed it yet), with the
  voice name, its licence, the check numbers and a link to the script. Also as the first cue of the `.vtt`.
  The label text comes from `status` in the script header; it changes only through the gate of F3.
- `video/publish.txt` gets `osos-0-idea-fa` and `wlf-propaganda-fa` (`p4-best-fa` renamed). Never sample clips.
- **Accept:** on a phone at 375px `/fa/video/` shows label, player and words on the first screen; the video
  plays with RTL captions in Chromium and Firefox; the link from `/en/` works. Shots:
  `dev/shots/2026-12-11/farsi/m-fa-video.png`, `d-fa-video.png`, `m-fa-case-player.png`, `m-en-home-fa-link.png`.

### F5. After the author's pick (small, each on its own)
- Re-render all Farsi videos with the picked voice; note the pick in `video/RESULTS.md`. Then V1 to V4 in Farsi.
- Reviewer's sheet: the old `video/out/listen-fa.html` cut to names, numbers and wording questions of the scripts in
  use, one voice, served on the project page. For any native speaker, not a task for the author.
- **F6, only if the answer is "none is good enough":** on the V0 text only, try MOSS-TTS-Nano-Persian with short
  sentences, Chatterbox Persian built from source, then one paid voice with cost and licence; each a tile in O-017.

## 3. The default voice (decided; nothing waits)

Piper `fa_IR-ganji_adabi-medium` (CC0, clean chain, best check among voices that may be published), with the
vowel-mark dictionary. Pace: `length_scale` 1.0 for V0 to V4 (short videos; the clearest setting by the check,
mean CER 6.8% against 8.4% at 0.75), 0.75 for the three-minute WLF video. The author's pick in O-017 replaces
it. Every video made before the pick is re-rendered after it, which costs minutes.

## 4. What not to do now

- No site-wide Farsi, Farsi Basics pages or Farsi top bar work. The old `/fa/` site stays unlinked.
- No new voices or engines before the author has listened (F6 is the only door). No three-rater study yet.
- No Farsi scene files made by hand per video. No karaoke captions. No GPU work. No Farsi Taiwan video, V5 or V6.
- No "reviewed" or "ready" on anything Farsi before the gate of F3. One question to the author, not five.

## 5. Question for the author (for `dev/questions.yml`)

- **A-023**, area Farsi video: "Listen to three Farsi voices read the same 30 seconds and pick one (2 minutes)."
  Context: "Open Try & compare, item O-017. Until you pick, videos use Piper ganji_adabi."
  Options: "I picked one in O-017" (recommended) · "None is good enough (note what was wrong)". Ask when F1 is live.
