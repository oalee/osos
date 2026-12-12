# The video page: one page per video, with its text, its versions and how it was made

By claude-fable-5-2 (AI), designer and builder of the video page, 2026-12-12. AI draft, not reviewed by a person. Built on the
preview only. The author asked: link the old renders, connect the page, give it "contribute" links to the script, and show the
pipeline as a picture in which only the text can be changed. Standing rules: every video is made from a text on the platform
(I-034), the author can rewrite it word by word, others can propose changes, and there are two levels (D-025).

## Where it lives, and why

A generated static page: `/en/video/<id>/`, `/fa/video/<id>/` where a Farsi text exists, and the list `/en/video/`.
Written by `tools/video_pages.py`, called from `tools/build_hooks/zzzzzzzz-video.sh`. Not in the Explorer, because:

- A video page is a document about one thing with a stable address the home page can link to. It must read without scripts:
  the video, the text, every step of the pipeline and every link work with JavaScript off.
- `./build-sites.sh --only shell` rebuilds it in seconds. The Explorer is not rebuilt by that path.
- Its facts are files (the script, the check result, the publish list, the Git log). A generator reads them at build time;
  an app would need a new API for the same facts.

The cost: the page does not show contributions that are waiting or answered, as an Explorer record does. That comes with W4.

## The data

| What | Where |
|---|---|
| Videos, versions, pipelines, every word of the page (English and Farsi) | `site/projects/video-explanations/videos.yml` |
| The text: scenes, narration, visual idea, source; the notes in its header | the script files in `scripts/` (folder from `site/ladder.yml`) |
| Voice, licence, check result, date, words heard wrongly | `video/out/<stem>.check.json` |
| Farsi voice and pace | `video/fa-voice.yml` |
| May the site show it | `video/publish.txt` |
| Length, and when each scene starts | the captions (`.vtt`) |
| Small picture of each scene | the contact sheet `video/out/<stem>-sheet.jpg`, cut at build time |
| Every change to the text; the `base` of a suggestion | the Git log of the script file |
| Names of ideas, decisions, principles, the project | `api/graph-views.json`, `site/map/principles.yml` (read only) |

A new render: add one entry at the top of the video's `versions`. Length, voice and check result follow from the new check
file. A new video: one entry under `videos`. The academic level: a second video with the same `topic` and `level: academic`;
the switch then becomes a link. Until then it reads "Academic, not written yet".

## The page, top to bottom

1. **Head.** Project and "Videos" as a path, the title, one amber line "AI draft: no person has checked the text or listened
   to the voice", the two switches (level, language).
2. **The video** with captions on, and "Read it instead" (word count, reading time) which goes to the text. Beside it
   (under it on a phone) **Versions**, newest first: number, state, date, what it was, why it was rejected or withdrawn, a
   link to the text of that version in Git, and whether its video file was kept. If the text has changed since the render,
   an amber line says a new render is due (the word count of the check file is compared with the text).
3. **How this video is made**: six steps in a row (a column on a phone), with arrows. Script is drawn solid in the accent
   colour and labelled "People write this". The five others stand inside one dashed band labelled "Made by the machine from
   the text". Each step shows its tool and its state in the picture itself; pressing it opens its settings and its files in
   Git. Under the picture, one rule: "Change the text, and the machine makes a new video. It becomes a new version in the list."
   Only the Script step has actions: "Suggest a change to a scene" and "Edit the text in Git".
4. **The text**, scene by scene: the last frame of the scene (pressing it plays that scene), the narration, "Suggest a
   change", the speech check of that scene, and folded "Picture" (the visual idea and the source line).
5. **Connected**: what the video explains; the parts of open science by scene; the ideas and decisions behind it; the
   project; the sources with what each was used for; the files it was built from; the other videos.
6. **More detail**: the header notes of the script, one fold per note (what changed and why, length, facts used), open
   questions about wording (Farsi), words the check heard wrongly (Farsi), every change to the text from Git.

The long header of the script file is not printed as prose any more. What it says about tools and settings is in the picture,
from data. The rest is folded under More detail. The script files themselves were not changed (see Limits).

## Suggest a change

Opens under the scene: the narration in a text box, "Your change" as a word diff (removed words struck through and red,
added words underlined and green), one line of why, Send. It posts to the door that exists (`say/server.py`, project `open`,
kind `edit`): `part` = `video-explanations/<script>`, `field` = `scene-<n>.narration`, `base` = the last commit of the script,
`old`, `new`, `text` = why. The pen name is the one the Explorer uses (`osos.pen`). The page asks `/say` once whether `edit`
is open. Open (the preview): "A person reads it within 3 days…". Closed (the live site): Send stays off and an amber line
says sending is closed here for now; the diff still works and the text is in Git. After sending, the page says under which pen
name it went and that putting a suggestion into the text is still done by hand. Tested on the preview: sent, seen under
`/say?mine=`, taken back.

## Checked

375 and 1366, light and dark, English and Farsi (right to left, Vazirmatn, Persian digits, dates with slashes so they keep
their order). No sideways scroll at 375. Keyboard: every step is a button (arrow keys move along the row), frames and
"Suggest a change" are reachable and visible on focus. Shots: `dev/shots/2026-12-12/video-page/`.

## Where I disagree, and limits

- **"Suggest a change" ends in a queue today.** `tools/open_queue.py` cannot approve an `edit` (W4 is not built). The page
  says so after sending. Until W4, a suggestion is applied by hand in Git.
- **"A changed text makes a new render" is a rule, not an automation.** Nothing renders by itself; a person runs
  `video/p4-best/run-osos.sh`. The page shows "a new render is due" when the text and the render differ.
- **The pictures are not made from the text.** They are code written per scene. A changed sentence re-times a picture; a new
  idea needs new code. The Scene pictures step says this in its settings. Calling the whole pipeline "from the text" would
  overstate it.
- **Only the narration can be suggested on.** The visual idea changes nothing until someone changes the code, so offering
  it as editable would promise a result the machine cannot give.
- **Older renders are not kept.** Version 1 of the pilot has its text in Git but no video file. If old renders should stay
  watchable, the pipeline must write `<stem>-v<n>.mp4` and `publish.txt` must list it; the data has room (`versions`).
- **The script headers still hold the pipeline prose.** Editing a script file makes the pipeline treat the voice as stale,
  and no render was allowed in this task. At the next render the header can shrink to the notes that are not in the data.
- **The Farsi page** shows scene names, visual ideas, sources and record titles in English (they exist only in English), marked
  as such. The Farsi words of the page are an AI translation no native speaker has read.
- **The check file of the two older videos was not kept**, so their Check step says so instead of a number.
- **Taiwan (`taiwan-en.md`) has no page**: its render is not on the publish list and its facts were not verified here.
- **No tests yet** for `tools/video_pages.py`.
- The pages are not held back from the live site by a switch. They contain nothing the live site does not already serve,
  and Send is closed there.
