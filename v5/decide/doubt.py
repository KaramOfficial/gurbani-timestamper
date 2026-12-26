"""Confidence for every cut of a dataset: word starts, line starts and line ends.
Evidence: the frame sound model of this voice (v5/audit, trained on the live timings' word middles).
For each cut it finds the place within +-0.4 s where the sound before fits the end of the word before
(or a gap) and the sound after fits the start of the word (or a gap, for a line end) best.
  clear     the model's best place is the cut (within 80 ms), or it hears no difference
  doubtful  the model hears a clear difference (gain >= G per frame, >= S frames of sound change hands)
  unsure    between the two: kept as it is
On the owner's approved cuts the model's own place was right in 11 and wrong in 22 of the 33 places
where it disagreed (26 Dec), so a doubtful cut is never moved by the model: it goes to a reading of
the strip, and that decision is stored (v5/decide/decisions.json).
usage: doubt.py MODEL.pkl DATA_DIR PATTERN OUT_DIR ANG...   env DOUBT_G (3), DOUBT_S (6)"""
import sys, os, json, pickle, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '../..'))
sys.path[:0] = [f'{R}/v5/audit']
from common import *
from rules.reading import annotate, silent
G = float(os.environ.get('DOUBT_G', 3)); S = int(os.environ.get('DOUBT_S', 6)); Wn = 8


def probs(M, a):
    clf, mu, sd = M['clf'], M['mu'], M['sd']; IDX = list(clf.classes_)
    F = cfg.feat(a); V = (frames(mel(f'{AUDIO}/ang{a}.mp3'), F) - mu) / sd
    p = np.full((len(V), len(CLASSES)), 1e-4, np.float32); p[:, IDX] = np.maximum(clf.predict_proba(V), 1e-4)
    return F, np.log(p)


def best_cut(LP, before, after, c, lo, hi):
    """best place in [lo, hi] for a cut with class lane `before` on its left and `after` on its right"""
    n = len(LP)
    if hi - lo < 4 or c < lo or c > hi or lo - Wn < 0 or hi + Wn >= n:
        return None
    cb = np.r_[0, np.cumsum(before)]; ca = np.r_[0, np.cumsum(after)]
    sc = lambda x: (cb[x] - cb[x - Wn]) + (ca[x + Wn] - ca[x])
    cand = range(lo, hi + 1); s = np.array([sc(x) for x in cand]); b = lo + int(np.argmax(s))
    return b, float((s.max() - sc(c)) / (2 * Wn))


def level(gain, move, snd):
    if move < 8 or gain < 1 or snd < 3:
        return 'clear'
    return 'doubtful' if gain >= G and snd >= S else 'unsure'


def ang_rows(a, D, F, LP):
    G_ = LP[:, CI['gap']]; out = []
    annotate(D, 'sggs', stem=f'ang{a}')
    LW = [(li + 1, [w for w in L['words'] if not silent(w) and w.get('start') is not None]) for li, L in enumerate(D['lines'])]
    LW = [(l, W) for l, W in LW if W]
    fr = lambda t: int(round(t * 100))
    def add(kind, l, k, A, B, c, bc, before, after):
        if bc is None:
            return
        b, gain = bc; x0, x1 = sorted((b, c))
        snd = int(sum(1 for j in range(x0, x1) if G_[j] < np.log(.5)))
        out.append(dict(a=a, l=l, k=k, kind=kind, A=A, B=B, cut=c / 100, best=b / 100, gain=round(gain, 2), snd=snd,
                        level=level(gain, abs(b - c), snd)))
    for i, (l, W) in enumerate(LW):
        pe = fr(LW[i - 1][1][-1]['end']) if i else 0
        ns = fr(LW[i + 1][1][0]['start']) if i + 1 < len(LW) else len(LP) - Wn - 1
        # line start: a gap (or the previous line's tail) before, the first word's first sound after
        B = W[0]; sB = first_sound(B['word']); c = fr(B['start'])
        if sB:
            add('line-start', l, 0, None, B['word'], c, best_cut(LP, G_, LP[:, CI[sB]], c, max(pe + 2, c - 40), min(fr(B['end']) - Wn, c + 40)), None, None)
        for k in range(1, len(W)):
            A, B = W[k - 1], W[k]; eA, sB = last_sound(A['word']), first_sound(B['word'])
            if not eA or not sB:
                continue
            c = fr(B['start'])
            add('start', l, k, A['word'], B['word'], c,
                best_cut(LP, np.maximum(LP[:, CI[eA]], G_), LP[:, CI[sB]], c, max(fr(A['start']) + 10, c - 40), min(fr(B['end']) - Wn, c + 40)), None, None)
        # line end: the last word's last sound before, a gap after
        A = W[-1]; eA = last_sound(A['word']); c = fr(A['end'])
        if eA:
            add('line-end', l, len(W) - 1, A['word'], None, c, best_cut(LP, LP[:, CI[eA]], G_, c, max(fr(A['start']) + 10, c - 40), min(ns - 2, c + 40)), None, None)
    return out


if __name__ == '__main__':
    M = pickle.load(open(sys.argv[1], 'rb')); DATA, PAT, OUT = sys.argv[2:5]; os.makedirs(OUT, exist_ok=True)
    for a in map(int, sys.argv[5:]):
        if os.path.exists(f'{OUT}/ang{a}.json') and not os.environ.get('FORCE'):
            continue  # done earlier: a stopped run resumes where it left off
        D = json.load(open(f'{DATA}/{PAT.format(a=a)}')); F, LP = probs(M, a)
        rows = ang_rows(a, D, F, LP)
        json.dump(rows, open(f'{OUT}/ang{a}.json', 'w'), ensure_ascii=False)
        c = {}
        for r in rows:
            c[(r['kind'], r['level'])] = c.get((r['kind'], r['level']), 0) + 1
        print(a, len(rows), {f'{k[0]}/{k[1]}': v for k, v in sorted(c.items()) if k[1] != 'clear'}, flush=True)
