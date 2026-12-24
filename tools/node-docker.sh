#!/bin/sh
# Node for release steps on a host without Node: the official node:22-slim image, no network, this checkout only.
exec docker run --rm -i --pull=never --network=none --user "$(id -u):$(id -g)" \
  -v "$(git -C "$(dirname "$0")" rev-parse --show-toplevel):$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" \
  -e NODE_PATH -w "$PWD" node:22-slim node "$@"
