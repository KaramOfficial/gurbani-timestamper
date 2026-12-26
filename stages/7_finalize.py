#!/usr/bin/env python3
"""Stage 7 — finalize one job (generalized from the Ang 196 work).

Steps:
  1. Optional human overrides: trace-verified word starts from
     overrides/<stem>.json ([[line, word_prefix, start], ...]) —
     only for jobs a human has reviewed word-by-word. Absent = none.
  2. The unspoken-marker zero-width pass: every verse marker ॥n॥ is
     parked at the previous spoken word's measured acoustic end
     (band-energy offset walk), so the previous word keeps its full
     tail and the marker can never steal sound again. Markers are
     identified by lib/markers.is_marker — the one definition.
  3. Ends re-chained (a word ends where the next begins); line starts
     follow their first word.

Input:  output/<stem>.v5.json
Output: output/<stem>.final.json (+ data/ang<N>.v4.json under
        --checker-dir when given and the job is an Ang — the file the
        Checker offers as its "V4 final" dataset; the Ang is also
        registered in <checker-dir>/datasets.json, which drives the
        Checker's V4-only selector)

Usage: python stages/7_finalize.py <job-stem> [--checker-dir DIR] [--overrides-dir DIR]
       (a bare number N still means ang<N>, as before)
"""
import json, os, re, sys
import numpy as np, librosa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from markers import is_marker as _is_marker
from refine import silent
from rules.reading import annotate

_arg = sys.argv[1]
STEM = f"ang{_arg}" if _arg.isdigit() else _arg
_m = re.fullmatch(r"ang(\d+)", STEM)
ANG_NUM = int(_m.group(1)) if _m else None  # Checker registration is Ang-only
args = sys.argv[2:]
def opt(name):
    return args[args.index(name) + 1] if name in args else None
CHECKER_DIR = opt('--checker-dir')
OVERRIDES_DIRS = [d for d in [opt('--overrides-dir'),
                              os.path.join(os.getcwd(), 'overrides'),
                              os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'overrides')] if d]

wav, sr = librosa.load(f'audio/{STEM}.mp3', sr=22050, mono=True)
hop = int(0.025 * sr); win = int(0.04 * sr); n = (len(wav) - win) // hop
env = np.zeros(n)
for i in range(n):
    seg = wav[i * hop:i * hop + win]
    S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))); f = np.fft.rfftfreq(len(seg), 1 / sr)
    m = (f >= 400) & (f < 2000); env[i] = 10 * np.log10(np.mean(S[m] ** 2) + 1e-12)
def mid(t): return env[min(n - 1, max(0, int(t / 0.025)))]
def acoustic_offset(t_from, t_to):
    # Walk BACK from the limit (next spoken start / line end): the
    # pause is the quiet stretch just before it; P is just after the
    # last window where the previous word's sound is still up.
    # (Forward scanning fails: intra-word dips look like endings.)
    t = t_to
    while t > t_from:
        if mid(t) >= 0:
            return round(t + 0.025, 2)
        t -= 0.025
    return None

d = json.load(open(f'output/{STEM}.v5.json'))
annotate(d, os.environ.get('GTS_GRANTH', 'sggs'), stem=STEM)  # the reading layer decides what holds time
old = json.loads(json.dumps(d))

for od in OVERRIDES_DIRS:
    ov_path = os.path.join(od, f'{STEM}.json')
    if os.path.exists(ov_path):
        for ln, wp, ns in json.load(open(ov_path)):
            for w in d['lines'][ln - 1]['words']:
                if w['word'].startswith(wp) and w['start'] is not None:
                    w['start'] = ns; break
            else: raise SystemExit(f'override target not found: L{ln} {wp}')
        print(f'applied overrides from {ov_path}')
        break

