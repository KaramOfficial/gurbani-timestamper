#!/usr/bin/env python3
"""Run the word-boundary segmenter on the test set, score it against
the ear-checked constraints, and (with --learn) fit the weights.

  python tools/seg_run.py --learn            # fit on orig + ang196, write boundary_weights.json
  python tools/seg_run.py --cv               # 2-fold cross-validation by Ang
  python tools/seg_run.py --out segtest/result.json   # run all lines with the fitted weights

Loss (seconds): an eq constraint costs |error| beyond its tolerance; a
directional one costs how far the edge falls short of marked +- 40 ms;
a guard (unmarked word of a checked line) costs 0.3 x drift beyond
150 ms from V4.
"""
import argparse, json, os, sys, time
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "lib"))
import segmenter as sg  # noqa: E402

M = 0.04
TUNE = ["w_dur", "r_last", "r_title", "w_dip", "w_flux", "w_sil", "sil_thr", "w_in", "w_gap", "w_ac", "w_far", "w_lead", "w_trail", "far_max"]
BOUNDS = {"w_dur": (0.05, 20), "r_last": (-0.5, 1.2), "r_title": (-0.5, 0.8), "w_dip": (0, 10),
          "w_flux": (0, 10), "w_sil": (0, 6), "sil_thr": (-40, -6), "w_in": (0, 6), "w_gap": (-3, 8),
          "w_ac": (0.1, 3), "w_far": (0, 1), "w_lead": (-4, 20), "w_trail": (-10, 10), "far_max": (5, 200)}


def is_title(word, spoken):
    from rules.sggs import STRIP
    bare = "".join(ch for ch in word if ch not in "।॥;,.·—-() ")
    return word in ("ਮਃ", "ੴ") or (bare and all(ch in STRIP for ch in bare)) or \
        (spoken and spoken.replace(" ", "") != "".join(ch for ch in word if ch not in STRIP))


def load_problems(ts, workdir, floor):
    import soundfile as sf
    from detect_ic import load_tokens, make_session, MODEL
    toks = load_tokens()
    tk = sg.Tokenizer(toks)
    sess = None
    cache = os.path.join(workdir, "cache")
    os.makedirs(cache, exist_ok=True)
    probs = {}
    for L in ts["lines"]:
        wav, sr = sf.read(os.path.join(workdir, "clips", L["id"] + ".wav"), dtype="float32")
        cp = os.path.join(cache, L["id"] + ".npy")
        if os.path.exists(cp):
            lp = np.load(cp)
        else:
            sess = sess or make_session(MODEL)
            lp = sg.ctc_logp(sess, wav)
            np.save(cp, lp)
        ws = L["words"]
        words = []
        for k, w in enumerate(ws):
            prev = ws[k - 1]["word"] if k else None
            prev2 = ws[k - 2]["word"] if k > 1 else None
            nxt = ws[k + 1]["word"] if k + 1 < len(ws) else None
            sp = sg.spoken_form(w["word"], w.get("sung"), prev, prev2, nxt)
            words.append({"word": w["word"], "spoken": sp, "title": bool(is_title(w["word"], sp))})
        probs[L["id"]] = (L, sg.LineProblem(lp, wav, words, tk, floor=floor))
    return probs


def times(L, prob, res):
    out = []
    for it in res["words"]:
        s = L["t0"] + it["start_f"] * sg.H
        e = L["t0"] + it["end_f"] * sg.H
        out.append((s, e, it))
    return out


def line_loss(L, tm):
    loss, n, viol = 0.0, 0, []
    for w, (s, e, _) in zip(L["words"], tm):
        for c in w["cons"]:
            kind, v = c[0], c[1]
            x = s if kind.endswith("start") else e
            if kind.startswith("eq"):
                err = max(0.0, abs(x - v) - c[2])
            elif kind.startswith("gt"):
                err = max(0.0, (v + M) - x)
            elif kind.startswith("lt"):
                err = max(0.0, x - (v - M))
            else:  # guard
                err = 0.3 * max(0.0, abs(x - v) - c[2])
            loss += err
            n += 1
            if err > 1e-9:
                viol.append((w["word"], kind, round(v, 2), round(x, 2), round(err, 3)))
    return loss, n, viol


_P = {}
_POOL = None


def _one(args):
    i, W = args
    L, p = _P[i]
    r = sg.segment_line(p, W, marginals=False)
    return i, line_loss(L, times(L, p, r))


def evaluate(probs, ids, W, verbose=False):
    """Total loss over lines (parallel over lines when a pool is up)."""
    global _POOL
    if _P is not probs:
        _P.clear()
        _P.update(probs)
    if _POOL is None and len(ids) > 8 and os.cpu_count() > 1:
        import multiprocessing as mp
        _POOL = mp.get_context("fork").Pool(os.cpu_count())
    it = _POOL.map(_one, [(i, W) for i in ids]) if _POOL else map(_one, [(i, W) for i in ids])
    tot, n, allv = 0.0, 0, {}
    for i, (l, c, v) in it:
        tot += l
        n += c
        if v:
            allv[i] = v
    return tot, n, allv


REG = 0.5   # pull toward the neutral starting weights (seconds of loss per unit^2)


def reg_cost(W):
    return REG * sum(((W[k] - sg.DEFAULT_WEIGHTS[k]) / (BOUNDS[k][1] - BOUNDS[k][0])) ** 2 * 16 for k in TUNE)


