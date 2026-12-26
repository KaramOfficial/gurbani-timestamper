"""SGGS title-digit grammar — the settled rules (owner-taught,
audio-verified, Vishraam-Pothi-checked, 2026-11-27).

This module is the granth-specific heart of the pipeline: it decides,
for every bare digit written in a title, WHAT IS ACTUALLY SUNG — or
that nothing is sung. The aligner (stages/5_famap.py) expands each
written digit through spoken_form() so the forced alignment has a
token path for the sung word.

To support another granth, write a sibling module with the same
interface (STRIP, spoken_form) and register it in rules/__init__.py.
The rest of the pipeline is granth-agnostic.

Full case registry with audio: https://karamofficial.github.io/gurbani-edge-cases/
"""

import unicodedata

STRIP = set('।॥;,.·—-()੦੧੨੩੪੫੬੭੮੯₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹ ')


# Bare digits occur in TITLES and are SUNG — but the sung form depends on
# the word before the digit (Punjabi grammar; corpus census of all 3,973
# bare digits + Sehaj Paath audio checks, 2026-11-27):
#  * After ਮਹਲਾ / ਮਃ / ਮਹਲੁ / ਘਰੁ / ਮਰਦਾਨਾ / ਸੋਲਹੇ / raag names the number
#    gives POSITION in a sequence -> ORDINAL (ਮਹਲਾ ੫ = ਪੰਜਵਾ, ਘਰੁ ੩ = ਤੀਜਾ).
#  * After ਮਹਲੇ the ordinal takes its oblique form (ਮਹਲੇ ੪ = ਚਉਥੇ).
#  * After the tuk-count nouns (ਛਕਾ/ਛਕੇ, ਤਿਪਦਾ/ਤਿਪਦੇ, ਦੁਪਦਾ, ਇਕਤੁਕਾ/
#    ਇਕਤੁਕੇ, ਦੁਤੁਕੇ, ਚਉਪਦੇ, ਪੰਚਪਦੇ) the number COUNTS compositions ->
#    CARDINAL (ਛਕਾ ੧ = ਇੱਕ, ਛਕੇ ੨ = ਦੋ, ਪੰਚਪਦੇ ੯ = ਨੌ — heard in audio).
#    Singular nouns only ever take ੧; plurals never do. ਮਾਲਾ is NOT in
#    this set: ਮਾਲਾ ੫ = ਪੰਜਵਾ (position in the garland series; owner's
#    ear verdict 2026-11-27, Ang 216 — the Granth's only ਮਾਲਾ title).
#  * A spelled ordinal followed by its digit twin is sung TWICE after ਮਹਲਾ
#    (ਮਹਲਾ ਪਹਿਲਾ ੧ = "ਪਹਿਲਾ ਪਹਿਲਾ", heard on Ang 14), but ONCE after ਘਰੁ:
#    ਘਰੁ ਦੂਜਾ ੨ = "ਘਰੁ ਦੂਜਾ", the ੨ silent (Karam's ear, 2026-12-26, Ang 23
#    line 21; the sound shows one ਦੂਜਾ, which the old split gave half to ੨).
#    These are the Granth's only two spelled-ordinal + digit-twin titles, and
#    the Nitnem Banis have none (census of the live data, 2026-12-26).
#  * Digit after ਕੇ: UNSUNG set-number when ਕੇ follows a spelled oblique
#    ordinal (ਸਵਈਏ ਮਹਲੇ ਪਹਿਲੇ ਕੇ ੧) or ਜੀਉ (ਵਾਰ ਕਬੀਰ ਜੀਉ ਕੇ ੭) — nothing is
#    heard after ਕੇ in the audio. When ਕੇ follows a bare digit
#    (ਘਰੁ ੬ ਕੇ ੩) the trailing digit is the shabad number -> ORDINAL
#    (model hearing unclear; owner ear-check pending).
ORDINAL = {'੧': 'ਪਹਿਲਾ', '੨': 'ਦੂਜਾ', '੩': 'ਤੀਜਾ', '੪': 'ਚੌਥਾ', '੫': 'ਪੰਜਵਾ',
           '੬': 'ਛੇਵਾਂ', '੭': 'ਸਤਵਾਂ', '੮': 'ਅਠਵਾਂ', '੯': 'ਨਾਵਾਂ',
           '੧੦': 'ਦਸਵਾਂ', '੧੧': 'ਗਿਆਰਵਾਂ', '੧੨': 'ਬਾਰਵਾਂ', '੧੩': 'ਤੇਰਵਾਂ',
           '੧੪': 'ਚੌਦਵਾਂ', '੧੫': 'ਪੰਦਰਵਾਂ', '੧੬': 'ਸੋਲਵਾਂ', '੧੭': 'ਸਤਾਰਵਾਂ'}
ORDINAL_OBLIQUE = {'੧': 'ਪਹਿਲੇ', '੨': 'ਦੂਜੇ', '੩': 'ਤੀਜੇ', '੪': 'ਚਉਥੇ',
                   '੫': 'ਪੰਜਵੇ', '੬': 'ਛੇਵੇਂ', '੭': 'ਸਤਵੇਂ', '੮': 'ਅਠਵੇਂ',
                   '੯': 'ਨਾਵੇਂ', '੧੦': 'ਦਸਵੇਂ', '੧੧': 'ਗਿਆਰਵੇਂ',
                   '੧੨': 'ਬਾਰਵੇਂ', '੧੩': 'ਤੇਰਵੇਂ', '੧੪': 'ਚੌਦਵੇਂ',
                   '੧੫': 'ਪੰਦਰਵੇਂ', '੧੬': 'ਸੋਲ੍ਹਵੇਂ', '੧੭': 'ਸਤਾਰਵੇਂ'}
