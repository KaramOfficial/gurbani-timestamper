#!/bin/bash
# Make $W/live: the timings live now (the Checker's v6 fast dataset), named as a run is
# (ang<N>.v5.json), so compare_runs.py can score it against a new run.
#   W=/path/to/work GC=/path/to/gurbani-checker v5/run/live_dir.sh
set -e; : "${W:?}" "${GC:?}"
rm -rf "$W/live"; mkdir -p "$W/live/banis"
for f in "$GC"/data/backup/v6fast/ang*.json; do b=$(basename "$f"); ln -s "$f" "$W/live/${b/.v6fast./.v5.}"; done
for f in "$GC"/data/backup/v6fast/banis/*.json; do b=$(basename "$f"); ln -s "$f" "$W/live/banis/${b/.v6fast./.v5.}"; done
echo "live: $(ls "$W/live" | grep -c 'v5.json$') Angs from $(git -C "$GC" log --oneline -1)"
