#!/usr/bin/env python3
"""Compare two full v6 fast runs (OLD, NEW dirs of ang<N>.v5.json) before replacing data.

1. Finalized lines (v5/testset/testset.json "original": Karam's final word timings, spoken words only;
   the run's verse markers are left out before scoring): per line, boundaries
   (word starts and ends) within 50 ms of the final, and mean |error|. A line is WORSE when it
   loses a within-50 ms boundary or its mean error grows by more than 10 ms.
2. The 114 test lines (specs_all.txt): every line whose words moved more than 20 ms, with
   warning signs that need no reference: a spoken word shorter than 80 ms or squeezed to under
   half its old length, or text that changed.
3. Whole SGGS: Angs whose text or line count changed, and verse markers (॥N॥) held 2 s or longer.
usage: compare_runs.py OLD NEW
"""
import json, os, sys, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
from markers import is_marker

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'testset')  # testset.json, specs_all.txt
OLD, NEW = sys.argv[1], sys.argv[2]


def lines(d, a):
    return json.load(open(f'{d}/ang{a}.v5.json'))['lines']


def bounds(ws):
    return [x for w in ws for x in (w[1], w[2])]


def words(L):
    return [(w.get('word', ''), w['start'], w['end']) for w in L['words']]


def spoken(L):
    # the finals hold spoken words only, no verse markers (॥N॥): score those
    return [w for w in words(L) if not is_marker(w[0])]


ts = json.load(open(f'{HERE}/testset.json'))
print('== Finalized lines (Karam\'s final timings), boundaries within 50 ms')
tot = [0, 0, 0]; worse = []
for e in ts['original']:
    a, ln, fin = e['ang'], e['line'], e['final']
    o, n = spoken(lines(OLD, a)[ln - 1]), spoken(lines(NEW, a)[ln - 1])
    fb = bounds(fin)
    def score(ws):
        b = bounds(ws)
        if len(b) != len(fb):
            return 0, 9.9
        err = [abs(x - y) for x, y in zip(b, fb)]
        return sum(x <= 0.05 for x in err), sum(err) / len(err)
    (ko, mo), (kn, mn) = score(o), score(n)
    tot[0] += len(fb); tot[1] += ko; tot[2] += kn
    tag = ''
    if kn < ko or mn > mo + 0.010:
        tag = '  <-- WORSE'; worse.append((a, ln))
    elif kn > ko or mn < mo - 0.010:
        tag = '  better'
    if tag or o != n:
        print(f'  Ang {a} line {ln}: old {ko}/{len(fb)} (mean {mo*1000:.0f} ms), new {kn}/{len(fb)} (mean {mn*1000:.0f} ms){tag}')
print(f'  all: old {tot[1]}/{tot[0]}, new {tot[2]}/{tot[0]}; worse lines: {worse or "none"}')

print('\n== 114 test lines: lines that moved more than 20 ms')
spec = [(int(a), int(l)) for tok in open(f'{HERE}/specs_all.txt').read().split() for a, ls in [tok.split(':')] for l in ls.split(',')]
moved = flags = 0
for a, ln in spec:
    o, n = words(lines(OLD, a)[ln - 1]), words(lines(NEW, a)[ln - 1])
    if [w[0] for w in o] != [w[0] for w in n]:
        print(f'  Ang {a} line {ln}: TEXT CHANGED'); flags += 1; continue
    d = max((max(abs(x[1] - y[1]), abs(x[2] - y[2])) for x, y in zip(o, n)), default=0)
    if d <= 0.02:
        continue
    moved += 1
    warn = []
    for (w, s0, e0), (_, s1, e1) in zip(o, n):
        if is_marker(w):
            continue
        if e1 - s1 < 0.08 and e0 - s0 >= 0.08:
            warn.append(f'{w} now {1000*(e1-s1):.0f} ms')
        elif (e1 - s1) < 0.5 * (e0 - s0):
            warn.append(f'{w} squeezed {e0-s0:.2f}->{e1-s1:.2f} s')
    if warn:
        flags += 1
    print(f'  Ang {a} line {ln}: max move {d:.2f} s' + (f'  <-- CHECK: {"; ".join(warn)}' if warn else ''))
print(f'  {moved} of {len(spec)} lines moved; {flags} flagged')

print('\n== All Angs')
ch_text = []; mk = {OLD: [], NEW: []}; changed = 0
for a in range(1, 1431):
    O, N = lines(OLD, a), lines(NEW, a)
    if len(O) != len(N) or any([w.get('word') for w in x['words']] != [w.get('word') for w in y['words']] for x, y in zip(O, N)):
        ch_text.append(a)
    if json.dumps(O) != json.dumps(N):
        changed += 1
    for d, LL in ((OLD, O), (NEW, N)):
        for i, L in enumerate(LL):
            for w in L['words']:
                if is_marker(w.get('word', '')) and w['end'] - w['start'] >= 2.0:
                    mk[d].append((a, i + 1, round(w['end'] - w['start'], 1)))
print(f'  Angs with any change: {changed}; text/line count changed: {ch_text or "none"}')
print(f'  verse markers held >= 2 s: old {len(mk[OLD])}, new {len(mk[NEW])}')
fixed = sorted({x[0] for x in mk[OLD]} - {x[0] for x in mk[NEW]})
new_ = sorted({x[0] for x in mk[NEW]} - {x[0] for x in mk[OLD]})
print(f'  Angs whose long markers all went away: {fixed}')
print(f'  Angs with long markers only in the new run: {new_ or "none"}')
