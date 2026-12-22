#!/bin/bash
# Colab: after mounting Drive, set everything up and (re)start the workers. Resumes from what Drive holds.
# usage: !bash /content/resume.sh   (cell: !curl -sL <raw url> -o /content/resume.sh && bash /content/resume.sh)
set -e
cd /content
[ -d gurbani-timestamper ] || git clone -q --depth 1 -b claude/v5-testset https://github.com/KaramOfficial/gurbani-timestamper
git -C gurbani-timestamper pull -q; git -C gurbani-timestamper log --oneline -1
if [ ! -d gurbani-checker ]; then
  GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 --filter=blob:none --sparse https://github.com/KaramOfficial/gurbani-checker
  git -C gurbani-checker sparse-checkout set data/backup/v4-files
fi
python -c "import onnxruntime as o; assert 'CUDAExecutionProvider' in o.get_available_providers()" 2>/dev/null || { pip uninstall -y -q onnxruntime; pip install -q onnxruntime-gpu; }
M=/content/indicconformer-pa-ctc-fp32.onnx
[ -f $M ] || curl -sL -o $M https://github.com/KaramOfficial/gurbani-timestamper/releases/download/model-v1/indicconformer-pa-ctc-fp32.onnx
echo "f0fe0e26bde3a840d3f97414390754dd  $M" | md5sum -c --quiet
export GTS_MODEL=$M V4D=/content/gurbani-checker/data/backup/v4-files
cd gurbani-timestamper
python v5/full/start.py gpu ${FIRST:-1} ${LAST:-1430}
python v5/full/start.py timing ${FIRST:-1} ${LAST:-1430}
sleep 30; echo "workers: $(ps aux | grep -c '[d]river.py')"; tail -1 /content/drive/MyDrive/gts_v5/gpu.log
