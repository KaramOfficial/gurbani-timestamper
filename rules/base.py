"""The rules-module interface — what every granth module must provide.

A rules module is a plain Python module (not a class) exposing:

STRIP : set[str]
    Characters removed from a written word before tokenization:
    punctuation, verse-marker dandas, and — importantly — digits in
    their UNSPOKEN positions (a bare digit is handled by spoken_form
    first; STRIP only sees what remains).

spoken_form(bare, prev=None, prev2=None, nxt=None) -> str | None
    The sung form of a bare digit string ("੫", "੧੪", ...) written in a
    title, given the neighbouring written words:
      prev  — the word immediately before the digit (its main cue)
      prev2 — the word before that (for constructions like ਮਹਲੇ X ਕੇ N)
      nxt   — the word immediately after (e.g. ਘਰੁ N ਕੇ …)
    Return the spoken word (e.g. "ਪੰਜਵਾ"), or None when the digit is
    NOT sung at all (a written set-number / print marker).

Why this shape: in SGGS the same digit is an ordinal after ਮਹਲਾ
(ਪੰਜਵਾ = the Fifth Guru), a cardinal after the tuk-count nouns
(ਪੰਚਪਦੇ ੯ = ਨੌ, nine compositions follow), an oblique ordinal after
ਮਹਲੇ (ਚਉਥੇ), a feminine ordinal after ਗਉੜੀ (ਗਿਆਰਵੀਂ), and silence
after a spelled oblique ordinal + ਕੇ (ਸਵਈਏ ਮਹਲੇ ਪਹਿਲੇ ਕੇ ੧). Only the
rules module knows this; the aligner just follows it. See
rules/sggs.py for the fully documented, settled SGGS grammar.
"""
