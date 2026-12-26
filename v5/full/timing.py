"""Stage 2 (no GPU): the whole v5 pipeline for full Angs, from the saved
letter log-probs (gpu_pass.py). Rerun whenever rules change.
Writes OUT/ang<N>.v5.json (aligned text) and OUT/ang<N>.v5.rep.json (confidence,
Listen marks, repeats), plus OUT/progress.json.
usage: timing.py LP_DIR V4_DIR AUDIO_DIR OUT ang ...   (env FORCE=1 redoes saved Angs)
"""
import sys, os, json, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(REPO, 'lib')); sys.path.insert(0, REPO)
import v5align as V
from rules import get_rules
from gpu_pass import QS, FR

LP = {}


def load_lp(lpdir, a):
    if a not in LP:
        LP.clear()  # keep at most one Ang's arrays plus the one being loaded
        LP[a] = -np.load(os.path.join(lpdir, f'ang{a}.lp.npz' if isinstance(a, int) else f'{a}.lp.npz'))['q'].astype(np.float64) / QS
    return LP[a]


class Saved:
    """Stands in for the ONNX session: V._posteriors slices the saved arrays."""
    def __init__(self, lpdir): self.lpdir = lpdir; self.ang = None


def make_posteriors(S):
    def _post(sess, wav, t0, t1):
        key = wav_ang[id(wav)]
        off = 0.0
        if isinstance(key, tuple):  # a piece of a longer recording: (name, offset in s, multiple of 0.04)
            key, off = key
        lp = load_lp(S.lpdir, key)
        k = int(round((t0 + off) / 0.01)); p = k % 4; j0 = (k - p) // 4
        j1 = j0 + int(round((t1 - t0) / FR))
        x = lp[p, max(0, j0):min(lp.shape[1], j1)]
        return x, FR
    return _post


wav_ang = {}


def features(adir, a):
    """(wav, Features) for Ang a. The lanes depend only on the audio, so they are saved once
    to FEAT_DIR/ang<a>.feat.npz; a later run (new rules) loads them and skips the mp3 decode:
    wav is then a zero-memory stand-in of the right length (only its length and id are used)."""
    fd = os.environ.get('FEAT_DIR')
    fp = fd and os.path.join(fd, f'ang{a}.feat.npz')
    z = np.load(fp) if fp and os.path.exists(fp) else None
    if z is not None and 'trim_db' not in z.files:
        z = None  # saved before the word-end trim's level lane: decode once more and save it
    if z is not None:
        wav = np.broadcast_to(np.float32(0), (int(z['_len']),))
        F = V.Features.__new__(V.Features)
        for k in z.files:
            if k != '_len':
                setattr(F, k, z[k] if z[k].ndim else z[k].item())
        F.wav = wav
        return wav, F
    wav = V.load_audio(f'{adir}/ang{a}.mp3')
    F = V.Features(wav)
    if fp:
        os.makedirs(fd, exist_ok=True)
        lanes = {k: v for k, v in vars(F).items() if k != 'wav'}
        tmp = fp + f'.{os.getpid()}.npz'
        np.savez_compressed(tmp, _len=len(wav), **lanes); os.replace(tmp, fp)
    return wav, F


W = json.loads(os.environ.get('GTS_W', '{}'))  # rule weights over the branch defaults, e.g. {"fast": 1}


EMPTY = []  # line windows the fast pass got with no frames (reversed or past the audio's end)


def _guard_fast():
    """fast_line on an empty window (a1 <= a0, or no model frames) has no path: return None,
    as fast_line itself does when no path fits, so the line goes to the v5 search."""
    import fastalign
    if getattr(fastalign.fast_line, 'guarded', False):
        return
    orig = fastalign.fast_line
    def fl(F, sess, sung, a0, a1, pace, w):
        if a1 - a0 < 2 or V.posteriors(sess, F.wav, a0 * V.HOP, a1 * V.HOP)[0].shape[0] == 0:
            EMPTY.append([round(a0 * V.HOP, 2), round(a1 * V.HOP, 2)])
            return None
        return orig(F, sess, sung, a0, a1, pace, w)
    fl.guarded = True
    fastalign.fast_line = fl


def align_safe(d, wav, S, rules, **kw):
    _guard_fast(); EMPTY.clear()
    o, rep = _align_safe(d, wav, S, rules, **kw)
    if EMPTY:
        rep['fast_empty_windows'] = list(EMPTY)
    return o, rep


