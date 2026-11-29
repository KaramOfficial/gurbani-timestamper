#!/usr/bin/env python3
"""Verse-marker tests: the one definition (lib/markers.is_marker)
and the spoken-only spacing chain (space_spoken_words).

Owner rule (2026-11-29): verse markers — tokens made of ॥…॥ — are
not spoken words and must never have their own time stretch, exactly
as commas and semicolons have none. They own no alignment path (stage
5 already gives them no tokens), no minimum gap (stage 6 chains
spoken words only), and no width (stage 7 parks them zero-width).

Run: python tests/test_markers.py
"""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from markers import is_marker, space_spoken_words

# (token, is_marker) — the pure print markers of SGGS, plus the
# near-misses that must NOT classify: bare digits are sung (ਮਹਲਾ ੫),
# and a token carrying a spoken letter is a word even with a danda.
CASES = [
    ("॥੧॥", True),            # verse number
    ("॥੨॥", True),
    ("॥੪॥੮੧॥੧੫੦॥", True),      # verse + shabad + ang compound marker
    ("॥", True),
    ("।", True),              # single danda
    ("੧", False),             # bare digit: spoken (ਪਹਿਲਾ)
    ("੫", False),             # bare digit: spoken (ਪੰਜਵਾ)
    ("੧੫੦", False),           # bare number, no danda: not a marker token
    ("ਸਤਿਨਾਮੁ", False),
    ("ਵਾਹਿਗੁਰੂ॥", False),       # spoken word carrying a danda: a word
    ("ਮਹਲਾ", False),
    ("", False),
]


def _words(*starts_words):
    return [{"word": w, "start": s} for s, w in starts_words]


def spacing_cases():
    """(words before, expected starts after) for space_spoken_words."""
    return [
        # no markers: the classic chain, unchanged
        (_words((1.00, "a"), (1.02, "b"), (1.30, "c")),
         [1.00, 1.05, 1.30]),
        # a marker between spoken words: the next spoken word is
        # chained to the previous SPOKEN word, not to the marker,
        # and the marker itself is never pushed
        (_words((1.00, "a"), (1.40, "॥੧॥"), (1.42, "b")),
         [1.00, 1.40, 1.42]),
        # ... even when the marker sits late: it cannot hold the
        # spoken word back to marker+0.05
        (_words((1.00, "a"), (1.40, "॥੧॥"), (1.10, "b")),
         [1.00, 1.40, 1.10]),
        # a run of markers manufactures no staircase of fake time
        (_words((1.00, "a"), (1.01, "॥੧॥"), (1.02, "॥੨॥"), (1.03, "b")),
         [1.00, 1.01, 1.02, 1.05]),
        # spoken-spoken gap still enforced across a marker
        (_words((1.00, "a"), (0.50, "॥੧॥"), (1.01, "b")),
         [1.00, 0.50, 1.05]),
        # leading marker: first spoken word is unconstrained
        (_words((0.50, "॥੧॥"), (0.52, "a"), (0.53, "b")),
         [0.50, 0.52, 0.57]),
    ]


def main():
    bad = 0
    for tok, want in CASES:
        got = is_marker(tok)
        if got != want:
            bad += 1
            print(f"FAIL: is_marker({tok!r}) -> {got}, want {want}")
    print(f"{len(CASES) - bad}/{len(CASES)} is_marker cases pass")

    cases = spacing_cases()
    sbad = 0
    for words, want in cases:
        space_spoken_words(words)
        got = [w["start"] for w in words]
        if got != want:
            sbad += 1
            print(f"FAIL: spacing {[w['word'] for w in words]} -> {got}, want {want}")
    print(f"{len(cases) - sbad}/{len(cases)} spacing cases pass")
    return 1 if (bad or sbad) else 0


if __name__ == "__main__":
    sys.exit(main())
