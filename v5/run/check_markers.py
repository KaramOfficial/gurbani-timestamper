#!/usr/bin/env python3
"""Verse-marker and squeeze checks between two runs (dirs of ang<N>.v5.json).
usage: check_markers.py OLD NEW [ANG:LINE ...]
- markers (॥N॥) with any time, inside the two known repeats (Angs 947-956, 1430) and outside them
- lines whose timings changed, and words squeezed to under half their old length (or <80 ms)
- prints the words of each ANG:LINE given (default 92:4) in both runs"""
import json, os, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
from markers import is_marker
OLD, NEW = sys.argv[1], sys.argv[2]; SHOW = sys.argv[3:] or ['92:4']
REPEAT = lambda a: 947 <= a <= 956 or a == 1430
def L(d, a): return json.load(open(f'{d}/ang{a}.v5.json'))['lines']
for d in (OLD, NEW):
    ins = collections.Counter(); out = []
    for a in range(1, 1431):
        for i, l in enumerate(L(d, a)):
            for w in l['words']:
                if is_marker(w.get('word', '')) and w['end'] - w['start'] > 0.005:
                    if REPEAT(a): ins[a] += 1
                    else: out.append((a, i + 1, w['word'], round(w['end'] - w['start'], 2)))
    print(f'{d}: markers with time in 947-956/1430: {sum(ins.values())} {dict(ins)}; outside: {len(out)} {out}')
tch = 0; sq = []
for a in range(1, 1431):
    for i, (o, n) in enumerate(zip(L(OLD, a), L(NEW, a))):
        if [(w['start'], w['end']) for w in o['words']] != [(w['start'], w['end']) for w in n['words']]:
            tch += 1
            for wo, wn in zip(o['words'], n['words']):
                do, dn = wo['end'] - wo['start'], wn['end'] - wn['start']
                if not is_marker(wo.get('word', '')) and do > 0.15 and (dn < 0.08 or dn < do / 2):
                    sq.append((a, i + 1, wo['word'], round(do, 2), round(dn, 2)))
print(f'lines with timing changes: {tch}; squeezed words: {sq}')
for s in SHOW:
    a, ln = map(int, s.split(':'))
    for d in (OLD, NEW):
        print(d, s, [(w['word'], round(w['start'], 2), round(w['end'], 2)) for w in L(d, a)[ln - 1]['words']])
