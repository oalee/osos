# OSOS project #0: media

Diagrams, share cards and an intro video for OSOS (project #0). All content comes from `osos-project-0.md`. English files end in `-en`, Farsi (right-to-left, Vazirmatn) in `-fa`. Total size about 11 MB.

## Files

### Diagrams (1200 px wide SVG, plus PNG at 2x = 2400 px wide)

- `layers-en.svg` / `layers-en.png`, `layers-fa.svg` / `layers-fa.png`: the six layers of an idea; the public reads the top, researchers go deeper.
- `how-it-works-en.svg` / `.png`, `how-it-works-fa.svg` / `.png`: editor, public record (Git), public site; experiment runs and Zenodo (DOIs) feed from the record; readers need no account.
- `decision-cycle-en.svg` / `.png`, `decision-cycle-fa.svg` / `.png`: the seven-step decision cycle with the "no broad agreement" loop back to proposals and "lessons feed the next round".

- `grid-{en,fa}.svg` / `.png`: an idea as a grid of level of knowledge by artifact, with language as a setting and transparency on every artifact (the current model; replaces the layers diagram).

### Share cards (square 1080x1080 for Instagram; `-wide` 1280x640 for Telegram and link previews)

- `card-what-{en,fa}.png`, `card-what-{en,fa}-wide.png`: the one-liner of OSOS.
- `card-layers-{en,fa}.png`, `card-layers-{en,fa}-wide.png`: the six layers, compact.
- `card-open-science-{en,fa}.png`, `card-open-science-{en,fa}-wide.png`: free to read, see how it was made, anyone can contribute.
- `card-pillars-{en,fa}.png`, `card-pillars-{en,fa}-wide.png`: the four pillars (transparent, accessible, shared, collaborative).
- Matching `.svg` sources sit next to each PNG.

### Video (1280x720, H.264, 25 fps, about 84 s, no audio track)

- `osos-intro-en.mp4`, `osos-intro-fa.mp4`: captioned slideshows of the diagrams and cards, 7 scenes, 0.8 s crossfades. Captions are burned into the frames.
- `video-script-en.md`, `video-script-fa.md`: narration script with on-screen text, 7 scenes.
- `storyboard.md`: scene list with the image each scene uses.
- `src/frames/{en,fa}-01..07.png`: the 7 caption frames per language (video inputs).

### Sources and tools

- `src/build.py`: generates all SVGs (diagrams, cards) and the video frame SVGs. Plain Python 3, no dependencies. Farsi pages are mirrored automatically.
- `src/render.sh`: runs the whole pipeline in Docker (see below).
- `src/Dockerfile.rsvg`: small Alpine image with `rsvg-convert` (librsvg) and fontconfig, used for SVG to PNG. ImageMagick's built-in SVG renderer does not shape Farsi, so it is not used for rendering.
- `fonts/fonts.conf`: fontconfig file that points rsvg at `fonts/`.

## Fonts and licences

Both fonts are under the SIL Open Font License 1.1; the licence texts are kept next to them.

- Vazirmatn (Farsi text): `fonts/Vazirmatn-{Regular,SemiBold,Bold}.ttf`, licence `fonts/OFL-Vazirmatn.txt`. From https://github.com/rastikerdar/vazirmatn/releases (v33.003).
- Inter (Latin text): `fonts/Inter-{Regular,SemiBold,Bold}.ttf`, licence `fonts/OFL-Inter.txt`. From https://github.com/rsms/inter/releases (v4.0).

SVG files reference the fonts by family name ("Inter", "Vazirmatn"); install the fonts or use the PNGs when viewing elsewhere.

## Regenerate

Run from this directory (`media/`). Every Docker call goes through `sg docker -c "..."` with `--rm --user 1000:1000 -v <media>:/m -w /m`. `src/render.sh` does exactly this:

```sh
sh src/render.sh          # everything: svg, png, frames, video
sh src/render.sh svg      # build rsvg image, run build.py svg
sh src/render.sh png      # SVG -> PNG
sh src/render.sh frames   # video frames
sh src/render.sh video    # ffmpeg
```

The underlying commands (with `D="docker run --rm --user 1000:1000 -v $PWD:/m -w /m"`):

```sh
# rsvg image (once)
sg docker -c "docker build -q -t osos-rsvg -f src/Dockerfile.rsvg src"
# generate SVGs
sg docker -c "$D python:3.13-slim python src/build.py svg"
# diagrams to PNG at 2x, cards at 1x
sg docker -c "$D -e FONTCONFIG_FILE=/m/fonts/fonts.conf osos-rsvg --zoom 2 layers-en.svg -o layers-en.png"
sg docker -c "$D -e FONTCONFIG_FILE=/m/fonts/fonts.conf osos-rsvg card-what-en.svg -o card-what-en.png"
# video frames (SVG with embedded PNG + caption band), then PNG
sg docker -c "$D python:3.13-slim python src/build.py frames"
sg docker -c "$D -e FONTCONFIG_FILE=/m/fonts/fonts.conf osos-rsvg src/frames/en-01.svg -o src/frames/en-01.png"   # one per frame, see render.sh
# video: 7 looped frames joined with xfade (0.8 s), scene lengths 10 12 8 13 16 15 9 s
sg docker -c "$D jrottenberg/ffmpeg:6.1-ubuntu -y -loop 1 -framerate 25 -t 10.8 -i src/frames/en-01.png ... \
  -filter_complex '[0:v][1:v]xfade=transition=fade:duration=0.8:offset=10[v2];...' -map '[v7]' \
  -r 25 -c:v libx264 -pix_fmt yuv420p -crf 20 -preset slow -movflags +faststart -an osos-intro-en.mp4"
# verify
sg docker -c "$D --entrypoint ffprobe jrottenberg/ffmpeg:6.1-ubuntu -v error -show_entries stream=codec_name,width,height:format=duration osos-intro-en.mp4"
```

The exact loops (frame names, xfade offsets) are in `src/render.sh`. To change text, edit the dictionaries at the top of each section in `src/build.py`, then re-run `sh src/render.sh`.

## Retired 2026-12-09 (osos/D-012)

The share cards, the layers and grid diagrams and the silent intro videos were decorative or outdated and are no longer used on any page. They are removed from the working tree and stay in Git history. `src/` still holds the generator.
