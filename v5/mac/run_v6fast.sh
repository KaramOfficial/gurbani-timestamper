#!/bin/bash
# v6 fast timing pass over saved model output, on one machine (CPU only).
#   W=/path/to/work OUT=v6fast3 V4D=/path/to/gurbani-checker/data/backup/v4-files v5/mac/run_v6fast.sh
# W must hold lp/ (the saved model output, from Drive MyDrive/gts_v5/lp). Ang audio is fetched into $W/audio,
# Bani mp3/json into $W/banis. Output: $W/$OUT/ang<N>.v5.json (+ .rep.json), $W/${OUT}_banis/.
# N parallel Ang shards (default 6); the Bani job runs alongside.
set -e
: "${W:?set W}" "${OUT:?set OUT}" "${V4D:?set V4D}"
REPO=$(cd "$(dirname "$0")/../.." && pwd); PY=${PY:-python3}; cd "$REPO"
export V4D GTS_W='{"fast": 1}' GTS_CLAMP=1 GTS_GRANTH=sggs \
  TIMING_DIR=$W/$OUT BANIS_OUT=$W/${OUT}_banis AUDIO=$W/audio FEAT_DIR=$W/audio_features_cache PUSH=1000
mkdir -p "$W/$OUT" "$W/${OUT}_banis"
N=${N:-6}
for k in $(seq 0 $((N-1))); do
  SHARD=$k/$N nohup $PY -u v5/full/driver.py timing "$W" 1 1430 > "$W/${OUT}_$k.log" 2>&1 < /dev/null &
done
pgrep -f 'banis.py timing' >/dev/null || nohup nice -n 5 $PY -u v5/full/banis.py timing "$W" > "$W/${OUT}_banis.log" 2>&1 < /dev/null &
wait
echo "done: $(ls "$W/$OUT" | grep -c 'v5.json$') Angs; errors: $(ls "$W/$OUT" | grep -c error || true)"
