# OSOS education site

MyST Markdown (mystmd) site. Node is not installed on the host; use Docker.

Build static HTML into `_build/html`. The `--sysctl` flag is needed: without it the build fails with ECONNREFUSED on 127.0.0.1:3100 (IPv6 localhost clash).

    sg docker -c "docker run --rm --sysctl net.ipv6.conf.all.disable_ipv6=1 --user 1000:1000 -e HOME=/tmp -e npm_config_cache=/tmp/.npm -v /home/al/claude/osos/site:/site -w /site node:22-slim npx -y mystmd build --html"

Preview at http://127.0.0.1:8091 (serves the built HTML):

    sg docker -c "docker run -d --name osos-site --user 1000:1000 -e HOME=/tmp -e npm_config_cache=/tmp/.npm -p 127.0.0.1:8091:8091 -v /home/al/claude/osos/site:/site -w /site/_build/html node:22-slim npx -y http-server -p 8091 -a 0.0.0.0"

Stop the preview: `sg docker -c "docker rm -f osos-site"`. Rebuild after edits; the server serves the files as they are.
