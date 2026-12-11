# Plan 2026-12-11: video quality, resting on learning science; one pilot, "What is OSOS and why"


> **Evidence check (2026-12-11, after this plan was written):** of 24 sources, 10 were confirmed against their abstracts, 12 needed corrected wording and 2 could not be checked. The effect descriptions below were written from memory and are superseded by [dev/handoff/evidence-check-2026-12-11.md](../dev/handoff/evidence-check-2026-12-11.md); confirmed entries are in `site/references-learning.bib`. Most important: "video helps most when it adds to teaching" rests on Noetel et al. only (adding video g = 0.80, replacing teaching g = 0.28), not on Fiorella & Mayer or Brame; Mayer & Chandler tested learner-paced animation, not short segments.
By claude-fable-5-2 (AI). Plan only, nothing built. Sources: the author, 2026-12-11 (D-025: two video levels; "use Fable to
make good educational video"; "decisions rest on science (acknowledging limitations)"; "a science base, kind of like a wiki
but more scientific: expert level vs layman, 2 versions of each topic"; "first we need to explain the platform and the idea best").

## 1. Honest critique

- **Today's slide videos are weak teaching by our own evidence.** A card is a title, two or three "chips" of words and burned captions, while a voice says the same words (seen in `video/out/school-1-democratic-en.jpg`). That is three copies of the words and no picture: it breaks the multimedia and redundancy principles (section 2). The chips show no relation, so they also fail our own D-012 ("an image must show a relation, process or data better than text").
- **We repeated a mistake we had already measured.** `video/RESULTS.md` (2026-12-10) judged P4 diagrams better than P1 slides; the next day we made eight P1 videos because P1 renders in 30 s. Speed chose the method. No person has heard any of them.
- **Withdraw:** V1 (five schools) and the five school videos: remove from `video/publish.txt` and `landing_videos` in `site/ladder.yml`; keep the scripts as drafts. **Keep on the landing: two videos.** V0 (30 s), marked a draft, only until the pilot replaces it; and the WLF P4 video in the case block. Nothing else gets a video.
- **Yes, a video on every rung is over-built against D-025.** The text ladder may stay (text is cheap to fix); videos exist at two levels only. Six unheard synthetic videos on the first screen bury the explanation and cost trust.
- **A limit on my own advice:** "P4 is better" is a design judgement, not a finding. Animation beats still pictures only modestly and only when the motion shows the content (Höffler & Leutner 2007; Tversky et al. 2002). Section 4 tests it on people.
- **The pilot topic is the hardest one.** "What is OSOS" is abstract; abstract scripts are what produced word-chips. The script must hang on one concrete case (a claim you cannot check), or it will fail the same way.

## 2. The evidence base: first instance of the science base

**What the science base is (no new system).** The existing wiki layer (`site/wiki/`) becomes it. A topic page has **two versions**:
- *Layman* (default; what "In plain words" is today): our own words, levels method (D-001), one everyday example, no jargon, at most three sources, and one line "how sure are we".
- *Expert*: each claim on its own line with a citation key, effect sizes where a meta-analysis gives them, boundary conditions, limits, open disputes, then "Used in OSOS for" (links to the decisions that rest on it).
- **Switch:** reuse the quiet reader setting of the case pages (`shell/case.js`, stored as `osos.explain`; cases offer Simple, Standard, Expert), with two values here; the page opens on Layman. It is not the retired level tabs (D-011): no level picker before reading, one page, one address.
- **Sources:** shared `site/references-openscience.bib` for now (18 entries; split per topic only when it passes about 100). Summaries in our own words; full text linked only when open access. Every expert claim needs a key that resolves to a DOI.
- **Growth rule:** a topic is added or deepened only when a decision needs it; the decision links to it, the page links back. The Wikipedia import (I-016) may seed the layman side where the licence allows; it never fills the expert side.
- **Risk, stated:** all 60-odd wiki pages are AI drafts no person has checked (Q-011). Two versions doubles unchecked text. So: five pages now, not sixty, and each shows "AI draft, not checked" until a person signs it.

**The five topic pages that ground the video decisions**

| Page | Status | Grounds which choice |
|---|---|---|
| `wiki-multimedia-learning` | extend (has plain version, 3 sources) | words + pictures, no duplicate text, signalling, segmenting |
| `wiki-cognitive-load` | extend | how much per scene; worked examples; experts need different material |
| `wiki-video-in-learning` | new, child of educational sciences | length, animation or stills, voice |
| `wiki-narrative-in-science-communication` | new, child of communication studies | story-led layman script |
| `wiki-testing-effect` | new, child of educational sciences | the question after the video; our before/after test |

**Principles and sources.** [repo] = already in a repo `.bib`. [doi] = not in the repo yet; author, year, title and DOI were
checked against Crossref on 2026-12-11 by this agent. I did not re-read the full texts: every effect described below is from
memory of the literature and must be checked against the paper (page number recorded) when the expert page is written.

| # | Principle, and what it means for us | Source |
|---|---|---|
| 1 | Multimedia, coherence, signalling, contiguity, pre-training, personalisation: pictures with words; cut what does not teach; point at what matters; label on the thing, at the moment it is said; name key terms first; say "you" | Mayer 2020, *Multimedia Learning*, 3rd ed. [repo]; Mayer & Moreno 2003 [repo]; Mayer & Fiorella (eds.) 2021, *The Cambridge Handbook of Multimedia Learning*, 3rd ed., 10.1017/9781108894333 [doi] |
| 2 | Redundancy: narration plus the same words on screen plus a picture is worse than narration plus picture | Mayer, Heiser & Lonn 2001, 10.1037/0022-0663.93.1.187 [doi] |
| 3 | Modality: explain a picture by voice, not by on-screen text | Ginns 2005, "Meta-analysis of the modality effect", 10.1016/j.learninstruc.2005.07.001 [doi] |
| 4 | Seductive details: interesting but irrelevant material hurts | Harp & Mayer 1998, 10.1037/0022-0663.90.3.414; Rey 2012 (meta-analysis), 10.1016/j.edurev.2012.05.003 [doi] |
| 5 | Segmenting: short parts the learner controls | Mayer & Chandler 2001, 10.1037/0022-0663.93.2.390 [doi] |
| 6 | Limited working memory; worked examples before problems | Sweller 1988, 10.1207/s15516709cog1202_4 (cited by `wiki-cognitive-load`); Sweller & Cooper 1985, 10.1207/s1532690xci0201_3; Sweller, van Merriënboer & Paas 2019, 10.1007/s10648-019-09465-5 [doi] |
| 7 | Expertise reversal: help for novices can hinder experts. The evidence reason for two versions | Kalyuga, Ayres, Chandler & Sweller 2003, 10.1207/S15326985EP3801_4 [doi] |
| 8 | Animation or stills: a modest average gain, when the motion is the content | Höffler & Leutner 2007, 10.1016/j.learninstruc.2007.09.013; Tversky, Morrison & Betrancourt 2002, "Animation: can it facilitate?", 10.1006/ijhc.2002.1017 [doi] |
| 9 | Video: short videos are watched to the end more often; video helps most when it adds to teaching | Guo, Kim & Rubin 2014 [repo]; Noetel et al. 2021 [repo]; Fiorella & Mayer 2018, 10.1016/j.chb.2018.07.015; Brame 2016, 10.1187/cbe.16-03-0125 [doi] |
| 10 | Voice: a human voice taught better than a 2003 machine voice; a 2017 study found a modern synthetic voice close to human | Mayer, Sobko & Mautone 2003, 10.1037/0022-0663.95.2.419; Craig & Schroeder 2017, 10.1016/j.compedu.2017.07.003 [doi] |
| 11 | Narrative: stories are understood and remembered more easily by non-experts, and can also persuade without good reasons | Dahlstrom 2014, 10.1073/pnas.1320645111 [doi] |
| 12 | Retrieval: answering a question after learning strengthens memory; questions inside a lecture reduce mind-wandering | Roediger & Karpicke 2006, 10.1111/j.1467-9280.2006.01693.x; Szpunar, Khan & Schacter 2013, 10.1073/pnas.1221764110 [doi] |

That is 22 sources: 4 [repo] plus Sweller 1988, 17 to add. **Could not verify: none of the bibliographic data; all of the
effect descriptions** (see above). Noetel's co-authors are "and others" in our `.bib`; complete them when the page is written.

**Limits to print on the pages**
- Most studies are short lab lessons with university students in rich countries (Henrich, Heine & Norenzayan 2010, "The weirdest people in the world?", 10.1017/S0140525X0999152X), tested minutes later. Long-term learning and our readers (many read English as a second language; Farsi speakers) are barely covered.
- Redundancy has exceptions, and the conflict with accessibility is real: captions are required for deaf viewers and help second-language viewers. Our resolution (captions as a track, not burned in) is our own compromise, not a finding.
- Guo et al. measured watching time on edX, not learning. Row 10 is two studies with avatars, not our voice or our listeners.
- Row 11 cuts both ways for a project that studies propaganda: a story must stay checkable (sources in the transcript).
- None of this was tested on a 60-second explainer of a platform. Our own small test (section 4) is the only direct evidence.

**Records.** D-012 says "Mayer's multimedia principles (not yet verified)": point it to `wiki-multimedia-learning` (expert) once
written. Add one decision record "Video rules" whose reasons cite the pages. Fill the empty
`site/projects/video-explanations/references.bib` by reference to the shared file, not by copy.

## 3. The video spec: two levels

| | Layman | Academic |
|---|---|---|
| Length | 60 to 90 s, 150 to 200 words, 4 scenes | 5 to 8 min in 4 or 5 chapters of at most 2 min, chapter marks in the player |
| Shape | one story: a problem you know, then what changes | a talk: claim, evidence, method, limits; terms defined first |
| Picture | one diagram per scene that **shows a relation or process** and builds in step with the voice | the same diagrams, plus figures from the paper and real screens with the relevant part highlighted |
| Words on screen | labels on the diagram only, 7 words or fewer; no title that repeats the voice | labels, plus the **source of each claim in the footer** (author, year) and a final sources card |
| Voice | "you", everyday words, one idea per sentence | neutral, full terms |

- **P4 reused as is:** `video/p4-best/run.sh` (animated scenes recorded with Playwright, Kokoro, Whisper word times, speech check), `common/pronounce.json`. New per video: one scene module like `common/visuals4.py` (95 lines, hand-drawn in HTML/CSS). That hand work is the real cost per video and the reason for one pilot. A storyboard (one sketch per scene, stating what relation it shows) is reviewed **before** any render; a scene that is only words is rewritten or cut.
- **Voice:** Kokoro `af_heart` for the draft. Gate: the author listens before anything is published. If the test viewers find the voice tiring, the author records the 90 s himself (row 10); the pipeline accepts a wav.
- **Captions:** WebVTT track only, on by default on the site, switchable; no burned captions on site videos (rows 2, 3). Transcript with sources under every video. The poster frame is the main diagram, not a title card.
- **After the video:** one question on the page ("In one sentence, what is OSOS for?") with our answer behind a tap (row 12).

## 4. The pilot: "What is OSOS (Open Source Open Science) and why", in both levels

**One source, used three times.** `site/projects/osos/` holds the two texts (layman, academic). The landing's first screen, the
platform's project page and the two video scripts are built from them; no second copy (DESIGN 2a).

**Layman outline (not final text), about 75 s**
1. *A problem you know.* Someone says "studies show…". You ask: how do you know? You get the result, not the work. Diagram: a claim as a closed box; a reader outside; the path behind it (data, method, who paid, what changed) hidden.
2. *What open science changes.* The box opens: the same path, now visible, step by step. One sentence, no schools named.
3. *What OSOS does.* One place where a study is shown with all its work, in plain words first, and anyone can check, ask or correct. Diagram: the open path with three doors: read, check, take part. One real example named (the WLF study).
4. *What you can do.* Read one study in five minutes; ask a question; say where it is wrong. Honest closing line: this is early, made by one person with AI; much is unchecked and says so.

**Academic outline (not final text), about 6 min, 5 chapters**
1. Problem: results without the work; what cannot be checked (sources from the OSOS paper's introduction, as cited there).
2. Open science is five schools, not one thing: democratic, pragmatic, infrastructure, public, measurement (Fecher & Friesike 2014, in `references-openscience.bib`), each with its aim on screen; open source as the working model for the infrastructure.
3. What OSOS provides for each school, shown on real screens (wiki; shared editor and review; version history; open problems; costs and records).
4. One study end to end: WLF, from question to data to paper to explanation.
5. Limits and what is untested: one author, AI drafts, no user study yet, the Farsi voice unheard; how to take part. Every claim carries its source in the footer; the last card lists all sources.

**What "best" means, and the test** (nobody has watched anything, so this comes before any polish)
- *Laymen, 3 to 5 people* who do not know the project, at least one of them a Farsi speaker reading English as a second language. Before: "In one sentence, what do you think OSOS is for?" Watch once, no help. After: the same question, plus "What could you do there?" and "What was unclear?".
- *Understood* means the after-answer contains, in the person's own words, both idea units written down before the test: (a) research shown together with the work behind it; (b) anyone can read and check it, not only experts.
- *Pass:* at least 4 of 5 (or 3 of 3) reach both units, and nobody leaves with a wrong idea (for example "it is a journal", "it is an AI that answers questions"). Otherwise rewrite the weakest scene and test again with new people.
- *Compare once:* two further people read only the landing text. If they do as well, the video adds little; say so in the record.
- *Academics, 1 or 2:* before and after, "What does OSOS claim to add to open science?"; then "Is anything wrong or over-claimed?" and "Would you send this to a colleague?". Pass: no factual error found; the claim restated correctly.
- Record as one test record (who by role, no names; date; answers verbatim; pass or fail). **Limits:** five acquaintances is a usability check, not evidence of learning; answers are immediate; the asker is the maker's side.

**The landing: keep, fold, withdraw**
- *Keep, first screen:* the layman text and its one video, side by side; one "Go deeper" link to the academic version.
- *Keep, lower:* the five-schools table (it is the academic outline in text, with its source line); the WLF case with its P4 video.
- *Fold:* the "1 minute" and "5 minutes" rungs become plain sections under "Go deeper"; no time chips and no video slots there.
- *Withdraw:* V1 and the five school videos (section 1); V0 when the pilot passes the test.

**Not now:** school videos, a propaganda series (I-019), the science tree (I-017), growing documentaries (I-018), prerequisites
loading (I-020), Farsi versions of the pilot (after the English passes and the Farsi voice has been heard), more wiki topics
than the five above, any new service.

**Order:** (1) withdraw the six videos; (2) write the five pages, expert side first, checking each effect against its paper;
(3) the two source texts; (4) storyboard, reviewed; (5) layman video; (6) layman test; (7) only if it passes, the academic video.
