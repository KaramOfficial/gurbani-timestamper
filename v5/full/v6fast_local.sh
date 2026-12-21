#!/bin/bash
# Local v6 fast run on this Mac: Ang shards + Bani jobs, from saved model output in $W/lp.
W=/Users/karam/Dev/Timestamper/v6fast_run; cd $W/gts_fast
export V4D=/Users/karam/Dev/Timestamper/gurbani-checker/data/backup/v4-files GTS_W='{"fast": 1}' GTS_CLAMP=1 \
  TIMING_DIR=$W/v6fast GTS_GRANTH=sggs BANIS_OUT=$W/v6fast_banis AUDIO=$W/audio FEAT_DIR=$W/audio_features_cache PUSH=1000
mkdir -p $W/v6fast $W/v6fast_banis
N=${N:-6}
for k in $(seq 0 $((N-1))); do
  SHARD=$k/$N nohup $W/venv/bin/python -u v5/full/driver.py timing $W 1 1430 > $W/v6fast$k.log 2>&1 < /dev/null &
done
pgrep -f 'banis.py timing' >/dev/null || nohup nice -n 5 $W/venv/bin/python -u v5/full/banis.py timing $W > $W/v6fast_banis.log 2>&1 < /dev/null &
