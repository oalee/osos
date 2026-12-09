# OSOS education site

English MyST Markdown (mystmd) pages are the source. Farsi is generated from them plus gettext PO files in
`../locales/fa/` (see `../docs/TRANSLATING.md`). Build everything with `../build-sites.sh` (Docker only):
it writes `_build/html/en/...` and `_build/html/fa/...` with identical paths, and `/` chooses a language.

Preview (serves `_build/html`, started once; `build-sites.sh` restarts it):

    sg docker -c "docker run -d --name osos-site --user 1000:1000 -e HOME=/tmp -e npm_config_cache=/tmp/.npm -p 127.0.0.1:8091:8091 -v /home/al/claude/osos/site:/site -w /site/_build/html node:22-slim npx -y http-server -p 8091 -a 0.0.0.0"
