#!/bin/sh
# usage: bench.sh N  -> builds with N synthetic items, prints wall time and peak memory
N=$1
/usr/bin/time -f "SYNTH=$N wall=%es maxrss=%MKB" env SYNTH=$N /home/al/claude/osos/trial/reader/scripts/dk.sh "sh -c 'rm -rf dist; npx astro build 2>&1 | grep -E \"page\\(s\\) built|Complete|rror\"'"
