"""test.py NAME: one saved model output file (Ang number or Bani stem): is each smaller exact copy byte-for-byte the same,
how big is it, and which word times change when parts are really dropped. Reads only; writes one text file.
env: W (work folder with lp/, audio_features_cache/), GC (gurbani-checker), OUT (folder for the result text)."""
import sys, os, json, copy, time, lzma, shutil, tempfile
import numpy as np
W, GC, OUT = os.environ['W'], os.environ['GC'], os.environ['OUT']; name = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..')
tmp = tempfile.mkdtemp(); os.environ.update(GTS_W='{"fast": 1}', GTS_CLAMP='1', FEAT_DIR=tmp)
sys.path[:0] = [HERE, R + '/v5/full', R + '/lib', R, R + '/v5/sounds']
from fmt import enc_a, dec_a, enc_b, dec_b
ang = int(name) if name.isdigit() else None
f = f'{W}/lp/ang{ang}.lp.npz' if ang else f'{W}/lp/{name}.lp.npz'
os.makedirs(OUT, exist_ok=True); L = []
def say(*x): L.append(' '.join(str(v) for v in x)); print(L[-1], flush=True)
t = time.time(); q = np.load(f)['q']; t = time.time() - t; today = os.path.getsize(f); P, M, V_ = q.shape
say(f'== {name}: {M*.04/60:.1f} min, today {today/1e6:.2f} MB, read {t:.2f} s')
got = {}
for nm, e, d in (('A', enc_a, dec_a), ('B', enc_b, dec_b)):
    t0 = time.time(); b = e(q); t1 = time.time(); x = d(b); t2 = time.time(); got[nm] = x
    say(f'{nm} exact={np.array_equal(x, q) and x.dtype == q.dtype} {len(b)/1e6:.2f} MB ratio {len(b)/today:.4f} write {t1-t0:.1f} s read {t2-t1:.2f} s')
bl = np.exp(q[0, :, -1] / -12.); nb = np.exp(q[0, :, :-1].min(1) / -12.)
say('frames: blank>.9 %.3f, a letter>.5 %.3f, a letter .1-.5 %.3f; scores: over 1%% %.4f, over .01%% %.4f, at floor %.3f' % (
    (bl > .9).mean(), (nb > .5).mean(), ((nb > .1) & (nb <= .5)).mean(), (q[:, :, :-1] < 56).mean(), (q[:, :, :-1] < 111).mean(), (q == 255).mean()))
if ang:
    import timing as T, v5align as V
    from rules import get_rules
    fc = f'{W}/audio_features_cache/ang{ang}.feat.npz'
    if os.path.exists(fc): shutil.copy(fc, tmp)
    T.features(f'{W}/audio', ang); wav, F = T.features(f'{W}/audio', ang); T.wav_ang[id(wav)] = ang
    rules = get_rules('sggs'); V._posteriors = T.make_posteriors(T.Saved('')); v4 = lambda b: json.load(open(f'{GC}/data/backup/v4-files/ang{b}.v4.json'))
    d0 = v4(ang); prev = [v4(b) for b in range(ang - 1, max(0, ang - 15), -1)]
    def run(x):
        T.LP.clear(); T.LP[ang] = -x.astype(np.float64) / 12
        d = copy.deepcopy(d0); refr = V.find_refrains(d, prev); d, reps = V.plan_repeats(d, rules); refr.update(reps)
        return T.align_safe(d, wav, None, rules, pins=V.load_pins(f'{R}/overrides/ang{ang}.json', d), F=F, refrains=refr)
    def words(o): return [(w['start'], w['end']) for l in o['lines'] for w in l['words']]
    def heard(x):  # the round 4 check (own.py): the letter heard in every 10 ms frame
        t = x.transpose(1, 0, 2).reshape(-1, V_); i = t[:, :-1].argmin(1); b = t[np.arange(len(t)), i]
        return np.where((b < t[:, -1]) & (b < -12 * np.log(.3)), i, -1)
    o0, r0 = run(q); W0 = np.array(words(o0)); H0 = heard(q); J = json.dumps
    say(f'words {len(W0)}, lines timed by the older search {sum((l or {}).get("path", "fast") != "fast" for l in r0["lines"])}')
    def rep(nm, x, size):
        o, r = run(x); m = np.abs(np.array(words(o)) - W0).max(1)
        say(f'{nm}: {size/today:.4f} | words changed {(m > 1e-9).sum()}, over 50 ms {(m > .05).sum()}, over 200 ms {(m > .2).sum()}, most {m.max():.2f} s'
            f' | whole result same {J(o) == J(o0) and J(r) == J(r0)} | letter check frames changed {(heard(x) != H0).sum()}')
    for nm in 'AB': rep(f'exact {nm}', got[nm], today * 0)
    lz = lambda *a: sum(len(lzma.compress(np.ascontiguousarray(x).tobytes(), preset=4)) for x in a)
    x = np.minimum(q, 111).astype(np.uint8); rep('faint under .01% dropped', x, len(enc_a(x)))
    s = np.sort(q[:, :, :-1], axis=2)[:, :, 7:8]; x = np.where(q <= s, q, 255).astype(np.uint8); x[:, :, -1] = q[:, :, -1]
    rep('best 8 letters + blank', x, lz(np.packbits(x < 255), x[x < 255]))
    k = q[:, :, :-1].min(2) < 28; x = np.where(q < 56, q, 255).astype(np.uint8); x[~k] = 255; x[~k, -1] = 0; x[k, -1] = q[k, -1]
    rep('spikes only', x, lz(np.packbits(x < 255), x[x < 255]))
    rep('one 40 ms grid', np.repeat(q[:1], 4, 0), len(enc_a(q[:1])))
shutil.rmtree(tmp); open(f'{OUT}/{name}.txt', 'w').write('\n'.join(L) + '\n')
