#!/bin/bash
# Copy a finished run into the Checker's v6 fast dataset and rebuild the reader's slim files.
#   W=/path/to/work OUT=v6fast3 GC=/path/to/gurbani-checker v5/run/to_checker.sh
# Renames ang<N>.v5[.rep].json -> ang<N>.v6fast[.rep].json, Bani files the same under banis/.
set -e; : "${W:?}" "${OUT:?}" "${GC:?}"
D=$GC/data/backup/v6fast; mkdir -p $D/banis
for f in "$W/$OUT"/ang*.v5*.json; do b=$(basename "$f"); cp "$f" "$D/${b/.v5./.v6fast.}"; done
for f in "$W/${OUT}_banis"/*.json; do b=$(basename "$f"); cp "$f" "$D/banis/${b/.v5./.v6fast.}"; done
cd "$GC" && python3 pipeline/build_reader_v6fast.py
