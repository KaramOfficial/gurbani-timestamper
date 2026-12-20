"""Candidate word cuts: the few places per second where the sound changes.

A word boundary sits at a silence edge, a stop's pop, a hiss starting,
voicing starting or stopping, a dip in level (ਵ, ਮ, voiced stops), or a
peak of spectral change (vowel into vowel). Each candidate carries its
type(s) and a strength.
"""
import numpy as np

HOP = 0.01


def _peaks(x, thr, sep=3):
    n = len(x)
    out = []
    for i in range(1, n - 1):
        if x[i] >= thr and x[i] >= x[max(0, i - sep):i + sep + 1].max():
            if not out or i - out[-1] > sep:
                out.append(i)
    return out


def candidates(F, a0=0, a1=None, flux_thr=1.0, dip_db=2.0):
    """{frame: {type: strength}} over [a0, a1)."""
    a1 = len(F.v) if a1 is None else a1
    C = {}

    def add(i, t, s):
        C.setdefault(i, {})[t] = max(float(s), C.get(i, {}).get(t, 0.0))
    q = F.quiet[a0:a1].astype(int)
    d = np.diff(q)
    for i in np.nonzero(d == 1)[0]:
        add(a0 + i + 1, "silence_in", 1.0)
    for i in np.nonzero(d == -1)[0]:
        add(a0 + i + 1, "silence_out", 1.0)
    for t, x, thr in (("pop", F.burst, 0.3), ("hiss", F.fric_on, 0.3), ("voice_on", F.v_on, 0.3),
                      ("voice_off", F.v_off, 0.3)):
        for i in _peaks(x[a0:a1], thr):
            add(a0 + i, t, x[a0 + i])
    v = F.v[a0:a1]
    for j in range(1, len(v) - 1):
        if v[j] <= v[max(0, j - 5):j + 6].min():
            l_, r_ = v[max(0, j - 10):j], v[j + 1:j + 11]
            if len(l_) and len(r_):
                dep = min(l_.max(), r_.max()) - v[j]
                if dep >= dip_db:
                    add(a0 + j, "dip", dep / 10)
    for i in _peaks(F.flux[a0:a1], flux_thr):
        add(a0 + i, "spectral", F.flux[a0 + i])
    return C
