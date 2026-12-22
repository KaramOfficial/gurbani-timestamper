#!/bin/bash
# v6 fast timing pass over saved model output, on one machine (CPU only; no model run).
#   W=/path/to/work OUT=v6fast4 V4D=/path/to/gurbani-checker/data/backup/v4-files v5/run/run_v6fast.sh
# W must hold lp/ (release model-output-v6, unpacked by fetch_lp.sh). Ang audio is fetched into
# $W/audio, Bani mp3/json into $W/banis. Output: $W/$OUT/ang<N>.v5.json (+ .rep.json), $W/${OUT}_banis/.
#   ANGS="92 956"   only these Angs (default: all 1430)      BANIS=0   skip the Banis (default: run them)
#   N=6             parallel Ang workers                       PY=python3
#   FORCE=1         redo Angs already in $W/$OUT
set -e
: "${W:?set W}" "${OUT:?set OUT}" "${V4D:?set V4D}"
REPO=$(cd "$(dirname "$0")/../.." && pwd); PY=${PY:-python3}; cd "$REPO"
export V4D GTS_W='{"fast": 1}' GTS_CLAMP=1 GTS_GRANTH=sggs NOWAIT=1 \
  TIMING_DIR=$W/$OUT BANIS_OUT=$W/${OUT}_banis AUDIO=$W/audio FEAT_DIR=$W/audio_features_cache PUSH=1000
mkdir -p "$W/$OUT" "$W/${OUT}_banis"
N=${N:-6}
if [ -n "$FORCE" ]; then
  for a in ${ANGS:-$(seq 1 1430)}; do rm -f "$W/$OUT/ang$a.v5.json" "$W/$OUT/ang$a.v5.rep.json" "$W/$OUT/ang$a.error.json"; done
fi
if [ -n "$ANGS" ]; then
  # chosen Angs: N workers, each times its share one Ang at a time
  i=0; for a in $ANGS; do echo "$a" >> "$W/${OUT}_list$((i % N))"; i=$((i + 1)); done
  for k in $(seq 0 $((N-1))); do
    [ -f "$W/${OUT}_list$k" ] || continue
    ( for a in $(cat "$W/${OUT}_list$k"); do $PY -u v5/full/driver.py timing "$W" $a $a; done; rm -f "$W/${OUT}_list$k" ) \
      > "$W/${OUT}_$k.log" 2>&1 < /dev/null &
  done
else
  for k in $(seq 0 $((N-1))); do
    SHARD=$k/$N nohup $PY -u v5/full/driver.py timing "$W" 1 1430 > "$W/${OUT}_$k.log" 2>&1 < /dev/null &
  done
fi
if [ "${BANIS:-1}" != 0 ]; then
  pgrep -f 'banis.py timing' >/dev/null || nohup nice -n 5 $PY -u v5/full/banis.py timing "$W" > "$W/${OUT}_banis.log" 2>&1 < /dev/null &
fi
wait
echo "done: $(ls "$W/$OUT" | grep -c 'v5.json$') Angs in $W/$OUT; errors: $(ls "$W/$OUT" | grep -c error || true)"
