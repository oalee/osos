# Video pipelines for explainers (O-011, project "Video explanations with AI", deliverable D2)

AI draft, 2026-12-10. Three open pipelines turn one script
([`wlf-propaganda-en.md`](../site/projects/video-explanations/scripts/wlf-propaganda-en.md)) into a 2 minute narrated video.
Everything runs locally, on CPU, with open-source tools, no API keys and no paid services. English first; a Farsi build of P4 exists (see below).

| Pipeline | One command | Picture | Voice |
|---|---|---|---|
| [P1 Slides + voice](p1-slides/README.md) | `video/p1-slides/run.sh` | HTML slides to PNG (Playwright) | Piper, `en_US-lessac-medium` |
| [P2 Animated scenes](p2-animated/README.md) | `video/p2-animated/run.sh` | CSS animation recorded with Playwright video | Kokoro, `af_heart` |
| [P3 Karaoke captions + speech check](p3-karaoke/README.md) | `video/p3-karaoke/run.sh` | Dark card, word-by-word highlighted text (ffmpeg/ASS) | Kokoro, `bm_george` |

Each command takes an optional voice name (for example `video/p1-slides/run.sh en_GB-alan-medium`). Output goes to `video/out/`
(`.mp4`, `.wav`, `.webm` and `out/work/` are git-ignored; the `.vtt` caption files are small and may be kept).

## What you need
Linux, Docker, `ffmpeg` and `python3` on the host (nothing else; the scripts call Docker through `sg docker`).
First run builds two images (`osos-tts` 0.6 GB, `osos-pw` 2.7 GB, based on `mcr.microsoft.com/playwright:v1.49.0-noble`) and downloads
models into `~/claude/osos-video-cache/` (override with `OSOS_VIDEO_CACHE`). Models are not stored in the repository.
The NVIDIA container toolkit did not work on the test machine (`docker run --gpus all` fails: no GPU driver for Docker), and
none of this needs a GPU anyway: all runs were CPU only (16 cores).

## Layout
- `common/script_parse.py` script markdown to scenes.json; `tts.py` Piper or Kokoro per scene; `align_qa.py` faster-whisper word times and word error rate;
  `visuals.py` the scene HTML; `browser.py` Playwright slides or recording; `assemble.py` ffmpeg, WebVTT and burned captions;
  `karaoke.py` ASS word highlighting; `frames.sh` three screenshots.
- `docker/` the two Dockerfiles.

## Farsi (P4 in Persian, AI draft)
`video/p4-best/run-fa.sh [piper-voice] [speaker]` builds `out/p4-best-fa.mp4` from `scripts-fa/wlf-propaganda-fa.md` (AI draft translation, needs a native
speaker's review): right-to-left diagram scenes (`common/visuals4_fa.py`), Vazirmatn font (`fonts/`, SIL OFL 1.1, embedded, no CDN), Persian Piper voice
(default `fa_IR-ganji_adabi-medium`, CC0), Whisper medium for word times and a CER check. Helpers: `common/fa_text.py` (numbers to words for the voice,
Persian digits for captions), `common/pronounce-fa.json`, `common/tts_fa.py`, `common/align_fa.py`, `common/asr_fa.py`, `common/sample_fa.py`.
Voice comparison and what to listen for: the "Farsi" section of [RESULTS.md](RESULTS.md).

## Licences of what is used
| Item | Licence | Notes |
|---|---|---|
| Piper (`piper-tts` 1.9) | GPL-3.0-or-later | the program; voices have their own licence |
| Piper voice `en_US-lessac-medium` | Blizzard 2013 Lessac dataset licence (see its model card) | check terms before commercial use |
| Piper voice `en_GB-alan-medium` | All rights reserved (Mycroft AI), **not for commercial use** | tested only; do not publish with it |
| Kokoro-82M, `kokoro-v1.0.onnx` (ONNX release by `kokoro-onnx`) | Apache-2.0 | model weights by hexgrad; `kokoro-onnx` code is MIT |
| faster-whisper, Whisper `small` model | MIT / MIT | used only to time and check our own audio |
| Playwright, Chromium, ffmpeg | Apache-2.0, BSD-style, LGPL/GPL | ffmpeg build on the host decides |
Licences were read from the model cards and package metadata on 2026-12-10 and are not legal advice; verify before reuse.

## Disk use
Models 458 MB (Kokoro 326 MB + voices 28 MB, two Piper voices of 63 MB each), Whisper small 464 MB: cache folder about 0.9 GB, outside the repo.
Docker images (osos-tts 0.6 GB, osos-pw 2.7 GB) are extra.

## Comparison and honest notes
See the table in [RESULTS.md](RESULTS.md). The author must still listen and watch: speech-recognition checks are only a proxy
for how a voice sounds.
