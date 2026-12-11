# Results of the first run (2026-12-10, AI draft)

Machine: 16 CPU cores, 61 GB RAM, RTX 3060 Laptop 6 GB. **All runs used the CPU only**: Docker could not see the GPU
(`docker run --gpus all` fails: no GPU device driver for Docker), and nothing here needs one. Same script (366 words, 6 scenes). English only.

| | P1 Slides + voice | P2 Animated scenes | P3 Karaoke captions + check |
|---|---|---|---|
| Output | `out/p1-slides-en.mp4` 3.2 MB, 2:10 | `out/p2-animated-en.mp4` 7 MB, 2:19 | `out/p3-karaoke-en.mp4` 3 MB, 2:26 |
| Render time (whole command, warm cache) | 30 s | about 300 s (real-time recording) | 135 s (of which 30 s speech check) |
| Voice | Piper lessac-medium (63 MB) | Kokoro af_heart (326 MB + 28 MB) | Kokoro bm_george |
| Voice speed on CPU | 125 s audio in 5 s | 134 s audio in 42 s | 139 s audio in about 45 s |
| Compute | CPU | CPU | CPU |
| Models on disk | 63 MB | 354 MB | 354 MB + Whisper small 464 MB |
| Licences | Piper GPL-3.0; voice: Blizzard 2013 Lessac licence | Kokoro Apache-2.0 | Kokoro Apache-2.0, faster-whisper/Whisper MIT |

Speech check (Whisper small transcribes our own audio; word error rate against the script; lower is better; a proxy, not listening):

| Voice | WER | Lippmann (as heard) | Bernays | Mahsa Amini (as heard) |
|---|---|---|---|---|
| Piper en_US-lessac-medium | 2.4% | "Lippman" | ok | "Masa Amini" |
| Piper en_GB-alan-medium (not commercial) | 2.7% | "Libman" (probably wrong) | ok | "Masa Amini" |
| Kokoro af_heart | 1.9% | "Lipman" | ok | "Masa Amini" |
| Kokoro bm_george | 1.9% | "Lippmann" | ok | "Maseramini" (run together, probably wrong) |

Whisper's spelling cannot tell "Lippman" from "Lippmann", but "Libman" and "Maseramini" suggest real mispronunciations.
Whisper heard "Masa" for "Mahsa" from three voices (this may be only its spelling); a fix is to write the names phonetically in the narration only (for example "Mah-sa") or
to give the voices a pronunciation dictionary. **The author must listen to all voices; I could not.**

## Honest quality notes
- **Voice:** Kokoro is the more natural of the two engines (smoother rhythm, fewer flat sentence ends); Piper medium is clearly synthetic
  but clear and 10 times faster. These are expectations from the models and the checks above; a human listening test is still needed (D6).
- **Visual clarity:** P1 and P2 share a clean card design (big title, one visual, source line); both are readable. P2 adds simple build-in
  animation, which helps the eye follow the narration but adds little meaning. P3 has no visual at all except the words: clear, but plain.
- **Captions:** P1/P2 captions are timed by character share per sentence, so they drift by up to a second inside long scenes. P3 timings
  come from speech recognition and follow each word closely.
- **Faults seen:** captions can sit over the lower part of the picture; the title and the big on-screen visual repeat each other in scene 6.
- **Not done:** Farsi (paused by the author), Paper2Video (needs paid LLM APIs and large GPU models; not tried), XTTS v2 (non-commercial
  licence and no Persian), GPU.

## Verdict
P1 is the cheapest to run and to change (30 s); P2 looks best for 10 times the time; P3 is the most accurate on captions and gives a free
pronunciation check. Best now: **P2 visuals with Kokoro voice, captions timed as in P3** (a merge not yet built). Next: listen and fix the names,
add the speech check to P1/P2, try Kokoro voices `af_bella` and `bm_lewis`, then Persian with Piper `fa_IR` when the author resumes Farsi.

