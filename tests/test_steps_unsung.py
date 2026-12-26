"""unsung_pass: an unsung title number gets no time (Ang 23:21 ਘਰੁ ਦੂਜਾ ੨; ਸਵਈਏ ਮਹਲੇ ਦੂਜੇ ਕੇ ੨)."""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'v5', 'sounds'), os.path.join(HERE, '..', 'lib'), os.path.join(HERE, '..')]
from steps import unsung_pass, unsung_digit
from rules.reading import annotate
def A(ws): annotate({'lines': [{'words': ws}]}); return ws

class F:  # 10 ms frames: voiced 0-3 s, a break 3.0-3.1 s, a burst 3.1-3.15 s, voiced 3.15-6 s
    voiced = np.zeros(700, bool); voiced[:300] = True; voiced[315:600] = True
    hiss = np.zeros(700, bool); burst = np.zeros(700, bool); burst[310:315] = True

def W(w, s, e): return {'word': w, 'start': s, 'end': e}

def test_digit_kinds():
    ws = [W('ਸਵਈਏ', 0, 1), W('ਮਹਲੇ', 1, 2), W('ਦੂਜੇ', 2, 3), W('ਕੇ', 3, 3.5), W('੨', 3.5, 4)]
    assert unsung_digit(A(ws), 4)
    ws = [W('ਮਹਲਾ', 0, 1), W('੨', 1, 2)]
    assert not unsung_digit(A(ws), 1)                       # ਮਹਲਾ ੨ = ਦੂਜਾ, sung
    ws = [W('ਘਰੁ', 0, 1), W('ਦੂਜਾ', 1, 2), W('੨', 2, 3)]
    assert unsung_digit(A(ws), 2)
    assert not unsung_digit(A([W('ਕੇ', 0, 1), W('॥੨॥', 1, 1)]), 1)   # a verse marker is not a title number

def test_held_word_takes_the_time():
    L = [{'words': [W('ਦੂਜੇ', 0.5, 2.9), W('ਕੇ', 2.9, 3.4), W('੨', 3.4, 5.0)]}]
    log = []; unsung_pass(F, L, 1, log)
    ws = L[0]['words']
    assert ws[1]['end'] == 5.0 and ws[2]['start'] == ws[2]['end'] == 5.0

def test_pushed_word_moves_back():
    # ਕੇ's start sits in the middle of ਦੂਜੇ's vowel; the real ਕੇ starts at the burst after the break
    L = [{'words': [W('ਦੂਜੇ', 0.5, 2.5), W('ਕੇ', 2.5, 3.6), W('੨', 3.6, 5.5)]}]
    log = []; unsung_pass(F, L, 1, log)
    ws = L[0]['words']
    assert ws[0]['end'] == 3.0 and ws[1]['start'] == 3.1 and ws[1]['end'] == 5.5

if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'): f(); print('ok', n)
