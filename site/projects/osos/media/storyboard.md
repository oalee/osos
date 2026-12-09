# OSOS intro video: storyboard

Both videos (`osos-intro-en.mp4`, `osos-intro-fa.mp4`) use the same 7 scenes: 1280x720, 25 fps, H.264, no audio, 0.8 s crossfades, total 83.8 s. Each frame is an image (top 620 px) plus a dark caption band (bottom 100 px) with the scene's on-screen text burned in. Frames are built by `src/build.py frames` and live in `src/frames/{en,fa}-NN.png`. Diagram scenes crop the diagram's title block, since the caption carries it. Farsi versions are right-to-left and mirrored.

| # | Time | Duration | Image (EN / FA suffix) | Frame file | Topic |
| --- | --- | --- | --- | --- | --- |
| 1 | 0:00 | 10 s | `card-what-{en,fa}-wide.png` | `src/frames/{en,fa}-01.png` | What OSOS is |
| 2 | 0:10 | 12 s | `card-open-science-{en,fa}-wide.png` | `src/frames/{en,fa}-02.png` | Two faces; free to read, see how it was made, anyone can contribute |
| 3 | 0:22 | 8 s | `card-layers-{en,fa}-wide.png` | `src/frames/{en,fa}-03.png` | Six layers, compact |
| 4 | 0:30 | 13 s | `layers-{en,fa}.png` | `src/frames/{en,fa}-04.png` | Public reads layers 1 and 2; researchers go deeper |
| 5 | 0:43 | 16 s | `how-it-works-{en,fa}.png` | `src/frames/{en,fa}-05.png` | Editor, Git record, public site; experiments; Zenodo; no account to read |
| 6 | 0:59 | 15 s | `decision-cycle-{en,fa}.png` | `src/frames/{en,fa}-06.png` | Seven-step decision cycle, loops (long-term vision) |
| 7 | 1:14 | 9.8 s | `card-what-{en,fa}-wide.png` | `src/frames/{en,fa}-07.png` | Project #0 is the platform itself |

Scene text (on-screen and narration) is in `video-script-en.md` and `video-script-fa.md`.
