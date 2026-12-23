#!/bin/bash
# Sound-match pass over whole Angs, on top of an existing timing run (e.g. the live dataset).
# usage: run.sh OUT ang ang ...     env: GTS_BASE GTS_FEAT GTS_LP GTS_AUDIO GTS_MFCC (see cfg.py), JOBS (default 4)
# Steps: 1 sound match per line (reads each recording once to fill GTS_MFCC), 2 stretch ownership with the
# model-letter check, 3 ਹ openings. Writes OUT/ang<N>.v5.json (+ .rep.json copied from the base).
set -e
HERE=$(cd "$(dirname "$0")" && pwd); OUT=$1; shift
export GTS_PH=${GTS_PH:-$OUT.ph}; mkdir -p "$GTS_PH" "$OUT.own" "$OUT"
printf '%s\n' "$@" | xargs -n 8 -P ${JOBS:-4} python3 "$HERE/runall.py" > "$OUT.log" 2>&1
python3 "$HERE/own.py" "$OUT.own" >> "$OUT.log" 2>&1
python3 "$HERE/rebal.py" "$OUT.own" "$OUT.reb" >> "$OUT.log" 2>&1
python3 "$HERE/onsets.py" "$OUT.reb" "$OUT" >> "$OUT.log" 2>&1
tail -2 "$OUT.log"
