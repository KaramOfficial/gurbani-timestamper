#!/usr/bin/env python3
"""V5 = V3 (CTC + energy onsets) with CONTINUOUS-word starts replaced by
forced-alignment char-map starts, calibrated against the acoustic
onsets (FA lag measured on the words V3 moved, where onset = truth).

Before that merge, an ORPHAN-SYLLABLE RESCUE runs (added 2026-11-27,
owner ear-caught on Ang 216): a word whose first syllable is sung as a
separate dragged burst, cut off from the rest of the word by the
closure dip of its own second sound (a stop), gets its start placed at
the stop RELEASE by both CTC and the stage-4 onset pass -- the burst
is handed to the previous word.  A word is rescued only when ALL of
these independent witnesses agree (no word lists, no per-Ang tuning):
  1. a quiet run (>=0.08 s, RMS<120) in [t-2.6, t] whose end is at or
     after the previous word's start, with acoustic onset O after it
     at least 0.25 s before the current start t;
  2. O is >=0.50 s after the previous word's start (the burst is not
     the previous word itself) and > prev final start + 0.10;
  3. closure-dip signature between O and t: energy falls below 35% of
     the burst peak for >=0.05 s, starting >=0.18 s after O (the burst
     is a full syllable, and t is a release, not an onset);
  4. the independent IndicConformer forced alignment (stage 5) also
     places this word's start within [-0.15, +0.45] s of O (its token
     peak can sit mid-burst, so it witnesses the burst's identity,
     not the exact onset).
Rescued words keep the acoustic onset O and are excluded from the FA
merge below.  Every rescue is logged to output/<stem>.rescue.json.

Verse markers (lib/markers.py) own no time in this stage: they are
never rescued, and the merge's minimum-gap chain runs over spoken
words only — a marker neither takes a gap nor holds the next spoken
word back.  Stage 7 parks every marker at zero width regardless.
Usage: .venv/bin/python build_v5.py <job-stem>  (a bare number N
still means ang<N>, as before)
"""
import json, os, sys
import numpy as np
import librosa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from markers import is_marker, space_spoken_words

_arg = sys.argv[1]
STEM = f"ang{_arg}" if _arg.isdigit() else _arg
ctc = json.load(open(f'app_data/{STEM}.json'))
v3 = json.load(open(f'output/{STEM}.v3.json'))
fa = json.load(open(f'output/{STEM}.famap.json'))

W = []
for li, line in enumerate(ctc['lines']):
    for wi, w in enumerate(line['words']):
        W.append({'li': li, 'wi': wi, 'word': w['word'], 'ctc': w['start'],
                  'v3': v3['lines'][li]['words'][wi]['start'],
                  'fa': fa['lines'][li]['words'][wi]['fa_start']})

# ---- orphan-syllable rescue (acoustic witnesses, 10 ms RMS as stage 4) ----
_wav, _ = librosa.load(f'audio/{STEM}.mp3', sr=16000, mono=True)
_x = (_wav * 32768).astype(np.float32)
_hop = 160; _nf = len(_x) // _hop
_rms = np.sqrt((_x[:_nf * _hop].reshape(_nf, _hop) ** 2).mean(axis=1) + 1e-9)

def _quiet_runs(lo_t, hi_t, min_len=8):
    runs = []
    i = max(0, int(lo_t * 100)); hi = min(_nf, int(hi_t * 100))
    while i < hi:
        if _rms[i] < 120:
            j = i
            while j < hi and _rms[j] < 120: j += 1
            if j - i >= min_len: runs.append((i, j))
            i = j
        else: i += 1
    return runs

def _onset_after(run):
    floor = float(np.median(_rms[run[0]:run[1]])) if run[1] > run[0] else 40.0
    thr = max(150.0, 4.0 * floor)
    k = run[1]
    while k < _nf and _rms[k] < thr: k += 1
    return k / 100.0

def _dip_start(o, t):
    a, b = int((o + 0.15) * 100), int((t - 0.01) * 100)
    if b - a < 5: return None
    peak = float(_rms[int(o * 100):b].max())
    if peak <= 0: return None
    run = 0
    for k in range(a, b):
        run = run + 1 if _rms[k] < 0.35 * peak else 0
        if run >= 5: return (k - 4) / 100.0
    return None

rescued = {}
_rescue_log = []
_prev_final = -10.0
_prev_v3 = -10.0
for _i, _w in enumerate(W):
    t = _w['v3']
    _new = None
    if _w['fa'] is not None and not is_marker(_w['word']) and _w.get('read') is not False:
        for run in reversed(_quiet_runs(t - 2.6, t + 0.05)):
            if run[1] / 100.0 < _prev_v3 - 0.02: continue
            O = _onset_after(run)
            if t - O < 0.25: continue
            if O - _prev_v3 < 0.50 or O <= _prev_final + 0.10: continue
            if not (O - 0.15 <= _w['fa'] <= O + 0.45): continue
            dip = _dip_start(O, t)
            if dip is None or dip - O < 0.18: continue
            _new = round(O, 2)
            break
    if _new is not None:
        rescued[_i] = _new
        _rescue_log.append({'line': _w['li'] + 1, 'word': _w['word'],
                            'from': t, 'to': _new, 'fa': _w['fa']})
        _prev_final = _new
    else:
        _prev_final = t
    _prev_v3 = t
if _rescue_log:
    json.dump(_rescue_log, open(f'output/{STEM}.rescue.json', 'w'),
              ensure_ascii=False, indent=1)
    for r in _rescue_log:
        print(f"RESCUE L{r['line']} {r['word']}: {r['from']:.2f} -> {r['to']:.2f} (fa {r['fa']})")
print(f"orphan-syllable rescue: {len(_rescue_log)} words")
cal = [w['fa'] - w['v3'] for w in W if abs(w['v3'] - w['ctc']) > 0.03 and w['fa'] is not None]
med = float(np.median(cal))
print(f"calibration pairs {len(cal)} · FA minus true onset: median {med:+.3f}s · P90 |.| {np.percentile(np.abs(np.array(cal) - med), 90):.3f}")
corr = med

out = json.loads(json.dumps(v3))
moved, rejected = 0, 0
for _i, w in enumerate(W):
    if _i in rescued:
        out['lines'][w['li']]['words'][w['wi']]['start'] = rescued[_i]
        continue
    if w['fa'] is None: continue
    if abs(w['v3'] - w['ctc']) > 0.005: continue      # onset-fixed words keep V3
    ns = round(w['fa'] - corr, 2)
    if abs(ns - w['ctc']) < 0.04: continue
    if abs(ns - w['ctc']) > 0.60: rejected += 1; continue
    out['lines'][w['li']]['words'][w['wi']]['start'] = ns
    moved += 1
for line in out['lines']:
    ws = line['words']
    space_spoken_words(ws)  # min-gap chain over spoken words; markers transparent
    for i, wd in enumerate(ws):
        wd['end'] = ws[i + 1]['start'] if i + 1 < len(ws) else line['end']
    line['start'] = ws[0]['start']
short = sum(1 for line in out['lines'] for a, b in zip(line['words'], line['words'][1:]) if b['start'] - a['start'] < 0.09)
print(f"V5: continuous words moved by FA {moved} · rejected (>0.60s) {rejected} · short windows {short}")
json.dump(out, open(f'output/{STEM}.v5.json', 'w'), ensure_ascii=False, indent=1)
print(f"wrote output/{STEM}.v5.json")
