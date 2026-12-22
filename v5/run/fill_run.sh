#!/bin/bash
# After a run of chosen Angs (ANGS=...), fill $W/$OUT with the live files for every other Ang,
# so the folder is a whole run again: compare_runs.py and to_checker.sh then see all 1430 Angs.
#   W=/path/to/work OUT=v6fast4 v5/run/fill_run.sh     (needs $W/live from live_dir.sh)
set -e; : "${W:?}" "${OUT:?}"
n=0
for f in "$W"/live/ang*.json; do b=$(basename "$f"); [ -e "$W/$OUT/$b" ] || { cp "$(readlink -f "$f")" "$W/$OUT/$b"; n=$((n+1)); }; done
mkdir -p "$W/${OUT}_banis"
for f in "$W"/live/banis/*.json; do b=$(basename "$f"); [ -e "$W/${OUT}_banis/$b" ] || cp "$(readlink -f "$f")" "$W/${OUT}_banis/$b"; done
echo "filled $n files from live"
