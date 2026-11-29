#!/usr/bin/env python3
"""V3-final v3: V2 base + acoustic onset correction for post-pause words.

Rules (each learned from a measured failure on Ang 196):
- A word may take an onset only from its OWN pause: the last quiet run
  (>=0.30 s) must END after the previous word's final start.
- Onset must be > prev start + 0.10 and within [v2 - 2.5, v2 + 0.05]
  (wide reach: ਚਰਣਕਮਲ's V2 start was +1.25 s late).
- Moves > 0.35 s need a sequence-consistent detector anchor within
  0.20 s of the onset — except line-start words, whose position
  guarantees identity.
- Structural guard: no word window < 0.09 s (revert offending snaps).
Usage: .venv/bin/python fix_onsets.py <job-stem>  (a bare number N
still means ang<N>, as before)
"""
import json, sys, unicodedata
import numpy as np
import librosa

_arg = sys.argv[1]
STEM = f"ang{_arg}" if _arg.isdigit() else _arg
SR = 16000
ref = json.load(open(f'app_data/{STEM}.json'))
v2 = json.load(open(f'output/{STEM}.v2.json'))
det = json.load(open(f'output/{STEM}.detected.json'))
wav, _ = librosa.load(f'audio/{STEM}.mp3', sr=SR, mono=True)
x = (wav * 32768).astype(np.float32)
hop = 160; nf = len(x) // hop
rms = np.sqrt((x[:nf * hop].reshape(nf, hop) ** 2).mean(axis=1) + 1e-9)

W = []
for li, line in enumerate(ref['lines']):
    for wi, w in enumerate(line['words']):
        W.append({'li': li, 'wi': wi, 'word': w['word'],
                  'v2': v2['lines'][li]['words'][wi]['start']})

def fold(s):
    s = unicodedata.normalize('NFC', s)
    out = []
    for ch in s:
        o = ord(ch)
        if ch in 'ਞਙ': ch = 'ਨ'
        if o == 0x0A71: continue
        if ch in '।॥;,.·—-() ': continue
        if 0x0A66 <= o <= 0x0A6F: continue
        out.append(unicodedata.normalize('NFD', ch)[0])
    return ''.join(out)

# sequence-consistent detector anchors (exact fold match, time-ordered)
D = [{'f': fold(d['w']), 'start': d['start']} for d in det]
anchor = {}
di = 0
for i, w in enumerate(W):
    f = fold(w['word']); j = di
    while j < len(D):
        if D[j]['f'] == f and abs(D[j]['start'] - w['v2']) < 2.6:
            anchor[i] = D[j]['start']; di = j + 1; break
        if D[j]['start'] > w['v2'] + 2.6: break
        j += 1

# all quiet runs >= 0.30 s, with their floors (for the inside-silence rule)
RUNS = []
_i = 0
while _i < nf:
    if rms[_i] < 120:
        _j = _i
        while _j < nf and rms[_j] < 120: _j += 1
        if _j - _i >= 30:
            RUNS.append((_i / 100.0, _j / 100.0, float(np.median(rms[_i:_j]))))
        _i = _j
    else:
        _i += 1

def onset_after(run_end_idx, floor):
    thr = max(150.0, 4.0 * floor)
    k = run_end_idx
    while k < nf and rms[k] < thr: k += 1
    return k / 100.0

def measure_onset(t, prev_start):
    end = min(nf, int((t + 0.05) * 100)); b = max(0, int((t - 2.6) * 100))
    seg = rms[b:end]; quiet = seg < 120; best = None; i = 0
    while i < len(seg):
        if quiet[i]:
            j = i
            while j < len(seg) and quiet[j]: j += 1
            if j - i >= 30: best = (b + i, b + j)
            i = j
        else: i += 1
    if best is None: return None
    if best[1] / 100.0 < prev_start - 0.02: return None
    floor = np.median(rms[best[0]:best[1]]) if best[1] > best[0] else 40.0
    thr = max(150.0, 4.0 * floor)
    k = best[1]
    while k < nf and rms[k] < thr: k += 1
    return k / 100.0

