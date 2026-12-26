"""The marks a cut decision is scored on: every approved word start (whole final lines: all starts;
partly approved lines: the approved starts), with the pipeline's cut and the sound model's best cut.
held(k) splits lines into tuning (2/3) and held-back (1/3) by a fixed hash; lines whose final came from
the 26 Dec audit page (the model's own guesses) are kept apart, since they would favour the model."""
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '../..'))
sys.path[:0] = [f'{R}/v5/sounds', f'{R}/lib', R]
import data
AUD = os.environ.get('GTS_AUDROWS', '/home/claude/gts_work/audit/r5')
AUDIT_KEYS = {(t['ang'], t['line']) for t in json.load(open(f'{R}/v5/testset/ticks.json')).values() if str(t.get('ver', '')).startswith('audit')}


def rows(a, cache={}):
    if a not in cache:
        cache[a] = {(r['l'], r['k']): r for r in json.load(open(f'{AUD}/ang{a}.json')) if 'kind' not in r}
    return cache[a]


def items():
    out = []
    for (a, l), v in data.lines().items():
        if not os.path.exists(f'{AUD}/ang{a}.json'):
            continue
        R_ = rows(a); ws = v['words']
        for k in range(1, len(ws)):
            if v['cuts'] is not None and (k, 's') not in v['cuts']:
                continue
            r = R_.get((l, k))
            if not r or r['B'] != ws[k][0]:
                continue
            out.append(dict(a=a, l=l, k=k, truth=ws[k][1], held=data.held((a, l)), audit=(a, l) in AUDIT_KEYS, **{x: r[x] for x in ('cut', 'best', 'gain', 'snd', 'join', 'eA', 'sB', 'A', 'B', 'gap')}))
    return out


if __name__ == '__main__':
    X = items()
    print(len(X), 'approved starts;', collections.Counter((x['held'], x['audit']) for x in X))
    V = set('a aa i e u o'.split())
    for lo, hi in [(0, .5), (.5, 1), (1, 2), (2, 4), (4, 99)]:
        S = [x for x in X if lo <= x['gain'] < hi and not x['audit'] and abs(x['best'] - x['cut']) >= .08 and x['snd'] >= 3]
        better = sum(abs(x['best'] - x['truth']) + .03 < abs(x['cut'] - x['truth']) for x in S)
        worse = sum(abs(x['cut'] - x['truth']) + .03 < abs(x['best'] - x['truth']) for x in S)
        print(f'gain {lo}-{hi}: {len(S)} would move; model better {better}, worse {worse}')