## P4 Best (added later the same day)
`video/p4-best/run.sh`: P2-style animation with diagram visuals (`common/visuals4.py`), Kokoro `af_heart`, names respelled for speech only
(`common/pronounce.json`), captions timed from Whisper word times, speech check in the run. 2:19, about 235 s to render on CPU, word error rate 1.9%.
Whisper hears Lippmann, Bernays, Mahsa Amini and MEK correctly (it spells "Lippmann" as "Lipman" or "Lippman", which sound the same). Still needs a human listen.


# Farsi (2026-12-10, AI draft): P4 in Persian

Everything here is an AI draft. **Translation, voice and captions were checked by programs and by looking at frames; nobody has listened or read them as a native speaker.**
CPU only (16 cores). Same 6 scenes and facts as the English P4 script; 423 Persian words.

## What was built
| Item | File |
|---|---|
| Persian narration (AI draft translation, marked as such) | `video/scripts-fa/wlf-propaganda-fa.md` (the site script was not touched; `site/` is off limits) |
| Full video | `video/out/p4-best-fa.mp4` (7.4 MB, 3:44, git-ignored) and `p4-best-fa.vtt` (RTL WebVTT) |
| Run it | `video/p4-best/run-fa.sh [piper-voice] [speaker]` (6.5 min warm: voice 8 s, speech check 110 s, real-time scene recording about 4 min) |
| Voice samples (about 22 s each, scene 1) | `video/out/fa-sample-<voice>.mp4` and `.wav` for 8 voices |
| RTL scenes | `video/common/visuals4_fa.py` (Vazirmatn embedded as data URI, no CDN) |
| Font | `video/fonts/Vazirmatn-{Regular,Bold}.{ttf,woff2}` + `OFL.txt`, Vazirmatn v33.003, SIL OFL 1.1 |
| Helpers | `common/fa_text.py` (numbers to words, Persian digits, normalising for the check), `pronounce-fa.json`, `tts_fa.py`, `align_fa.py`, `asr_fa.py`, `sample_fa.py`; `assemble.py` and `script_parse.py` got small Farsi branches (English output unchanged) |
| Frames I looked at | `dev/shots/video-fa-slide1..6.png` (scenes), `video-fa-t75/t120/t180.png` (video frames with burned captions), `video-fa-sample-caption.png` |

## Voices (Q1 and Q2)
Speech check: faster-whisper **medium** (int8) transcribes our audio; CER = character error rate against the spoken text (digits turned into words), spaces and ZWNJ ignored.
Whisper `small` was clearly worse on Persian (same 5 Piper samples: CER 13 to 24%, vs 5 to 19% with medium), so only medium is used. WER is inflated by spelling variants
(می‌کنند / می کنند, واژه / واژهٔ) and is shown only for completeness. Speed = audio seconds made per second of CPU time on this machine.

| Voice | Licence (read from model card 2026-12-10) | Size | CPU speed | CER sample (22 s, delivered file) | CER full script | Verdict |
|---|---|---|---|---|---|---|
| Piper `fa_IR-ganji_adabi-medium` | CC0 data; chain amir (CC0, from Flemish rdh CC0) to ganji to ganji_adabi: clean | 63 MB | 218 s in 8 to 13 s (about 20x real time) | 6.2% | 7.2% (6.6% with ZWNJ as space) | **recommended** (slow, literary reading: video 3:44) |
| Piper `fa_IR-gyro-medium` | model card says "License: See URL" (a GitHub profile): **unclear, do not publish** | 63 MB | 152 s in 10 s | 5.3% | 7.0% | best CER and fastest speech, but licence unclear |
| Piper `fa_IR-ganji-medium` | CC0 data, clean chain | 63 MB | 193 s in 14 s | 6.7% | 9.1% | usable, second choice |
| Piper `fa_IR-reza_ibrahim-medium` | data CC0, but fine-tuned from the English lessac voice (Blizzard 2013, research use), so unsafe for publishing | 63 MB | 241 s in 14 s | 6.0% | 13.1% | dropped (worst on full script, licence) |
| Piper `fa_IR-amir-medium` | CC0 | 63 MB | 22 s in 0.7 s | 15.4% (first run 18.7%) | not run | dropped early |
| Piper `fa_IR-magnoliasis-medium` | **none** ("no one has granted any rights") | 63 MB | not tested | not tested | not tested | excluded on licence |
| `alifthi/persian-TTS` (VITS ONNX, Piper-compatible, 7 speakers, new 2026) speakers 1 and 2 | **CC-BY-4.0** (commercial use allowed, credit "Ali Fathi"; trained on FLEURS, GPTInformal, Mana-TTS, all open licences; lessac-free) | 76 MB | 22 s in 0.7 s | spk1 11.9%, spk2 8.2% (other speakers 0,3,4,5,6: 11.8 to 19.5% in the first run) | not run | clean licence but slightly worse than ganji_adabi; samples provided; worth a listen |
| Meta `facebook/mms-tts-fas` (VITS, 36 M parameters) | **CC-BY-NC-4.0: non-commercial, ruled out for anything but a test** | 139 MB | 31 s in 5.7 s (PyTorch CPU, 5 s load) | 13.4% | not run | test only, dropped |

