# English landing video · version 4

Run from video/landing. The script is the platform file at
site/projects/video-explanations/scripts/osos-pilot-layman-en.md.
Two spaces separate narration cues. Preserve the 35 cue positions or
update the matching frame timings and chapter boundaries in render.py.

1. Run python3 voice.py with NumPy, ONNX Runtime, libespeak-ng and the
   project's cached Kokoro v1.0 model and voices under OSOS_VIDEO_CACHE/models.
2. Run python3 render.py with NumPy, Pycairo, Pillow, Noto Sans and Noto Serif,
   and FFmpeg on PATH. Use the preview argument for a contact sheet only.
3. Inspect the MP4, WebVTT, poster and chapter sheet under video/out.
   The MP4 and intermediate WAVs are local build outputs. Retain the MP4
   when moving the site build to another machine.

The chart is fictional. Averages are 4, 7 and 9 before including zero,
then 4, 7 and 6. The sensor fault is a hypothesis for viewers to question.
The automated transcription spot check used PocketSphinx. No human review
or full pipeline speech quality approval is claimed.
