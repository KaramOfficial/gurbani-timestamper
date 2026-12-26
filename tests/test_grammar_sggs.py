#!/usr/bin/env python3
"""Routing tests for the settled SGGS title-digit grammar.

Every case here is a construction that occurs in Sri Guru Granth
Sahib Ji, with the sung form settled by the owner's ear, the
Vishraam Pothi, or both (see rules/sggs.py and the edge-case
registry: karamofficial.github.io/gurbani-edge-cases).

Run: python tests/test_grammar_sggs.py
"""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from rules.sggs import spoken_form

# (digit, prev, prev2, next, expected sung form)
CASES = [
    ("੫", "ਮਹਲਾ", None, None, "ਪੰਜਵਾ"),        # position: which Guru
    ("੨", "ਦੂਜਾ", "ਘਰੁ", None, None),           # ਘਰੁ ਦੂਜਾ ੨: sung once, ੨ silent (Ang 23, Karam)
    ("੧", "ਪਹਿਲਾ", "ਮਹਲਾ", None, "ਪਹਿਲਾ"),      # ਮਹਲਾ ਪਹਿਲਾ ੧: sung twice (Ang 14)
    ("੯", "ਮਹਲਾ", None, None, "ਨਾਵਾਂ"),         # 9th Guru = Naawan (classical)
    ("੧", "ਮਰਦਾਨਾ", None, None, "ਪਹਿਲਾ"),       # Mardana salok set 1
    ("੩", "ਸੋਲਹੇ", None, None, "ਤੀਜਾ"),         # Solhe = Mahalla Teeja's
    ("੪", "ਮਹਲੇ", None, None, "ਚਉਥੇ"),          # oblique after ਮਹਲੇ
    ("੬", "ਘਰੁ", None, "ਕੇ", "ਛੇਵੇਂ"),          # ਘਰੁ digit bends oblique before ਕੇ
    ("੧੬", "ਘਰੁ", None, "ਕੇ", "ਸੋਲ੍ਹਵੇਂ"),       # ... also above ੯ (Ang 369)
    ("੧੧", "ਗਉੜੀ", "ਰਾਗੁ", None, "ਗਿਆਰਵੀਂ"),    # feminine: Gauri is feminine
    ("੧੨", "ਪੂਰਬੀ", "ਗਉੜੀ", None, "ਬਾਰਵੀਂ"),    # feminine: Purbi too
    ("੧", "ਛਕਾ", None, None, "ਇੱਕ"),           # count nouns -> cardinals
    ("੨", "ਛਕੇ", None, None, "ਦੋ"),
    ("੯", "ਪੰਚਪਦੇ", None, None, "ਨੌਂ"),          # nine panchpadas follow
    ("੧੪", "ਚਉਪਦੇ", None, None, "ਚੌਦਾਂ"),       # the Pothi's own example
    ("੫", "ਮਾਲਾ", "ਗਉੜੀ", None, "ਪੰਜਵਾ"),       # NOT a count: position in the
                                                # garland series (owner's ear,
                                                # Ang 216 — the only ਮਾਲਾ title)
    ("੭", "ਕੇ", "ਜੀਉ", None, "ਸੱਤ"),            # ਵਾਰ ਕਬੀਰ ਜੀਉ ਕੇ ੭ IS sung
    ("੩", "ਕੇ", "ਘਰੁ", None, "ਤਿੰਨ"),           # ਘਰੁ ੬ ਕੇ ੩: trailing = count (pothi: ਤਿੰਨ)
    ("੧", "ਕੇ", "ਪਹਿਲੇ", None, None),           # ਸਵਈਏ ਮਹਲੇ ਪਹਿਲੇ ਕੇ ੧: silent
    ("੫", "ਕੇ", "ਪੰਜਵੇ", None, None),           # ਸਵਈਏ ਮਹਲੇ ਪੰਜਵੇ ਕੇ ੫: silent
]

def main():
    bad = 0
    for bare, prev, prev2, nxt, want in CASES:
        got = spoken_form(bare, prev, prev2, nxt)
        if got != want:
            bad += 1
            print(f"FAIL: {bare} after {prev} (prev2={prev2}, next={nxt}) -> {got!r}, want {want!r}")
    print(f"{len(CASES) - bad}/{len(CASES)} grammar routing cases pass")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
