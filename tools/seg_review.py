#!/usr/bin/env python3
"""Review step for low-confidence word edges.

  render   python tools/seg_review.py render  --result segtest/result.json
           For every word edge whose confidence is below --thr, draw a
           crop (waveform + log-mel spectrogram, the line's words as
           shaded spans, the chosen edge and the runner-up candidates
           lettered A, B, C ...) to segtest/review/<id>_<k>_<edge>.png
           and list them in segtest/review/queue.json.

  apply    python tools/seg_review.py apply --decisions segtest/review/decisions.json
           decisions: [{"id", "k", "edge", "pick": "A"|"B"|...|"none"|"unsure"}]
           A letter pins that edge to that candidate and re-solves the
           line around it (tools/seg_run.py machinery). "none" or
           "unsure" keeps the DP's edge and flags the word for the owner.
           Writes segtest/result_reviewed.json.
"""
import argparse, json, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "lib"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LET = "ABCDEFG"


def render(a):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import soundfile as sf
    import librosa
    plt.rcParams["font.family"] = ["Noto Sans Gurmukhi", "DejaVu Sans"]
    res = json.load(open(a.result))
    ts = {L["id"]: L for L in json.load(open(os.path.join(a.workdir, "testset.json")))["lines"]}
    out = a.outdir or os.path.join(a.workdir, "review")
    os.makedirs(out, exist_ok=True)
    queue = []
    only = set(a.only.split(",")) if a.only else None
    for line in res:
        if only and line["id"] not in only:
            continue
        L = ts[line["id"]]
        wav, sr = sf.read(os.path.join(a.workdir, "clips", line["id"] + ".wav"), dtype="float32")
        for k, w in enumerate(line["words"]):
            if w["zero"]:
                continue
            for edge in ("start", "end"):
                conf = w["conf_" + edge]
                if conf >= a.thr:
                    continue
                chosen = w[edge]
                # only real alternatives (local peaks >= 70 ms away) are worth a look
                cands = [c for c in w["cand_" + edge] if abs(c - chosen) > 0.07][:3]
                if not cands:
                    continue
                # a join shared with the previous word is reviewed once, as its end
                if edge == "start" and k > 0 and abs(line["words"][k - 1]["end"] - chosen) < 0.03 \
                        and any(q["id"] == line["id"] and q["k"] == k - 1 and q["edge"] == "end" for q in queue):
                    continue
                lo = min([chosen] + cands) - 0.6
                hi = max([chosen] + cands) + 0.6
                lo = max(lo, L["t0"])
                hi = min(hi, L["t0"] + len(wav) / sr)
                seg = wav[int((lo - L["t0"]) * sr):int((hi - L["t0"]) * sr)]
                fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 5.2), sharex=True,
                                               gridspec_kw={"height_ratios": [1, 1.6]})
                t = lo + np.arange(len(seg)) / sr
                ax1.plot(t, seg, lw=0.4, color="#333")
                S = librosa.amplitude_to_db(np.abs(librosa.stft(seg, n_fft=512, hop_length=80)), ref=np.max)
                ax2.imshow(S[:200], origin="lower", aspect="auto", cmap="magma",
                           extent=[lo, hi, 0, 200 * sr / 512], vmin=-70)
                ax2.set_ylabel("Hz")
                for kk, ww in enumerate(line["words"]):
                    if ww["zero"] or ww["end"] < lo or ww["start"] > hi:
                        continue
                    col = "#1d7a46" if kk != k else "#0b4f8a"
                    ax1.axvspan(max(ww["start"], lo), min(ww["end"], hi), color=col, alpha=0.12)
                    ax1.text((max(ww["start"], lo) + min(ww["end"], hi)) / 2, ax1.get_ylim()[1] * 0.85,
                             ww["spoken"], ha="center", fontsize=12, color=col)
                for ax in (ax1, ax2):
                    ax.axvline(chosen, color="#00c2ff", lw=2)
                    for i, c in enumerate(cands):
                        ax.axvline(c, color="#ff5a63", lw=1.4, ls="--")
                for i, c in enumerate(cands):
                    ax2.text(c, 200 * sr / 512 * 0.92, LET[i + 1], color="white", fontsize=13,
                             ha="center", weight="bold", bbox=dict(fc="#c1121f", ec="none", pad=1))
                ax2.text(chosen, 200 * sr / 512 * 0.80, "A", color="black", fontsize=13, ha="center",
                         weight="bold", bbox=dict(fc="#00c2ff", ec="none", pad=1))
                ax2.set_xlabel("s")
                fig.suptitle(f'{line["id"]} word {k} "{w["spoken"]}" {edge}: A={chosen:.2f} (DP, conf {conf:.2f})  '
                             + "  ".join(f"{LET[i + 1]}={c:.2f}" for i, c in enumerate(cands)), fontsize=11)
                fig.tight_layout()
                fn = f'{line["id"]}_{k}_{edge}.png'
                fig.savefig(os.path.join(out, fn), dpi=a.dpi)
                plt.close(fig)
                queue.append({"id": line["id"], "k": k, "edge": edge, "word": w["word"], "conf": conf,
                              "options": {"A": chosen, **{LET[i + 1]: c for i, c in enumerate(cands)}},
                              "png": fn})
    json.dump(queue, open(os.path.join(out, "queue.json"), "w"), ensure_ascii=False, indent=1)
    print(f"{len(queue)} low-confidence edges -> {out}/queue.json")


