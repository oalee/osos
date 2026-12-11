---
title: "Farsi video explanations"
project:
  slug: video-explanations-farsi
  status: active
  kind: subproject
  part_of: video-explanations
  topics:
    - video
    - farsi
    - localization
    - text-to-speech
  opened: 2026-12-11
  opened_by: "the author"
  reviewed: false
---

# Farsi video explanations

Persian speakers should be able to watch and hear the OSOS explainers in Farsi, spoken by a voice they find clear and natural. This project builds and tests the Farsi side of the [video explanations](../video-explanations/video-explanations.md) pipeline: the translated script, the voice, the right-to-left captions and the listening tests with native speakers.

**Status:** active, research and tests only. **One AI-draft Farsi video (the WLF propaganda explainer, machine translation and machine voice, not reviewed by any Persian speaker) was publicly reachable until 2026-12-11 and has been withdrawn; the voice samples were withdrawn too. Nothing Farsi is published now.** · **Opened:** 2026-12-11 · **Slug:** `video-explanations-farsi` · **Repository:** [osos/video-explanations-farsi](https://ososcience.duckdns.org/git/osos/video-explanations-farsi) · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=video-explanations-farsi)

**Part of** [Video explanations with AI](../video-explanations/video-explanations.md). **Related:** [Localization (Farsi first)](../localization-farsi/localization-farsi.md), which keeps the Farsi text of the site and the case.

:::{note}
**AI draft, not reviewed.** Everything Farsi here was checked by programs and by looking at frames. Nobody has listened to the voices or read the translation as a native speaker. This page is in English only; Farsi text for this project will come from a native speaker.
:::

## The problem

Many people who need these explanations speak Persian and will not read long English text. Text-to-speech in Farsi is much less developed than in English: open voices are few, they sound synthetic, they guess short vowels that the Persian script leaves out, they stumble on names and numbers, and several have unclear or non-commercial licences. Nobody on OSOS knows yet which voice is good enough ([Q-016](../../decisions.md#q-016)).

## What exists already

All of this is local test work from 2026-12-10 and 2026-12-11, described in `video/RESULTS.md`. The Farsi files are in the repository of this project.

- **A Farsi narration script**, an AI draft translation of the six-scene explainer on propaganda around Woman Life Freedom (`video/scripts-fa/`), with its open wording questions listed at the top.
- **A Farsi video made from it** (3 minutes), with right-to-left captions in the Vazirmatn font (SIL OFL). The video files are local and not published.
- **Voices tried, with their licences and a program check** (Whisper transcribes the audio and the character error rate is measured; this shows that a machine understood it, not that it sounds good):
  - Piper `ganji_adabi` (CC0): recommended for now, character error rate about 6 to 8 percent on the full script, slow and flat.
  - Piper `ganji` (CC0): second choice. Piper `gyro`: best numbers but its licence is unclear, so not for publishing. Piper `reza_ibrahim`: unsafe licence chain. Piper `amir`: dropped, worst sample. Piper `magnoliasis`: no licence.
  - `alifthi` persian-TTS (CC-BY-4.0, seven speakers): clean licence, slightly worse numbers, worth a listen.
  - Meta MMS-TTS Farsi: non-commercial licence, a test only.
  - MOSS-TTS-Nano-Persian (Apache-2.0): runs but drops long sentences (character error rate 65 percent on a test), not usable as it is. Chatterbox Persian: not run.
- **Pronunciation helpers**: numbers turned into spoken words, respelling of a few names, and vowel marks for 17 words that the check heard wrongly. The gain was small and within noise.
- **Pace**: slowed-down speech made the video 3:44; a faster setting gives 3:00. Which one is clear enough is not decided.
- **A listening page** (local, marked as a test) where every voice reads the same sentences, then names and numbers, with one line to answer per item.
- **Captions** in the WebVTT format opened right to left in Chromium. Not tried in Safari, Firefox or phone players.

<!-- package:chain -->
## How this project is built

**Problem or requirement:** Open science, everyone understands · Education → **Proposal** → 6 deliverables, 0 approved by a person.

**Also helps against:** propaganda (an indirect link).

- Proposal: not written yet
- Explanation, 30 seconds: not written yet
- Explanation, 1 minute: not written yet
- Explanation, 5 minutes: not written yet
- Details: not written yet
- Records: not written yet
- Citations: `site/projects/video-explanations-farsi/references.bib`
- Deliverables: `site/projects/video-explanations-farsi/deliverables.yml`
- Finances: `site/finances/video-explanations-farsi.yml`
- Provenance: `site/projects/video-explanations-farsi/provenance.yml`
<!-- /package -->

## Deliverables

<!-- deliverables:table -->
| ID | Deliverable | Acceptance criterion | Meets | Status |
|---|---|---|---|---|
| F1 | Voice comparison with licences | Every candidate voice has its licence read from the model card and a program check on the same script | Education (in spoken Persian) | Ready to test, AI draft, not checked by a person |
| F2 | Native-speaker voice ratings | At least three native speakers rate intelligibility and naturalness from 1 to 5 for each short-listed voice | Education (in spoken Persian) | Planned |
| F3 | Reviewed Farsi script | A native speaker corrects the translation and answers its open wording questions | Education (in spoken Persian) | Planned |
| F4 | One Farsi explainer video, published | Spoken Farsi, right-to-left captions, transcript, provenance file naming models and voice, marked as AI-made | Education (in spoken Persian) | Ready to test, AI draft, not checked by a person |
| F5 | Name and number lexicon | Names, numbers and short vowels the voice gets wrong, fixed and checked by a native speaker | Education (in spoken Persian) | In progress, AI draft: started, unreviewed |
| F6 | Recipe | Anyone can make a Farsi video from the repository README | Education (in spoken Persian) | Planned |

0 of 6 approved by a person.

:::{admonition} F1: Voice comparison with licences
:class: deliv-block
:name: deliverable-F1

**Status:** Ready to test, AI draft, not checked by a person

**Meets:** Education (in spoken Persian)

**Criterion:** Every candidate voice has its licence read from the model card and a program check on the same script

**Test it** (about 3 minutes): in the workbench on the author's computer (not on the public site)

1. Restart the workbench once (python3 dashboard/server.py) so it serves the audio; open the first screen (Now): the row 'Listen: pick the Farsi voice' is under Needs you
2. Tap the row; press play on the three voices (each about 25 s, same text, shown in Persian under the player)
3. Read each card's licence line (CC0, CC-BY-4.0, CC0); press 'Use this' on the one you want, or on 'None is good enough' and write what was wrong in the note; 'Undo pick' takes it back

**Evidence:** screenshot `commit 'Farsi voice listening' (O-017, dashboard audio route, A-023)`, screenshot `dev/shots/2026-12-11/farsi/d-listen.png, m-listen.png, m-listen-picked.png, m-now-row.png`, screenshot `dashboard/audio/fa-voice/*.mp3 (3 clips, generated by video/fa-voice-clips.sh)`, screenshot `video/RESULTS.md (Farsi section, CER of each voice)`

**Delivered by:** claude-sonnet-5-5 (AI agent)

:::

:::{admonition} F4: One Farsi explainer video, published
:class: deliv-block
:name: deliverable-F4

**Status:** Ready to test, AI draft, not checked by a person

**Meets:** Education (in spoken Persian)

**Criterion:** Spoken Farsi, right-to-left captions, transcript, provenance file naming models and voice, marked as AI-made

**Test it** (about 5 minutes): `file:///home/al/claude/osos/video/out/osos-0-idea-fa.mp4`

1. Play video/out/osos-0-idea-fa.mp4 (30 s) and osos-1-five-schools-fa.mp4 (1:30) locally in a browser or player; captions are burned in, right to left, with the label 'machine translation and voice, not reviewed' at the foot
2. Open video/out/osos-0-idea-fa.check.json: it names the voice (ganji_adabi, CC0), the speech-check numbers, status ai-draft, reviewed_by none and the open wording questions
3. Note: these are local files only; by plan they are not published (not in video/publish.txt) until a native speaker has reviewed them

**Evidence:** screenshot `commit 'Farsi V0 and V1 from the English cards' and 'One command renders a ladder video in Farsi'`, screenshot `video/out/osos-0-idea-fa.mp4 .vtt .jpg .check.json; video/out/osos-1-five-schools-fa.mp4 .vtt .jpg .check.json (mp4 git-ignored, re-make with video/run-fa.sh <stem>)`, screenshot `dev/shots/2026-12-11/farsi/v0-fa-scene1-3.png, v0-fa-t10.png, v0-fa-poster-375.png, v1-fa-scene2,3,6.png, v1-fa-t40.png`, screenshot `CER 6.6% (V0) and 7.9% (V1), gate 10%; video/RESULTS.md`

**Delivered by:** claude-sonnet-5-5 (AI agent)

:::
<!-- /deliverables -->

Due dates are not set; the project has no start date for outside work yet.

## Open questions

- Which voice sounds acceptable to a native listener, and is a Piper voice good enough at all? Only people can judge this ([Q-016](../../decisions.md#q-016)).
- Is the faster pace (3:00) clear enough, or too fast?
- Are the names (Lippmann, Bernays, Mahsa Amini, MEK) and the numbers pronounced well?
- Is the translation right in meaning and tone, for example the wording of "Guidance Patrol" and "hashtag"?
- Does a better open voice exist, or is a paid service worth its cost and licence?
- Do the captions read well in real players?

## Needed from you

A native Farsi speaker to listen and read. Until then everything stays marked "AI draft, needs a native speaker's review".

## Finances

No money has been recorded for this project yet. The [ledger](../../finances/) has an empty entry with amounts not given; nothing is guessed.
