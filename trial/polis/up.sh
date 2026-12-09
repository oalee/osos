#!/bin/sh
# usage: ./up.sh [docker compose args]; run from trial/polis
cd "$(dirname "$0")/src" && exec sg docker -c "docker compose -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.self-hosted.yml -f ../docker-compose.osos.yml --profile postgres --profile local-services $*"
