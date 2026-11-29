#!/usr/bin/env python3
"""Verse markers: the one definition, and the one spacing rule.

A verse marker is a print token made only of dandas and digits —
॥੧॥, ॥੪॥੮੧॥੧੫੦॥, । — the verse/section numbers set into the text.
It is never sung, so it must never own time: no alignment path, no
minimum gap, no stretch. Every stage that touches word timings
consults is_marker() so the definition lives in exactly one place.

NOT markers: bare digit words (the ੫ of ਮਹਲਾ ੫ is sung ਪੰਜਵਾ — the
grammar in rules/ expands it), and any token carrying a spoken
letter, even one that also carries a danda.
"""
import unicodedata

_DANDA = set("॥।")
_DIGITS = set("੦੧੨੩੪੫੬੭੮੯0123456789")
_PUNCT = set(";:,.·—-() ")


def is_marker(word):
    """True iff the token is an unspoken verse marker: it contains a
    danda (॥ or ।) and nothing but dandas, digits and punctuation."""
    w = unicodedata.normalize("NFC", word or "")
    if not any(ch in _DANDA for ch in w):
        return False
    return all(ch in _DANDA or ch in _DIGITS or ch in _PUNCT for ch in w)


def space_spoken_words(words, min_gap=0.05):
    """Enforce the pipeline's minimum start gap between the SPOKEN
    words of one line, in place (each word is a dict with 'word' and
    'start'). Markers are transparent: never pushed themselves, and
    never the reference a spoken word is pushed against — a marker
    owns no time, so it cannot hold the next spoken word back.

    (Stage 6's merge used to chain every token, marker included, at
    +min_gap apiece, so a run of markers manufactured a staircase of
    fake time and could push a real word late. Owner rule, 2026-11-29:
    verse markers get no time stretch, exactly like commas and
    semicolons get none.)
    """
    last = None
    for wd in words:
        if is_marker(wd["word"]):
            continue
        if last is not None and wd["start"] < last["start"] + min_gap:
            wd["start"] = round(last["start"] + min_gap, 2)
        last = wd
