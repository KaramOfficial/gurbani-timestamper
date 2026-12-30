"""Moves the doubtful cuts the sound model places better, by class (v5/decide/doubt.py rows).
Classes, from my reading of 46 doubtful strips (26 Dec; verdicts in v5/decide/SAMPLE.md):
  start-earlier  the next word's first sound sits before its cut (a hiss, a hum, a vowel before its stop)
  start-later    the word before still sounds after the cut (its last syllable, a release, a held vowel)
  line-end       singing goes on after a line's last cut (a held vowel, a final s or kh)
  line-start     a line's first word sounds before its cut: moved only when that stretch is voiced, or the
                 word starts with a hiss (ਸ ਹ ਖ ...); a hiss before a voiced first sound is breath
A word starting with ਹ moves only earlier, and only onto a pause: where the 0.1 s before the model's start
holds no voice, its start is where the h begins (Karam's after-a-silence rule; his tick on 575:19, 30 Dec).
Before a ਰ ਲ ਵ ਨ ਮ the model's start is taken over an unvoiced stretch too (his picks on 1063:18 and 1170:21,
30 Dec; until then those 237 moves were left out as breath).
Never moved: a ਹ start later, a line end moving earlier, a line start moving later, and every cut the owner set (apply.py pins
them after this step).
usage: move.py DOUBT_DIR IN_DIR OUT_DIR ANG...   (files ang<N>.v6fast.json)"""
import sys, os, json, collections
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '../..'))
sys.path[:0] = [f'{R}/v5/audit', f'{R}/v5/sounds', f'{R}/lib', R]
from rules.reading import annotate, silent
HISS = {'s', 'h', 'T'}
VOICED_CONS = {'r', 'l', 'v', 'n', 'y'}


def klass(r):
    later = r['best'] > r['cut']
    return {'start': 'start-later' if later else 'start-earlier', 'line-start': None if later else 'line-start',
            'line-end': 'line-end' if later else None}[r['kind']]


def voiced_share(F, t0, t1):
    a, b = sorted((int(round(t0 * 100)), int(round(t1 * 100))))
    v = F.voiced[a:b]
    return float(v.mean()) if len(v) else 0.0


def move_ang(a, D, rows, F, log, classes):
    from common import first_sound
    annotate(D, 'sggs', stem=f'ang{a}')
    LW = {li + 1: [w for w in L['words'] if not silent(w) and w.get('start') is not None] for li, L in enumerate(D['lines'])}
    for r in rows:
        if r['level'] != 'doubtful':
            continue
        c = klass(r)
        if c not in classes:
            continue
        W = LW.get(r['l']); k = r['k']
        if not W or k >= len(W):
            continue
        x = W[k]
        if c == 'line-end':
            if x['word'] != r['A'] or abs(x['end'] - r['cut']) > .005:
                continue
            nxt = next((LW[l][0]['start'] for l in range(r['l'] + 1, r['l'] + 4) if LW.get(l)), None)
            new = min(r['best'], nxt - .01) if nxt else r['best']
            log.append(dict(a=a, l=r['l'], k=k, cls=c, word=x['word'], edge='e', old=x['end'], new=round(new, 2)))
            x['end'] = round(new, 2); continue
        if x['word'] != r['B'] or abs(x['start'] - r['cut']) > .005:
            continue
        fs = first_sound(x['word'])
        if fs == 'h':
            b = int(round(r['best'] * 100))
            if c not in ('start-earlier', 'line-start') or F.voiced[max(b - 10, 0):b].mean() >= .2:
                continue
        if c == 'line-start' and fs not in HISS and voiced_share(F, r['best'], r['cut']) < .3:
            continue
        old = x['start']; x['start'] = round(r['best'], 2)
        if k > 0:
            p = W[k - 1]
            if abs(p['end'] - old) < .005 or p['end'] > x['start']:
                p['end'] = x['start']
        log.append(dict(a=a, l=r['l'], k=k, cls=c, word=x['word'], edge='s', old=old, new=x['start']))
    for L in D['lines']:
        last = None
        for x in L['words']:
            if silent(x) and not x.get('sung') and last is not None:
                x['start'] = x['end'] = last
            elif not silent(x) and x.get('start') is not None:
                last = x['end']
        st = [x['start'] for x in L['words'] if x.get('start') is not None]
        if st:
            L['start'], L['end'] = min(st), max(x['end'] for x in L['words'] if x.get('end') is not None)


if __name__ == '__main__':
    import cfg
    DD, IN, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
    classes = set(os.environ.get('MOVE_CLASSES', 'start-earlier,start-later,line-end,line-start').split(','))
    log = []
    for a in map(int, sys.argv[4:]):
        D = json.load(open(f'{IN}/ang{a}.v6fast.json'))
        p = f'{DD}/ang{a}.json'
        if os.path.exists(p):
            move_ang(a, D, json.load(open(p)), cfg.feat(a), log, classes)
        json.dump(D, open(f'{OUT}/ang{a}.v6fast.json', 'w'), ensure_ascii=False)
    json.dump(log, open(f'{OUT}/moves.log.json', 'w'), ensure_ascii=False, indent=0)
    print('moved', len(log), dict(collections.Counter(x['cls'] for x in log)))