def _align_safe(d, wav, S, rules, **kw):
    """align_job with W. If a line's break search ends its window before it starts
    (anchors_mask: negative dimensions), retry once with that window clamped to
    one frame, and record it in the report as clamped."""
    try:
        return V.align_job(d, wav, S, rules, w=W, **kw)
    except ValueError as e:
        if 'negative dimensions' not in str(e) or not os.environ.get('GTS_CLAMP'):
            raise
    # retry: a reversed line window (its end before its start) is widened to 0.5 s per word,
    # within the audio, and anchors_mask gets at least one frame
    orig, oinit = V.anchors_mask, V.Line.__init__
    V.anchors_mask = lambda F, a, b, run_s: orig(F, a, max(b, a + 1), run_s)
    def init(self, F, sess, words, sung, a0, a1, *r):
        if a1 - a0 < 2:
            a1 = max(a1, min(F.i(len(F.wav) / V.SR), a0 + int(0.5 / V.HOP) * max(1, len(words))))
            a0 = min(a0, a1 - 2)
        oinit(self, F, sess, words, sung, a0, a1, *r)
    V.Line.__init__ = init
    try:
        o, rep = V.align_job(d, wav, S, rules, w=W, **kw)
    finally:
        V.anchors_mask, V.Line.__init__ = orig, oinit
    rep['clamped'] = True
    return o, rep


def main():
    lpdir, v4d, adir, out = sys.argv[1:5]
    angs = [int(x) for x in sys.argv[5:]]
    os.makedirs(out, exist_ok=True)
    pf = os.path.join(out, 'progress.json')
    prog = json.load(open(pf)) if os.path.exists(pf) and not os.environ.get('FORCE') else {'done': [], 'secs': {}}
    S = Saved(lpdir)
    V._posteriors = make_posteriors(S)
    rules = get_rules('sggs')
    todo = [a for a in angs if a not in prog['done']]
    t_all = time.time()
    for i, a in enumerate(todo, 1):
        t = time.time()
        d = json.load(open(f'{v4d}/ang{a}.v4.json'))
        wav, F = features(adir, a); wav_ang[id(wav)] = a
        pins = V.load_pins(os.path.join(REPO, 'overrides', f'ang{a}.json'), d)
        prev = [json.load(open(f'{v4d}/ang{b}.v4.json')) for b in range(a - 1, max(0, a - 15), -1)
                if os.path.exists(f'{v4d}/ang{b}.v4.json')]
        refr = V.find_refrains(d, prev)
        d, reps = V.plan_repeats(d, rules)
        refr.update(reps)
        o, rep = align_safe(d, wav, S, rules, pins=pins, F=F, refrains=refr, stem=f'ang{a}')
        mis = V.misplaced_first_line(d, rules)
        if mis is not None and a > 1 and os.path.exists(f'{adir}/ang{a-1}.mp3') \
                and os.path.exists(os.path.join(lpdir, f'ang{a-1}.lp.npz')):
            pd = json.load(open(f'{v4d}/ang{a-1}.v4.json'))
            pw, pF = features(adir, a - 1); wav_ang[id(pw)] = a - 1
            r = V.align_in_previous(d, mis, pd, pw, S, rules, w=W, F=pF)
            if r is not None:
                r['audio'] = f'ang{a-1}'; rep['lines'][mis] = r
        json.dump(o, open(f'{out}/ang{a}.v5.json', 'w'), ensure_ascii=False)
        json.dump(rep, open(f'{out}/ang{a}.v5.rep.json', 'w'), ensure_ascii=False)
        dt = time.time() - t
        prog['done'].append(a); prog['secs'][str(a)] = round(dt, 1)
        try:  # several workers share this file: own temp name, and never fail an Ang over it
            tmp = f'{pf}.{os.getpid()}.tmp'; json.dump(prog, open(tmp, 'w')); os.replace(tmp, pf)
        except OSError as e:
            print('progress.json not updated:', e, flush=True)
        el = time.time() - t_all
        print(f"Ang {a:>5} | {dt:5.1f} s | {len(prog['done'])} timed in all | this run {i}/{len(todo)},"
              f" avg {el/i:4.1f} s/Ang, left ~{el/i*(len(todo)-i)/60:.0f} min", flush=True)


if __name__ == '__main__':
    main()
