"""The Banis' word starts moved by kind, from the sound check trained on the Bani recordings (v5/audit/train.py,
score.py on the live Bani files; Karam's marks on the Bani sound-pair page, 30 Dec).

A flagged start (classifier gain >= 1, move >= 0.08 s, sound on >= 3 frames, as on the Angs) moves when its kind
was approved on the page:
  earlier  a word opening on a vowel, a stop (ਫ too), ਸ or ਨ, whatever the join; a ਹ word after a pause or a breath
  later    a ਹ word sung straight on from the word before (ਕਰਨ ਹੈਂ heard "kar nahain")
  ਰ        sung straight on from the word before: the start is where the classifier first hears r (p >= 0.5),
           not its best cut, which took a bit of the vowel before ("arahai", Rehraas ਦੇਦਾ ਰਹੈ)
A ਹ or ਸ start moves earlier only over a stretch that is mostly unvoiced (both are breath or hiss; a voiced
stretch before the cut is the word before, Jaap ਅਨਾਸ ਹੈਂ), and a ਰ start at most 0.2 s (longer stretches the
classifier calls r were l or a vowel when read, Jaap ਰਾਜ ਰਾਜੇ).
Left as they are ("both sound ok" or worse on the page): a ਹ word with no pause, every later move but the ਹ one,
a ਰ ਲ ਵ word after a pause or breath ("araate", Sukhmani ਦਿਨੁ ਰਾਤਿ).
A start that the Dec 28 hold fix set by the model's mark (v5/testset/bani_hold_starts.json) is not moved again.
r10 (his marks on the r9 words page, 31 Dec):
  - the further a start moves, the surer the check must be: a move of more than 0.22 s needs gain >= 1.5 (the four
    least sure moves he heard as worse all went 0.24 to 0.40 s on gain under 1.15; every move he kept was 0.20 s or less)
  - a ਰ sung straight on: the word before ends where r is first heard, but the ਰ word keeps the model's later start;
    the stretch between goes with neither word ("r when being run into benefits from a little late start")
  - a ਹ sung straight on after a word ending in a stop starts where h is heard steadily (3 frames at p >= 0.5), when
    that is 0.08 to 0.3 s after the cut; the brief h before it is the stop's release ("saa jahain", Jaap ਸਾਜ ਹੈਂ)
  - a line's last word that runs past the next line's start is re-split inside the time before it, at the longest
    silence, when both words then hold sound (Asa di Vaar ਸੋ ਪਾਏ had ਪਾਏ on the next line's ਆਸ)
The word before ends at the new start where the two touched or would overlap. His finals on the page
(v5/testset/bani_ticks.json) are set last.
usage: bani_pairs.py LIVE_DIR SCORE_DIR OUT_DIR BANI...   (LIVE_DIR: <bani>.v6fast.json; SCORE_DIR: ang<bani>.json)"""
import sys, os, json, pickle, collections
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '../..'))
sys.path[:0] = [f'{R}/v5/audit', f'{R}/v5/full', f'{R}/v5/sounds', f'{R}/lib', R]
import importlib.util
_s = importlib.util.spec_from_file_location('bani_hold', f'{R}/v5/full/bani_hold.py')
bh = importlib.util.module_from_spec(_s); _s.loader.exec_module(bh)
VOW = {'a', 'aa', 'i', 'e', 'u', 'o'}
BIG, SURE = .22, 1.5
CLF = os.environ.get('GTS_BANI_CLF', '/home/claude/gts_work/baudit/bani_clf.pkl')


def kind_move(r):
    """'early' / 'late' / 'r' / None for one flagged row."""
    if r.get('kind') or 'gain' not in r or r['gain'] < 1 or abs(r['best'] - r['cut']) < .08 or r['snd'] < 3:
        return None
    if abs(r['best'] - r['cut']) > BIG and r['gain'] < SURE:
        return None
    s, j, early = r['sB'], r['join'], r['best'] < r['cut']
    if early:
        if s in VOW or s in ('T', 'D', 's', 'n'):
            return 'early'
        if s == 'h':
            return 'early' if j in ('silence', 'breath', 'dip') else None
        if s == 'r' and j == 'unbroken':
            return 'r'
        return None
    return 'late' if s == 'h' and j == 'unbroken' else None


