# P1 Slides + voice

Command: `video/p1-slides/run.sh [piper-voice]` (default `en_US-lessac-medium`). Output: `out/p1-slides-en.mp4` and `.vtt`.

Steps: parse script, Piper speaks each scene (CPU), Playwright (Chromium in Docker) renders one static 1920x1080 slide per scene
(`common/visuals.py`), ffmpeg shows each slide for the audio length plus 0.8 s, WebVTT is timed from audio lengths (split by sentence,
share of characters), captions are burned in and the `.vtt` is kept as a sidecar.
Models: Piper voice 63 MB. Licences and results: see [../README.md](../README.md) and [../RESULTS.md](../RESULTS.md).
