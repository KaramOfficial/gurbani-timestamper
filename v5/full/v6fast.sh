#!/bin/bash
# Colab (CPU is enough), after mounting Drive: build the "v6 fast" timings from the saved model output.
# Code: lib/ from claude/v5-fast (fastalign, weight fast=1, the branch's other settings as they stand);
# run scripts from claude/v5-testset. Results: MyDrive/gts_v5/v6fast/ (Angs) and v6fast_banis/ (Banis).
set -e
cd /content
[ -d gurbani-timestamper ] || git clone -q --depth 1 -b claude/v5-testset https://github.com/KaramOfficial/gurbani-timestamper
git -C gurbani-timestamper pull -q
rm -rf gts_fast; git clone -q --depth 1 -b claude/v5-fast https://github.com/KaramOfficial/gurbani-timestamper gts_fast
cp gurbani-timestamper/v5/full/*.py gts_fast/v5/full/
echo "fast code: $(git -C gts_fast log --oneline -1)"
if [ ! -d gurbani-checker ]; then
  GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 --filter=blob:none --sparse https://github.com/KaramOfficial/gurbani-checker
  git -C gurbani-checker sparse-checkout set data/backup/v4-files
fi
python -c "import onnxruntime" 2>/dev/null || pip install -q onnxruntime
W=/content/drive/MyDrive/gts_v5
export V4D=/content/gurbani-checker/data/backup/v4-files GTS_W='{"fast": 1}' GTS_CLAMP=1 \
       TIMING_DIR=$W/v6fast LOGP=v6fast GTS_GRANTH=sggs BANIS_OUT=$W/v6fast_banis FEAT_DIR=$W/audio_features_cache
mkdir -p $W/v6fast $W/v6fast_banis
cd gts_fast
N=$(( $(nproc) - 4 ))
python v5/full/start.py timing ${FIRST:-1} ${LAST:-1430} $N
for b in japji-sahib jaap-sahib tav-prasad-savaiye chaupai-sahib anand-sahib rehraas-sahib kirtan-sohila sukhmani-sahib; do
  [ -f $W/v6fast_banis/${b//-/_}.v5.json ] || setsid nohup nice -n 5 python -u v5/full/banis.py timing $W $b > $W/v6fast_b_$b.log 2>&1 < /dev/null &
done
sleep 60; echo "cpus $(nproc), Ang workers: $(ps aux | grep -c '[d]river.py'), Bani jobs: $(ps aux | grep -c '[b]anis.py')"; tail -n2 $W/v6fast0.log
