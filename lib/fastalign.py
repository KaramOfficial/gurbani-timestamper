"""Fast line alignment: V4's quick pass with v5's fixes.

One CTC Viterbi pass over the line's typed-out (sung) text, which is
O(frames x letters) instead of v5's search over every word length. Inside
the pass:
  - breaths are walls: a frame inside a breath or silence run can only be
    the gap between two words, never inside one;
  - each letter holds at least a minimum number of model frames, so a short
    word can't be squeezed to nothing;
  - a merged first piece (▁ਵਿਚ) may start up to 160 ms per extra letter
    before its spike.
Each cut is then placed in the gap between the words, at the start cue that
fits the next word's first letter (pop for a stop, hiss for a sibilant,
voice start or level dip otherwise), and each end at the voice-off.

The line is only kept when every word passes a confidence check (length
against the expected length, letters actually heard, not mostly quiet).
Otherwise the caller runs the full v5 search on that line.
"""
import numpy as np

import v5align as V

NEG = -1e9


def _cues(F, a0, a1, w):
    """Start cues by first-letter class and the end cue, over [a0, a1)."""
    pool = lambda x: np.maximum(np.maximum(x, np.roll(x, 1)), np.roll(x, -1))
    dip = pool(V.level_dip(F))
    pb, pf, pv = pool(F.burst), pool(F.fric_on), pool(F.v_on)
    base_s = w["von"] * pv + w["quiet"] * F.q_before - w["mid"] * F.mid
    qe = (w["voff"] * pool(F.v_off) + w["quiet"] * F.q_at + w["burst"] * pool(np.roll(F.burst, -1))
          - w["mid"] * F.mid)
    # sound resuming after a pause: the first sounding frame after 100 ms
    # that is mostly quiet or unvoiced. A word sung after a pause starts
    # there, whatever its first letter (the model often marks it later).
    snd = F.voiced | F.hiss
    n = len(snd)
    k = 10
    c = np.r_[0, np.cumsum((~snd).astype(float))]
    prev_q = (c[np.arange(n)] - c[np.maximum(0, np.arange(n) - k)]) / k
    resume = (snd & (prev_q >= 0.8)).astype(float)
    base_s = base_s + w["fast_resume"] * pool(resume)
    sl = slice(a0, a1)
    by = {"stop": (base_s + w["burst"] * pb)[sl], "sib": (base_s + w["fric"] * pf)[sl],
          "nas": (base_s + w["dip"] * dip)[sl], "other": base_s[sl]}
    return by, qe[sl]


_VSTOP = set("ਗਘਜਝਡਢਦਧਬਭ")
_VLESS = set("ਕਖਚਛਟਠਤਥਪਫ")
_HISS = set("ਸਸ਼ਖ਼ਫ਼ਜ਼ਛ")
_STOPS = set("ਕਖਗਘਚਛਜਝਟਠਡਢਤਥਦਧਪਫਬਭ")


def inhale_mask(F, a0, a1, min_s):
    """Frames inside an inhale: an unvoiced stretch (voicing blips of 50 ms
    or less ignored) whose quiet or breath frames span at least min_s and
    fill at least 40% of that span. Same test as the line breaks use."""
    uv = ~F.voiced[a0:a1].copy()
    q = F.quiet[a0:a1]
    n = len(uv)
    k = 0
    while k < n:
        if not uv[k]:
            m = k
            while m < n and not uv[m]:
                m += 1
            if k > 0 and m < n and (m - k) * V.HOP <= 0.05:
                uv[k:m] = True
            k = m
        else:
            k += 1
    out = np.zeros(n, bool)
    i = 0
    while i < n:
        if uv[i]:
            j = i
            while j < n and uv[j]:
                j += 1
            idx = np.nonzero(q[i:j])[0]
            if len(idx):
                c0, c1 = i + int(idx[0]), i + int(idx[-1]) + 1
                if (c1 - c0) * V.HOP >= min_s and q[c0:c1].mean() >= 0.4:
                    out[c0:c1] = True
            i = j
        else:
            i += 1
    return out


def _letters(tok):
    import unicodedata
    return sum(1 for c in tok.lstrip("▁") if unicodedata.category(c)[0] in "LM")


import os
_DBG = bool(os.environ.get('FDBG'))


def _voiced_runs(vv, lo, hi, blip):
    """[i0, i1) voiced runs in vv[lo:hi], gaps of `blip` frames or less closed."""
    runs = []
    i = lo
    while i < hi:
        if vv[i]:
            j = i
            while j < hi and vv[j]:
                j += 1
            if runs and i - runs[-1][1] <= blip:
                runs[-1][1] = j
            else:
                runs.append([i, j])
            i = j
        else:
            i += 1
    return runs


