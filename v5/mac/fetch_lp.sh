#!/bin/bash
# Download the saved model output (release model-output-v6) into $W/lp and check every file's sha256.
#   W=/path/to/work v5/mac/fetch_lp.sh          (needs gh signed in, or set NOGH=1 for curl from the public URLs)
set -e; : "${W:?set W}"; R=KaramOfficial/gurbani-timestamper; T=model-output-v6
mkdir -p "$W/lp" "$W/lp_tars"; cd "$W/lp_tars"
if [ -z "$NOGH" ]; then gh release download $T -R $R --skip-existing
else for f in MANIFEST.txt MANIFEST.json $(curl -sL https://github.com/$R/releases/download/$T/MANIFEST.txt | grep -v '^#' | cut -f1); do
  [ -f "$f" ] || curl -sfL -o "$f" https://github.com/$R/releases/download/$T/$f; done; fi
grep -v '^#' MANIFEST.txt | awk -F'\t' '{print $5"  "$1}' | shasum -a 256 -c -
for f in *.tar; do tar -xf "$f" -C "$W/lp"; done
python3 - "$W" <<'PY'
import json, hashlib, sys, os
W = sys.argv[1]; m = json.load(open(f'{W}/lp_tars/MANIFEST.json'))['files']; bad = []
for n, e in m.items():
    p = f'{W}/lp/{n}'
    if not os.path.exists(p) or hashlib.sha256(open(p, 'rb').read()).hexdigest() != e['sha256']: bad.append(n)
print(f'{len(m) - len(bad)}/{len(m)} lp files match the manifest', bad[:10])
sys.exit(1 if bad else 0)
PY
