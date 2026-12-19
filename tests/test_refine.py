#!/usr/bin/env python3
"""Stage-8 refinement tests on synthetic audio (no models, no files).

A harmonic "voice" is switched on and off to make words with clear
gaps; the tests pin the behaviour the refinement promises:
  - a line-final word cut off mid-sound extends to where the voice
    trails off, and its verse marker follows it;
  - a boundary already in a gap is left alone;
  - sung digits get their spoken weight (੫ weighs like ਪੰਜਵਾ);
  - reviewed decisions apply (internal and tail) and "none" changes nothing.

Run: python tests/test_refine.py
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import refine
from rules import get_rules

SR = refine.SR


def voice(segments, total):
    t = np.arange(int(total * SR)) / SR
    y = np.random.default_rng(0).normal(0, 1e-4, t.size)
    for a, b in segments:
        m = (t >= a) & (t < b)
        y[m] += sum(0.3 / h * np.sin(2 * np.pi * 180 * h * t[m]) for h in range(1, 12))
    return y.astype(np.float32)


def W(word, s, e):
    return {"word": word, "start": s, "end": e}


def main():
    bad = total = 0

    def check(label, cond):
        nonlocal bad, total
        total += 1
        if not cond:
            bad += 1
            print(f"FAIL: {label}")

    # line 1: two words, sound 0.5-1.4 | 1.6-3.0; V4 cut the last word at 2.3
    # line 2: one word at 4.0-5.0
    wav = voice([(0.5, 1.4), (1.6, 3.0), (4.0, 5.0)], 6.0)
    strip = refine.Strip(wav)
    data = {"lines": [
        {"words": [W("ਸਤਿ", 0.5, 1.5), W("ਨਾਮੁ", 1.5, 2.3), W("॥੧॥", 2.3, 2.3)]},
        {"words": [W("ਕਰਤਾ", 4.0, 5.0)]},
    ]}
    rules = get_rules("sggs")
    out, rep = refine.refine_job(data, strip, rules)
    w = out["lines"][0]["words"]
    check("cut-off line end extended to the trail-off", 2.95 <= w[1]["end"] <= 3.1)
    check("marker parked at the new end", w[2]["start"] == w[2]["end"] == w[1]["end"])
    check("boundary in a gap left alone", w[0]["end"] == 1.5 and w[1]["start"] == 1.5)
    check("input not modified", data["lines"][0]["words"][1]["end"] == 2.3)
    check("report covers every spoken word", len(rep["words"]) == 3)

    # sung forms and weights
    forms = refine.sung_forms([W("ਮਹਲਾ", 0, 1), W("੫", 1, 2)], rules)
    check("੫ sung as ਪੰਜਵਾ", forms[1] == "ਪੰਜਵਾ")
    check("digit weighs like its sung form",
          abs(refine.syllable_weight(forms[1]) - refine.syllable_weight("ਪੰਜਵਾ")) < 1e-9)
    check("long vowels weigh more", refine.syllable_weight("ਨਾਮ") > refine.syllable_weight("ਨਮ"))
    check("ਮਃ expanded", refine.sung_forms([W("ਸਲੋਕ", 0, 1), W("ਮਃ", 1, 2)], rules)[1] == "ਮਹਲਾ")

    # reviewed decisions
    d2 = refine.apply_decisions(data, [
        {"line": 1, "k": 0, "kind": "internal", "next_k": 1, "next_line": 1, "t": 1.55},
        {"line": 1, "k": 1, "kind": "tail", "t": 3.02},
        {"line": 2, "k": 0, "kind": "tail", "t": None},
    ])
    w = d2["lines"][0]["words"]
    check("internal decision moves both sides", w[0]["end"] == 1.55 and w[1]["start"] == 1.55)
    check("tail decision moves end and marker", w[1]["end"] == 3.02 and w[2]["start"] == 3.02)
    check("'none' leaves the word", d2["lines"][1]["words"][0]["end"] == 5.0)

    print(f"{total - bad}/{total} refinement checks pass")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