def _deep_dip(lv, lo, hi, T, min_d=3.0):
    """The deepest local level minimum in (lo, hi): (frame, depth) or None."""
    best, bd = None, min_d
    for j in range(lo + 1, hi):
        if lv[j] > lv[max(0, j - 3):j + 4].min():
            continue
        left = lv[max(0, j - 15):j].max()
        right = lv[j + 1:j + 16].max() if j + 1 < T else lv[j]
        d = min(left, right) - lv[j]
        if d > bd:
            best, bd = j, d
    return (best, bd) if best is not None else None


def _vstop_onset(F, a0, T, st, prev_st, back=0.1):
    """A voiced stop (ਦ ਗ ਬ ...) sung straight on holds the voice through a
    deep dip: the word starts at the bottom of the deepest dip near the
    mark, not at a shallower one before it (the ਮ of ਹਮ before ਦੇਖਾ)."""
    vo = F.voiced[a0:a0 + T]
    lv = F.v[a0:a0 + T]
    st = min(st, T - 1)
    lo = max(prev_st + int(round(0.15 / V.HOP)), st - int(round(back / V.HOP)))
    hi = min(T - 1, st + int(round(0.25 / V.HOP)))
    if hi - lo <= 4 or not vo[max(0, lo - 3):hi + 1].all():
        return st
    r = _deep_dip(lv, lo, hi, T, 6.0)
    if r is None:
        return st
    j = r[0]
    while j + 1 < hi and lv[j + 1] <= lv[r[0]] + 0.5:
        j += 1
    return j


def _h_onset(F, a0, T, st, prev_st):
    """ਹ is a breath, not a pop. Sung straight on inside the voice it is a
    dip in level: the word starts half way down into the deepest dip near
    the mark (ਸਦ ਹੀ, ਘਰ ਹੀ; a shallower dip before it is the ਰ). Sung
    from a breath, its breath noise before the voice is the ਹ (ਵਿਛੁੜੈ ਹਰਿ)."""
    vo = F.voiced[a0:a0 + T]
    lv = F.v[a0:a0 + T]
    st = min(st, T - 1)
    lo = max(prev_st + int(round(0.15 / V.HOP)), st - int(round(0.1 / V.HOP)))
    hi = min(T - 1, st + int(round(0.25 / V.HOP)))
    if hi - lo > 4 and vo[max(0, lo - 10):hi + 1].all():
        best, bd = None, 3.0
        for j in range(lo + 1, hi):
            if lv[j] > lv[max(0, j - 3):j + 4].min():
                continue
            left = lv[max(0, j - 15):j].max()
            right = lv[j + 1:j + 16].max() if j + 1 < T else lv[j]
            d = min(left, right) - lv[j]
            if d > bd:
                best, bd = j, d
        if best is None:
            return st
        thr = lv[best] + 0.5 * bd
        j = best
        while j - 1 > lo and lv[j - 1] < thr:
            j -= 1
        return j
    # from a breath: the voice comes on near the mark
    on = st
    if not vo[on]:
        while on < min(T - 1, st + int(round(0.25 / V.HOP))) and not vo[on]:
            on += 1
        if not vo[on]:
            return st
    while on - 1 > lo - int(round(0.05 / V.HOP)) and vo[on - 1]:
        on -= 1
    if on < st - int(round(0.2 / V.HOP)) or vo[max(0, on - 1)]:
        return st
    # the ਹ's breath rises out of the silence before the voice: it starts
    # where the level climbs to within 25 dB of the sung level, after the
    # quietest point before the voice
    vl = float(np.median(lv[on:min(T, on + int(round(0.15 / V.HOP)))]))
    lim = max(prev_st + int(round(0.15 / V.HOP)), on - int(round(0.4 / V.HOP)))
    if on - lim < 3:
        return st
    m = lim + int(np.argmin(lv[lim:on]))
    j = m
    while j < on and lv[j] < vl - 25.0:
        j += 1
    return min(j, st)


def _hiss_head(hs, vo, j, lo):
    """The first frame of the hiss run at j, reaching back over a voicing blip
    of 60 ms or less between two hiss runs: that blip is still the ਸ (ਭਵ
    ਸਾਗਰੁ), not the word before."""
    gap, blip = int(round(0.1 / V.HOP)), int(round(0.06 / V.HOP))
    while j - 1 > lo and hs[j - 1]:
        j -= 1
    while True:
        k = j - 1
        while k > lo and not hs[k] and j - k <= gap:
            k -= 1
        if not (k > lo and hs[k] and j - 1 - k <= gap and 0 < int(vo[k + 1:j].sum()) <= blip):
            return j
        j = k
        while j - 1 > lo and hs[j - 1]:
            j -= 1


