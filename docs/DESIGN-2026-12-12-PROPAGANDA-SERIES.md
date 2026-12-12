# The video series "Propaganda, from the beginning"

By claude-fable-5-2 (AI), designer and writer of the series, 2026-12-12. AI draft, not reviewed by a person. For idea
`osos/I-019` (site/decisions.md) and the project "Explaining propaganda" (site/projects/explaining-propaganda/).

The author's request (2026-12-12): to explain the Woman Life Freedom (WLF) paper we must explain the basics first, for a
layman. How the part of the mind we do not notice works and which thinking errors it makes, with examples; how ideas about
the mind, Freud's among them, were used on purpose to steer crowds, with the story of Freud's nephew Bernays; how propaganda
uses both. Then the WLF case builds on these. Later the same day the author added: teach through concrete examples, and gave
one (the fake member, below).

Every fact comes from `site/projects/explaining-propaganda/research/video-series-facts.md` (IDs like A4, B13, C1). Its "Do not
say" list and its pushback are binding for the scripts.

## 1. The ladder

| Part | Script | Title | What the viewer can do afterwards | Facts |
|---|---|---|---|---|
| 1 (V-A) | `propaganda-a-unconscious-en.md` | Your mind runs mostly by itself | Name five shortcuts of the mind and say that they are useful and slip in predictable ways | A1, A3 to A9, C1, C2, C3, C5, C6 |
| 2 (V-B) | `propaganda-b-bernays-en.md` | The man who said he could steer the crowd | Tell the Bernays story with its doubts: what he did, what he only claimed | B1 to B16, A1 |
| 3 (V-C) | `propaganda-c-techniques-en.md` | How propaganda uses the shortcuts | Match four tricks to shortcuts, explain the fake-member trick step by step, and name three things to do | C1, C5 to C15 |
| 4 (V-D) | not written | The case: Persian Twitter, 2022 | Say what one study found and what it could not measure | the WLF study, after its corrections |

All scripts are in `site/projects/video-explanations/scripts/`. Each video ends with one sentence that names the next.

**Order inside part 2, checked against the facts (B16).** The request said "politics and then advertising". The dates give:
writers on crowds (the idea Bernays borrowed); government in war (the Committee on Public Information, 1917 to 1919); business
(the books of 1923 and 1928, the cigarette parade of 1929); politics again (the article of 1947, the work for United Fruit
before the coup of 1954). The script follows the dates.

**Where the series pushes back on the request** (the author wants critique, not compliance; these follow the fact sheet):

- "Freud's theories were applied to steer the masses" is stronger than the sources. Bernays used Freud's name more than
  Freud's theory, and leaned on writers about crowds and on Lippmann (B3, B6, B7). Part 2 says so and makes it the plot:
  "what do we know, what did he only claim".
- Freud's theories are not established science (A1). The evidence that thinking can be steered comes from later experiments.
  Part 1 says this in one scene and credits nothing to Freud.
- Many "hidden cue" results failed when repeated (A9). None is used; part 1 says that they failed. No popcorn story.
- "Propaganda makes us do what others want" is too strong (C10). Part 3 has one scene on how weak mass persuasion often is,
  and uses it as the bridge to the trick that needs no persuasion: dividing people.
- "Errors" fits only some situations (A8). The scripts say "shortcuts" and "slips".

**Part 3 is our explanation, not a finding.** The WLF paper names techniques in hashtags; it did not measure what they did to
a reader (C9). The link from a technique to a shortcut is made by us and is labelled so, in the narration of scene 1 and on
screen in scenes 2 to 5.

**The fake member (part 3, scenes 8 to 12), the central teaching scene.** The author's example: someone poses as a monarchist
and says crazy things, so that other Iranians think monarchists are crazy and cannot be reasoned with. Design decisions:

- It is shown as a mechanism in five steps: a fake account dressed as a member posts extreme lines; the loudest are seen most;
  viewers judge the whole group by them; the conclusion is "you cannot talk to them"; talk across groups stops, which suits
  whoever wants the opposition divided.
- Tone, on the author's word: the narration states plainly that a government which wants its opponents divided has the reason
  and the means, and does not argue about proof. One limit stays, as a corner label on screen and in the script notes, not as
  narration: the video does not say that a specific account, or the WLF data, is an impersonator.
