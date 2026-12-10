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
