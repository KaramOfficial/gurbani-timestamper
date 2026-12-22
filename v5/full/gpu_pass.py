"""Stage 1 (GPU): IndicConformer letter log-probs for a whole Ang recording,
saved per Ang so every rule change after this needs no GPU.

The model sees 30 s windows (5 s context each side kept out of the result),
run at four 10 ms phase offsets, so any region v5align asks for (always on the
10 ms grid) can be sliced exactly from the saved arrays.
Saved: OUT/ang<N>.lp.npz  q = uint8 log-probs (-logp*12, clipped at 255 = -21.25)
                          shape [4, M, V], frame j of phase p starts at p*0.01 + j*0.04 s
Progress: OUT/progress.json  {done: [...], secs: {ang: s}}
usage: gpu_pass.py OUT AUDIO_DIR ang ang ...    (Angs already saved are skipped)
"""
import sys, os, json, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'lib'))
import detect_ic
from refine import load_audio, SR

WIN, CTX, FR = 30.0, 5.0, 0.04
QS = 12.0


def ang_logp(sess, wav):
    dur = len(wav) / SR
    phases = []
    for p in range(4):
        off = p * 0.01
        nfr = int((dur - off) / FR)
        out = None
        step = WIN - 2 * CTX
        k0 = 0.0
        while k0 < nfr * FR:
            a = max(0.0, k0 - CTX); b = min(dur, k0 + step + CTX)
            seg = wav[int((off + a) * SR):int((off + b) * SR)]
            feats = detect_ic.featurize(seg)
            T = feats.shape[1]
            lp = sess.run(None, {"audio_signal": feats[None], "length": np.array([T], dtype=np.int64)})[0][0]
            if out is None:
                out = np.full((nfr, lp.shape[1]), -99.0, np.float32)
            j0 = int(round(k0 / FR)); j1 = min(nfr, int(round((k0 + step) / FR)))
            s0 = int(round((k0 - a) / FR))
            n = min(j1 - j0, lp.shape[0] - s0)
            out[j0:j0 + n] = lp[s0:s0 + n]
            k0 += step
        phases.append(out)
    M = min(len(x) for x in phases)
    lp = np.stack([x[:M] for x in phases])
    return np.clip(np.round(-lp * QS), 0, 255).astype(np.uint8)


def main():
    out, adir = sys.argv[1], sys.argv[2]
    angs = [int(x) for x in sys.argv[3:]]
    os.makedirs(out, exist_ok=True)
    pf = os.path.join(out, 'progress.json')
    prog = json.load(open(pf)) if os.path.exists(pf) else {'done': [], 'secs': {}}
    sess = detect_ic.make_session(os.environ['GTS_MODEL'])
    # an Ang counts as saved only if its file is really there and opens (Drive sync can lag behind progress.json)
    def ok(a):
        f = os.path.join(out, f'ang{a}.lp.npz')
        try:
            with np.load(f) as z: return z['q'].ndim == 3
        except Exception:
            return False
    todo = [a for a in angs if not (a in prog['done'] and ok(a))]
    prog.setdefault('meta', {'model_md5': 'f0fe0e26bde3a840d3f97414390754dd', 'format': 'uint8 -logp*12 clip 255, [4 phases, frames, vocab], frame 0.04 s, phase p offset p*0.01 s', 'win': WIN, 'ctx': CTX})
    t_all = time.time()
    for i, a in enumerate(todo, 1):
        t = time.time()
        wav = load_audio(os.path.join(adir, f'ang{a}.mp3'))
        q = ang_logp(sess, wav)
        tmp = os.path.join(out, f'ang{a}.lp.tmp.npz')
        np.savez_compressed(tmp, q=q)
        os.replace(tmp, os.path.join(out, f'ang{a}.lp.npz'))
        if not ok(a):
            print(f'Ang {a}: saved file does not open, will redo', flush=True); continue
        dt = time.time() - t
        prog['done'] = sorted(set(prog['done']) | {a}); prog['secs'][str(a)] = round(dt, 1)
        json.dump(prog, open(pf + '.tmp', 'w')); os.replace(pf + '.tmp', pf)
        el = time.time() - t_all
        print(f"Ang {a:>5} | {dt:5.1f} s | audio {len(wav)/SR/60:4.1f} min | {len(prog['done'])} saved in all"
              f" | this run {i}/{len(todo)}, avg {el/i:4.1f} s/Ang, left ~{el/i*(len(todo)-i)/60:.0f} min", flush=True)


if __name__ == '__main__':
    main()
