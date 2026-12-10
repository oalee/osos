# P3 Karaoke captions + automatic speech check

Command: `video/p3-karaoke/run.sh [kokoro-voice]` (default `bm_george`). Output: `out/p3-karaoke-en.mp4` and `.vtt`.

Different idea: no slides. A dark card shows the on-screen text, and the narration is shown a few words at a time with the spoken word
highlighted. Word times come from running faster-whisper (Whisper `small`, CPU) on our own audio, which also gives a word error rate
of the voice against the script (a rough check of pronunciation, names and numbers). Pure ffmpeg + ASS; no browser.