- Balance: the group in the picture has a plain colour and no name, and the narration says the trick works on any group
  (monarchists, republicans, the left, the religious). The project's risk list says one-sided examples would turn the explainer
  into propaganda. The example posts are invented and stamped "invented example". No real account, post or hashtag.
- Each step is tied to a fact, and the script header has a table of how sure each is (C8, C13, C14, C15; the step "cannot be
  reasoned with" has no verified source and is marked as our reading).
- A documented case, read on 2026-12-12 in a primary source (C12): US Senate Report 116-290, Volume 2, pages 46 to 47. An
  office in Saint Petersburg ran pages posing as two opposite American groups and called both to the same place in Houston
  at noon on 21 May 2016, for 200 dollars. It is the same family of trick (posing as group members to divide), not a case of
  making a group look crazy; the narration says only what the report says. Reports on Iran-linked accounts were not checked
  and are not cited.
- It ends with three things to do (who gains; is the account new, with one single pattern; talk to real people from that
  group) and says which of them has evidence.

**Part 4** waits for the corrections to the WLF study (another agent is working on it). The existing video `wlf-propaganda`
is the stand-in for part 4 on the video pages until then. When part 4 is written it should pick up the board of part 3 (the
tricks) and the label "what it could not measure", and it must not say that the study found impersonators.

## 2. Length

Decision D-026: a video is as long as its content needs, cut into segments the viewer starts and repeats herself. One idea per
scene; a scene is a segment (the video page lists the scenes with their start times once a render exists).

| Part | Scenes | Words | Estimated length |
|---|---|---|---|
| 1 | 11 | 816 | 4 minutes 48 seconds, measured on the listening preview (speech check passed: 3.4 percent of words heard wrongly, no scene above 10 percent; the misses are spellings such as "90 %" for "ninety percent") |
| 2 | 12 | 962 | about 6 minutes |
| 3 | 13 | 1,058 | about 6 and a half minutes |

The estimate uses the layman pilot: 608 words took 3 minutes 40 seconds, about 2.8 words a second, pauses included. These are
longer than anything we have tested with a viewer. Parts 1 and 3 fall into natural halves if a test shows they are too long:
part 1 after scene 4 (how the mind works / five shortcuts), part 3 after scene 7 (four tricks / the fake member). Whether the
length works is a question for a test with real people, not for this note.

## 3. Pictures

What the code pipeline draws today (`video/common/`):

- `visuals_cards.py` (pipeline `p1-slides`): a title and one row of boxes with arrows (`flow: a > b > c`), chips, or a
  screenshot. Static. The slide series was withdrawn on 2026-12-11 because a title that repeats the voice is weak teaching.
- `visuals4_osos.py` (pipeline `p4-osos`, the layman pilot): one hand-coded SVG diagram per scene, built from circles, boxes,
  lines and short labels, where each part appears when its phrase is spoken (fade in, move, draw a line, grow, pulse). Labels
  on the parts only; no title; captions as a separate track; everything inside the central square; a Farsi mirror.

The scripts' Visual idea lines are written for the second kind and use only what it can do: shapes, lines, arrows, short
labels, parts that appear, move, grow or fade. No photos, no faces of real people, no decorative images. The recurring pictures:

| Picture | Where | What it shows |
|---|---|---|
| Two tracks, fast and slow | part 1 scene 2; small in the corner of scenes 5 to 9; part 3 scene 9 | which speed of thinking is at work |
| A sentence that turns "true" | part 1 scene 5; part 3 scene 2 | a grey bar with a question mark arrives again and again, darkens, and gets a tick |
| The shortcut path with a marked hole | part 1 scenes 4 and 11 | usually right, wrong at the same spot; then someone points walkers at the hole |
| Grey dots that become us and them | part 1 scene 9; part 3 scene 4 | a label is enough; a flag and an insult widen the gap |
| A timeline with three bands | part 2 scenes 4 to 12 | government, business, politics again; fills as the story moves |
| Two columns: "we know", "he claimed" | part 2 scenes 1, 9, 11, 12 | a card drops into one column per claim |
| A board of tricks joined to shortcuts | part 3 scenes 1 to 5 and 13 | dotted lines drawn in one per scene, with the label "our explanation, not a measurement" |
| The mask, the puppet and the round table | part 3 scenes 8 to 12 | the fake member, the three steps, the table that breaks and moves together again |
| One office, one street corner, two crowds | part 3 scene 11 | the documented Houston case |

**What is needed to draw them** (not done; substantial code):

1. A module `video/common/visuals4_prop.py` in the manner of `visuals4_osos.py`: 36 scenes. The pilot needed about 30 lines of
   code per scene (328 lines for 11 scenes), so this is on the order of 1,000 lines, less where a picture returns. Each scene
   needs its cue phrases (which words start which part).
2. `video/p4-best/run-osos.sh` has the pilot's name written into it. It needs the script stem and the visuals module as
   arguments.
3. `video/common/pronounce.json` needs Bernays, Le Bon, Trotter, Creel (and Lippmann is there already).
4. Farsi: labels for every diagram, as in the pilot, when the Farsi text is written.

Until then each scene also has a **Preview card** line (a `flow:` row the slide pipeline can draw) and a small runner,
`video/p1-slides/run-preview.sh`, that renders a listening preview from those cards: the voice at the pilot's pace, the speech
check with the pilot's gate, captions as a separate track. A preview lets the author hear the text. It is not the picture the
video should have, and it never goes into `video/publish.txt`.

## 4. On the video pages

`site/projects/video-explanations/videos.yml` has three new entries (`propaganda-a-unconscious`, `propaganda-b-bernays`,
`propaganda-c-techniques`), each with:

- `level: layman` and its own `topic`. A later academic version of the same topic gets the same `topic` and
  `level: academic`, and the page's level switch then shows both (decision D-025).
- `series: propaganda-basics` and `part: 1..3`. The page generator does not read these yet; today the order is carried by
  `links` ("Before, part 1", "Next, part 3") in the "Connected" block of each page. A small addition to
  `tools/video_pages.py` could draw the series as a row of four steps with the current one marked; proposed, not built.
- `versions`: one entry with the new state `draft` ("draft, not rendered"; the word was added in English and Farsi). `stems`
  is empty, so the page says the video has no render on the site and shows the text scene by scene with "Suggest a change".
- `records`: I-019, D-025, D-026. `sources`: the main papers with what each was used for. A link to the fact sheet.

Part 3 links forward to the existing `wlf-propaganda` video as part 4 for now.

## 5. In the knowledge graph

Not done here: `site/map/graph.yml` is being edited by another agent. Proposed edges, for whoever holds that file:

- Topics: part 1 is about `topic/cognitive-biases` and `topic/critical-thinking` (and `topic/cognitive-science`); part 2 about
  `topic/propaganda` (and a topic for public relations, if one is made); part 3 about `topic/propaganda`,
  `topic/cognitive-biases`, `topic/critical-thinking`, `topic/disinformation` and `topic/media-literacy`.
- If videos are not nodes yet, the simplest form is edges from the project: `explaining-propaganda` about
  `topic/cognitive-biases` and `topic/critical-thinking` (it already has `topic/propaganda` and `topic/media-literacy`), and
  `osos/I-019` about the same two.
- Claims that could become graph claims with their source keys in `references.bib`: repetition makes a statement feel truer
  (dechene2010truth and the others of C1); people overestimate how much of a group fits its stereotype (ahler2018parties); people
  think the other side despises them twice as much as it does (mooreberg2020exaggerated); short videos that explain a
  technique improve its recognition (roozenbeek2022psychological). The existing claim `heuristics-cause-biases` already
  supports `topic/cognitive-biases` and is the claim behind part 1, scene 4.
- The series is the first deliverable of the project "Explaining propaganda" and what `wlf-propaganda` depends on (that edge
  exists: `wlf-propaganda depends-on explaining-propaganda`).

## 6. Open points for the author

1. Part 2 tells the Bernays story as "what we know, what he claimed". If the author wants the stronger version (Freud's theory
   steering the masses), the fact sheet does not support it.
2. Part 3, scene 11: the verified case is "posing as opposite groups to divide", not "posing as a group to make it look crazy".
   A closer case needs a source that was read, not remembered.
3. Part 3, scene 3 says a crowd online can be made of accounts run by few people; that is how the trick is built, and the
   count for the WLF data belongs in part 4.
4. Part 1, scene 8: the numbers for the group test come from an encyclopedia summary. Part 2, scene 2: the family tree too.
5. Balance: a second person should check the examples, as the project's risk list asks.
6. All three texts are long for a layman video. A test with one real viewer (the author's mother, once the Farsi exists) is
   the measure, as D-026 says.
