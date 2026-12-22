---
title: "Video explanations with AI: details"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/51-restructure-proposals-with-claims.md
    human_reviewed: false
---

# Video explanations with AI: deliverables, cost, risks and claims

**This page gives the measurable deliverables, the cost, the risks, the open questions and the claims with sources behind the [proposal](video-explanations.md).** The reasoning is in the [explanation](video-explanations-explanation.md).

## Evaluation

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

## Deliverables

Months are counted from the project start (M0). The start date is not set.

<!-- deliverables:table -->
| ID | Deliverable | Acceptance criterion | Due | Meets | Status |
|---|---|---|---|---|---|
| D1 | Test set and rubric | 3 sources in 2 languages with checked key-claim lists; rubric with the 8 criteria above and a scoring scale; published in Git | M1 | Education (narrated video explanations) | Planned |
| D2 | Open pipeline code | At least 3 pipelines (target 5) in `osos/video-explanations` under an OSI licence; a person other than the author makes a video from the README in under 30 minutes | M2 | Education (narrated video explanations) | Planned |
| D3 | Contribution guide for outside pipelines | Explains how to submit a pipeline or a hand-made video and how it is credited ([Q-014](../../decisions.md#q-014)) | M2 | Education (narrated video explanations) | Planned |
| D4 | Video set | Each pipeline × 3 sources × 2 languages; every video 60 to 90 s with captions, transcript and a provenance file | M3 | Education (narrated video explanations) | Planned |
| D5 | Accuracy and cost report | Sentence-level accuracy and measured cost and time per finished minute for every pipeline, compared with this estimate | M3 | Education (narrated video explanations) | Planned |
| D6 | Learning pilot | Plan published before data; at least 30 participants for English and, if recruitable, 15 for Farsi; results published including null results | M5 | Education (narrated video explanations) | Planned |
| D7 | Recommendation | A decision record naming the pipeline Open Science uses by default, with its claims and counter-claims; full report under CC-BY 4.0 | M6 | Education (narrated video explanations) | Planned |
| D8 | Every video is generated from a platform text | Each video is generated from a specific text on the platform (its script page under `scripts/`). The author can rewrite that text word by word and anyone can propose changes to it; a changed text gives a changed video (voice, captions and scene pictures) without hand-written code per video |  | Education (narrated video explanations) | In progress, AI draft: requirement from the author, 2026-12-11. Narration partly built: the voice and captions are generated from the Narration lines of the script page, and the editor already opens that page. Scene pictures are still hand-coded per video (`video/common/visuals4_*.py`), so a rewritten word changes the voice but not the picture |

0 of 8 approved by a person.
<!-- /deliverables -->

## Cost estimate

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

## Budget and funding

The author pays for now. Every cost goes into the open ledger with its project, category and evidence reference, under the Open Science finance rules ([D-018](../../decisions.md#d-018)). Shared costs such as an existing AI subscription are not counted above; they are split by the shared-cost rule ([Q-015](../../decisions.md#q-015)). Open Science is open to grants and in-kind donations of API credit or GPU time; a donor would be named in the ledger and could not influence results. An outside fiscal host is an idea for later ([I-011](../../decisions.md#i-011)).

## Risks and ethics

- **No cloning of real people's voices or faces.** Only synthetic stock voices and no talking heads of real people. Paper2Video's voice cloning and talking head are not used.
- **Disclosure.** Every video says in its first seconds and in its caption file that it was made with AI, names the models and links its provenance file.
- **Hallucination.** AI scripts can state things the source does not say. No video is published without the sentence-level check in step 3 and the verification process that is still open ([Q-011](../../decisions.md#q-011)). Until then, videos are marked "not yet reviewed by a person".
- **Licences.** Some open models are non-commercial (MMS-TTS) or have unclear terms; each output records the licences of everything used in it. API terms of service may restrict use of outputs; they are checked per provider.
- **Bias and tone.** A neutral narration can still frame a political topic one-sidedly, which matters for the propaganda work. Scripts on contested topics get a second human reviewer.
- **Cost overrun.** Prices change monthly. Each run stops at a spending cap set by the user, and costs are reported as measured.
- **Participants.** The learning pilot collects no names or contact data, uses informed consent, and publishes only aggregated results.

## Open questions

These are recorded as records in [Ideas, questions and decisions](../../decisions.md):

- [Q-016](../../decisions.md#q-016) Which text-to-speech gives acceptable Farsi narration?
- [Q-014](../../decisions.md#q-014) How are outside pipelines and hand-made videos evaluated and credited?
- [Q-011](../../decisions.md#q-011) How is content verified before it counts as reviewed?
- Not yet recorded: which open-weight LLM to use for pipeline E, and whether paid study participants are worth the money.

## How to contribute

- Run a pipeline with your own key and share the cost log.
- Submit your own pipeline, or a hand-made video of one of the three test sources; it is judged with the same rubric and credited ([Q-014](../../decisions.md#q-014)).
- Rate Farsi narration as a native speaker.
- Challenge this proposal: a wrong price, a missing tool or a weak method is a welcome correction.

Submission is not open yet; ideas reach the author, who records them with credit ([Q-013](../../decisions.md#q-013)). See [Propose an idea or a project](../../start-a-project.md).

(video-explanations-claims)=
## Claims

Each claim is one sentence with its source and what speaks against it, and is a node on the map that supports this proposal. All claims are AI drafts: no person has checked them yet. Source links were fetched on 2026-12-10.

| ID | Claim | Source | Counter-claims and limits | Map |
|---|---|---|---|---|
| C1 | A systematic review of randomised trials in higher education found a small learning gain when video replaced existing teaching (g = 0.28) and a larger one when video was added to it (g = 0.80). | [Noetel et al. 2021, record](https://doi.org/10.3102/0034654321990713) | The authors warn of possible experimental and publication bias. Higher education only; AI-made videos and Farsi were not studied. | [claim/video-learning-gain](https://ososcience.duckdns.org/explore/#/map?focus=claim/video-learning-gain) |
| C2 | Mayer's research on multimedia learning gives design principles with experimental support: coherence, signalling, redundancy, segmenting, pre-training and modality. | [Mayer, Multimedia Learning (2020)](https://doi.org/10.1017/9781316941355) | Not tested on Farsi narration or on AI-made videos, which is the gap this project addresses (see the explanation). | [claim/mayer-multimedia-principles](https://ososcience.duckdns.org/explore/#/map?focus=claim/mayer-multimedia-principles) |
| C3 | In 6.9 million viewing sessions on edX, engagement dropped sharply for videos longer than about six minutes, and informal, hand-drawn styles held attention well. | [Guo et al. 2014, record](https://doi.org/10.1145/2556325.2566239) | Engagement is watching time, not learning; MOOC viewers are not the general public. | [claim/mooc-video-length](https://ososcience.duckdns.org/explore/#/map?focus=claim/mooc-video-length) |
| C4 | Open-source research systems already generate explanatory videos: Paper2Video (paper to slides, speech and talking head) and Code2Video (agents write Manim animation code). | [Paper2Video, arXiv 2510.05096](https://arxiv.org/abs/2510.05096); [Code2Video, arXiv 2510.01174](https://arxiv.org/abs/2510.01174) | Neither reports Farsi results or money cost per minute in the sources checked; Paper2Video needs a 48 GB GPU per its README. | [claim/open-video-generation-systems](https://ososcience.duckdns.org/explore/#/map?focus=claim/open-video-generation-systems) |
| C5 | Claude Sonnet 5.5 costs \$2 / \$10 per million input / output tokens and Opus 5.5 \$4 / \$20; other prices used are in the cost table. | [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing) | Prices change monthly (Gemini TTS doubles on 2027-01-01); costs will be reported as measured. | [claim/claude-prices-2026-12](https://ososcience.duckdns.org/explore/#/map?focus=claim/claude-prices-2026-12) |

**Related projects:** supports [Open Science](../osos/osos-overview.md), [Woman Life Freedom propaganda](../wlf-propaganda/wlf-overview.md) and [Explaining propaganda](../explaining-propaganda/explaining-propaganda.md).

**Next:** [Propose an idea or a project](../../start-a-project.md)

**Next:** back to the [overview](video-explanations.md) or the [explanation](video-explanations-explanation.md).