def _onset_fix(F, a0, T, cls, st, prev_st, s1, first='', prev_word=''):
    """A word's first sound, where the model's mark sits off it.
    - opens on a stop (ਪ of ਪਹਿਲਾ): if the voice before the mark runs on
      into a short hold that ends in a pop within 0.4 s, that voice is the
      word before (its ੁ), and this word starts at the pop
    - opens on a hiss (ਸ of ਸੈਨਾ): the whole hiss is this word's, so the
      start moves back to where the hiss begins, even past the model's
      last letter of the word before (a vowel never hisses)"""
    vo = F.voiced[a0:a0 + T]
    qu = F.quiet[a0:a0 + T]
    hs = F.hiss[a0:a0 + T]
    pop = np.maximum(F.burst[a0:a0 + T], F.fric_on[a0:a0 + T])
    if first == "ਹ":
        return _h_onset(F, a0, T, st, prev_st)
    if first in "ਅਆਇਈਉਊਏਐਓਔ" and _last_cons(prev_word) in _STOPS and st < T:
        # a word opening on a vowel after a word ending in a stop (ਨਾਦ ਅਨੇਕ):
        # the stop's hold and release go with the new word, so it starts
        # where the hold begins, not in the word before's vowel
        qu = F.quiet[a0:a0 + T]
        j = st
        lim = min(T - 1, st + int(round(0.15 / V.HOP)))
        while j < lim and not qu[j]:
            j += 1
        r = j
        while r < T and qu[r]:
            r += 1
        if qu[j] and (r - j) * V.HOP >= 0.05:
            return j
        return st
    if first == "ਰ":
        st2 = _vstop_onset(F, a0, T, st, prev_st, back=0.2)
        if st2 != st:
            return st2
    if first in _VSTOP:
        st2 = _vstop_onset(F, a0, T, st, prev_st)
        if st2 != st:
            return st2
    if cls == "stop" and first in _VLESS and 0 < st < T and vo[st] and vo[st - 1]:
        lim = min(T - 1, st + int(round(0.6 / V.HOP)))
        j = st
        while j < lim and vo[j]:
            j += 1
        q0 = j
        while j < lim and not vo[j]:
            j += 1
        hold = int(qu[q0:j].sum())
        if j < lim and 0.05 <= hold * V.HOP <= 0.25:
            p = [c for c in range(q0, min(T, j + 3)) if pop[c] > 0.3]
            return p[-1] if p else j
    if cls == "sib" and first in _HISS and st < T and not hs[st]:
        # the start sits in the voice just before the hiss: the ਸ starts
        # where its hiss does, not in the word before's vowel (ਚਰਨ ਸਰਨ)
        j = st
        while j < min(T - 1, st + int(round(0.1 / V.HOP))) and not hs[j]:
            j += 1
        if hs[j] and vo[st:j].all():
            h = _hiss_head(hs, vo, j, max(prev_st + 1, st - int(round(0.3 / V.HOP))))
            return h if h > 2 and vo[h - 3:h].any() else j
    if cls == "sib" and first in _HISS and st < T:
        # only a hiss sung straight on from the word before's voice; a hiss
        # after a pause is breath. The start may sit in the hiss or just after
        # it (the vowel's onset)
        j = st
        back = st - int(round(0.1 / V.HOP))
        while j > max(back, 0) and not hs[j]:
            j -= 1
        if not hs[j]:
            return st
        lo = max(prev_st + 1, st - int(round(0.3 / V.HOP)))
        while j - 1 > lo and hs[j - 1]:
            j -= 1
        for h in (_hiss_head(hs, vo, j, lo), j):
            if h > 2 and vo[h - 3:h].any():
                return h
    return st


def _last_cons(word):
    c = [ch for ch in (word or "") if "\u0A15" <= ch <= "\u0A39"]
    return c[-1] if c else ""


