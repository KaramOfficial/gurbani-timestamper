"""A word's short first syllable left with the word before (Ang 1087 ਰਸੁ ਚਖਾ, 30 Dec).

Cause: the fast aligner (lib/fastalign.py, every v6 fast build since 20 Dec) takes the silence of a stop's
closure inside a word (ਚ|ਖਾ, ਕ|ਟੇ, ਪਿ|ਤਾ) for the space between two words, so the word's first syllable goes
to the word before, or to no word, and the word starts at its second letter. The Banis thread fixed the same
fault in the Dasam Banis with hold weights in the aligner (needs model output) plus bani_hold.py's short
first syllable step; this is that step made general and checked from the sound alone, so it runs on every
Ang and Bani without the model.

A start moves to the brief sound when all of these hold:
  - the word opens on one short syllable that ends on a stop (bani_hold.short_open);
  - just before its start: a short silence, a brief sound (0.03-0.14 s), and a silence before that, all
    after the word before began (bani_hold.brief_sound);
  - that brief sound is voiced for at least 0.03 s (a breath or a click is not a syllable);
  - the 0.08 s before the brief sound is not voiced for 0.07 s or more (else the sound is still the word
    before, sung on);
  - when the word before ends in ੁ or ਿ (never silent): the brief sound is not heard mostly as that vowel
    (u/o, i/e) by the sound classifier, since it may be that vowel sung after its consonant's closure
    (ਏਕੁ, ਹਰਿ ਰੰਗਿ). Without the classifier these words are left alone;
  - not when the word opens on a vowel letter and the word before ends on a stop: the brief sound is that
    stop's release after its closure (Rehraas ਸੰਤਾਪ ਉਤਰੇ sounded "pa-utre"; Karam, 30 Dec).
The word before then ends where its sound last fell (plus 0.03 s), if it reached past the new start.
His pinned cuts (apply.owner_cuts) are never moved: apply.py runs this before it applies them.
usage: firstsyl.py IN.json FEAT.npz OUT.json [AUDIO.mp3]   (one Ang or Bani file; prints the moves)
env GTS_CLF: the sound classifier (default /home/claude/gts_work/audit_clf.pkl)"""
import sys, os, json, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '../..'))
sys.path[:0] = [f'{R}/v5/full', f'{R}/lib', R]
_s = importlib.util.spec_from_file_location('bani_hold', f'{R}/v5/full/bani_hold.py')
bh = importlib.util.module_from_spec(_s); _s.loader.exec_module(bh)


FINAL = {'ੁ': 'uo', 'ਿ': 'ie'}
VOWELS = set('ਅਆਇਈਉਊਏਐਓਔ')
STOPS = set('ਕਖਗਘਚਛਜਝਟਠਡਢਤਥਦਧਪਫਬਭ')


def moves(L, F, heard=None):
    """[(n, t)] over bh.timed(L): word n should start at t. heard(lo, hi) -> classes of the voiced frames
    (classifier letters a A i e u o ...), or None when there is no classifier."""
    W = bh.timed(L); out = []
    for n in range(1, len(W)):
        (i, k, w), (pi, pk, p) = W[n], W[n - 1]
        if not bh.short_open(w['word'].lstrip()):
            continue
        ps = w['start'] - .75 if pi != i and w['start'] - p['end'] > .4 else p['start']
        t = bh.brief_sound(F, w['start'], ps, 30 if 'ੱ' in w['word'] else 16)
        if t is None:
            continue
        lo, hi = int(round(t * 100)), int(round(w['start'] * 100))
        if F.voiced[lo:hi].sum() < 3 or F.voiced[max(lo - 8, 0):lo].sum() >= 7:
            continue
        if w['word'].lstrip()[:1] in VOWELS and p['word'].rstrip(';,. ')[-1:] in STOPS:
            continue
        v = FINAL.get(p['word'].rstrip(';,. ')[-1:])
        if v:
            h = heard(lo, hi) if heard else None
            if not h or sum(c in v for c in h) * 2 >= len(h):
                continue
        out.append((n, t))
    return W, out


def apply(L, F, pinned=lambda w, edge: False, log=None, tag=None, heard=None):
    """Move the starts in place; returns the number moved. pinned(word_dict, 's'|'e') keeps his cuts."""
    W, M = moves(L, F, heard); r2 = lambda x: round(float(x), 2); done = 0; ended = {}
    for n, t in M:
        (i, k, w), (pi, pk, p) = W[n], W[n - 1]
        if pinned(w, 's') or (p['end'] > t - .02 and pinned(p, 'e')):
            if log is not None: log.append(dict(at=tag, l=i + 1, word=w['word'], skipped='his cut'))
            continue
        old = w['start']; w['start'] = r2(t); done += 1
        if L[i].get('start') is not None and L[i]['start'] > w['start']:
            L[i]['start'] = w['start']
        if p['end'] > t - .02:
            j = int(round(t * 100)) - 1
            while F.lvl[j] < .5 and j > int(p['start'] * 100) + 10:
                j -= 1
            ended[(pi, pk)] = p['end']; p['end'] = r2(min(j / 100 + .03, t))
        if log is not None:
            log.append(dict(at=tag, l=i + 1, prev=p['word'], word=w['word'], old=old, new=w['start'], prev_end=p['end']))
    for (pi, pk), oe in ended.items():   # untimed markers after that word, and its line's end, follow its new end
        l = L[pi]; ne = l['words'][pk]['end']
        for x in l['words'][pk + 1:]:
            if x['start'] == x['end'] == oe: x['start'] = x['end'] = ne
            elif x['end'] > x['start']: break
        if l.get('end') == oe: l['end'] = ne
    return done


def classifier(audio, F):
    """heard(lo, hi) from the sound classifier on this recording, or None if either is missing."""
    clf = os.environ.get('GTS_CLF', '/home/claude/gts_work/audit_clf.pkl')
    if not (audio and os.path.exists(audio) and os.path.exists(clf)):
        return None
    import pickle, numpy as np
    sys.path.insert(0, f'{R}/v5/audit'); from common import frames, mel, CLASSES
    M = pickle.load(open(clf, 'rb')); c = M['clf']; IDX = list(c.classes_); P = []
    SH = {'gap': '_', 'a': 'a', 'aa': 'A', 'i': 'i', 'e': 'e', 'u': 'u', 'o': 'o', 'T': 't', 'D': 'd', 's': 's', 'h': 'h', 'n': 'n', 'r': 'r', 'l': 'l', 'v': 'v', 'y': 'y'}

    def heard(lo, hi):
        if not P:
            P.append(c.predict_proba((frames(mel(audio), F) - M['mu']) / M['sd']))
        return [SH[CLASSES[IDX[int(np.argmax(P[0][j]))]]] for j in range(lo, hi) if F.voiced[j]]
    return heard


def main():
    inp, feat, out = sys.argv[1:4]; audio = sys.argv[4] if len(sys.argv) > 4 else None
    d = json.load(open(inp)); L = bh.line_objs(d); log = []; F = bh.features(feat)
    n = apply(L, F, log=log, tag=os.path.basename(inp), heard=classifier(audio, F))
    json.dump(d, open(out, 'w'), ensure_ascii=False)
    print(f'{os.path.basename(inp)}: {n} starts moved')
    for x in log: print(x)


if __name__ == '__main__':
    main()