def is_marker(w): return silent(w)  # verse markers and tokens the reading layer leaves unread
marker_fixes = []
for li, line in enumerate(d['lines']):
    ws = line['words']
    for i, w in enumerate(ws):
        if not is_marker(w) or i == 0: continue
        prev = ws[i - 1]
        if is_marker(prev): continue
        nxt = next((x for x in ws[i + 1:] if not is_marker(x)), None)
        limit = (nxt['start'] if nxt else line['end'] + 0.3)
        P = acoustic_offset(prev['start'] + 0.2, limit)
        if P is None or P <= prev['start']: P = w['start']
        # The envelope walk can overshoot the next spoken word's start
        # by a frame step; a marker must never sit past it (consumers
        # require non-decreasing word starts).
        if nxt and P > nxt['start']: P = nxt['start']
        marker_fixes.append((li + 1, prev['word'], w['word'], w['start'], P))
        w['start'] = P  # end set in re-chain

for li, line in enumerate(d['lines']):
    ws = line['words']
    # A line's last word ends where the NEXT line's first word starts:
    # a sung word (classically a title's digit word, e.g. ਮਾਲਾ ੫'s
    # ਪੰਜਵਾ) can ring into the inter-line pause, past the stale CTC
    # line boundary — chaining only within the line would leave its
    # end before its (correct, later) start.
    nxt_line_start = (d['lines'][li + 1]['words'][0]['start']
                      if li + 1 < len(d['lines']) and d['lines'][li + 1]['words'] else None)
    for i, w in enumerate(ws):
        if is_marker(w): w['end'] = w['start']
        elif i + 1 < len(ws): w['end'] = ws[i + 1]['start']
        elif nxt_line_start is not None: w['end'] = max(nxt_line_start, round(w['start'] + 0.05, 2))
        else: w['end'] = max(line['end'], round(w['start'] + 0.05, 2))
    line['start'] = ws[0]['start']
    line['end'] = ws[-1]['end']

# Final monotonic repair: a parked marker can land a hair AFTER the
# next line's first word start (observed 0.02-0.09s on Angs 338/344/
# 377), and consumers require non-decreasing starts across the whole
# Ang. Clamp any start that breaks the order, then re-fix ends.
_prev = None
for line in d['lines']:
    for w in line['words']:
        if _prev is not None and w['start'] < _prev:
            w['start'] = _prev
        _prev = w['start']
        if is_marker(w): w['end'] = w['start']
        elif w['end'] < w['start']: w['end'] = w['start']
    line['start'] = line['words'][0]['start']
    line['end'] = line['words'][-1]['end']

changed = 0
for li, (ol, nl) in enumerate(zip(old['lines'], d['lines'])):
    for ow, nw in zip(ol['words'], nl['words']):
        assert nw['start'] is not None and nw['end'] >= nw['start'] - 1e-9, (li + 1, nw)
        if abs(ow['start'] - nw['start']) > 0.005: changed += 1
print(f'marker zero-width pass: {len(marker_fixes)} markers parked; {changed} word starts changed vs v5')
json.dump(d, open(f'output/{STEM}.final.json', 'w'), ensure_ascii=False, indent=1)
if CHECKER_DIR and ANG_NUM is not None:
    os.makedirs(CHECKER_DIR, exist_ok=True)
    json.dump(d, open(os.path.join(CHECKER_DIR, f'ang{ANG_NUM}.v4.json'), 'w'), ensure_ascii=False, indent=1)
    # Register this Ang in the Checker's dataset manifest so the V4
    # selector offers it (the manifest is the Checker's source of
    # truth for which Angs/Banis exist in the V4 dataset).
    man_path = os.path.join(CHECKER_DIR, 'datasets.json')
    man = json.load(open(man_path)) if os.path.exists(man_path) else {}
    v4 = man.setdefault('v4', {'angs': [], 'banis': []})
    if ANG_NUM not in v4['angs']:
        v4['angs'] = sorted(v4['angs'] + [ANG_NUM])
    json.dump(man, open(man_path, 'w'), ensure_ascii=False, indent=1)
    print(f'wrote output/{STEM}.final.json + {CHECKER_DIR}/ang{ANG_NUM}.v4.json (datasets.json updated)')
else:
    if CHECKER_DIR:
        print(f'note: --checker-dir ignored for non-Ang job {STEM} (Checker datasets are Ang-keyed)')
    print(f'wrote output/{STEM}.final.json')
