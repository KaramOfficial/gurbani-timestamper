#!/bin/bash
# One whole round on the machine that holds the saved model output (Karam's Mac):
# time all Angs and Banis with VERSION, check against the live data and Karam's finals, ticks,
# ear checks and test lines, write the report into the repo. Changes nothing live.
#   W=/path/to/work GC=/path/to/gurbani-checker VERSION=main ROUND=r1 v5/run/round.sh
# W holds lp/ (the saved model output) and the audio/feature caches. The run goes to $W/$ROUND.
# The report goes to rounds/<date>_<ROUND>.md on main (pushed), and to $W/$ROUND/REPORT.md.
# A trial on a few Angs: ANGS="92 956" BANIS=0 (the rest of the run is filled from the live data);
# NOPUSH=1 keeps the report out of the repo.
set -e
# commits take the author most of each repo's recent commits carry, so they match its history
who() { git -C "$1" log -60 --format='%an|%ae' | sort | uniq -c | sort -rn | head -1 | sed 's/^ *[0-9]* //'; }
gitas() { local a; a=$(who "$1"); git -C "$1" -c user.name="${a%%|*}" -c user.email="${a#*|}" "${@:2}"; }
: "${W:?set W}" "${GC:?set GC}" "${VERSION:?set VERSION (a branch or commit)}" "${ROUND:?set ROUND (a short name)}"
REPO=$(cd "$(dirname "$0")/../.." && pwd); PY=${PY:-python3}; N=${N:-6}
git -C "$REPO" fetch -q origin
git -C "$GC" pull -q --ff-only
CODE=$W/code_$ROUND; rm -rf "$CODE"; git -C "$REPO" worktree prune
git -C "$REPO" worktree add -q --detach "$CODE" "$(git -C "$REPO" rev-parse --verify -q "origin/$VERSION" || echo "$VERSION")"
SHA=$(git -C "$CODE" rev-parse --short HEAD)
echo "round $ROUND: code $VERSION ($SHA), checker $(git -C "$GC" log --oneline -1)"
T0=$(date +%s)
W=$W OUT=$ROUND V4D=$GC/data/backup/v4-files N=$N PY=$PY "$CODE/v5/run/run_v6fast.sh"
T1=$(date +%s)
ERR=$(ls "$W/$ROUND" | grep -c 'error.json$' || true)
NT=$(ls "$W/$ROUND" | grep -c 'v5.json$' || true); NB=$(ls "$W/${ROUND}_banis" 2>/dev/null | grep -c 'v5.json$' || true)
if [ "$ERR" != 0 ]; then echo "STOP: $ERR Angs failed (see $W/$ROUND/ang*.error.json)"; exit 1; fi
W=$W GC=$GC "$CODE/v5/run/live_dir.sh"
[ -z "$ANGS" ] || W=$W OUT=$ROUND "$CODE/v5/run/fill_run.sh"
R=$W/$ROUND/REPORT.md
{
  echo "# Round $ROUND: $(date -u +%Y-%m-%d)"
  echo
  echo "- Code: \`$VERSION\` at $SHA"
  echo "- Compared with the live data: checker $(git -C "$GC" log --oneline -1 | cut -c1-80)"
  echo "- Live reader build: $(curl -s https://raw.githubusercontent.com/KaramOfficial/gurbani-reader/main/index.html | grep -o 'reader-build:t[0-9]*' | head -1 | cut -d: -f2)"
  echo "- Timed: $NT Angs, $NB Banis, in $(( (T1 - T0) / 60 )) min${ANGS:+ (only Angs $ANGS; the rest is the live data)}"
  echo
  echo '```'
  $PY "$CODE/v5/run/compare_runs.py" "$W/live" "$W/$ROUND" 2>&1
  echo
  $PY "$CODE/v5/run/check_markers.py" "$W/live" "$W/$ROUND" 92:4 956:50 2>&1
  echo '```'
} > "$R"
grep '^RESULT' "$R"
# the report into the repo, beside LOG.md
[ -z "$NOPUSH" ] || exit 0
D=$W/report_clone; rm -rf "$D"; git clone -q --depth 60 https://github.com/KaramOfficial/gurbani-timestamper "$D"
mkdir -p "$D/rounds"; cp "$R" "$D/rounds/$(date -u +%Y-%m-%d)_$ROUND.md"
git -C "$D" add rounds && gitas "$D" commit -qm "Round $ROUND report ($VERSION $SHA): $(grep '^RESULT' "$R")" && git -C "$D" push -q origin HEAD:main
echo "report: rounds/$(date -u +%Y-%m-%d)_$ROUND.md on main"
