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
CLF = os.environ.get('GTS_BANI_CLF', '/home/claude/gts_work/baudit/bani_clf.pkl')


def kind_move(r):
    """'early' / 'late' / 'r' / None for one flagged row."""
    if r.get('kind') or 'gain' not in r or r['gain'] < 1 or abs(r['best'] - r['cut']) < .08 or r['snd'] < 3:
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
                if P is None:
                    from common import frames, mel, CLASSES, cfg
                    cfg.FEAT = os.environ.get('GTS_FEAT', cfg.FEAT)
                    M = pickle.load(open(CLF, 'rb')); c = M['clf']; idx = list(c.classes_)
                    F = cfg.feat(b); P = c.predict_proba((frames(mel(f"{os.environ['GTS_AUDIO']}/ang{b}.mp3"), F) - M['mu']) / M['sd'])
                    ri = idx.index(CLASSES.index('r'))
                new = r_onset(P, ri, r['best'], r['cut'])
                if new is None or r['cut'] - new < .05 or r['cut'] - new > .2:
                    continue
            x, p = W[k], W[k - 1]; old = x['start']; x['start'] = round(new, 2)
            if abs(p['end'] - old) < .02 or p['end'] > x['start']:
                p['end'] = x['start']
            log.append(dict(bani=b, l=r['l'], prev=p['word'], word=x['word'], kind=m, old=old, new=x['start']))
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
