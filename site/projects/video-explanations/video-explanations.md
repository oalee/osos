---
title: "Video explanations with AI: research proposal"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/35-opus-write-real-project-proposals.md
    human_reviewed: false
---

# Video explanations with AI

**Find out which open, AI-assisted pipeline turns a paper or page into a short narrated video that people actually learn from, and what it costs.**

**Status:** proposal (not started) · **Slug:** `video-explanations` · **Repository:** not created yet · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=video-explanations) · [Questions & decisions](../../decisions.md#p-005) · Funding: the author, for now

This is an open research proposal (CC-BY 4.0). Anyone may read it, reuse it, criticise it or propose a better plan. Prices below are estimates from public list prices checked on 2026-12-09; they change often.

## 1. Summary

OSOS wants every explanation to exist as a short narrated video, because understanding by everyone is its hardest requirement ([P-005](../../decisions.md#p-005)). This project builds and compares at least three open-source pipelines that turn a source text (a paper section or a wiki page) into a 60 to 90 second narrated video in English and Farsi, using either the user's own API keys or fully local open-weight models. The deliverable is research and development: measured learning effect, accuracy against the source, cost and time per finished minute, licences, Farsi quality, accessibility and provenance, plus the code, the videos and an honest report.

## 2. Problem

**Text alone does not reach everyone.** The OSOS explainers are text and still images. An early video exists but is outdated ([P-005](../../decisions.md#p-005)).

**Narrated video, done well, helps learning.** A systematic review of randomised trials in higher education found that replacing existing teaching with video gave a small learning gain (g = 0.28) and adding video to existing teaching gave a larger one (g = 0.80); the authors warn of possible experimental and publication bias [@noetel2021video]. "Done well" matters. Mayer's research on multimedia learning gives design principles with experimental support, among them coherence (leave out extra material), signalling (highlight the key structure), redundancy (do not add on-screen text that repeats the narration), segmenting (learner-paced parts), pre-training (key terms first) and modality (spoken words with pictures rather than printed words with pictures) [@mayer2020multimedia; @mayer2003nine]. Length matters too: in 6.9 million viewing sessions on edX, engagement dropped sharply for videos longer than about six minutes, and informal, hand-drawn styles held attention well [@guo2014video]. These findings are why OSOS limits videos to about six minutes with narration, captions and a transcript (design document, section 9, rule 5).

**Making such videos by hand is slow and expensive.** AI can now write scripts, draw diagrams with code, synthesise speech and even generate video. Nobody has shown which combination gives videos that are accurate, open, affordable, and good in Farsi as well as English. Commercial tools hide their methods and lock content in. OSOS needs a pipeline anyone can inspect, rerun and improve.

## 3. Research questions

- **RQ1 Learning.** Which pipeline produces the largest learning gain for non-experts (score after watching minus score before), compared with reading the same text?
- **RQ2 Accuracy.** How many of a video's claims are supported by the source, and how many are wrong or invented?
- **RQ3 Cost and time.** What does one finished minute cost in money and in human time, per pipeline?
- **RQ4 Farsi.** Which text-to-speech (TTS) gives Farsi narration that native speakers rate as acceptable? (Recorded as [Q-016](../../decisions.md#q-016).)
- **RQ5 Openness.** Can a pipeline that runs only on open-weight models, on the user's own computer, reach quality close to the paid ones?
- **RQ6 Accessibility and provenance.** Does every video meet the OSOS rules (captions, transcript, chapters, alt text for stills) and carry a complete provenance record (models, prompts, sources, costs)?

## 4. Prior work

Several open-source research systems already generate explanatory video. This project reuses them where possible rather than building from scratch.

| System | What it does | Licence | Notes |
|---|---|---|---|
| Paper2Video / PaperTalker [@zhu2025paper2video] | Paper → slides, subtitles, speech, cursor and talking head; benchmark of 101 papers with author-made videos | MIT ([repo](https://github.com/showlab/Paper2Video)) | Recommends GPT-4.1 or Gemini 2.5 Pro by API; talking head uses Hallo2; speech is cloned from a reference voice clip; needs a 48 GB GPU per its README |
| Code2Video [@chen2025code2video] | Planner, coder and critic agents write Manim animation code for teaching videos; TeachQuiz metric for knowledge transfer | MIT ([repo](https://github.com/showlab/Code2Video)) | Reports best code from Claude Opus 4 and layout critique from Gemini 2.5 Pro, both by API |
| TheoremExplainAgent [@ku2025theoremexplainagent] | Agents plan a story and write Manim code for long theorem explanations; TheoremExplainBench | Not verified | Code linked from the [project page](https://tiger-ai-lab.github.io/TheoremExplainAgent) |
| Manim Community | Python library for drawing explanatory animations with code | MIT ([repo](https://github.com/ManimCommunity/manim)) | Basis of the two systems above |
| Piper TTS voices | Fast local TTS; Persian voices (`fa_IR`, for example "amir") exist | Repository MIT; each voice has its own model card ([voices](https://huggingface.co/rhasspy/piper-voices/tree/main/fa/fa_IR)) | Per-voice licence to check |
| Meta MMS-TTS Persian | Open-weight Persian TTS | CC-BY-NC 4.0 ([model](https://huggingface.co/facebook/mms-tts-fas)) | Non-commercial: allowed for OSOS, but limits reuse of the videos |
| Wan 2.2 TI2V-5B | Open-weight text/image-to-video, 720p at 24 fps | Apache 2.0 ([repo](https://github.com/Wan-Video/Wan2.2)) | Reported under 9 minutes per 5-second clip on one RTX 4090 ([the-decoder](https://the-decoder.com/alibaba-launches-wan2-2-its-improved-open-source-video-generation-model/)) |

None of these systems reports Farsi results or money cost per minute in the sources checked, and none was evaluated with a learning test on lay audiences in the way RQ1 asks. That is the gap.

## 5. Approach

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

**Same inputs for everyone.** Three test sources (one Basics page, one OSOS decision record, one finding from the [Woman Life Freedom paper](../wlf-propaganda/wlf-overview.md)), each in English and Farsi. Outside pipelines and hand-made videos are judged on the same sources and rubric ([Q-014](../../decisions.md#q-014)).

## 6. Evaluation

| Criterion | Measure | How |
|---|---|---|
| Learning effect (RQ1) | Gain from a 5-question quiz before and after; one transfer question | Participants randomly assigned to one pipeline or to reading the text; plan published in Git before data collection |
| Accuracy (RQ2) | Share of script sentences supported by the source; count of wrong or invented claims | Two people label each sentence; disagreements recorded |
| Cost (RQ3) | Money per finished minute, from the cost log | Sum of API charges or electricity per run, including failed attempts |
| Time (RQ3) | Human minutes per finished minute | Logged by whoever runs the pipeline |
| Openness (RQ5) | Licences of code, models, voices and outputs | Checklist; flag any non-commercial or unclear licence |
| Farsi quality (RQ4) | Native speakers rate intelligibility and naturalness from 1 to 5; pronunciation errors per minute | At least three native speakers per voice |
| Accessibility (RQ6) | Captions, transcript, chapters, length at most six minutes, contrast | Checklist from the design document, section 9 |
| Provenance (RQ6) | Models, prompts, sources, costs and reviewer recorded | Provenance file must validate |

Negative and null results are published.

## 7. Deliverables

Months are counted from the project start (M0). The start date is not set.

| ID | Deliverable | Acceptance criterion | Due |
|---|---|---|---|
| D1 | Test set and rubric | 3 sources in 2 languages with checked key-claim lists; rubric with the 8 criteria above and a scoring scale; published in Git | M1 |
| D2 | Open pipeline code | At least 3 pipelines (target 5) in `osos/video-explanations` under an OSI licence; a person other than the author makes a video from the README in under 30 minutes | M2 |
| D3 | Contribution guide for outside pipelines | Explains how to submit a pipeline or a hand-made video and how it is credited ([Q-014](../../decisions.md#q-014)) | M2 |
| D4 | Video set | Each pipeline × 3 sources × 2 languages; every video 60 to 90 s with captions, transcript and a provenance file | M3 |
| D5 | Accuracy and cost report | Sentence-level accuracy and measured cost and time per finished minute for every pipeline, compared with this estimate | M3 |
| D6 | Learning pilot | Plan published before data; at least 30 participants for English and, if recruitable, 15 for Farsi; results published including null results | M5 |
| D7 | Recommendation | A decision record naming the pipeline OSOS uses by default, with its claims and counter-claims; full report under CC-BY 4.0 | M6 |

## 8. Cost estimate

**Assumptions.** One finished minute is about 150 spoken words, about 900 characters of script. Prices are public list prices in US dollars, checked on 2026-12-09; electricity is in euros. Low uses the cheaper model or tier and few retries; high uses the stronger model and more retries. These are estimates, not quotes.

**Unit prices used**

| Item | Price | Source (checked 2026-12-09) |
|---|---|---|
| LLM, Claude Sonnet 5.5 | \$2 input / \$10 output per million tokens | [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing) |
| LLM, Claude Opus 5.5 | \$4 input / \$20 output per million tokens | same |
| TTS, OpenAI tts-1 / tts-1-hd | \$15 / \$30 per million characters | [OpenAI pricing](https://developers.openai.com/api/docs/pricing) |
| TTS, Gemini 3.8 Flash TTS | \$9 per million audio tokens (25 tokens per second); doubles on 2027-01-01 | [Gemini API pricing](https://aistudio.google.com/docs/pricing) |
| TTS, ElevenLabs | \$0.08 per 1,000 characters (v4, v3, Multilingual v2); \$0.04 (Flash/Turbo) | [ElevenLabs API pricing](https://elevenlabs.io/pricing/api) |
| Image, Gemini image models | \$0.0336 to \$0.134 per 1K image | [Gemini API pricing](https://aistudio.google.com/docs/pricing) |
| Video, Gemini Omni 1.2 Flash | about \$0.07 per second at 720p, \$0.104 at 1080p | [Gemini API pricing](https://aistudio.google.com/docs/pricing) |
| GPU rental, RTX 4090 | \$0.34 to \$0.89 per hour | [RunPod pricing](https://www.runpod.io/pricing) |
| Electricity, EU households | €0.28 per kWh on average (€0.11 to €0.39 by country), first half of 2026 | [Euronews, from Eurostat](https://www.euronews.com/2026/11/12/eu-household-electricity-and-gas-prices-fell-in-the-first-half-of-2026-who-pays-the-most) |
| Study participants (if paid) | Prolific minimum \$8 per hour, recommended \$12 per hour | [Prolific researcher help](https://researcher-help.prolific.com/en/article/2273bd) |

**Per finished minute**

| Pipeline | LLM tokens | TTS | Images | Video generation | Total, low to high |
|---|---|---|---|---|---|
| A. Diagrams and slides | \$0.20 to \$2.40 (50k in / 10k out on Sonnet; 300k in / 60k out on Opus) | \$0.01 to \$0.07 | \$0 to \$0.27 (0 to 2 images) | none | **\$0.21 to \$2.74** |
| B. Code-drawn animation | \$0.50 to \$5.00 (more code iterations) | \$0.01 to \$0.07 | none | none | **\$0.51 to \$5.07** |
| C. Generated stills | \$0.20 to \$2.40 | \$0.01 to \$0.07 | \$0.20 to \$1.61 (6 to 12 images) | none | **\$0.42 to \$4.08** |
| D. Direct video generation | \$0.20 to \$2.40 | \$0.01 to \$0.07 | none | \$6.30 to \$18.72 (60 s × 1.5 to 3 takes) | **\$6.51 to \$21.19** |
| E. Fully local | \$0 (open weights) | \$0 | \$0 | optional, local | **€0.03 to €0.67 electricity** (0.5 to 3.8 GPU hours at an assumed 0.45 kW), or \$0.17 to \$3.38 rented GPU time |

**Whole R&D phase.** 3 sources × 2 languages × 1.5 minutes × 4 iterations = 36 generated minutes per pipeline.

| Item | Low | High |
|---|---|---|
| Pipeline A (36 min) | \$8 | \$99 |
| Pipeline B (36 min) | \$18 | \$183 |
| Pipeline C (36 min) | \$15 | \$147 |
| Pipeline D (36 min) | \$234 | \$763 |
| Pipeline E (36 min): electricity, or GPU rental if no local GPU | €1 | \$122 |
| Learning pilot: volunteers (low) or 60 paid participants × 20 min at \$12 per hour plus platform fee (high; fee not verified) | \$0 | \$350 |
| Contingency, 20 % of the high cash total | \$0 | \$333 |
| **Cash total (estimate)** | **about \$280** | **about \$2,000** |
| Author's time (in-kind, not paid) | hours logged | rate not recorded yet |

Pipeline D dominates the cost. If the money is short, D is tested on one source only, which lowers the high total to about \$1,400.

## 9. Budget and funding

The author pays for now. Every cost goes into the open ledger with its project, category and evidence reference, under the OSOS finance rules ([D-018](../../decisions.md#d-018)). Shared costs such as an existing AI subscription are not counted above; they are split by the shared-cost rule ([Q-015](../../decisions.md#q-015)). OSOS is open to grants and in-kind donations of API credit or GPU time; a donor would be named in the ledger and could not influence results. An outside fiscal host is an idea for later ([I-011](../../decisions.md#i-011)).

## 10. Risks and ethics

- **No cloning of real people's voices or faces.** Only synthetic stock voices and no talking heads of real people. Paper2Video's voice cloning and talking head are not used.
- **Disclosure.** Every video says in its first seconds and in its caption file that it was made with AI, names the models and links its provenance file.
- **Hallucination.** AI scripts can state things the source does not say. No video is published without the sentence-level check in step 3 and the verification process that is still open ([Q-011](../../decisions.md#q-011)). Until then, videos are marked "not yet reviewed by a person".
- **Licences.** Some open models are non-commercial (MMS-TTS) or have unclear terms; each output records the licences of everything used in it. API terms of service may restrict use of outputs; they are checked per provider.
- **Bias and tone.** A neutral narration can still frame a political topic one-sidedly, which matters for the propaganda work. Scripts on contested topics get a second human reviewer.
- **Cost overrun.** Prices change monthly. Each run stops at a spending cap set by the user, and costs are reported as measured.
- **Participants.** The learning pilot collects no names or contact data, uses informed consent, and publishes only aggregated results.

## 11. Open questions

These are recorded as records in [Ideas, questions and decisions](../../decisions.md):

- [Q-016](../../decisions.md#q-016) Which text-to-speech gives acceptable Farsi narration?
- [Q-014](../../decisions.md#q-014) How are outside pipelines and hand-made videos evaluated and credited?
- [Q-011](../../decisions.md#q-011) How is content verified before it counts as reviewed?
- Not yet recorded: which open-weight LLM to use for pipeline E, and whether paid study participants are worth the money.

## 12. How to contribute

- Run a pipeline with your own key and share the cost log.
- Submit your own pipeline, or a hand-made video of one of the three test sources; it is judged with the same rubric and credited ([Q-014](../../decisions.md#q-014)).
- Rate Farsi narration as a native speaker.
- Challenge this proposal: a wrong price, a missing tool or a weak method is a welcome correction.

Submission is not open yet; ideas reach the author, who records them with credit ([Q-013](../../decisions.md#q-013)). See [Propose an idea or a project](../../start-a-project.md).

**Related projects:** supports [OSOS](../osos/osos-overview.md), [Woman Life Freedom propaganda](../wlf-propaganda/wlf-overview.md) and [Explaining propaganda](../explaining-propaganda/explaining-propaganda.md).

**Next:** [Propose an idea or a project](../../start-a-project.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from from [prompt 35](https://ososcience.duckdns.org/provenance-files/prompts/35-opus-write-real-project-proposals.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/projects/video-explanations/video-explanations.md) · [AI provenance](../../provenance.md)*
