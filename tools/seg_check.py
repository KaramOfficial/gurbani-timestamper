#!/usr/bin/env python3
"""Acoustic sanity checks on word timings, independent of the segmenter's
own score: the failure classes the owner hears.

  squeezed     word shorter than half its expected length (syllable
               weight x line pace) and under 0.4 s
  cut_end      sound still at speech level just after the word ends and
               no next word there to take it (clipped ending / mukta)
  early_start  sound already at speech level in the 60 ms before the word
               starts and the previous word ended earlier (lead-in lost)
  speech_gap   a gap between two words that holds >= 120 ms of speech
               (speech left between words)

  python tools/seg_check.py --result segtest/result.json [--compare v4]
"""
import argparse, json, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(REPO, "lib"))
import segmenter as sg  # noqa: E402

LOUD = -14.0   # dB re the line's speech level


def check_line(wav, t0, words, pace_sw):
    ac = sg.acoustic_features(wav)
    er = ac["erel"]
    H = sg.H

    def fr(t):
        return int(np.clip(round((t - t0) / H), 0, len(er) - 1))

    out = []
    spoken = [w for w in words if not w.get("zero") and w["end"] > w["start"]]
    for i, w in enumerate(spoken):
        issues = []
        d = w["end"] - w["start"]
        if w.get("expected") and d < 0.5 * w["expected"] and d < 0.4:
            issues.append("squeezed")
        nxt = spoken[i + 1] if i + 1 < len(spoken) else None
        prv = spoken[i - 1] if i else None
        e = fr(w["end"])
        after = er[e:e + 3]
        if (nxt is None or nxt["start"] - w["end"] > 0.06) and len(after) and after.mean() > LOUD:
            issues.append("cut_end")
        s = fr(w["start"])
        before = er[max(0, s - 3):s]
        if (prv is None or w["start"] - prv["end"] > 0.06) and len(before) and before.mean() > LOUD:
            issues.append("early_start" if prv is not None else "lead_in_lost")
        if nxt is not None and nxt["start"] - w["end"] >= 0.12:
            g = er[fr(w["end"]):fr(nxt["start"])]
            if (g > LOUD).sum() * H >= 0.12:
                issues.append("speech_gap")
        out.append((w["word"], issues))
    return out


def main():
    import soundfile as sf
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", default=os.path.join(REPO, "segtest"))
    ap.add_argument("--result", default=os.path.join(REPO, "segtest", "result.json"))
    ap.add_argument("--json")
    a = ap.parse_args()
    ts = {L["id"]: L for L in json.load(open(os.path.join(a.workdir, "testset.json")))["lines"]}
    res = json.load(open(a.result))
    summary = {"new": {}, "v4": {}}
    per = {}
    for line in res:
        L = ts[line["id"]]
        wav, _ = sf.read(os.path.join(a.workdir, "clips", line["id"] + ".wav"), dtype="float32")
        new = check_line(wav, L["t0"], line["words"], None)
        per[line["id"]] = {"new": new}
        if L["words"][0].get("v4"):
            v4w = [{"word": w["word"], "start": w["v4"][0], "end": w["v4"][1],
                    "expected": nw.get("expected")} for w, nw in zip(L["words"], line["words"])]
            v4 = check_line(wav, L["t0"], v4w, None)
            per[line["id"]]["v4"] = v4
        for ver in ("new", "v4"):
            if ver not in per[line["id"]]:
                continue
            for _, iss in per[line["id"]][ver]:
                for x in iss:
                    key = (line["group"], x)
                    summary[ver][key] = summary[ver].get(key, 0) + 1
    for ver in ("v4", "new"):
        print(ver, sorted(summary[ver].items()))
    if a.json:
        json.dump(per, open(a.json, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
