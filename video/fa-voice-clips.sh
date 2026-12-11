#!/usr/bin/env bash
# The three Farsi voices that may be published, each reading the Farsi V0 script at the default pace -> dashboard/audio/fa-voice/<option>.mp3
# (mono, 56k). Used by option O-017 in the dashboard. ./fa-voice-clips.sh
. "$(dirname "$0")/common/lib.sh"
W="$VIDEO/out/work/fa/clips"; mkdir -p "$W" "$REPO/dashboard/audio/fa-voice"; S=$(rel $W)
python3 "$VIDEO/common/script_parse.py" "$VIDEO/scripts-fa/osos-0-idea-fa.md" "$W/scenes.json"
one() {  # one <option> <piper voice stem> [speaker]
  TTS_ENV="-e PRON=pronounce-fa.json -e LS=1.0" tts_run tts_fa.py $S/scenes.json $S/$1 $2 ${3:-}
  : > "$W/$1.txt"; for f in "$W/$1"/scene*.wav; do echo "file '$f'" >> "$W/$1.txt"; done
  ffmpeg -y -loglevel error -f concat -safe 0 -i "$W/$1.txt" -ac 1 -ar 22050 -b:a 56k "$REPO/dashboard/audio/fa-voice/$1.mp3"
}
one ganji_adabi fa_IR-ganji_adabi-medium
one alifthi-spk2 fa_IR-alifthi-medium 2
one ganji fa_IR-ganji-medium
ls -l "$REPO/dashboard/audio/fa-voice/"
