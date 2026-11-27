#!/usr/bin/env python3
"""V5 = V3 (CTC + energy onsets) with CONTINUOUS-word starts replaced by
forced-alignment char-map starts, calibrated against the acoustic
onsets (FA lag measured on the words V3 moved, where onset = truth).
Usage: .venv/bin/python build_v5.py <ang>
"""
import json, sys
import numpy as np

ANG = int(sys.argv[1])
ctc = json.load(open(f'app_data/ang{ANG}.json'))
v3 = json.load(open(f'output/ang{ANG}.v3.json'))
fa = json.load(open(f'output/ang{ANG}.famap.json'))

W = []
for li, line in enumerate(ctc['lines']):
    for wi, w in enumerate(line['words']):
        W.append({'li': li, 'wi': wi, 'ctc': w['start'],
                  'v3': v3['lines'][li]['words'][wi]['start'],
                  'fa': fa['lines'][li]['words'][wi]['fa_start']})
cal = [w['fa'] - w['v3'] for w in W if abs(w['v3'] - w['ctc']) > 0.03 and w['fa'] is not None]
med = float(np.median(cal))
print(f"calibration pairs {len(cal)} · FA minus true onset: median {med:+.3f}s · P90 |.| {np.percentile(np.abs(np.array(cal) - med), 90):.3f}")
corr = med

out = json.loads(json.dumps(v3))
moved, rejected = 0, 0
for w in W:
    if w['fa'] is None: continue
    if abs(w['v3'] - w['ctc']) > 0.005: continue      # onset-fixed words keep V3
    ns = round(w['fa'] - corr, 2)
    if abs(ns - w['ctc']) < 0.04: continue
    if abs(ns - w['ctc']) > 0.60: rejected += 1; continue
    out['lines'][w['li']]['words'][w['wi']]['start'] = ns
    moved += 1
for line in out['lines']:
    ws = line['words']
    for i, wd in enumerate(ws):
        if i and wd['start'] < ws[i - 1]['start'] + 0.05:
            wd['start'] = round(ws[i - 1]['start'] + 0.05, 2)
    for i, wd in enumerate(ws):
        wd['end'] = ws[i + 1]['start'] if i + 1 < len(ws) else line['end']
    line['start'] = ws[0]['start']
short = sum(1 for line in out['lines'] for a, b in zip(line['words'], line['words'][1:]) if b['start'] - a['start'] < 0.09)
print(f"V5: continuous words moved by FA {moved} · rejected (>0.60s) {rejected} · short windows {short}")
json.dump(out, open(f'output/ang{ANG}.v5.json', 'w'), ensure_ascii=False, indent=1)
print(f"wrote output/ang{ANG}.v5.json")
