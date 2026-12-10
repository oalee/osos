# P2 Animated scenes

Command: `video/p2-animated/run.sh [kokoro-voice]` (default `af_heart`; try `bm_george`, `af_bella`). Output: `out/p2-animated-en.mp4` and `.vtt`.

Same scene markup as P1, but with CSS animation timed to the narration length. Playwright records each scene as a WebM in real time
(1280x720), so rendering takes about as long as the video. Manim was not needed: HTML/CSS gave enough motion with no extra install.
Voice: Kokoro-82M via ONNX Runtime, CPU (326 MB model, Apache-2.0). Captions as in P1.
