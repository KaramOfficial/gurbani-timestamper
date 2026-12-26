"""A small foot number that is sung (Karam, 26 Dec: 327:28 ਤਿਪਦੇ₁₅, "that 15 is spoken").

The reading layer marks such a word with foot=<sung form> (rules/overrides_<granth>.json). The
word's own cuts are the head's (ਤਿਪਦੇ) and are never moved here. The number is timed in the gap
between the head and the next spoken word, by the same edges the pipeline uses for a word sung
after a pause: it starts at the first sound after the silence before the longest sung stretch
in the gap, and ends where the level falls below 0.3 of the sung level after it.

The data then carries one word with both parts, the shape the reader reads (t93, §2.1c):
    start = the head's start, num = the number's start, end = the number's end,
    head_end = the head's own end (kept for the record), sung = '<head> <number>' for Follow me.
A word whose gap holds no sung stretch is left as it was, and logged.
"""
import numpy as np

MIN_SUNG = 0.25   # s of voiced sound at sung level, or it is not the number


def time_foot(F, head_end, next_start):
    lo, hi = int(round(head_end * 100)) + 3, min(len(F.lvl), int(round(next_start * 100)) - 3)
    if hi - lo < 20:
        return None
    m = (F.lvl[lo:hi] >= 0.6)
    best = (0, 0); cur = 0
    for i, v in enumerate(m):
        cur = cur + 1 if v else 0
        if cur > best[0]:
            best = (cur, i - cur + 1)
    n, b = best
    if n == 0 or F.voiced[lo + b:lo + b + n].sum() < MIN_SUNG * 100:
        return None
    s = lo + b
    while s > lo and not F.sil[s - 1]:
        s -= 1
    e = lo + b + n
    while e < hi and F.lvl[e] >= 0.3:
        e += 1
    return round(s / 100, 2), round(e / 100, 2)


def apply_feet(D, F, log, a=None):
    """D: an Ang job (lines of words). F: its sound features. Returns the number of feet timed."""
    from rules.reading import silent
    seq = [(L, x) for L in D['lines'] for x in L['words'] if not silent(x) and x.get('start') is not None]
    n = 0
    for i, (L, x) in enumerate(seq):
        if not x.get('foot'):
            continue
        head_end = x.get('head_end', x['end'])
        nxt = seq[i + 1][1]['start'] if i + 1 < len(seq) else D.get('duration', head_end + 3)
        t = time_foot(F, head_end, nxt)
        if not t:
            log.append(dict(a=a, by='reading', word=x['word'], foot=x['foot'], skipped='no sung stretch in the gap')); continue
        x['head_end'], x['num'], x['end'] = head_end, t[0], t[1]
        x['sung'] = f"{x.get('sung') or x['word'].rstrip('₀₁₂₃₄₅₆₇₈₉')} {x['foot']}"
        log.append(dict(a=a, by='reading', word=x['word'], foot=x['foot'], head_end=head_end, num=t[0], end=t[1]))
        n += 1
    return n