final = {}
stats = {'fixed': 0, 'big': 0, 'kept_pp': 0, 'cont': 0, 'noanchor': 0, 'silence': 0}
prev = -10.0
for i, w in enumerate(W):
    t = w['v2']
    # physical constraint: a start inside >=0.30 s of silence is certainly
    # wrong (V2's pause-start snap, e.g. ਚਰਣਕਮਲ) -> onset after that run
    sil = None
    for rs, re_, fl in RUNS:
        if rs - 0.02 <= t < re_ - 0.05:
            sil = onset_after(int(re_ * 100), fl)
            break
    if sil is not None and sil > prev + 0.10:
        final[i] = sil; prev = sil; stats['silence'] += 1
        continue
    # line-start early error: dataset start sits inside the PREVIOUS line's
    # speech (loud at t) and this line's own pause only begins ahead of t
    # (ਆਠ, ਭ੍ਰਮ on Ang 196) -> move forward to the onset after that pause
    if w['wi'] == 0 and rms[min(nf - 1, int(t * 100))] >= 300:
        fwd = None
        for rs, re_, fl in RUNS:
            if t - 0.02 <= rs <= t + 1.6:
                fwd = onset_after(int(re_ * 100), fl)
                break
        nxt = W[i + 1]['v2'] if i + 1 < len(W) else t + 9
        if fwd is not None and t + 0.15 < fwd <= nxt - 0.05:
            final[i] = fwd; prev = fwd; stats['silence'] += 1
            continue
    on = measure_onset(t, prev)
    move = None
    if on is not None and t - 2.5 <= on <= t + 0.05 and on > prev + 0.10:
        if abs(on - t) <= 0.03:
            move = t; stats['kept_pp'] += 1
        elif abs(on - t) <= 0.35 or w['wi'] == 0:
            move = on; stats['fixed'] += 1
        elif i in anchor and abs(anchor[i] - on) <= 0.20:
            move = on; stats['big'] += 1
        else:
            stats['noanchor'] += 1
    if move is None:
        move = t; stats['cont'] += 1
    final[i] = move
    prev = move

order = sorted(final)
for _ in range(3):
    bad = False
    for a, b in zip(order, order[1:]):
        if W[b]['li'] == W[a]['li'] and final[b] - final[a] < 0.09:
            if final[b] != W[b]['v2']: final[b] = W[b]['v2']
            elif final[a] != W[a]['v2']: final[a] = W[a]['v2']
            bad = True
    if not bad: break
prev = -1.0
for i in order:
    final[i] = max(final[i], prev + 0.02); prev = final[i]

out = json.loads(json.dumps(ref))
for i, w in enumerate(W):
    ow = out['lines'][w['li']]['words'][w['wi']]
    ow['start'] = round(final[i], 2)
    if i + 1 < len(W) and W[i + 1]['li'] == w['li']:
        ow['end'] = round(final[i + 1], 2)
for li, line in enumerate(out['lines']):
    line['start'] = line['words'][0]['start']
    line['end'] = line['words'][-1]['end']
json.dump(out, open(f'output/{STEM}.v3.json', 'w'), ensure_ascii=False, indent=1)
short = sum(1 for a, b in zip(order, order[1:]) if W[b]['li'] == W[a]['li'] and final[b] - final[a] < 0.09)
print(f"{stats} · anchors {len(anchor)} · short windows left: {short}")
if STEM == 'ang196':  # Ang-196 regression spot-check (the word this stage was tuned on)
    print(f"first word: {final[0]:.2f} · ਚਰਣਕਮਲ (L54 w0): {final[[i for i,w in enumerate(W) if w['li']==53 and w['wi']==0][0]]:.2f} (V2 327.20, onset 325.95)")
print(f"wrote output/{STEM}.v3.json")