def fit(probs, ids, W0, rounds=4, seed=0):
    """Coordinate search with shrinking steps. At each weight it tries two
    step sizes in both directions and keeps the best, so it does not stop
    at the first small gain (a first-improvement search stalled in poor
    spots). The DP is exact for given weights; the loss is
    piecewise-constant in them, so a derivative-free search it is.
    W0 may be a list of starting points: the best one is searched from."""
    rng = np.random.default_rng(seed)
    starts = W0 if isinstance(W0, list) else [W0]
    scored = [(evaluate(probs, ids, w)[0] + reg_cost(w), dict(w)) for w in starts]
    best, W = min(scored, key=lambda x: x[0])
    print("start losses " + ", ".join(f"{l:.3f}" for l, _ in scored), flush=True)
    step = {k: (BOUNDS[k][1] - BOUNDS[k][0]) / 4 for k in TUNE}
    for rd in range(rounds):
        improved = True
        while improved:
            improved = False
            for k in rng.permutation(TUNE):
                tries = []
                for mult in (1.0, 0.4):
                    for sgn in (+1, -1):
                        v = float(np.clip(W[k] + sgn * mult * step[k], *BOUNDS[k]))
                        if v != W[k] and all(v != t[1] for t in tries):
                            cand = dict(W)
                            cand[k] = v
                            tries.append((evaluate(probs, ids, cand)[0] + reg_cost(cand), v, cand))
                if tries:
                    l, v, cand = min(tries, key=lambda t: t[0])
                    if l < best - 1e-6:
                        best, W, improved = l, cand, True
                        print(f"  r{rd} {k}={v:.3f} loss {best:.3f}", flush=True)
        for k in TUNE:
            step[k] /= 2.5
    return W, best


def main():
    global REG
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", default=os.path.join(REPO, "segtest"))
    ap.add_argument("--learn", action="store_true")
    ap.add_argument("--cv", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--reg", type=float, default=REG)
    ap.add_argument("--start", action="append", default=[],
                    help="extra starting weights file(s) for --learn")
    ap.add_argument("--weights", default=os.path.join(REPO, "boundary_weights.json"))
    a = ap.parse_args()
    REG = a.reg
    ts = json.load(open(os.path.join(a.workdir, "testset.json")))
    W = sg.load_weights(a.weights) if not (a.learn or a.cv) else dict(sg.DEFAULT_WEIGHTS)
    t = time.time()
    pk = os.path.join(a.workdir, "probs.pkl")
    if os.path.exists(pk) and os.path.getmtime(pk) > os.path.getmtime(os.path.join(a.workdir, "testset.json")):
        import pickle
        probs = pickle.load(open(pk, "rb"))
    else:
        probs = load_problems(ts, a.workdir, W["floor"])
    print(f"loaded {len(probs)} lines in {time.time() - t:.0f}s")
    train = [L["id"] for L in ts["lines"] if L["group"] in ("orig", "ang196")]
    if a.cv:
        angs = sorted({probs[i][0]["ang"] for i in train})
        folds = [set(angs[0::2]), set(angs[1::2])]
        for fi, held in enumerate(folds):
            tr = [i for i in train if probs[i][0]["ang"] not in held]
            te = [i for i in train if probs[i][0]["ang"] in held]
            Wf, _ = fit(probs, tr, sg.DEFAULT_WEIGHTS, rounds=3)
            l0, n0, _ = evaluate(probs, te, sg.DEFAULT_WEIGHTS)
            l1, n1, v1 = evaluate(probs, te, Wf)
            print(f"fold {fi}: held-out Angs {sorted(held)}  loss default {l0:.3f} -> fitted {l1:.3f} "
                  f"({n1} constraints, {sum(len(v) for v in v1.values())} violated)")
    if a.learn:
        W, best = fit(probs, train, [W] + [sg.load_weights(f) for f in a.start], rounds=3)
        json.dump({"weights": W, "fitted_on": train, "loss": round(best, 4),
                   "note": "fitted by tools/seg_run.py --learn on ear-checked lines"},
                  open(a.weights, "w"), indent=1, ensure_ascii=False)
        print(f"wrote {a.weights} (loss {best:.3f})")
    if a.out:
        res = []
        for L in ts["lines"]:
            _, p = probs[L["id"]]
            r = sg.segment_line(p, W, marginals=True)
            tm = times(L, p, r)
            l, n, v = line_loss(L, tm)
            ws = []
            for w, (s, e, it) in zip(L["words"], tm):
                ws.append({"word": w["word"], "spoken": p.words[it["k"]]["spoken"],
                           "start": round(s, 3), "end": round(e, 3), "zero": bool(it.get("zero")),
                           "conf": round(min(it.get("conf_start", 1), it.get("conf_end", 1)), 3),
                           "conf_start": round(it.get("conf_start", 1), 3), "conf_end": round(it.get("conf_end", 1), 3),
                           "cand_start": [round(L["t0"] + c * sg.H, 3) for c in it.get("cand_start", [])],
                           "cand_end": [round(L["t0"] + c * sg.H, 3) for c in it.get("cand_end", [])],
                           "expected": round(float(p.sw[it["k"]] * r["pace"]), 3)})
            res.append({"id": L["id"], "group": L["group"], "pace": round(r["pace"], 4),
                        "loss": round(l, 4), "violations": v, "words": ws})
        json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1)
        tl = sum(x["loss"] for x in res if x["group"] != "hard")
        nv = sum(len(x["violations"]) for x in res)
        print(f"wrote {a.out}: train-group loss {tl:.3f}, violated constraints {nv}")


if __name__ == "__main__":
    main()