# (੧੬ oblique = ਸੋਲ੍ਹਵੇਂ in the owner's own words for Ang 369's
# 'ਘਰੁ ੧੬ ਕੇ ੨' — "gharo solvein ke do"; the table previously stopped
# at ੯ and silently fell back to the plain ordinal.)
CARDINAL = {'੧': 'ਇੱਕ', '੨': 'ਦੋ', '੩': 'ਤੀਨ', '੪': 'ਚਾਰ', '੫': 'ਪੰਜ',
            '੬': 'ਛੇ', '੭': 'ਸੱਤ', '੮': 'ਅੱਠ', '੯': 'ਨੌ',
            '੧੦': 'ਦਸ', '੧੧': 'ਗਿਆਰਾਂ', '੧੨': 'ਬਾਰਾਂ', '੧੩': 'ਤੇਰਾਂ',
            '੧੪': 'ਚੌਦਾਂ', '੧੫': 'ਪੰਦਰਾਂ', '੧੬': 'ਸੋਲਾਂ', '੧੭': 'ਸਤਾਰਾਂ'}
SPOKEN_DIGIT = ORDINAL  # default context (kept for older imports)
CARDINAL_PREV = {'ਛਕਾ', 'ਛਕੇ', 'ਤਿਪਦਾ', 'ਤਿਪਦੇ', 'ਦੁਪਦਾ', 'ਦੁਪਦੇ', 'ਇਕਤੁਕਾ',
                 'ਇਕਤੁਕੇ', 'ਦੁਤੁਕੇ', 'ਚਉਪਦੇ', 'ਪੰਚਪਦੇ'}
# ਮਾਲਾ is NOT a count noun: the owner's ear verdict (2026-11-27, Ang 216
# line 17 'ਗਉੜੀ ਮਾਲਾ ੫') is ਪੰਜਵਾ — the number gives the garland's
# POSITION in its series -> ORDINAL via the default branch. It is the
# only ਮਾਲਾ+digit title in the Granth (corpus census).
SPELLED_OBLIQUE = {'ਪਹਿਲੇ', 'ਦੂਜੇ', 'ਤੀਜੇ', 'ਚਉਥੇ', 'ਪੰਜਵੇ'}
FEMININE_ORDINAL = {'੧': 'ਪਹਿਲੀ', '੨': 'ਦੂਜੀ', '੩': 'ਤੀਜੀ', '੪': 'ਚੌਥੀ',
                    '੫': 'ਪੰਜਵੀਂ', '੬': 'ਛੇਵੀਂ', '੭': 'ਸਤਵੀਂ', '੮': 'ਅਠਵੀਂ',
                    '੯': 'ਨੌਵੀਂ', '੧੦': 'ਦਸਵੀਂ', '੧੧': 'ਗਿਆਰਵੀਂ',
                    '੧੨': 'ਬਾਰਵੀਂ', '੧੩': 'ਤੇਰਵੀਂ', '੧੪': 'ਚੌਦਵੀਂ',
                    '੧੫': 'ਪੰਦਰਵੀਂ', '੧੬': 'ਸੋਲਵੀਂ', '੧੭': 'ਸਤਾਰਵੀਂ'}
FEMININE_PREV = {'ਗਉੜੀ', 'ਪੂਰਬੀ'}


def _clean_prev(w):
    if w is None:
        return None
    w = unicodedata.normalize('NFC', w)
    return ''.join(ch for ch in w if ch not in STRIP)

def spoken_form(bare, prev=None, prev2=None, nxt=None):
    """Sung form of a bare digit string, or None if it is not sung.
    Rules settled with the owner + audio, 2026-11-27 (see the edge-cases
    registry: karamofficial.github.io/gurbani-edge-cases)."""
    p, p2, nx = _clean_prev(prev), _clean_prev(prev2), _clean_prev(nxt)
    if p2 == 'ਘਰੁ' and p in (ORDINAL.get(bare), ORDINAL_OBLIQUE.get(bare)):
        return None  # ਘਰੁ ਦੂਜਾ ੨: the digit twin of a spelled ordinal after ਘਰੁ is not sung
    if p == 'ਕੇ':
        if p2 in SPELLED_OBLIQUE:
            return None  # unsung set-number (ਸਵਈਏ ਮਹਲੇ ਪਹਿਲੇ ਕੇ ੧)
        return CARDINAL.get(bare)  # ਵਾਰ ਕਬੀਰ ਜੀਉ ਕੇ ੭ = ਸੱਤ; ਘਰੁ ੬ ਕੇ ੩ = ਤਿੰਨ
    if p in CARDINAL_PREV:
        return CARDINAL.get(bare)
    if p == 'ਮਹਲੇ':
        return ORDINAL_OBLIQUE.get(bare) or ORDINAL.get(bare)
    if p in FEMININE_PREV:
        return FEMININE_ORDINAL.get(bare)  # ਗਉੜੀ ੧੧ = ਗਿਆਰਵੀਂ (feminine)
    if p == 'ਘਰੁ' and nx == 'ਕੇ':
        return ORDINAL_OBLIQUE.get(bare) or ORDINAL.get(bare)  # ਘਰੁ ਛੇਵੇਂ ਕੇ…
    return ORDINAL.get(bare)
