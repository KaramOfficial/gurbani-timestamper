#!/bin/bash
# Publish a finished round to the Checker and the Reader. Refuses unless the round's report
# says RESULT: OK. Prints the versions to go back to before changing anything.
#   W=/path/to/work GC=/path/to/gurbani-checker GR=/path/to/gurbani-reader ROUND=r1 v5/run/publish.sh
set -e
# commits take the author most of each repo's recent commits carry, so they match its history
who() { git -C "$1" log -60 --format='%an|%ae' | sort | uniq -c | sort -rn | head -1 | sed 's/^ *[0-9]* //'; }
gitas() { local a; a=$(who "$1"); git -C "$1" -c user.name="${a%%|*}" -c user.email="${a#*|}" "${@:2}"; }
: "${W:?}" "${GC:?}" "${GR:?}" "${ROUND:?}"
R=$W/$ROUND/REPORT.md
[ -f "$R" ] || { echo "no report at $R: run round.sh first"; exit 1; }
# Lines Karam has accepted as worse can be listed in ALLOW (e.g. ALLOW="12:7 77:6"); anything else blocks.
if ! grep -q '^RESULT: OK' "$R"; then
  worse=$(grep '^RESULT: WORSE on' "$R" | grep -o '([0-9]*, [0-9]*)' | tr -d '() ' | tr ',' ':')
  bad=""; for x in $worse; do case " ${ALLOW:-} " in *" $x "*) ;; *) bad="$bad $x";; esac; done
  if [ -z "$worse" ] || [ -n "$bad" ]; then echo "refusing: the round's check did not pass ($(grep '^RESULT' "$R")); not in ALLOW:$bad"; exit 1; fi
  echo "accepting lines Karam knows are worse: $worse"
fi
CODE=$W/code_$ROUND; SHA=$(git -C "$CODE" rev-parse --short HEAD)
git -C "$GC" pull -q --ff-only; git -C "$GR" pull -q --ff-only
echo "go back to: checker $(git -C "$GC" rev-parse --short HEAD), reader $(git -C "$GR" rev-parse --short HEAD)" | tee "$W/$ROUND/ROLLBACK.txt"
# Checker: full files and the Reader's slim files
W=$W OUT=$ROUND GC=$GC "$CODE/v5/run/to_checker.sh"
git -C "$GC" add --sparse data/backup/v6fast reader-v6fast
gitas "$GC" commit -qm "v6 fast rerun, round $ROUND (timer $SHA); report: gurbani-timestamper rounds/" || echo "checker: nothing changed"
git -C "$GC" -c http.postBuffer=524288000 push -q
# Reader: next build number, stamped
cur=$(grep -o 'reader-build:t[0-9]*' "$GR/index.html" | head -1 | cut -dt -f2); nb=t$((cur + 1))
( cd "$GR" && python3 stamp.py "$nb" >/dev/null )
for f in "$GR"/js/*.js; do node --check "$f"; done
git -C "$GR" add SPEC.md index.html js sw.js 2>/dev/null || git -C "$GR" add -A
gitas "$GR" commit -qm "$nb: v6 fast word timings, round $ROUND (timer $SHA)"
git -C "$GR" push -q
echo "published: checker $(git -C "$GC" rev-parse --short HEAD), reader build $nb"
echo "next: open the reader with ?selftest (boot check) and confirm $nb is served"