def _own_orphans(F, a0, T, idx, starts, ends, w, sung=None):
    """Sound left between two words belongs to a word. A voiced island in
    the gap goes to the word it sits closer to, across the shorter silence,
    when that silence is short enough to be a stop's closure (the ਟੁ of
    ਪਰਗਟੁ after its ਟ hold; the ਇ of ੴ before the ਕ hold)."""
    vv = F.voiced[a0:a0 + T]
    cmax = int(round(w["fast_closure_max"] / V.HOP))
    cmax2 = int(round(w["fast_hold_max"] / V.HOP))  # a hold ending in a pop
    imin = int(round(0.08 / V.HOP))
    imax = int(round(0.6 / V.HOP))
    for n, k in enumerate(idx):
        lo = ends[idx[n - 1]] if n else 0
        hi = starts[k]
        for i0, i1 in _voiced_runs(vv, lo, hi, 3):
            if n and i1 - i0 > imax and w["fast_long_orphan"]:
                # a long sung stretch the path left to no word, right before a word,
                # that is the word's own first part (the model put ਸਾਧਸੰਗੇਣ's first
                # letters on its second ਸ, Ang 1355): the word starts there, from any
                # hiss just before it. Only when the stretch is nearer this word than
                # the word before, no longer than 1.5 s and no longer than the rest of
                # the word: a longer one is singing the text doesn't hold (the saloks
                # before Kirtan Sohila), and stays with no word
                if hi - i1 <= i0 - lo and (i1 - i0) * V.HOP <= 1.5 and i1 - i0 <= ends[k] - hi:
                    j = i0
                    hs = F.hiss[a0:a0 + T]
                    while j - 1 > lo and hs[max(lo, j - 6):j].any():
                        j -= 1
                    starts[k] = j
                    break
                continue
            if i1 - i0 < imin or i1 - i0 > imax:
                continue
            before, after = i0 - lo, hi - i1
            popped = F.burst[a0 + max(0, i0 - 3):a0 + i0 + 3].max(initial=0) > 0.3 or \
                F.fric_on[a0 + max(0, i0 - 3):a0 + i0 + 3].max(initial=0) > 0.3
            cm = cmax2 if popped else cmax
            # a pop after a hold is a stop's release: it belongs to the word
            # whose last letter is that stop (ਵੇਦੁ before ਹਥੀਆਰੁ), unless
            # the next word opens on a stop of its own
            tail_stop = n and sung is not None and _last_cons(sung[idx[n - 1]]) in _STOPS \
                and sung[k][:1] not in _STOPS
            soft_next = sung is not None and sung[k][:1] in "ਹਅਆਇਈਉਊਏਐਓਔ"
            if n and tail_stop and (popped or soft_next) and before <= cmax2:
                ends[idx[n - 1]] = i1
                lo = i1
            elif n and w["fast_breath_island"] and after <= cmax2 and not popped \
                    and inhale_mask(F, a0 + lo, a0 + i0, w["fast_pause_min"]).any() \
                    and not inhale_mask(F, a0 + i1, a0 + hi, w["fast_pause_min"]).any():
                # a breath between the word before and the island: nobody sings
                # a word's end across a breath, so the island opens the next
                # word (ਵਿ of ਵਿਚਿ after the breath, Ang 466 line 17). Not a
                # stop's release after its hold (ਵੇਦੁ before ਹਥੀਆਰੁ)
                starts[k] = i0
                break
            elif n and before <= cm and before < after:
                ends[idx[n - 1]] = i1
                lo = i1
            elif after <= cmax and 2 * after <= before:
                starts[k] = i0
                break
    # the gap after the last word: the island before a longer silence
    k = idx[-1]
    lo = ends[k]
    for i0, i1 in _voiced_runs(vv, lo, T, 3):
        popped = F.burst[a0 + max(0, i0 - 3):a0 + i0 + 3].max(initial=0) > 0.3
        if i1 - i0 < imin or i1 - i0 > imax or i0 - lo > (cmax2 if popped else cmax):
            break
        rest = vv[i1:i1 + int(round(0.3 / V.HOP))]
        if i1 < T and not rest.any():
            ends[k] = i1
            lo = i1
        else:
            break


def _own_by_length(F, a0, T, idx, starts, ends, w, sung, pace):
    """One ownership decision for each pair of neighbouring words. The voice from the first
    word's start to the second word's end is split into stretches at pauses (quiet or breath of
    0.1 s or more); every stretch belongs to one of the two words, in order, so the cut sits in
    one of those pauses. The cut kept is the one that makes both words' lengths most plausible
    for their syllables at the line's pace, and it replaces today's cut only when it is clearly
    better (a word left far too long beside one far too short, or a stretch left to neither:
    ਗਊ ਆਪੇ, ਸਬਦੁ's ਦੁ after its hold, ਪੁਰਖੁ sung in two halves)."""
    snd = F.voiced[a0:a0 + T] | F.hiss[a0:a0 + T]
    qu = F.quiet[a0:a0 + T] & ~snd
    need = int(round(0.1 / V.HOP))
    ex = lambda q: max(0.12, V.syllable_weight(sung[q]) * pace) / V.HOP
    cost = lambda d, e: abs(np.log(max(d, 1) / e))
    for n, k in enumerate(idx[:-1]):
        nk = idx[n + 1]
        lo, hi = starts[k], ends[nk]
        if hi - lo < 4:
            continue
        # stretches of sound in [lo, hi), split at pauses of 0.1 s or more
        st, i = [], lo
        while i < hi:
            if not snd[i]:
                i += 1
                continue
            j = i
            while j < hi:
                if snd[j]:
                    j += 1
                    continue
                q = j
                while q < hi and not snd[q]:
                    q += 1
                if q - j >= need and qu[j:q].mean() > 0.5 or q >= hi:
                    break
                j = q
            st.append((i, j))
            i = j
        if len(st) < 2:
            continue
        cur = cost(ends[k] - starts[k], ex(k)) + cost(ends[nk] - starts[nk], ex(nk))
        best = None
        for c in range(1, len(st)):
            e0, s1 = st[c - 1][1], st[c][0]
            v = cost(e0 - starts[k], ex(k)) + cost(ends[nk] - s1, ex(nk))
            if best is None or v < best[0]:
                best = (v, e0, s1)
        # a voiced stretch of 0.2 s or more left to neither word must go to one of them
        vo = F.voiced[a0:a0 + T]
        if any(a >= ends[k] and b <= starts[nk] and vo[a:b].sum() >= 20 for a, b in st):
            cur = 9e9
        if (best and cur < 9e9 and 0.25 < cur - best[0] <= w["fast_own_margin"]
                and abs(best[1] - ends[k]) * V.HOP > 0.2 and os.environ.get("GTS_UNSURE")):
            with open(os.environ["GTS_UNSURE"], "a") as fh:  # a close call: today's cut kept, word listed as unsure
                fh.write(f"{sung[k]}\t{sung[nk]}\t{(a0 + ends[k]) * V.HOP:.2f}\t{(a0 + best[1]) * V.HOP:.2f}\n")
        if best and cur - best[0] > w["fast_own_margin"] and (best[1], best[2]) != (ends[k], starts[nk]):
            ends[k], starts[nk] = best[1], best[2]


