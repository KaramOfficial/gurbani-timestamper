#!/bin/bash
# Round 4 on the machine that holds the saved model output (Karam's Mac). Changes nothing live.
#   W=/path/to/work GC=/path/to/gurbani-checker GTS_MODEL=/path/to/model.onnx v5/sounds/round4.sh
# 1. Asa di Vaar's model output (once) and its timing. Jaap Sahib's last two lines (the couplet sung
#    twice, ॥੧੯੯॥) only with JAAP=1, once the Dasam Granth rules exist. Other Banis stay as live.
# 2. Sound features for Angs that have none (fillfeat.py), then every Ang: the sound match on top of
#    the live timings, ownership, ਹ and ਸ starts (v5/sounds/run.sh).
# 3. compare_runs against live (timing and numbers only). Report in $W/$ROUND/REPORT.md.
# A trial: ANGS="92 956" BANIS=0.  Publish afterwards with v5/run/publish.sh (needs RESULT: OK, or
# every WORSE line listed in ALLOW).
set -e; : "${W:?set W}" "${GC:?set GC}"
ROUND=${ROUND:-r4}; VERSION=${VERSION:-main}; PY=${PY:-python3}
REPO=$(cd "$(dirname "$0")/../.." && pwd)
git -C "$REPO" fetch -q origin; git -C "$GC" pull -q --ff-only
CODE=$W/code_$ROUND; rm -rf "$CODE"; git -C "$REPO" worktree prune
git -C "$REPO" worktree add -q --detach "$CODE" "$(git -C "$REPO" rev-parse --verify -q "origin/$VERSION" || echo "$VERSION")"
SHA=$(git -C "$CODE" rev-parse --short HEAD); T0=$(date +%s)
W=$W GC=$GC "$CODE/v5/run/live_dir.sh"
rm -rf "$W/$ROUND" "$W/$ROUND.own" "$W/$ROUND.ph" "$W/${ROUND}_banis"; mkdir -p "$W/${ROUND}_banis"
if [ "${BANIS:-1}" = 1 ]; then
  [ -f "$W/lp/asa_di_vaar.lp.npz" ] || { : "${GTS_MODEL:?set GTS_MODEL for the Asa di Vaar model pass}"; GTS_MODEL=$GTS_MODEL $PY "$CODE/v5/full/banis.py" gpu "$W" asa-di-vaar; }
  # Asa di Vaar: a failure here leaves it on live and never stops the Angs
  if BANIS_OUT=$W/${ROUND}_banis.new $PY "$CODE/v5/full/banis.py" timing "$W" asa-di-vaar && [ -f "$W/${ROUND}_banis.new/asa_di_vaar.v5.json" ]; then
    cp "$W/${ROUND}_banis.new/asa_di_vaar.v5.json" "$W/${ROUND}_banis/"
  else echo "WARNING: Asa di Vaar timing failed; it stays as live"; fi
  # Jaap Sahib's end needs the Dasam Granth rules (rules/dasam.py, not settled yet): off unless JAAP=1
  if [ "${JAAP:-0}" = 1 ]; then
    BANIS_OUT=$W/${ROUND}_banis.new $PY "$CODE/v5/full/banis.py" timing "$W" jaap-sahib
    $PY "$CODE/v5/sounds/take_end.py" "$W/live/banis/jaap_sahib.v5.json" "$W/${ROUND}_banis.new/jaap_sahib.v5.json" "$W/${ROUND}_banis/jaap_sahib.v5.json" 2
  fi
fi
T1=$(date +%s)
# sound features for any Ang that has none yet (each recording decoded once; skipped where they exist)
printf '%s\n' ${ANGS:-$(seq 1 1430)} | GTS_FEAT=$W/audio_features_cache GTS_AUDIO=$W/audio xargs -n 20 -P ${JOBS:-6} $PY "$CODE/v5/sounds/fillfeat.py" | grep -c '^features' | sed 's/^/features made for Angs: /' || true
grep -L . /dev/null >/dev/null; for a in ${ANGS:-$(seq 1 1430)}; do [ -f "$W/audio_features_cache/ang$a.feat.npz" ] || echo "WARNING: Ang $a has no features (no recording?): it keeps live's cuts"; done | tee "$W/$ROUND.nofeat.txt" | head -5
GTS_BASE=$W/live GTS_LP=$W/lp GTS_FEAT=$W/audio_features_cache GTS_AUDIO=$W/audio GTS_MFCC=$W/mfcc \
  JOBS=${JOBS:-6} "$CODE/v5/sounds/run.sh" "$W/$ROUND" ${ANGS:-$(seq 1 1430)}
T2=$(date +%s)
W=$W OUT=$ROUND "$CODE/v5/run/fill_run.sh"
R=$W/$ROUND/REPORT.md
{ echo "# Round $ROUND: $(date -u +%Y-%m-%d)"; echo
  echo "- Code: \`$VERSION\` at $SHA; live data: checker $(git -C "$GC" log --oneline -1 | cut -c1-80)"
  echo "- Banis: $((T1-T0)) s; sound match over ${ANGS:-all} Angs: $((T2-T1)) s"
  echo '```'; $PY "$CODE/v5/run/compare_runs.py" "$W/live" "$W/$ROUND" 2>&1; echo '```'; } > "$R"
cat "$R" | tail -25
