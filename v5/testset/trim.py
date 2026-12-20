"""Tail/lead trim: a word ends where its body sound ends (level falls DB below the
word's loud level and stays down MINRUN s), and starts where its body starts."""
import numpy as np, librosa
_cache = {}
def level(path):
    if path not in _cache:
        y, sr = librosa.load(path, sr=16000, mono=True)
        hop = 160
        r = librosa.feature.rms(y=y, frame_length=480, hop_length=hop, center=True)[0]
        _cache[path] = 20 * np.log10(np.maximum(r, 1e-6))
    return _cache[path]
def trim_word(lv, s, e, DB=20.0, MINRUN=0.08, PAD=0.02, lead=True, tail=True):
    i0, i1 = int(round(s / 0.01)), int(round(e / 0.01))
    if i1 - i0 < 8:
        return s, e
    seg = lv[i0:i1]
    top = np.percentile(seg, 80)
    loud = seg >= top - DB
    idx = np.nonzero(loud)[0]
    if not len(idx):
        return s, e
    ns, ne = s, e
    first, last = idx[0], idx[-1]
    run = int(MINRUN / 0.01)
    if tail and (len(seg) - 1 - last) >= run:
        ne = round(float((i0 + last + 1) * 0.01 + PAD), 2)
    if lead and first >= run:
        ns = round(float((i0 + first) * 0.01 - PAD), 2)
    if ne - ns < 0.08:
        return s, e
    return ns, ne
