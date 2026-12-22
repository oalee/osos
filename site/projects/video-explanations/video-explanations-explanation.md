---
title: "Video explanations with AI: explanation"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/35-opus-write-real-project-proposals.md
    human_reviewed: false
---

# Video explanations with AI: the problem, the idea and how it would work

**This page explains in plain language why the proposal exists and how it would work.** Numbers in brackets like (C1) point to the claims in the [details](video-explanations-details.md).

## Summary

Open Science wants every explanation to exist as a short narrated video, because understanding by everyone is its hardest requirement ([P-005](../../decisions.md#p-005)). This project builds and compares at least three open-source pipelines that turn a source text (a paper section or a wiki page) into a 60 to 90 second narrated video in English and Farsi, using either the user's own API keys or fully local open-weight models. The deliverable is research and development: measured learning effect, accuracy against the source, cost and time per finished minute, licences, Farsi quality, accessibility and provenance, plus the code, the videos and an honest report.

## Problem

**Text alone does not reach everyone.** The Open Science explainers are text and still images. An early video exists but is outdated ([P-005](../../decisions.md#p-005)).

**Narrated video, done well, helps learning.** A systematic review of randomised trials in higher education found that replacing existing teaching with video gave a small learning gain (g = 0.28) and adding video to existing teaching gave a larger one (g = 0.80); the authors warn of possible experimental and publication bias [@noetel2021video]. "Done well" matters. Mayer's research on multimedia learning gives design principles with experimental support, among them coherence (leave out extra material), signalling (highlight the key structure), redundancy (do not add on-screen text that repeats the narration), segmenting (learner-paced parts), pre-training (key terms first) and modality (spoken words with pictures rather than printed words with pictures) [@mayer2020multimedia; @mayer2003nine]. Length matters too: in 6.9 million viewing sessions on edX, engagement dropped sharply for videos longer than about six minutes, and informal, hand-drawn styles held attention well [@guo2014video]. These findings are why Open Science limits videos to about six minutes with narration, captions and a transcript (design document, section 9, rule 5).

**Making such videos by hand is slow and expensive.** AI can now write scripts, draw diagrams with code, synthesise speech and even generate video. Nobody has shown which combination gives videos that are accurate, open, affordable, and good in Farsi as well as English. Commercial tools hide their methods and lock content in. Open Science needs a pipeline anyone can inspect, rerun and improve.

## Research questions

- **RQ1 Learning.** Which pipeline produces the largest learning gain for non-experts (score after watching minus score before), compared with reading the same text?
- **RQ2 Accuracy.** How many of a video's claims are supported by the source, and how many are wrong or invented?
- **RQ3 Cost and time.** What does one finished minute cost in money and in human time, per pipeline?
- **RQ4 Farsi.** Which text-to-speech (TTS) gives Farsi narration that native speakers rate as acceptable? (Recorded as [Q-016](../../decisions.md#q-016).)
- **RQ5 Openness.** Can a pipeline that runs only on open-weight models, on the user's own computer, reach quality close to the paid ones?
- **RQ6 Accessibility and provenance.** Does every video meet the Open Science rules (captions, transcript, chapters, alt text for stills) and carry a complete provenance record (models, prompts, sources, costs)?

## Prior work

Several open-source research systems already generate explanatory video. This project reuses them where possible rather than building from scratch.

| System | What it does | Licence | Notes |
|---|---|---|---|
| Paper2Video / PaperTalker [@zhu2025paper2video] | Paper → slides, subtitles, speech, cursor and talking head; benchmark of 101 papers with author-made videos | MIT ([repo](https://github.com/showlab/Paper2Video)) | Recommends GPT-4.1 or Gemini 2.5 Pro by API; talking head uses Hallo2; speech is cloned from a reference voice clip; needs a 48 GB GPU per its README |
| Code2Video [@chen2025code2video] | Planner, coder and critic agents write Manim animation code for teaching videos; TeachQuiz metric for knowledge transfer | MIT ([repo](https://github.com/showlab/Code2Video)) | Reports best code from Claude Opus 4 and layout critique from Gemini 2.5 Pro, both by API |
| TheoremExplainAgent [@ku2025theoremexplainagent] | Agents plan a story and write Manim code for long theorem explanations; TheoremExplainBench | Not verified | Code linked from the [project page](https://tiger-ai-lab.github.io/TheoremExplainAgent) |
| Manim Community | Python library for drawing explanatory animations with code | MIT ([repo](https://github.com/ManimCommunity/manim)) | Basis of the two systems above |
| Piper TTS voices | Fast local TTS; Persian voices (`fa_IR`, for example "amir") exist | Repository MIT; each voice has its own model card ([voices](https://huggingface.co/rhasspy/piper-voices/tree/main/fa/fa_IR)) | Per-voice licence to check |
| Meta MMS-TTS Persian | Open-weight Persian TTS | CC-BY-NC 4.0 ([model](https://huggingface.co/facebook/mms-tts-fas)) | Non-commercial: allowed for Open Science, but limits reuse of the videos |
| Wan 2.2 TI2V-5B | Open-weight text/image-to-video, 720p at 24 fps | Apache 2.0 ([repo](https://github.com/Wan-Video/Wan2.2)) | Reported under 9 minutes per 5-second clip on one RTX 4090 ([the-decoder](https://the-decoder.com/alibaba-launches-wan2-2-its-improved-open-source-video-generation-model/)) |

None of these systems reports Farsi results or money cost per minute in the sources checked, and none was evaluated with a learning test on lay audiences in the way RQ1 asks. That is the gap.

## Approach

**Input:** a source text with a stable identity (a paper section or a wiki page at a given Git commit). **Output:** a 60 to 90 second video, captions (SRT), a transcript, chapters, and a provenance file.

All pipelines share the first steps:

1. **Extract** the key claims of the source (an LLM drafts, a person checks).
2. **Script** a narration of about 150 words per minute that only uses checked claims, following Mayer's principles (one idea per segment, key terms first, no on-screen text that repeats the narration).
3. **Verify** the script against the source: every sentence is linked to the claim it states; unsupported sentences are removed (see [Q-011](../../decisions.md#q-011)).
4. **Narrate** with TTS.

Then the pipelines differ in how pictures are made:

| Pipeline | Pictures | Assembly | Runs on |
|---|---|---|---|
| **A. Diagrams and slides** | Diagrams written as code (Mermaid, SVG) and simple slides | ffmpeg | API keys or local |
| **B. Code-drawn animation** | Manim animations written by an agent, as in Code2Video | Manim + ffmpeg | API keys or local |
| **C. Generated stills** | 6 to 12 generated images per minute, with slow pan and zoom | ffmpeg | API keys |
| **D. Direct video generation** | A video model makes the moving pictures from the script | ffmpeg (narration laid over) | API keys |
| **E. Fully local** | A or B with an open-weight LLM, Piper or MMS TTS, optionally Wan 2.2 | ffmpeg | User's own computer, no keys |

**Bring your own key.** All code is open source in the repository `osos/video-explanations`. Paid services are called with the user's own API key, read from an environment variable and never stored or logged. Every run writes a cost log (tokens, characters, images, seconds of video) so that cost per minute is measured, not guessed.

**Same inputs for everyone.** Three test sources (one Basics page, one Open Science decision record, one finding from the [Woman Life Freedom paper](../wlf-propaganda/wlf-overview.md)), each in English and Farsi. Outside pipelines and hand-made videos are judged on the same sources and rubric ([Q-014](../../decisions.md#q-014)).

**Next:** the [details](video-explanations-details.md): deliverables with measures, cost, risks, open questions and claims. Or go back to the [overview](video-explanations.md).