Dropped early without a full run: amir (worst sample), MMS (non-commercial and 13% CER), magnoliasis (no licence), reza_ibrahim after the full run.
**Not tested (researched only, from model cards):** `mehdi-hf/pocket-tts-farsi-v2` (CC-BY-NC, so out); `nimaaaAI/MOSS-TTS-Nano-Persian` (Apache-2.0, 117 M parameters, 1.1 GB, voice cloning needs a reference clip and the project's own code; trained on Common Voice; **the most interesting newer model to try next**);
`mazrba/Chatterbox-TTS-Persian-gguf` (MIT, about 1.5 GB GGUF, needs a llama.cpp-style runtime, likely slow on CPU); `KEYHAN-A/aava-tts-persian-3b` (Apache-2.0, Orpheus 3B, 7.6 GB, too slow on CPU)
`C1Tech/OmniVoice_Persian_TTS` (Apache-2.0, 3.3 GB); `Kamtera/persian-tts-*-vits` (OpenRAIL or unstated, Coqui checkpoints of several GB, old).
Kokoro (our English voice) has no Persian voice; XTTS v2 has no Persian and a non-commercial licence.
Cloud and paid services were only noted, not used (no keys): from general knowledge (not checked today) Azure neural TTS has Persian voices (fa-IR Dilara and Farid), ElevenLabs and OpenAI TTS can read Persian text. None of these is open or local.

Other tests: ZWNJ in the TTS input kept versus replaced by a space (ganji_adabi, full script): CER 7.2% vs 6.6%, within noise; space is the default in `tts_fa.py`.
Final full video: ganji_adabi, Whisper medium CER 6.4% (WER 32.9%).

## Text, numbers, names, punctuation (Q3)
- AI draft translation in `scripts-fa/wlf-propaganda-fa.md`, marked "AI draft, needs a native speaker's review"; open wording questions are listed at the top of the file (گشت ارشاد, پرچم‌تکانی, هشتگ vs برچسب, whether MEK should get its full name مجاهدین خلق).
- The script is written with Persian digits (۱۹۲۲, ۴۶۵, ۸ درصد); the voice gets words (هزار و نهصد و بیست و دو, چهارصد و شصت و پنج, هشت درصد) from `fa_text.speech()`; captions and charts keep digits.
- ZWNJ: written as `_` in the script (so it cannot be lost by editors), converted to U+200C when parsed; captions keep it (می‌شنوید), and frames show it correctly.
- Punctuation: Persian ؟ ، « » ؛; sentence splitting for captions includes ؟.
- Names: Persian script (والتر لیپمن, ادوارد برنیز, مهسا امینی) are read by espeak as written; `pronounce-fa.json` only respells MEK (ام ای کی) and توییتر (توئیتر). In the speech check Whisper wrote "برنیز" correctly but "والتر لیپمن" as "والتردی پمن" (probably a mispronounced or split name; to listen for), and "مهسا امینی" as "محسا امینی" (probably only Whisper's spelling); only a native ear can tell if they sound right.

## Visuals and captions (Q4)
Looked at all 6 scene frames and three video frames. What I could judge: letters are joined (shaping works in Chromium and in ffmpeg/libass), text runs right to left,
the layouts are mirrored (first box on the right, arrows point left, bars grow from the right, timeline runs from 1922 on the right), ZWNJ forms (می‌خواهد, واژه‌های) look right, the burned captions wrap in two lines with the full stop at the left end, as it should be in RTL,
and the mixed "MEK، یک گروه مخالف" reads correctly. Persian digits in the chart (۴٫۱٪ ۳٫۵٪ ۰٫۲٪ ۹۲٫۲٪, axis ۰٪ ۵۰٪ ۱۰۰٪). Faults and doubts: Vazirmatn draws the Persian zero as a small ring and the decimal separator ٫ looks like a slash at this size (normal for the font, but the author should say if it reads well);
scene 3 repeats the title in big letters (as in English); the caption box is opaque black as in the English version; the animated state of scenes 4 and 6 was only seen in the middle of the build-in animation.
The WebVTT file has `Language: fa` and a NOTE line; I did not open it in a browser player, so "renders correctly" is only checked for the burned-in captions.

## Recommendation
Use **Piper `fa_IR-ganji_adabi-medium`** (CC0, clean chain, CER 6 to 7%, 20 times faster than real time) for the Farsi P4 now; keep `alifthi` speaker 2 (CC-BY-4.0) as the alternative if the author likes it better. `gyro` sounds best by the ear-less numbers but has no clear licence.
Piper medium voices are clearly synthetic; expect a flat, slow reading (ganji_adabi runs 218 s for 423 words, about 116 words a minute, so the video is 3:44 against 2:26 in English).

## What the author must listen to and judge
1. All sample files `out/fa-sample-*.wav`: naturalness, speed, accent, which speaker. A low CER only means Whisper understood it.
2. Names: لیپمن, برنیز, مهسا امینی, ام ای کی, توییتر; numbers read aloud (سال هزار و نهصد و بیست و دو, ...).
3. The translation: meaning, tone, the open questions listed in the script header; "املا" for look-alike spellings of the hashtag.
4. Short vowels: Piper (espeak) has to guess them from unvowelled text; wrong guesses (such as the word واژه, which Whisper sometimes heard as "واجه") would show up here. Diacritics in the narration or a respelling map are the fix.
5. Captions: line breaks, timing against the voice, and the on-screen layout in the real video (`p4-best-fa.mp4`).

## Gaps
No one listened; no native review; WebVTT not tested in a browser; MOSS-TTS-Nano-Persian, Chatterbox-Persian and the cloud services not tested; speaker choice among `alifthi`'s 7 voices is by CER of one 22 s sample (noisy, a few points either way); Whisper medium is itself imperfect on Persian, so CER is a rough proxy;
the gyro licence was not resolved (the model card points to a GitHub profile only).
Disk used: models cache 0.9 to 2.7 GB (+1.8 GB: Whisper medium 1.5 GB, 6 Persian voices 0.4 GB), `video/out` 240 MB (128 MB of it work files), fonts 0.4 MB, frames in `dev/shots` a few MB; scratch files (MMS packages 1.2 GB) deleted. Disk free now 47 GB.

# Farsi, second round (2026-12-11, AI draft): listening page, two newer voices, vowels and pace, captions, Taiwan video
Still an AI draft; **nobody has listened or read as a native speaker.**

## 1. Listening page
`video/out/listen-fa.html` (local, git-ignored, marked TEST PAGE; built by `video/listen_fa.py`, audio in `video/out/listen-fa/`, 2.5 MB). Same 22 s of scene 1 in every voice (first Play button on the first phone screen),
then 7 names and 5 number sentences in 5 voices, the open translation questions, captions, overall pick; one line to answer per item, saved in the browser, a button gathers the answers to copy.
Licence badges: red = listening only (gyro: unclear; reza_ibrahim: unsafe chain; MMS: non-commercial). Shots: `dev/shots/2026-12-11/E/d-listen-fa.png`, `m-listen-fa.png`, `m-listen-fa-names.png`.
Serve it with any static server (`python3 -m http.server` in `video/out`) or open the file directly.

## 2. Two newer voices (stopped by course correction after the first run)
| Voice | Licence | Result |
|---|---|---|
| `nimaaaAI/MOSS-TTS-Nano-Persian` (117 M, voice cloning from a 10 s clip of our own CC0 Piper voice) | Apache-2.0 (tokenizer Apache-2.0; trained on Common Voice) | runs on CPU with torch 2.7 (needs `trust_remote_code` and the project's repo on the path, 1.1 GB of Python packages, 0.6 GB of weights). Speed: 3.4 s of audio in 18 s (about 5x slower than real time, 20 s load). Quality by the check: **CER 65%** on the first four sentences: it dropped most of the long third sentence (the README warns about long input). Short sentences only; names and numbers not tested. Audio is on the listening page for accent only. **Not usable for the full script as it is.** Code: `common/moss_fa.py` |
| `mazrba/Chatterbox-TTS-Persian-gguf` (MIT, 1.1 GB + 0.35 GB) | MIT (base Chatterbox MIT) | **not run**: it needs the prebuilt CrispASR binary from GitHub, and the permission system refused to run a downloaded third-party binary. Files were downloaded to scratch (1.5 GB) and are deleted. Left as a gap |
Neither is clearer than ganji_adabi, so no full script was made.

## 3. Short vowels and pace
- Vowel marks for the voice only: `common/pronounce-fa-v2.json` (base map plus 17 words with fatha/kasra/damma: واژِه, فِکر, آگاهانِه, لیپمَن, اِرشاد, هَشتَگ, شَبیه, اِشاره, عَوَض, کارشِناسان, مَهسا, پَرچَم‌تَکانی, اِدوارد, کُنترُل, پِلَتفُرم, بَرانگیخت). The words came from what Whisper heard wrongly (واجه for واژه, فیکش for فکر, حشتگ for هشتگ, ...). Captions and the check text keep the plain spelling. Whisper's mismatches also include many plain spelling variants (می‌شنوی/میشنوی), which are not errors.
- CER per scene, Whisper medium, scenes 1 to 5 (scene 6 was dropped by a script slip in the comparison): plain 4.1 / 4.9 / 6.5 / 5.9 / 12.7 (mean 6.8%); with vowel marks 4.1 / 4.2 / 5.5 / 8.1 / 9.3 (mean 6.2%): a small gain, within noise; whether the vowel marks sound better only an ear can say.
- Pace (Piper `length_scale`, `LS` in `tts_fa.py`): 1.0 = 217 s of audio; 0.75 = 175 s (mean CER 8.4%); 0.65 = 154 s (mean CER 10.7%). Chosen: **0.75 with vowel marks**: full script CER 8.2% (was 6.4%; WER 37.1%), **video 3:00 (was 3:44)**. Still slow-ish and flat; the author must say if 0.75 is clear enough or too fast. The old video is kept as `out/p4-best-fa-slow.mp4` (+ `.vtt`) for a side-by-side listen.
- Run: `video/p4-best/run-fa.sh` (now sets `PRON` and `LS`; override with env). Frame: `dev/shots/2026-12-11/E/d-fa-video-t100.png`. Fault seen: in the burned-in caption "MEK، یک گروه مخالف" the comma lands before MEK at a line break (a bidi wrap detail of libass).

## 4. Captions in a real player
The `.vtt` opened in Chromium (Playwright 1.49) in an HTML `<video>` with a `<track>`: 5 cues loaded, text right to left with the full stop at the left end, readable at 375 px; Chromium's own cue box is drawn over the burned-in caption in this test (the test clip came from the burned-in mp4). Shot: `dev/shots/2026-12-11/E/m-fa-vtt.png`. Chromium cannot play H.264, so a WebM cut of 25 s was used. Not tested: Safari, Firefox, phone players.

## 5. case.fa.yml
`/home/al/claude/osos-projects/wlf-propaganda/paper/case.fa.yml`: 7 parts with the same ids as `case.yml`, each in plain, standard and expert versions, open wording questions, AI-draft line. `tools/check_case.py` on it fails exactly the same paper-anchor lines as `case.yml` (the print build numbers differ from the anchors), so no Farsi-only error.

## Disk used by stream E
Cache `osos-video-cache/hf-moss` 630 MB (MOSS weights, can be deleted); scratch (torch/transformers packages 1.1 GB, Chatterbox files 1.5 GB) deleted at the end; `video/out/listen-fa` 2.5 MB; new `out/work` files about 120 MB (git-ignored). Disk free about 45 GB.

## 6. Taiwan video in English
`video/p4-best/run-tw.sh` (P4 pipeline on `site/projects/video-explanations/scripts/taiwan-en.md`, diagram scenes `common/visuals4_tw.py`, names respelled in `common/pronounce-tw.json`): `video/out/p4-tw-en.mp4` (+ `.vtt`), 2:15, Kokoro af_heart, speech check in the run: **WER 1.4%**. Frame: `dev/shots/2026-12-11/E/d-tw-video-frame.png` (mid-animation, as with the WLF frames). On screen: 5,000 signatures, 262 petitions with 38.5% filled (the narration says "about 38 percent"; 38.5% is from taiwan-join.md), 134 apps, 447 people, 85%; all as in the script. The unconfirmed 5,000/38% figures flagged by stream B stay unconfirmed. Not listened to; g0v and vTaiwan are respelled ("G zero V", "V Taiwan") and only the speech check has judged them.

# One command for Farsi ladder videos: `video/run-fa.sh <stem>` (2026-12-11, AI draft, F2 of docs/PLAN-2026-12-11-FARSI-VIDEO.md)
Voice, pace and dictionary: `video/fa-voice.yml` (`pick` follows the author's choice for O-017). Scenes: `common/visuals.py` in Farsi mode (RTL, Vazirmatn, Persian digits, words-only card; the scene ids and order must equal the English script, else the run stops). Dictionary: `common/pronounce-fa.json` (entries with spoken form, why, `reviewed: false`; v2 merged, OSOS added). Gate: total CER at most 10%, no scene above 15%.
**Nobody has listened; the numbers are from Whisper medium, a proxy.**

| Run | Voice | Audio | Total CER | WER (words heard wrongly, spacing forgiven) | Scenes CER | Render (warm cache) |
|---|---|---|---|---|---|---|
| `ALLOW_NO_EN=1 run-fa.sh osos-0-idea` (trial: the English V0 script is not committed yet) | ganji_adabi, length_scale 1.0 | 29.8 s | 4.4% | 16.9% | 2.2, 5.0, 5.0 | 35 s |
| `run-fa.sh wlf-propaganda` (English ids checked, same scenes) | ganji_adabi, length_scale 1.0 | about 3:40 | 6.3% | 23.8% | 4.1 to 10.3 | 194 s |

Words heard wrongly in V0 (candidates for the dictionary, not yet changed): دانی (دنی), پاسخ (پاسوخ), نتیجه (نتیج), پژوهشگران (پجوهش گران), بخواند (بخاند). Whisper's own errors may be part of this.
V0 in Farsi waits for the English V0 scenes: the card here is words only, the English slides' graphics are not reused yet.

## Farsi V0 and V1 from the English cards (2026-12-11, AI draft, ganji_adabi, length_scale 1.0)
`video/run-fa.sh osos-0-idea` and `osos-1-five-schools`: same cards as the English videos (`visuals_cards.py`, mirrored, Vazirmatn, Persian digits), scene ids checked against the English scripts (passed). Nobody has listened. Piper is not deterministic, so CER moves a few points between runs.
| Video | Audio | Total CER | WER (words heard wrongly) | Scenes CER | Render |
|---|---|---|---|---|---|
| V0 `osos-0-idea-fa` | 27.6 s (video about 30 s) | 6.6% | 25.4% | 2.2, 13.3, 5.0 | 34 s |
| V1 `osos-1-five-schools-fa` | 82 s (video about 1:30, longer than the English 60 s) | 7.9% | 24.6% | 8.9, 8.2, 10.4, 11.5, 7.1, 4.4 | 77 s |
Both pass the gate. Not in `video/publish.txt`: nothing Farsi is published before F4.