def _breath_split(F, a0, T, idx, starts, ends, w, nlet, sung=None, pace=0.25):
    """A short word never holds a breath (only a long joined word may, as the path
    allows). When one runs on across a breath and the sound after the breath runs
    straight into the next word's start, that sound is the next word's opening
    (the ਆ of ਆਪਿ/ਆਪੇ after ਜੋ, Ang 143 line 46; ਵੇਖਦਾ ਆਪੇ, Ang 1094 line 7): the
    word ends where the breath begins, the next word starts where the sound after
    it begins (a hiss included)."""
    snd = F.voiced[a0:a0 + T] | F.hiss[a0:a0 + T]
    gap, reach = int(round(0.06 / V.HOP)), int(round(1.5 / V.HOP))
    for n, k in enumerate(idx[:-1]):
        nk = idx[n + 1]
        if nlet[k] >= w["fast_breath_word"] or ends[k] - starts[k] < 3:
            continue
        if w.get("hold") and sung is not None and V.inner_hold(sung[k]):
            continue
        # only a pair that looks wrong by its lengths: this word well over what its letters take
        # and the next well under (one took the other's sound); good pairs are never touched
        if w["fast_split_flag"]:
            ex = lambda q: max(0.12, V.syllable_weight(sung[q]) * pace) / V.HOP
            if (ends[k] - starts[k]) < 1.0 * ex(k) or (ends[nk] - starts[nk]) > 0.56 * ex(nk):
                continue
        b = inhale_mask(F, a0 + starts[k], a0 + ends[k], w["line_break"])
        if not b.any():
            continue
        r = np.nonzero(b)[0]
        g0 = int(r[-1])  # the last breath in the word
        while g0 - 1 >= 0 and b[g0 - 1]:
            g0 -= 1
        b0, b1 = starts[k] + g0, starts[k] + int(r[-1]) + 1
        # voice, a silent hold, then sound: the closure of the word's own last stop
        # (ਵੇ|ਦੁ, ਅੰਮ੍ਰਿ|ਤੁ), not a breath
        if sung is not None and nlet[k] >= 2 and _last_cons(sung[k]) in _STOPS \
                and (b1 - b0) * V.HOP <= w["fast_closure_max"] and F.voiced[a0 + max(0, b0 - 3):a0 + b0].any():
            continue
        j = b1
        while j < starts[nk] and not snd[j]:
            j += 1
        if j >= starts[nk] or starts[nk] - j > reach or not snd[starts[k]:b0].any():
            continue
        # the sound from j runs on to the next word's start with no gap over 60 ms, or to a
        # breath that the next word itself holds (sung in two halves: ਪੁ | ਰਖੁ, Ang 1040)
        nb = inhale_mask(F, a0 + j, a0 + starts[nk], w["line_break"])
        q, run = j, 0
        while q < starts[nk]:
            run = 0 if snd[q] else run + 1
            if run > gap:
                break
            q += 1
        # (a breath inside a word is short: one over 0.35 s before the next word is a pause
        # between words, and the sound before it ends this word: ਗਲੀ|ਈ ... ਢੂਢੀਐ, Ang 465 line 1)
        if q < starts[nk] and not (q - j < len(nb) and nb[q - j:].all()
                                   and (starts[nk] - q) * V.HOP <= 0.35):
            continue
        ends[k] = b0
        starts[nk] = j