def apply(a):
    import seg_run as R
    import segmenter as sg
    W = sg.load_weights(a.weights)
    res = json.load(open(a.result))
    queue = {(q["id"], q["k"], q["edge"]): q for q in json.load(open(os.path.join(a.workdir, "review", "queue.json")))}
    dec = json.load(open(a.decisions))
    ts = json.load(open(os.path.join(a.workdir, "testset.json")))
    need = {d["id"] for d in dec}
    probs = R.load_problems({"lines": [L for L in ts["lines"] if L["id"] in need]}, a.workdir, W["floor"])
    pins, flags = {}, {}
    for d in dec:
        q = queue[(d["id"], d["k"], d["edge"])]
        if d["pick"] in q["options"]:
            L = probs[d["id"]][0]
            pins.setdefault(d["id"], {})[(d["k"], d["edge"])] = int(round((q["options"][d["pick"]] - L["t0"]) / sg.H))
        if d["pick"] in ("none", "unsure"):
            flags.setdefault(d["id"], {})[d["k"]] = d.get("why", "unsure after review")
    for line in res:
        i = line["id"]
        if i in pins:
            L, p = probs[i]
            r = sg.segment_line(p, W, marginals=True, pins=pins[i])
            tm = R.times(L, p, r)
            for w, (s, e, it) in zip(line["words"], tm):
                if (s, e) != (w["start"], w["end"]):
                    w["start"], w["end"] = round(s, 3), round(e, 3)
            line["loss"], _, line["violations"] = R.line_loss(L, tm)
            line["reviewed_pins"] = [[k, e] for (k, e) in pins[i]]
        for k, why in flags.get(i, {}).items():
            line["words"][k]["flag"] = why
        # an edge reviewed and picked is confirmed
        for (k, e) in pins.get(i, {}):
            line["words"][k]["reviewed_" + e] = True
    json.dump(res, open(os.path.join(a.workdir, "result_reviewed.json"), "w"), ensure_ascii=False, indent=1)
    print(f"applied {sum(len(v) for v in pins.values())} picks, {sum(len(v) for v in flags.values())} flags")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["render", "apply"])
    ap.add_argument("--workdir", default=os.path.join(REPO, "segtest"))
    ap.add_argument("--result", default=os.path.join(REPO, "segtest", "result.json"))
    ap.add_argument("--weights", default=os.path.join(REPO, "boundary_weights.json"))
    ap.add_argument("--decisions")
    ap.add_argument("--thr", type=float, default=0.6)
    ap.add_argument("--dpi", type=int, default=90)
    ap.add_argument("--only", help="comma-separated line ids")
    ap.add_argument("--outdir", default=None)
    a = ap.parse_args()
    render(a) if a.cmd == "render" else apply(a)