def r_onset(P, ri, best, cut):
    a, b = int(round(best * 100)), int(round(cut * 100))
    for j in range(a, b):
        if P[j][ri] >= .5:
            return j / 100
    return None


_C = {}


def probs(b):
    """Frame probabilities of the Bani sound check for one recording, kept on disk next to the features."""
    from common import frames, mel, CLASSES, cfg
    cfg.FEAT = os.environ.get('GTS_FEAT', cfg.FEAT)
    M = pickle.load(open(CLF, 'rb')); c = M['clf']
    _C['idx'] = [CLASSES[i] for i in c.classes_]
    f = f"{cfg.FEAT}/ang{b}.probs.npy"
    if os.path.exists(f):
        import numpy as np
        return np.load(f)
    P = c.predict_proba((frames(mel(f"{os.environ['GTS_AUDIO']}/ang{b}.mp3"), cfg.feat(b)) - M['mu']) / M['sd'])
    import numpy as np
    np.save(f, P)
    return P


def col(name):
    return _C['idx'].index(name)


def main():
    LIVE, SC, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
    ticks = json.load(open(f'{R}/v5/testset/bani_ticks.json'))
    held = {(b, l, w, round(s, 2)) for b, l, w, s in json.load(open(f'{R}/v5/testset/bani_hold_starts.json'))}
    log = []
    for b in sys.argv[4:]:
        d = json.load(open(f'{LIVE}/{b}.v6fast.json')); L = bh.line_objs(d)
        rows = json.load(open(f'{SC}/ang{b}.json')); P = None; Fv = None
        for r in rows:
            m = kind_move(r)
            if not m:
                continue
            W = [w for w in L[r['l'] - 1]['words'] if '॥' not in w['word']]
            k = r['k']
            if k >= len(W) or W[k]['word'] != r['B'] or abs(W[k]['start'] - r['cut']) > .005:
                continue
            if (b, r['l'], W[k]['word'], round(W[k]['start'], 2)) in held:
                continue
            new = r['best']
            if m == 'early' and r['sB'] in ('h', 's'):
                if Fv is None:
                    Fv = bh.features(f"{os.environ['GTS_FEAT']}/ang{b}.feat.npz")
                a0, a1 = int(round(new * 100)), int(round(r['cut'] * 100))
                if Fv.voiced[a0:a1].mean() >= .4:
                    continue
            if m == 'r':
                P = P if P is not None else probs(b)
                new = r_onset(P, col('r'), r['best'], r['cut'])
                if new is None or r['cut'] - new < .05 or r['cut'] - new > .2:
                    continue
                x, p = W[k], W[k - 1]          # the word before ends at the r; the ਰ word keeps its start
                if p['end'] > new:
                    log.append(dict(bani=b, l=r['l'], prev=p['word'], word=x['word'], kind='r', old=p['end'], new=round(new, 2), what='end'))
                    p['end'] = round(new, 2)
                continue
            x, p = W[k], W[k - 1]; old = x['start']; x['start'] = round(new, 2)
            if abs(p['end'] - old) < .02 or p['end'] > x['start']:
                p['end'] = x['start']
            log.append(dict(bani=b, l=r['l'], prev=p['word'], word=x['word'], kind=m, old=old, new=x['start']))
        for r in rows:                       # ਹ after a stop, sung straight on: start at the steady h
            if 'cut' not in r or r.get('sB') != 'h' or r.get('eA') not in ('T', 'D') or r.get('join') != 'unbroken':
                continue
            W = [w for w in L[r['l'] - 1]['words'] if '॥' not in w['word']]; k = r['k']
            if k >= len(W) or W[k]['word'] != r['B'] or abs(W[k]['start'] - r['cut']) > .005:
                continue
            P = P if P is not None else probs(b); hi = col('h'); a = int(round(r['cut'] * 100)) - 5; on = None
            for j in range(a, a + 45):
                if all(P[j + t][hi] >= .5 for t in range(3)):
                    on = j / 100; break
            if on is None or not .08 <= on - r['cut'] <= .3 or on >= W[k]['end'] - .1:
                continue
            x, p = W[k], W[k - 1]; old = x['start']; x['start'] = on
            if abs(p['end'] - old) < .02:
                p['end'] = on
            log.append(dict(bani=b, l=r['l'], prev=p['word'], word=x['word'], kind='h-stop', old=old, new=on))
        for i in range(len(L) - 1):          # a line's end running into the next line: re-split before it
            A = [w for w in L[i]['words'] if w['end'] > w['start'] and '॥' not in w['word']]
            N = [w for w in L[i + 1]['words'] if w['end'] > w['start']]
            if len(A) < 2 or not N or A[-1]['end'] <= N[0]['start'] + .02:
                continue
            P = P if P is not None else probs(b); g = col('gap')
            a0, a1 = int(round(A[-2]['start'] * 100)), int(round(N[0]['start'] * 100))
            sil = [P[j][g] >= .5 for j in range(a0, a1)]
            runs, j = [], 0                  # silences of 0.1 s or more inside the span
            while j < len(sil):
                e = j
                while e < len(sil) and sil[e] == sil[j]:
                    e += 1
                if sil[j] and e - j >= 10:
                    runs.append((j, e))
                j = e
            pick = None
            for g0, g1 in sorted(runs, key=lambda r: r[0] - r[1]):
                nxt = min([r[0] for r in runs if r[0] >= g1] + [len(sil)])
                if sum(not v for v in sil[:g0]) >= 15 and sum(not v for v in sil[g1:nxt]) >= 15:
                    pick = (g0, g1, nxt); break
            if not pick:
                continue
            best = pick[:2]
            last = max(j for j in range(pick[1], pick[2]) if not sil[j])
            w1, w2 = A[-2], A[-1]
            log.append(dict(bani=b, l=i + 1, prev=w1['word'], word=w2['word'], kind='line-end',
                            old=[w1['end'], w2['start'], w2['end']], new=[(a0 + best[0]) / 100, (a0 + best[1]) / 100, (a0 + last + 1) / 100]))
            w1['end'], w2['start'], w2['end'] = (a0 + best[0]) / 100, (a0 + best[1]) / 100, (a0 + last + 1) / 100
            for x in L[i]['words']:
                if '॥' in x['word']:
                    x['start'] = x['end'] = w2['end']
        for t in ticks.get(b, []):           # his finals on the page: every cut of that line as he heard it
            W = [w for w in L[t['line'] - 1]['words'] if '॥' not in w['word']]
            if [w['word'] for w in W] != [w[0] for w in t['words']]:
                log.append(dict(bani=b, l=t['line'], skipped='text differs')); continue
            for w, (_, s, e) in zip(W, t['words']):
                w['start'], w['end'] = s, e
        for l in L:                          # untimed markers follow the word before; the line span its words
            for k, x in enumerate(l['words']):
                if k and '॥' in x['word'] and x['end'] == x['start']:
                    x['start'] = x['end'] = l['words'][k - 1]['end']
            st = [x for x in l['words'] if x['end'] > x['start']]
            if st and l.get('start') is not None:
                l['start'] = min(l['start'], st[0]['start'])
        json.dump(d, open(f'{OUT}/{b}.v6fast.json', 'w'), ensure_ascii=False)
    json.dump(log, open(f'{OUT}/pairs.log.json', 'w'), ensure_ascii=False, indent=0)
    print(collections.Counter((x['bani'], x.get('kind', 'skip')) for x in log))


if __name__ == '__main__':
    main()
