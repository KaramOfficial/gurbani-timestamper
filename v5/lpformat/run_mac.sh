#!/bin/bash
# Test smaller copies of the saved model output on a handful of files. Reads W and GC, writes only $OUT.
#   W=/path/to/work GC=/path/to/gurbani-checker PY=python3 v5/lpformat/run_mac.sh
# Then the small results table goes to this branch: v5/lpformat/RESULTS.txt (commit + push are yours to run).
: "${W:?set W}" "${GC:?set GC}"; HERE=$(cd "$(dirname "$0")" && pwd); export W GC OUT=${OUT:-$(mktemp -d)}
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2; T0=$(date +%s)
LIST=${LIST:-1 92 196 302 466 956 1272 1356 1429 1430 chaupai_sahib kirtan_sohila}
printf '%s\n' $LIST | xargs -P "${JOBS:-5}" -I{} sh -c '"$0" "$1/test.py" {} > "$OUT/{}.log" 2>&1 || echo "FAILED {}: $(tail -3 "$OUT/{}.log")" > "$OUT/{}.txt"' "${PY:-python3}" "$HERE"
{ echo "Saved model output: smaller copies, $(date -u +%F), $(( $(date +%s) - T0 )) s"; for n in $LIST; do cat "$OUT/$n.txt"; done; } > "$HERE/RESULTS.txt"
cat "$HERE/RESULTS.txt"
