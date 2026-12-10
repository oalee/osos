#!/usr/bin/env bash
# P3 Karaoke captions timed by speech recognition (no browser, no images) + automatic speech check. ./run.sh [kokoro-voice]  (default bm_george)
. "$(dirname "$0")/../common/lib.sh"
V="${1:-bm_george}"
need_models kokoro-v1.0.onnx voices-v1.0.bin
prep p3; S=$(rel $W)
tts_run tts.py $S/scenes.json $S/voice kokoro $V
tts_run align_qa.py $S/scenes.json $S/voice en        # word timings + word-error-rate of our own voice
python3 "$VIDEO/common/karaoke.py" $W/scenes.json $W/voice $W/kara
ffmpeg -y -loglevel error -f lavfi -i "color=c=0x111826:s=1920x1080:r=25" -i $W/kara.wav \
  -vf "ass=$W/kara.ass" -shortest -c:v libx264 -preset fast -pix_fmt yuv420p -c:a aac "$VIDEO/out/p3-karaoke-en.mp4"
cp $W/kara.vtt "$VIDEO/out/p3-karaoke-en.vtt"
python3 -c "import json;print('speech-check word error rate:',json.load(open('$W/voice/words.json'))['wer_total'])"
