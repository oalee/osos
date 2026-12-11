# shared helpers for all pipelines; source this file
set -euo pipefail
VIDEO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="$(cd "$VIDEO/.." && pwd)"
CACHE="${OSOS_VIDEO_CACHE:-$HOME/claude/osos-video-cache}"   # models live outside the repo
SCRIPT_EN="$REPO/site/projects/video-explanations/scripts/wlf-propaganda-en.md"
UIDGID="$(id -u):$(id -g)"
dk() { sg docker -c "$*"; }     # run docker through the docker group if you are not in it yet
tts_run() {  # tts_run <python-script> args...   (osos-tts image; builds it on first use)
  dk "docker image inspect osos-tts >/dev/null 2>&1 || docker build -q -t osos-tts -f $VIDEO/docker/Dockerfile.tts $VIDEO/docker"
  local s="$1"; shift
  dk "docker run --rm --user $UIDGID -e HOME=/tmp -v $VIDEO:/work ${TTS_ENV:-} -v $CACHE:/cache osos-tts python /work/common/$s $*"
}
pw_run() {   # osos-pw = Playwright v1.49.0-noble + Python client; built on first use
  dk "docker image inspect osos-pw >/dev/null 2>&1 || docker build -q -t osos-pw -f $VIDEO/docker/Dockerfile.pw $VIDEO/docker"
  dk "docker run --rm --user $UIDGID -e HOME=/tmp -v $VIDEO:/work osos-pw python3 /work/common/browser.py $*"
}
need_models() {  # need_models <file...>  downloads missing model files into the cache
  mkdir -p "$CACHE/models"
  for f in "$@"; do
    [ -s "$CACHE/models/$f" ] && continue
    case "$f" in
      kokoro-v1.0.onnx|voices-v1.0.bin) u="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f";;
      en_US-lessac-medium.onnx*) u="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/$f";;
      en_GB-alan-medium.onnx*) u="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/$f";;
      *) echo "unknown model $f"; exit 1;;
    esac
    curl -fL -o "$CACHE/models/$f" "$u"
  done
}
prep() {  # prep <name>  : parse the script, make work dir. sets W
  W="$VIDEO/out/work/en/$1"; mkdir -p "$W" "$VIDEO/out"
  python3 "$VIDEO/common/script_parse.py" "$SCRIPT_EN" "$W/scenes.json"
}
rel() { echo "/work/${1#$VIDEO/}"; }   # host path -> path inside containers
