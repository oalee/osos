# Tooling image for the OSOS translation pipeline (po4a + gettext + polib + PyYAML).
# po4a comes from the Debian package of the python:3.12-slim base, so its version is pinned by the base image.
FROM python:3.12-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends po4a gettext graphviz fonts-dejavu-core >/dev/null \
 && rm -rf /var/lib/apt/lists/* \
 && pip install -q --no-cache-dir polib pyyaml