def fast_line(F, sess, sung, a0, a1, pace, w):
    """Align the words `sung` (typed-out text, None for unsung) over 10 ms
    frames [a0, a1). Returns dict(starts, ends, ok, why, conf) in local
    10 ms frames, or None when no path fits."""
    toks_, _ = V._tokens()
    lp, sh = V.posteriors(sess, F.wav, a0 * V.HOP, a1 * V.HOP)
    M, Vn = lp.shape
    blank = Vn - 1
    ratio = sh / V.HOP
    T = a1 - a0
    idx = [k for k, s in enumerate(sung) if s]
    if not idx:
        return dict(ok=False, why=[(-1, ['no words'])])
    ids = {k: V.tokenize(V.VARIANTS.get(sung[k], [sung[k]])[0]) for k in idx}
    if any(not ids[k] for k in idx):
        return dict(ok=False, why=[(-1, ['untokenized'])])
    # minimum frames per letter: each token is a chain of minf states that
    # must be walked through, so a letter holds at least minf model frames
    minf = max(1, int(round(w["fast_min_letter"] / sh)))
    # states: gap blank, then per word its tokens (chains) with optional
    # in-word blanks, then a gap blank
    st_tok, st_word, st_gap, loop, skip_src, st_piece = [], [], [], [], [], []
    last_tok_end = None  # index of the previous token chain's last state

    def add(t, k, gap, lp_, sk=-1, j=-1):
        st_piece.append(j)
        st_tok.append(t); st_word.append(k); st_gap.append(gap); loop.append(lp_); skip_src.append(sk)

    add(blank, -1, True, True)
    prev_tok = None
    for k in idx:
        for j, t in enumerate(ids[k]):
            if j:
                add(blank, k, False, True)
            sk = last_tok_end if (last_tok_end is not None and prev_tok != t) else -1
            for c in range(minf):
                add(t, k, False, c == minf - 1, sk if c == 0 else -1, j)
            last_tok_end = len(st_tok) - 1
            prev_tok = t
        add(blank, -1, True, True)
    S = len(st_tok)
    st_tok = np.array(st_tok); st_word = np.array(st_word); st_gap = np.array(st_gap)
    loop = np.array(loop); skip_src = np.array(skip_src)
    is_tok = st_tok != blank
    has_skip = skip_src >= 0
    # breath walls, per model frame
    anch = V.anchors_mask(F, a0, a1, w["anchor"]) | inhale_mask(F, a0, a1, w["line_break"])
    mf = np.minimum((np.arange(T) / ratio).astype(int), M - 1)
    wall = np.zeros(M, bool)
    for m in range(M):
        fr = anch[mf == m]
        wall[m] = len(fr) > 0 and fr.mean() > 0.5
    E = lp[:, st_tok]  # [M, S]
    # a long joined word (ਕਰਤਾਪੁਰਖੁ) may hold a breath between its letters
    nlet = {k: sum(1 for c in sung[k] if "\u0A05" <= c <= "\u0A39") for k in idx}
    ok_wall = st_gap.copy()
    for s_ in range(S):
        k_ = st_word[s_]
        if k_ >= 0 and not is_tok[s_] and nlet[k_] >= w["fast_breath_word"]:
            ok_wall[s_] = True
    E0 = E
    E = np.where(wall[:, None] & ~ok_wall[None, :], NEG, E)
    if w.get("hold"):
        # the silence of a stop letter inside a word (ਚੱ|ਤ੍ਰ, ਨਮਸ|ਤ੍ਵੰ, ਤ੍ਵ|ਪ੍ਰਸਾਦਿ): the in-word blank just
        # before that letter may cross a silence of up to w["hold"] s
        wide = V.drop_short_runs(np.repeat(wall, max(1, int(round(ratio)))), w["hold"])[::max(1, int(round(ratio)))][:M]
        # the cost per frame keeps a word from reaching over a silence unless its letters are really there;
        # a doubled letter (ੱ) writes that silence, so it costs nothing
        hc = np.full(S, np.inf)
        dbl = {k: V.after_addak(sung[k]) for k in idx}
        for s_ in range(S - 1):
            k_ = st_word[s_]
            if k_ >= 0 and not is_tok[s_] and is_tok[s_ + 1] and st_word[s_ + 1] == k_:
                if st_piece[s_ + 1] < len(dbl[k_]) and dbl[k_][st_piece[s_ + 1]]:
                    hc[s_] = 0.0
                elif toks_[st_tok[s_ + 1]].lstrip("\u2581")[:1] in V.STOPS:
                    hc[s_] = w["hold_cost"]
        E = np.where(wall[:, None] & np.isfinite(hc)[None, :] & ~wide[:, None], E0 - np.where(np.isfinite(hc), hc, 0), E)
        # and no word, long ones included, crosses a longer silence: that is the pause between two words
        E = np.where(wide[:, None] & ~st_gap[None, :], NEG, E)
    dp = np.full(S, NEG)
    dp[0] = E[0, 0]
    dp[1] = E[0, 1]
    bp = np.zeros((M, S), np.int32)  # predecessor state
    ar = np.arange(S)
    for m in range(1, M):
        stay = np.where(loop, dp, NEG)
        prev1 = np.r_[NEG, dp[:-1]]
        prev2 = np.where(has_skip, dp[np.maximum(skip_src, 0)], NEG)
        cand = np.stack([stay, prev1, prev2])
        arg = np.argmax(cand, 0)
        best = cand[arg, ar]
        bp[m] = np.where(arg == 0, ar, np.where(arg == 1, ar - 1, skip_src))
        dp = best + E[m]
    end_s = S - 1 if dp[S - 1] >= dp[S - 2] else S - 2
    if dp[end_s] < NEG / 2:
        return dict(ok=False, why=[(-1, ['no path'])])
    path = np.zeros(M, int)
    s = end_s
    for m in range(M - 1, -1, -1):
        path[m] = s
        s = bp[m, s]
    pw = st_word[path]
    # per word: model-frame span of its states, and its first token frame
    starts, ends = [0] * len(sung), [0] * len(sung)
    by, qe = _cues(F, a0, a1, w)
    cmask = cmask_end = cend = None
    if w["fast_tail"]:
        q = F.quiet[a0:a1 + 1].astype(int)
        cend = np.zeros(T + 2, bool)
        cend[1:len(q)][np.diff(q) == 1] = True  # into silence
        vo = F.v_off[a0:a1 + 1]
        cend[:len(vo)] |= vo > 0.3
    if w["fast_cand"]:
        import candidates as CD
        C = CD.candidates(F, a0, a1, w["fast_cand_flux"])
        cmask = np.zeros(T + 1, bool)
        cmask_end = np.zeros(T + 1, bool)
        cmask_dip = np.zeros(T + 1, bool)
        for i, ty in C.items():
            for d_ in (-1, 0, 1):
                if 0 <= i - a0 + d_ <= T:
                    cmask[i - a0 + d_] = True
                    if "dip" in ty or "silence_out" in ty or "voice_on" in ty:
                        cmask_dip[i - a0 + d_] = True
                    if set(ty) & {"silence_in", "voice_off", "dip", "spectral", "pop", "hiss"}:
                        cmask_end[i - a0 + d_] = True
    tspan = {}
    for k in idx:
        fr = np.nonzero(pw == k)[0]
        if not len(fr):
            return dict(ok=False, why=[(k, ['no frames'])])
        tspan[k] = (int(fr[0] * ratio), int((fr[-1] + 1) * ratio))
    why = []
    conf = {}
    # starts first: each in the gap before its first letter, bounded by the
    # previous word's last letter
    prev_tok_end = 0
    for n_, k in enumerate(idx):
        s0, s1 = tspan[k]
        cls = V.first_class(sung[k])
        extra = _letters(toks_[ids[k][0]]) - 1 if ids[k][0] < len(toks_) else 0
        # the start is the best cue for this first letter near the model's
        # mark, paying (as in v5) for every frame it sits before the mark
        # beyond the free lead; a merged piece gets more free lead
        free = (2 + w["piece_lead"] * max(0, extra)) * ratio
        allow = w["fast_lead"] + free * V.HOP
        lo = max(prev_tok_end, s0 - int(round(allow / V.HOP)))
        hi = min(T - 1, s0 + int(round(ratio)))
        if hi >= lo:
            j = np.arange(lo, hi + 1)
            pen = (w["fast_lead_nas"] if cls == "nas" else w["lead"]) * np.maximum(0, s0 - j - free) / ratio
            sc = w["cut"] * by[cls][lo:hi + 1] - pen
            if cmask is not None and cmask[lo:hi + 1].any():
                # a word starts only where the sound changes; a glide or nasal
                # (ਵ ਮ ਨ ...) sung straight on changes the level (a dip), not
                # the timbre, so the flash of a ਰ flap before it doesn't count
                cm_ = cmask
                if sung[k][:1] in w["dip_letters"] and cmask_dip[lo:hi + 1].any():
                    cm_ = cmask_dip
                sc = np.where(cm_[lo:hi + 1], sc + w["fast_cand_bonus"], NEG)
            starts[k] = lo + int(np.argmax(sc))
        else:
            starts[k] = s0
        if w["fast_pause_start"]:
            # a word sung after a pause starts where the sound comes back,
            # however late the model marks it: if the sound runs unbroken
            # from that point to the model's mark, it is this word's (the
            # word before has all its letters before the pause)
            # a vowel, nasal or voiced start comes back with the voice; a
            # hiss or a voiceless pop counts only for a word that opens on one
            snd = (~F.quiet[a0:a1]) if cls in ("sib", "stop") else F.voiced[a0:a1].astype(bool)
            if w["fast_pause_db"]:
                # a pause is also where the level falls far below the line's
                # sung level (a decay into near-silence), not only true silence
                ref_ = float(np.percentile(F.v[a0:a1], 90))
                snd = snd & (F.v[a0:a1] >= ref_ - w["fast_pause_db"])
            j = min(s0, T - 1)
            if snd[j]:
                r = j
                gap_ok = int(round(w["fast_pause_gap"] / V.HOP))
                while True:
                    while r - 1 >= prev_tok_end and snd[r - 1]:
                        r -= 1
                    # a gap shorter than a pause is a break inside the word
                    # (a stop's hold): keep walking back through it
                    g = 0
                    while r - 1 - g >= prev_tok_end and not snd[r - 1 - g] and g <= gap_ok:
                        g += 1
                    if 0 < g <= gap_ok and r - 1 - g >= prev_tok_end and snd[r - 1 - g]:
                        r -= g
                        continue
                    break
                pause = 0
                while r - 1 - pause >= 0 and not snd[r - 1 - pause]:
                    pause += 1
                if (r < starts[k] and r > prev_tok_end and pause * V.HOP >= w["fast_pause_min"]
                        and (s0 - r) * V.HOP <= w["fast_pause_reach"]):
                    starts[k] = r
            # and no word starts inside a silence: move up to where its sound
            # (voice, or hiss/pop for a word opening on one) begins
            if w["fast_no_silent_start"]:
                j = starts[k]
                while j < min(s0, T - 1) and not snd[j]:
                    j += 1
                if j > starts[k] and F.quiet[a0 + starts[k]]:
                    starts[k] = j
        if w["fast_onset"] and n_:
            starts[k] = _onset_fix(F, a0, T, cls, starts[k], starts[idx[n_ - 1]], s1, sung[k][:1], sung[idx[n_ - 1]])
        prev_tok_end = s1
    # ends: where the word's own sound drops away (a held vowel runs on past
    # its last letter), never past the next word's start
    for n_, k in enumerate(idx):
        s0, s1 = tspan[k]
        st = starts[k]
        nk = idx[n_ + 1] if n_ + 1 < len(idx) else None
        e_hi = starts[nk] if nk is not None else min(T, s1 + int(round(0.5 / V.HOP)))
        e_hi = max(e_hi, st + 2)
        if w["fast_pause_start"]:
            # nor across a pause: a word ends before a silence of 120 ms or more
            qq = F.quiet[a0:a1]
            need = int(round(w["fast_pause_min"] / V.HOP))
            j = max(st + 1, s1 - 1)
            while j < e_hi:
                if not qq[j]:
                    j += 1
                    continue
                r0 = j
                while j < len(qq) and qq[j]:
                    j += 1
                # a silent hold that ends in a pop is a stop's closure inside
                # the word (ਚ in ਖਰਚੁ), not a pause
                # the next word starting right after the silence makes it the
                # gap between them
                rel = max(F.burst[a0 + j - 1:a0 + j + 3].max(), F.fric_on[a0 + j - 1:a0 + j + 3].max()) \
                    if a0 + j + 3 <= len(F.burst) else 0.0
                nxt_close = nk is not None and starts[nk] - j <= int(round(0.15 / V.HOP))
                closure = rel > 0.3 and (j - r0) * V.HOP <= w["fast_closure_max"] and not nxt_close
                if j - r0 >= need and not closure:
                    e_hi = max(st + 2, min(e_hi, r0 + int(round(0.02 / V.HOP))))
                    break
        lv = F.v[a0 + st:a0 + e_hi]
        top = float(np.percentile(lv[:max(2, s1 - st)], 80))
        loud = np.nonzero(lv >= top - w["fast_end_db"])[0]
        en = st + int(loud[-1]) + 1 + int(round(0.02 / V.HOP)) if len(loud) else s1
        en = max(en, s1)  # never before its own last letter
        if cend is not None:
            # the word ends where its sound has gone: the first silence or
            # voice-off edge from the loudness drop on (a soft tail fades
            # past the drop), if one comes before the next word
            lim = min(e_hi, en + int(round(w["fast_tail"] / V.HOP)))
            near = [c for c in range(max(st + 1, en - 2), lim + 1) if c < len(cend) and cend[c]]
            if near:
                en = near[0]
        ends[k] = min(max(en, st + 1), e_hi, T)
    if w["fast_orphan"]:
        _own_orphans(F, a0, T, idx, starts, ends, w, sung)
    if w["fast_own_len"] and not w.get("fast_own_after"):
        _own_by_length(F, a0, T, idx, starts, ends, w, sung, pace)
    if w["fast_breath_split"]:
        _breath_split(F, a0, T, idx, starts, ends, w, nlet, sung, pace)
    if w["fast_own_len"] and w.get("fast_own_after"):
        _own_by_length(F, a0, T, idx, starts, ends, w, sung, pace)
    # confidence
    ok = True
    for k in idx:
        d = (ends[k] - starts[k]) * V.HOP
        e = max(0.12, V.syllable_weight(sung[k]) * pace)
        r = d / e
        fr = np.nonzero(pw == k)[0]
        heard = float(np.mean([np.exp(lp[m, st_tok[path[m]]]) for m in fr if is_tok[path[m]]])) if len(fr) else 0.0
        qf = float(F.quiet[a0 + starts[k]:a0 + ends[k]].mean()) if ends[k] > starts[k] else 1.0
        c = dict(ratio=round(r, 2), heard=round(heard, 2), quiet=round(qf, 2))
        conf[k] = c
        bad = []
        last = k == idx[-1]
        if r < w["fast_rmin"] or (r > w["fast_rmax"] and not last):
            bad.append("length")
        if heard < w["fast_heard"]:
            bad.append("letters")
        if qf > 0.5:
            bad.append("quiet")
        if bad:
            ok = False
            why.append((k, bad))
    return dict(starts=starts, ends=ends, ok=ok, why=why, conf=conf)
