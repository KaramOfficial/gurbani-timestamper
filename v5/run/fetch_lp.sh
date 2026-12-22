#!/bin/bash
# Download the saved model output (release model-output-v6) into $W/lp and check every file's sha256.
#   W=/path/to/work v5/run/fetch_lp.sh   (curl from the release's public URLs; GH=1 to use `gh release download`)
#   Only some archives: ONLY='lp-ang0773-0964.tar lp-banis.tar' (see MANIFEST.txt for which Angs each holds)
set -e; : "${W:?set W}"; R=KaramOfficial/gurbani-timestamper; T=model-output-v6
mkdir -p "$W/lp" "$W/lp_tars"; cd "$W/lp_tars"
SHA=$(command -v sha256sum || echo "shasum -a 256")
if [ -n "$GH" ]; then gh release download $T -R $R --skip-existing
else
  for f in MANIFEST.txt MANIFEST.json; do [ -f "$f" ] || curl -sfL -o "$f" https://github.com/$R/releases/download/$T/$f; done
  for f in ${ONLY:-$(grep -v '^#' MANIFEST.txt | cut -f1)}; do
    if [ ! -f "$f" ]; then curl -sfL --retry 5 -o "$f.part" https://github.com/$R/releases/download/$T/$f && mv -f "$f.part" "$f"; fi
  done
fi
grep -v '^#' MANIFEST.txt | awk -F'\t' '{print $5"  "$1}' | while read h n; do [ -f "$n" ] && echo "$h  $n"; done | $SHA -c -
for f in *.tar; do tar -xf "$f" -C "$W/lp" && { [ -n "$KEEP_TARS" ] || rm -f "$f"; }; done
python3 - "$W" <<'PY'
import json, hashlib, sys, os
W = sys.argv[1]; m = json.load(open(f'{W}/lp_tars/MANIFEST.json'))['files']; bad = []
for n, e in m.items():
    p = f'{W}/lp/{n}'
    if not os.path.exists(p):
        continue  # an archive not fetched (ONLY=...)
    if hashlib.sha256(open(p, 'rb').read()).hexdigest() != e['sha256']: bad.append(n)
print(f'{sum(os.path.exists(f"{W}/lp/{n}") for n in m) - len(bad)} lp files present and matching the manifest; bad: {bad[:10]}')
sys.exit(1 if bad else 0)
PY
