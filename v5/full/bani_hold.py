"""Words that hold a silence inside them, on a Bani's live timings (Karam, 27 Dec: "Jaap Sahib has issues with words").

Slow singing goes silent before a stop letter: ਚੱ|ਤ੍ਰ, ਤ੍ਵ|ਪ੍ਰਸਾਦਿ, ਨਮਸ|ਤ੍ਵੰ, ਅ|ਕਾਸ. The timer took any silence of
0.2-0.3 s for the space between two words, so it cut such words there. Two steps, both on the live file:
  1. a short first syllable (ਅ|ਕਾਸ, ਚੱ|ਕ੍ਰ) sung as a brief sound between two short silences and left with the word
     before: the word starts at that sound.
  2. the timer's own run with the held silence allowed (v5align W hold/hold_cost, GTS_UNHEARD): each start it moves
     by more than 0.1 s.
A move is kept only when the word then starts closer (0.05 s or more) to where the sound model hears its first
letter; where the model gives no such mark, step 2's move must be over 0.15 s. Every other word stays as it is live.

  GTS_W='{"fast":1,"hold":0.45,"hold_cost":2}' GTS_UNHEARD=1 GTS_CLAMP=1 FORCE=1 BANIS_OUT=$W/hold banis.py timing $W <bani>
  v5/sounds/bfeat.py <bani>.mp3 $W/<stem>.feat.npz
  bani_hold.py LIVE.v6fast.json $W/hold/<stem>.v5.json $W/<stem>.feat.npz $W/lp/<stem>.lp.npz OUT.json
OUT is the live file with those cuts moved: text, marks and every other time are copied from it."""
import sys, os, json, re, copy, difflib, statistics
import numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path[:0] = [os.path.join(R, 'lib'), R]
import v5align as V
from detect_ic import load_tokens

FOLD = {'ਯ': 'ਜ', 'ਣ': 'ਨ', 'ੜ': 'ਰ'}
cons = lambda w: ''.join(FOLD.get(c, c) for c in w if 'ਕ' <= c <= 'ਹ')


def features(p):
    z = np.load(p); F = V.Features.__new__(V.Features)
    for k in z.files:
        if k != '_len': setattr(F, k, z[k] if z[k].ndim else z[k].item())
    return F


def line_objs(d):
    out = []
    for v in d.values():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            if 'words' in v[0]: out += v
            elif 'lines' in v[0]: out += [l for s in v for l in s['lines']]
    return out


def heard(lp):
    """The model's own reading, best letter per 40 ms: [word, time of its first letter]."""
    tk = load_tokens(); q = np.load(lp)['q'][0]; ids = q.argmin(1); blank = q.shape[1] - 1; out = []; p = blank
    for j, i in enumerate(ids):
        if i != p and i != blank:
            c = tk[i]
            if c.startswith('\u2581') or not out: out.append([c.lstrip('\u2581'), j * .04])
            else: out[-1][0] += c
        p = i
    return out


def timed(L):
    return [(i, k, w) for i, l in enumerate(L) for k, w in enumerate(l['words']) if '॥' not in w['word'] and w['end'] > w['start']]


def marks(W, H):
    """{index in W: time the model hears the word's first consonant}, from the longest common letter runs."""
    A = [(c, n, i) for n, (_, _, w) in enumerate(W) for i, c in enumerate(cons(w['word'] if w['word'] in 'ੴ' else w.get('sung') or w['word']))]
    B = [(c, t, i) for w, t in H for i, c in enumerate(cons(w))]
    st = {}
    for a, b, n in difflib.SequenceMatcher(None, [x[0] for x in A], [x[0] for x in B], autojunk=False).get_matching_blocks():
        for j in range(n if n > 1 else 0):
            if A[a + j][2] == 0 and B[b + j][2] == 0: st[A[a + j][1]] = B[b + j][1]
    return st


def offsets(L, H):
    W = timed(L); st = marks(W, H); m = statistics.median(st[n] - W[n][2]['start'] for n in st)
    return W, {n: W[n][2]['start'] - st[n] + m for n in st}


def short_open(w):
    """First letter with no vowel sign but a short one, then a stop letter or a doubled one: ਅਕਾਸ, ਚੱਕ੍ਰ, ਸਿਕੰਨ."""
    return bool(re.match('[ਅਇਉਕ-ਹ]਼?(੍[ਕ-ਹ])?[ਿੁੰਂ]?(ੱ|[ਕਖਗਘਚਛਜਝਟਠਡਢਤਥਦਧਪਫਬਭ])', w))


def brief_sound(F, s, ps, qmax):
    """Start of a sound of 0.03-0.14 s standing just before s: silence, sound, silence (qmax frames at most), s."""
    q = F.lvl < .5; k = j = int(round(s * 100)) + 2; lo = int(round(ps * 100)) + 15
    while k > j - 8 and not q[k - 1]: k -= 1
    if not q[k - 1]: return None
    e = k
    while e > lo and q[e - 1]: e -= 1
    b = e
    while b > lo and not q[b - 1]: b -= 1
    p = b
    while p > lo and q[p - 1]: p -= 1
    return b / 100 if 3 <= k - e <= qmax and 3 <= e - b <= 14 and b - p >= 3 else None


def main():
    live, held, feat, lp, out = sys.argv[1:6]
    d = json.load(open(live)); L = line_objs(d); O = copy.deepcopy(L); N = line_objs(json.load(open(held)))
    assert [len(l['words']) for l in L] == [len(l['words']) for l in N], 'texts differ'
    F, H = features(feat), heard(lp)
    W, D = offsets(O, H); DN = offsets(N, H)[1]; at = {(i, k): n for n, (i, k, _) in enumerate(W)}
    NW = {(i, k): n for n, (i, k, _) in enumerate(timed(N))}; r2 = lambda x: round(float(x), 2)
    short, log, left = set(), [], []
    for n in range(1, len(W)):
        (i, k, w), (pi, pk, p) = W[n], W[n - 1]
        if not short_open(w['word']): continue
        t = brief_sound(F, w['start'], w['start'] - .75 if pi != i and w['start'] - p['end'] > .4 else p['start'], 30 if 'ੱ' in w['word'] else 16)
        if t is None or (n in D and abs(D[n]) - abs(D[n] + t - w['start']) < .05): continue
        L[i]['words'][k]['start'] = r2(t); short.add((i, k)); q = L[pi]['words'][pk]
        if q['end'] > t - .02:
            j = int(round(t * 100)) - 1
            while F.lvl[j] < .5 and j > int(q['start'] * 100) + 10: j -= 1
            q['end'] = r2(min(j / 100 + .03, t))
    for i, (o, g, x) in enumerate(zip(O, N, L)):
        ks = [k for k in range(len(o['words'])) if (i, k) in at]
        for a, k in enumerate(ks):
            ow, gw, xw = o['words'][k], g['words'][k], x['words'][k]; mv = gw['start'] - ow['start']
            if abs(mv) <= .1 or (i, k) in short or gw['end'] <= gw['start']: continue
            n, gn = at[i, k], NW.get((i, k))
            if not (abs(D[n]) - abs(DN[gn]) >= .05 if n in D and gn in DN else abs(mv) > .15):
                left.append((i + 1, ow['word'], round(mv, 2))); continue
            xw['start'] = r2(gw['start'])
            if abs(gw['end'] - ow['end']) > .1: xw['end'] = r2(gw['end'])
            if a:
                p, gp = x['words'][ks[a - 1]], g['words'][ks[a - 1]]
                if p['end'] > xw['start'] or gp['end'] - p['end'] > .1:
                    p['end'] = r2(min(max(gp['end'], p['start'] + .08), xw['start']))
        for a in range(1, len(ks)):
            p, w = x['words'][ks[a - 1]], x['words'][ks[a]]
            if p['end'] > w['start']: p['end'] = w['start']
    for i, (o, x) in enumerate(zip(O, L)):
        # a marker with no time of its own stands at the end of the word before it; the line's span follows its words
        for k, w in enumerate(x['words']):
            if k and '॥' in w['word'] and w['end'] == w['start'] == o['words'][k - 1]['end']: w['start'] = w['end'] = x['words'][k - 1]['end']
        if o['words']:
            if o['start'] == o['words'][0]['start']: x['start'] = x['words'][0]['start']
            if o['end'] == o['words'][-1]['end']: x['end'] = x['words'][-1]['end']
    D2 = offsets(L, H)[1]; T = timed(L)
    for (i, k, w), (_, _, x) in zip(W, T):
        if x['start'] != w['start']:
            n = at[i, k]; log.append((i + 1, w['word'], w['start'], x['start'], None if n not in D else round(D[n], 2), None if n not in D2 else round(D2[n], 2)))
    json.dump(d, open(out, 'w'), ensure_ascii=False)
    far = lambda D, t: sum(abs(v) > t for v in D.values())
    print(f"{os.path.basename(live)}: {len(log)} starts moved on {len({x[0] for x in log})} lines; off by more than 0.3 s: {far(D, .3)} -> {far(D2, .3)}, 0.2 s: {far(D, .2)} -> {far(D2, .2)}, of {len(D)}; left as live: {left}")
    for x in log: print(*x)
    bad = [(a[0] + 1, a[2]['word'], b[2]['word']) for a, b in zip(T, T[1:]) if b[2]['start'] < a[2]['start'] or a[2]['end'] < a[2]['start'] + .05 or (a[0] == b[0] and a[2]['end'] > b[2]['start'] + .001)]
    worse = [(W[n][0] + 1, W[n][2]['word']) for n in D if n in D2 and abs(D2[n]) - abs(D[n]) >= .05]
    print('out of order or too short:', bad, '| further from the model:', worse)


if __name__ == '__main__':
    main()
