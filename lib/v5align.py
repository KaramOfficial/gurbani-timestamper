"""Word boundaries v5: one search per line over all the evidence at once.

Replaces the stage-8 patch (lib/refine.py). V4 timings are one input
among several, not the base.

1. Sung text. Each written word gets the form that is sung (ਮਹਲਾ ੩ ->
   ਮਹਲਾ ਤੀਜਾ, ਮਃ -> ਮਹਲਾ, ੴ -> ਇਕ ਓਅੰਕਾਰ) through the granth rules; the
   word list stays 1:1 with the written spoken words, so every result
   maps straight back to the written text.
2. Features every 10 ms (Features): voicing and pitch (autocorrelation),
   silence / breath / hiss classes, consonant bursts (broadband
   spectral flux out of a closure), hiss onsets (4-8 kHz rise),
   spectral flux, and IndicConformer token log-probabilities (40 ms
   frames) for the line.
3. Anchors: a run of breath or silence of 150 ms or more. No word may
   contain one; breath and silence belong to no word.
4. A semi-Markov search per line (align_line): every split of the
   line's region into [gap] word [gap] word ... [gap] is scored on
     letters   CTC log-likelihood of the word's tokens over its span
               (blank frames inside the span count for the word),
     length    log-normal prior around syllable weight x pace, wider
               on the long side and wider still before a written pause
               or at the line end (reciters stretch there),
     cuts      starts are good at a burst, a hiss onset, voice coming on
               or out of quiet; ends at voice going off or into quiet;
               both are bad inside a steady vowel,
     V4        a small pull towards the V4 cut (one input among many),
   plus hard rules: a voiced core, a minimum length, no anchor inside,
   not mostly breath. Gap frames cost nothing when quiet and a lot when
   voiced, so held sound has to belong to a word (no clipped endings).
   The next line's first word rides along as a sentinel so it can claim
   its own sound.
5. Forward and backward passes give, for every word start and end, the
   best total score with the cut there; the margin between the best
   position and the best one at least 50 ms away is the cut's
   confidence. The top three separated positions are the review
   candidates.
"""
import json, math, os, re, unicodedata
import numpy as np

from refine import load_audio, sung_forms, syllable_weight, SR
from markers import is_marker
from refine import silent

HOP = 0.01
NEG = -1e9

# ------------------------------------------------------------- tokens

_TOK = None


def _tokens():
    global _TOK
    if _TOK is None:
        from detect_ic import load_tokens
        toks = load_tokens()
        _TOK = (toks, {t: i for i, t in enumerate(toks)})
    return _TOK


# letters the sound model never writes: in the Dasam Banis and Rehraas (about 140 words spelled with ੱ) it wrote ੱ
# 0 times, so asking for one only buys a penalty. Set by the caller (banis.py) for texts that hold them.
UNHEARD = set("ੱ") if os.environ.get("GTS_UNHEARD") else set()


def tokenize(sung):
    """Greedy longest-piece tokenization of a sung form (same pieces and
    rule as stage 5). A space starts a new word piece (ੴ -> two words)."""
    toks, tid = _tokens()
    ids = []
    for part in unicodedata.normalize("NFC", sung).split():
        w = "".join(c for c in part if unicodedata.category(c)[0] in "LM" and c not in UNHEARD)
        pos, first = 0, True
        while pos < len(w):
            best, bl = None, 0
            for L in range(min(6, len(w) - pos), 0, -1):
                cand = ("▁" + w[pos:pos + L]) if first else w[pos:pos + L]
                if cand in tid:
                    best, bl = tid[cand], L
                    break
            if best is None:
                if first:
                    ids.append(tid["▁"]); first = False
                else:
                    pos += 1
                continue
            ids.append(best); pos += bl; first = False
    return ids


def spellings(sung, limit=6):
    """All ways to spell a sung form with the model's pieces, shortest
    first, at most `limit`, within one piece of the shortest. The model may
    fire any of them (ਦੁਖੁ as ▁ਦ ੁ ਖੁ, not only the longest match ▁ਦੁ ਖੁ),
    so the letter score takes the best."""
    from functools import lru_cache
    toks, tid = _tokens()
    out = [[]]
    for part in unicodedata.normalize("NFC", sung).split():
        w = "".join(c for c in part if unicodedata.category(c)[0] in "LM" and c not in UNHEARD)

        @lru_cache(maxsize=None)
        def rec(pos, fst):
            if pos >= len(w):
                return [()]
            res = []
            for L in range(min(6, len(w) - pos), 0, -1):
                cand = ("▁" + w[pos:pos + L]) if fst else w[pos:pos + L]
                if cand in tid:
                    res += [(tid[cand],) + r for r in rec(pos + L, False)]
            if not res:
                res = [(tid["▁"],) + r for r in rec(pos, False)] if fst else rec(pos + 1, False)
            return sorted(set(res), key=len)[:40]
        segs = rec(0, True) or [()]
        m = len(segs[0])
        segs = [list(x) for x in segs if len(x) <= m + 1][:limit]
        out = [o + sg for o in out for sg in segs][:limit]
    return [o for o in out if o]


# ------------------------------------------------------------ features

def _trim_level(wav):
    """Level in dB every 10 ms (rms over 30 ms) that the word-end trim reads. A stand-in wav
    of zeros (features loaded from a cache, timing.py) has no sound to measure: fail, so a
    run never goes on with the trim silently doing nothing."""
    if len(wav) and getattr(wav, "strides", (1,))[0] == 0:
        raise RuntimeError("end_trim: no audio to measure (stand-in wav); the feature cache must hold trim_db")
    import librosa
    r_ = librosa.feature.rms(y=np.ascontiguousarray(wav, dtype=np.float32), frame_length=480, hop_length=160, center=True)[0]
    return (20 * np.log10(np.maximum(r_, 1e-6))).astype(np.float32)


class Features:
    """10 ms feature lanes for one recording."""

    def __init__(self, wav, sr=SR):
        self.wav, self.sr = wav, sr
        self.trim_db = _trim_level(wav)
        hop, win = int(HOP * sr), int(0.04 * sr)
        n = max(1, (len(wav) - win) // hop)
        idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
        fr = wav[idx] * np.hanning(win)[None, :]
        spec = np.abs(np.fft.rfft(fr, n=1024, axis=1)) ** 2
        f = np.fft.rfftfreq(1024, 1 / sr)
        k3 = np.ones(3) / 3
        sm = lambda x: np.convolve(x, k3, mode="same")
        self.n = n
        self.v = sm(10 * np.log10(spec[:, (f >= 250) & (f <= 3500)].mean(1) + 1e-10))
        self.hf = sm(10 * np.log10(spec[:, (f >= 4000) & (f <= 7800)].mean(1) + 1e-10))
        self.lo = sm(10 * np.log10(spec[:, (f >= 60) & (f <= 400)].mean(1) + 1e-10))
        floor, loud = np.percentile(self.v, 5), np.percentile(self.v, 95)
        rng = loud - floor
        self.floor, self.loud = float(floor), float(loud)
        # periodicity: normalised autocorrelation peak, 80-400 Hz
        x = fr - fr.mean(1, keepdims=True)
        ac = np.fft.irfft(np.abs(np.fft.rfft(x, n=2048, axis=1)) ** 2, axis=1)[:, :sr // 70]
        ac = ac / (ac[:, :1] + 1e-9)
        lo_l, hi_l = sr // 400, sr // 80
        seg = ac[:, lo_l:hi_l]
        self.per = seg.max(1)
        self.f0 = sr / (lo_l + seg.argmax(1))
        lvl = (self.v - floor) / max(rng, 1e-6)
        self.lvl = np.clip(lvl, 0, 1.5)
        med = lambda b: np.r_[b[:2], np.median(np.stack([b[i:len(b) - 4 + i] for i in range(5)]), 0), b[-2:]] > 0.5
        self.voiced = med(((self.per > 0.45) & (lvl > 0.30)).astype(float))
        hf_floor, hf_loud = np.percentile(self.hf, 5), np.percentile(self.hf, 95)
        hlv = (self.hf - hf_floor) / max(hf_loud - hf_floor, 1e-6)
        self.hiss = med(((~self.voiced) & (hlv > 0.45) & (self.hf > self.v - 22)).astype(float))
        self.sil = med((lvl < 0.18).astype(float))
        self.breath = (~self.voiced) & (~self.hiss) & (~self.sil) & (lvl < 0.55)
        self.quiet = med((self.sil | self.breath).astype(float)) & ~self.voiced
        # spectral flux (positive log-spectral change), broadband 2-8 kHz
        ls = np.log(spec + 1e-10)
        d = np.diff(ls, axis=0, prepend=ls[:1])
        dp = np.maximum(d, 0)
        z = lambda a: (a - np.median(a)) / (np.percentile(a, 90) - np.median(a) + 1e-9)
        self.flux = z(dp.mean(1))
        hb = (f >= 2000) & (f <= 8000)
        fh = z(dp[:, hb].mean(1))
        # a burst: broadband jump right after a closure (low level before)
        closure = np.zeros(n)
        for s in (2, 3, 4):
            closure = np.maximum(closure, np.r_[np.ones(s), (lvl[:-s] < 0.35).astype(float)][:n])
        self.burst = np.clip(fh, 0, 4) / 4 * closure
        # hiss onset: 4-8 kHz rising over 30 ms
        rise = self.hf - np.r_[np.full(3, self.hf[0]), self.hf[:-3]]
        hs = self.hiss.astype(float)
        soon = np.maximum.reduce([np.r_[hs[s:], np.zeros(s)] for s in range(0, 4)])
        self.fric_on = np.clip(rise / 15.0, 0, 1) * (hlv > 0.35) * soon
        vf = self.voiced.astype(float)
        self.v_on = np.clip(np.r_[0, np.diff(sm(vf))] * 3, 0, 1)
        self.v_off = np.clip(-np.r_[0, np.diff(sm(vf))] * 3, 0, 1)
        # mid-vowel: voiced all around, little spectral change, steady pitch
        steady = np.ones(n, bool)
        for s in (-3, -2, -1, 1, 2, 3):
            steady &= np.roll(self.voiced, s)
        df0 = np.abs(np.log(self.f0 / np.roll(self.f0, 2)))
        self.mid = (steady & (self.flux < 0.3) & (df0 < 0.06)).astype(float)
        # quiet edges
        # quiet edges: sound starting out of quiet, sound going into quiet
        q = self.quiet.astype(float)
        qb = np.r_[0, q[:-1]]
        self.q_before = qb * (1 - q)          # start here: quiet before, sound now
        self.q_at = q * (1 - qb)              # end here: sound before, quiet now

    def t(self, i):
        return i * HOP

    def i(self, t):
        return int(min(self.n - 1, max(0, round(t / HOP))))


CACHE = None  # set to a dict to reuse posteriors and letter tables (tuning)


def posteriors(sess, wav, t0, t1):
    """IndicConformer token log-probs for [t0, t1): (logp [M, V], shift s)."""
    if CACHE is not None:
        key = ("lp", id(wav), round(t0, 2), round(t1, 2))
        if key not in CACHE:
            CACHE[key] = _posteriors(sess, wav, t0, t1)
        return CACHE[key]
    return _posteriors(sess, wav, t0, t1)


def _posteriors(sess, wav, t0, t1):
    from detect_ic import featurize
    seg = wav[int(t0 * SR):int(t1 * SR)]
    feats = featurize(seg)
    T = feats.shape[1]
    lp = sess.run(None, {"audio_signal": feats[None], "length": np.array([T], dtype=np.int64)})[0][0]
    return lp.astype(np.float64), (T * 0.01) / lp.shape[0]


def ctc_table(lp, ids, dmax, lead_pen=0.0, lead_free=2):
    """CTC log-likelihood of token sequence ids over model frames
    [A, A+d) for every start A and length d (1..dmax): array [M, dmax+1]."""
    M, V = lp.shape
    blank = V - 1
    L = len(ids)
    out = np.full((M, dmax + 1), NEG)
    if L == 0:
        cum = np.r_[0, np.cumsum(lp[:, blank])]
        for d in range(1, dmax + 1):
            A = np.arange(M - d + 1)
            out[A, d] = cum[A + d] - cum[A]
        return out
    ext = [blank]
    for t in ids:
        ext += [t, blank]
    S = len(ext)
    ext = np.array(ext)
    allow2 = np.zeros(S, bool)
    for s in range(2, S):
        allow2[s] = ext[s] != blank and ext[s] != ext[s - 2]
    alpha = np.full((M, S), NEG)
    A = np.arange(M)
    alpha[:, 0] = lp[A, blank]
    alpha[:, 1] = lp[A, ext[1]]
    out[:, 1] = np.logaddexp(alpha[:, S - 1], alpha[:, S - 2]) if S > 2 else alpha[:, S - 1]
    for d in range(2, dmax + 1):
        rows = A + d - 1
        ok = rows < M
        rows = np.minimum(rows, M - 1)
        e = lp[rows][:, ext]  # [M, S]
        a1 = np.r_['1', np.full((M, 1), NEG), alpha[:, :-1]]
        a2 = np.r_['1', np.full((M, 2), NEG), alpha[:, :-2]]
        a2[:, ~allow2] = NEG
        alpha = np.logaddexp(np.logaddexp(alpha, a1), a2) + e
        if lead_pen and d > lead_free:
            # blank before the first letter: a held sound before a word
            # belongs to the word before it
            alpha[:, 0] -= lead_pen
        val = np.logaddexp(alpha[:, S - 1], alpha[:, S - 2])
        out[:, d] = np.where(ok, val, NEG)
    return out


# --------------------------------------------------------------- search

W = dict(
    letter=1.0,     # CTC log-likelihood (per 40 ms frame, natural units)
    # dur was fitted to the owner's final timings (half the Angs fitted, the
    # other half checked) and kept because it breaks none of his ear checks.
    # The fit also wanted cut 8, sig_short 0.2 and gap_voiced 0.4; cut 8 broke
    # ਓਟ ਗਹੀ (heard as "o tagahi"), so those stay hand-set.
    dur=3.0,        # log-normal length prior (hand-set 6)
    sig_short=0.40, sig_long=0.60, sig_pause=1.10,
    cut=4.0,        # cut quality
    burst=1.0, fric=0.8, von=0.6, voff=0.8, quiet=0.8, mid=1.2,
    v4=1.0, v4_s=0.12,
    gap_voiced=0.8, gap_hiss=0.25,  # per 10 ms frame of voice/hiss in a gap
    min_len=0.08, max_len=4.5,
    core=0.04,      # voiced core (s)
    anchor=0.30,    # breath/silence run that splits a line (s); shorter runs read stop closures (ਜ in ਪੰਕਜੁ, ਦ in ਦੁਖੁ, ਚ in ਖਰਚੁ) as breaths
    lead=1.0,       # per 40 ms frame of blank before a word's first letter
    lead_nas=4.0,   # the same for a word that starts with a nasal or liquid
    inner=0.0,      # per unit of another word's start spike inside a span (off: hurt the finals)
    spell=1,        # >1: letter score takes the best of this many spellings (spellings)
    merge_ws=0,     # 1: letter score ignores the model's word-start mark (merge_word_start)
    nas_rise=0,     # 1: nasal/liquid starts move to the rise into the vowel after the spike
    repeat=0,       # 1: guess a line sung twice from a long last word (off: the only repeats are the ਵਾਹੁ ਵਾਹੁ refrain and SGGS's last line, both known)
    repeat_min=6.0,  # s: last word's V4 length that suggests a repeat (and > 4x expected)
    gap_sound=0.0,  # per 10 ms frame of any non-quiet sound left between words (ਖਰਚੁ's ਚੁ)
    lead_room=0.8,  # s: how far before V4's first word a line's search may start
    line_break=0.2,
    brk_room=0.3,
    end_trim=1,     # 1: word ends trimmed to where the body sound ends (as the test page)   # s: a line break closer than this to the line's window start is ignored
    sent_open=1,
    break_unvoiced=1,
    after_break=1,
    break_burst=0.6,
    piece_lead=4,
    glide_cut=1,
    dip_letters="ਵਯਮਨਣਗਜਡਦਬ",
    fast=0, fast_min_letter=0.06, fast_rmin=0.25, fast_rmax=5.0, fast_heard=0.0, fast_lead=0.2, fast_band=0.0, fast_lead_nas=1.0, fast_end_db=20.0, fast_resume=0.0, fast_cand=0, fast_cand_flux=1.5, fast_cand_bonus=0.0, fast_tail=0.0, fast_pause_start=1, fast_pause_min=0.12, fast_pause_reach=0.8, fast_closure_max=0.3, fast_no_silent_start=0, fast_pause_db=0.0, fast_breath_word=6, fast_orphan=1, fast_long_orphan=1, fast_breath_island=1, fast_breath_split=1, fast_split_flag=1, fast_own_len=1, fast_own_after=1, fast_own_margin=0.7, fast_onset=1, fast_hold_max=0.5, fast_pause_gap=0.0,
    fix=0, fix_pad=1.0, fix_grow=1.5, fix_min=0.25, fix_n=2, fix_v4=0.0, fix_v4s=0.8, fix_gain=0.0,
    break_back=3.0,  # s: how far before the next line's V4 start to look for the breath
    break_letter=2.0,  # weight of the next line's first letter right after a candidate breath  # s: quiet run between lines that closes a line's region (0: off)
    letter_cues=1,  # 1: start cues follow the word's first letter (first_class)
    hold=0.0,       # s: longest silence a word may hold before a stop letter inside it (ਚੱ|ਤ੍ਰ, ਨਮਸ|ਤ੍ਵੰ, ਅ|ਕ੍ਰਿਸੈ); 0 = off (inner_hold)
    hold_cost=0.0,  # per 40 ms model frame of that silence
    dip=1.0,        # level dip inside voicing (nasal / liquid onset: ਮ ਨ ਲ ਵ ...)
    closure=0,      # 1: a stop-initial word takes its closure (see closure_start)
)


CLOSURE_MAX = 0.25  # s: longest silent stop closure kept inside a word

# What a written word may be sung as, beyond its sung form: the letter
# score is the best of these (the model also knows the glyph ੴ).
VARIANTS = {
    "ਇਕ ਓਅੰਕਾਰ": ["ਇਕ ਓਅੰਕਾਰ", "ਏਕ ਓਅੰਕਾਰ", "ਇਕ ੴਕਾਰ", "ਏਕ ੴਕਾਰ", "ੴ", "ੴਕਾਰ"],
}


STOPS = set("ਕਖਗਘਚਛਜਝਟਠਡਢਤਥਦਧਪਫਬਭ")
SIBILANTS = set("ਸਸ਼ਖ਼ਜ਼ਫ਼ਹ")
NASALS = set("ਮਨਣਙਞਲਰਵਯੜਲ਼")


def first_class(sung):
    """stop / sib / nas / other, from the sung form's first letter."""
    if not sung:
        return "other"
    c = next((ch for ch in unicodedata.normalize("NFC", sung) if unicodedata.category(ch)[0] == "L"), "")
    if c in STOPS:
        return "stop"
    if c in SIBILANTS or sung.startswith(("ਸ਼", "ਖ਼", "ਜ਼", "ਫ਼")):
        return "sib" if not c in STOPS else "stop"
    if c in NASALS:
        return "nas"
    return "other"


def closure_start(F, i, back=0.18, fwd=0.10):
    """For a word that starts with a stop: the stop's closure belongs to
    it, so its start is where the level has fallen halfway from the vowel
    before into the closure. i: the search's start frame. Returns a new
    frame, or None when there is no closure close by."""
    lo, hi = max(1, i - int(back / HOP)), min(len(F.lvl) - 2, i + int(fwd / HOP))
    if hi <= lo:
        return None
    seg = F.lvl[lo:hi + 1]
    m = lo + int(np.argmin(seg))
    lmin = F.lvl[m]
    if lmin > 0.5:
        return None
    # the closure must be released: level comes back up within 120 ms
    if F.lvl[m:m + 13].max() < lmin + 0.25:
        return None
    p0 = max(0, m - int(0.25 / HOP))
    plateau = F.lvl[p0:m].max() if m > p0 else lmin
    if plateau < lmin + 0.25:
        return None
    half = (plateau + lmin) / 2
    j = m
    while j > p0 and F.lvl[j - 1] < half:
        j -= 1
    return j


def level_dip(F, side=(2, 7), depth_db=8.0):
    """A dip in level inside voiced sound: a frame that is the lowest within
    +-30 ms and sits under the louder of both sides by up to depth_db. This is
    what the onset of a nasal or liquid (ਮ ਨ ਲ ਵ ਰ) looks like between vowels,
    where there is no burst, hiss or quiet to cut at. 0..1 per frame."""
    if getattr(F, "_dip", None) is not None:
        return F._dip
    v = F.v
    n = len(v)
    lo_, hi_ = side
    pad = np.r_[np.full(hi_, v[0]), v, np.full(hi_, v[-1])]
    L = np.max(np.stack([pad[hi_ - k:hi_ - k + n] for k in range(lo_, hi_ + 1)]), 0)
    R = np.max(np.stack([pad[hi_ + k:hi_ + k + n] for k in range(lo_, hi_ + 1)]), 0)
    locmin = np.min(np.stack([pad[hi_ + k:hi_ + k + n] for k in range(-3, 4)]), 0) >= v - 1e-9
    d = np.minimum(L, R) - v
    F._dip = np.clip(d / depth_db, 0, 1) * locmin * (F.lvl > 0.3)
    return F._dip


_PAIRS = None


def merge_word_start(lp):
    """Sung Gurbani runs words together, so the model's word-start mark
    ("▁ਜੋ" against "ਜੋ") is a guess about word breaks, not about letters.
    Give each letter piece the summed probability of both forms, so the
    letter score sees the letter whichever way the model marked it."""
    global _PAIRS
    if _PAIRS is None:
        toks, tid = _tokens()
        _PAIRS = np.array([(i, tid[t[1:]]) for i, t in enumerate(toks)
                           if t.startswith("▁") and len(t) > 1 and t[1:] in tid], int)
    if not len(_PAIRS):
        return lp
    out = lp.copy()
    a, b = _PAIRS[:, 0], _PAIRS[:, 1]
    m = np.logaddexp(lp[:, a], lp[:, b])
    out[:, a] = m
    out[:, b] = m
    return out


def inner_hold(sung):
    """True when a stop letter (ਕ ਚ ਟ ਤ ਪ ...) or a doubled letter (ੱ) stands inside the word, after
    its first letter. The mouth closes for it, so slow singing goes silent there, inside the word."""
    seen = False
    for c in unicodedata.normalize("NFC", sung or ""):
        if seen and (c in STOPS or c == "\u0A71"):
            return True
        if unicodedata.category(c)[0] == "L" and c != "\u0A74":
            seen = True
    return False


def after_addak(sung):
    """For each piece of tokenize(sung): True when the letter it opens on is written doubled (ੱ before it):
    the spelling itself says the voice stops there."""
    toks, _ = _tokens()
    w = "".join(c for c in unicodedata.normalize("NFC", sung or "") if unicodedata.category(c)[0] in "LM")
    dbl, n = set(), 0
    for c in w:
        if c == "\u0A71":
            dbl.add(n)
        if c not in UNHEARD:
            n += 1
    out, pos = [], 0
    for t in tokenize(sung):
        out.append(pos in dbl); pos += len(toks[t].lstrip("\u2581"))
    return out


def drop_short_runs(m, max_s):
    """The mask without its runs of max_s or less."""
    out, i, need = m.copy(), 0, int(round(max_s / HOP))
    while i < len(m):
        j = i
        while j < len(m) and m[j]:
            j += 1
        if j > i and j - i <= need:
            out[i:j] = False
        i = max(j, i + 1)
    return out


def anchors_mask(F, a, b, run_s):
    """Frames in [a, b) inside a quiet run of run_s or more."""
    q = F.quiet[a:b]
    m = np.zeros(b - a, bool)
    i = 0
    need = int(round(run_s / HOP))
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]:
                j += 1
            # a silent hold that ends in a stop release is a closure inside
            # a word (ਕ ਪ ਤ ...), not a breath, unless it is long
            rel = F.burst[a + j - 1:a + j + 3].max() if a + j < len(F.burst) else 0.0
            closure = rel > 0.3 and (j - i) * HOP < CLOSURE_MAX
            if j - i >= need and not closure:
                m[i:j] = True
            i = j
        else:
            i += 1
    return m


class Line:
    """What the search needs for one line's region [a0, a1) (10 ms frames)."""

    def __init__(self, F, sess, words, sung, a0, a1, v4_starts, v4_ends, pause_after, pace, w):
        self.F, self.words, self.sung, self.w = F, words, sung, w
        self.pins = {}
        self.a0, self.a1 = a0, a1
        T = self.T = a1 - a0
        self.lp, shift = posteriors(sess, F.wav, a0 * HOP, a1 * HOP)
        if w["merge_ws"]:
            self.lp = merge_word_start(self.lp)
        self.ratio = shift / HOP  # 10 ms frames per model frame (~4)
        M = self.lp.shape[0]
        self.minlen = max(2, int(round(w["min_len"] / HOP)))
        self.maxlen = int(round(w["max_len"] / HOP))
        dmax_m = int(math.ceil(self.maxlen / self.ratio)) + 2
        self.ids = [tokenize(s) if s else [] for s in sung]
        self.ctc = []
        for s_ in sung:
            # a nasal or liquid onset has no pop or hiss to cut at; the model's
            # first-letter spike marks it, and the blank before it is the
            # release of the word before (its mukta, hiss or held vowel)
            lp_ = w["lead_nas"] if first_class(s_) == "nas" else w["lead"]
            key = ("ctc", id(self.lp), s_, dmax_m, lp_, w["spell"], w["piece_lead"])
            if CACHE is not None and key in CACHE:
                self.ctc.append(CACHE[key]); continue
            vs = VARIANTS.get(s_, [s_]) if s_ else [""]
            ids_list = []
            for v in vs:
                ids_list += (spellings(v, w["spell"]) if (v and w["spell"] > 1) else [tokenize(v)])
            # a merged first piece (▁ਵਿਚ) spikes at its end, so the word
            # gets about 120 ms before the spike for each extra letter in it
            toks_ = _tokens()[0]
            def _free(ids):
                if not ids or not w["piece_lead"]:
                    return 2
                nm = toks_[ids[0]].lstrip("▁") if ids[0] < len(toks_) else ""
                nl = sum(1 for c in nm if unicodedata.category(c)[0] in "LM")
                return 2 + int(w["piece_lead"]) * max(0, nl - 1)
            tabs = [ctc_table(self.lp, ids, dmax_m, lp_, _free(ids)) for ids in ids_list]
            self.ctc.append(np.maximum.reduce(tabs))
            if CACHE is not None:
                CACHE[key] = self.ctc[-1]
        blank = self.lp.shape[1] - 1
        # per-10ms blank score (gaps), spread over the 40 ms frame
        mfr = np.minimum((np.arange(T) / self.ratio).astype(int), M - 1)
        self.gap_letter = self.lp[mfr, blank] / self.ratio
        sl = slice(a0, a1)
        self.gapf = (w["letter"] * self.gap_letter
                     - w["gap_voiced"] * F.voiced[sl] - w["gap_hiss"] * F.hiss[sl]
                     - w["gap_sound"] * (~F.quiet[sl]).astype(float))
        self.anch = anchors_mask(F, a0, a1, w["anchor"])
        c = lambda x: np.r_[0, np.cumsum(x[sl].astype(float))]
        self.cv = c(F.voiced)
        self.cq = c(F.quiet)
        self.ca = np.r_[0, np.cumsum(self.anch.astype(float))]
        # a word with a stop letter inside may hold that letter's silence (w["hold"])
        self.held = [bool(w.get("hold")) and inner_hold(s_) for s_ in sung]
        self.ca_hold = np.r_[0, np.cumsum(drop_short_runs(self.anch, w["hold"]).astype(float))] if any(self.held) else self.ca
        # word-start evidence: the model marks a word's first letter with a
        # "▁" piece. A span that holds another word's start spike past its
        # own opening has swallowed the start of the next word (or the end
        # of the one before), so it pays for it.
        toks_, _ = _tokens()
        wsid = np.array([i for i, t in enumerate(toks_) if t.startswith("▁") and i < self.lp.shape[1] - 1])
        pws = np.exp(self.lp[:, wsid]).sum(1)
        first = np.r_[True, mfr[1:] != mfr[:-1]]
        ws10 = np.where(first, pws[mfr], 0.0)
        self.cws = np.r_[0, np.cumsum(ws10)]
        self.ws_prob = pws[mfr]
        self.lead_win = [int(round((0.12 if first_class(sg) == "stop" else 0.06) / HOP)) for sg in sung]
        # cut quality, pooled over +-10 ms
        pool = lambda x: np.maximum(np.maximum(x, np.roll(x, 1)), np.roll(x, -1))
        dip = pool(level_dip(F))
        pb, pf, pv = pool(F.burst), pool(F.fric_on), pool(F.v_on)
        base_s = w["von"] * pv + w["quiet"] * F.q_before - w["mid"] * F.mid
        qe = (w["voff"] * pool(F.v_off) + w["quiet"] * F.q_at + w["burst"] * pool(np.roll(F.burst, -1))
              - w["mid"] * F.mid)
        # a start cue only counts for a word whose first letter makes it:
        # a pop for a stop, a hiss onset for a sibilant, a level dip for a
        # nasal or liquid. A hiss or a vowel release that ends the word
        # before (the ਸ and its mukta in ਜਿਸ) is no place for the next word
        # to start.
        by_class = {
            "stop": base_s + w["burst"] * pb,
            "sib": base_s + w["fric"] * pf,
            "nas": base_s + w["dip"] * dip,
            "other": base_s,
        }
        if not w.get("letter_cues", 1):
            allc = base_s + w["burst"] * pb + w["fric"] * pf
            by_class = {c: allc for c in by_class}
        self.qsk = [w["cut"] * by_class[first_class(sg)][sl] for sg in sung]
        self.qs, self.qe = w["cut"] * base_s[sl], w["cut"] * qe[sl]
        self.exp = np.array([max(0.12, syllable_weight(s) * pace) if s else 0.0 for s in sung])
        self.sig_long = np.array([w["sig_pause"] if p else w["sig_long"] for p in pause_after])
        self.v4s = [None if v is None else (v / HOP - a0) for v in v4_starts]
        self.v4e = [None if v is None else (v / HOP - a0) for v in v4_ends]

    def span(self, k, a, d):
        """Score of word k over [a, a+d) for arrays a (local 10 ms frames)."""
        w = self.w
        b = a + d
        ok = (a >= 0) & (b <= self.T)
        a_ = np.clip(a, 0, self.T)
        b_ = np.clip(b, 0, self.T)
        if not self.sung[k]:
            # unsung (e.g. a set number that is not recited): zero length only
            return np.full(a.shape, NEG)
        A = (a_ / self.ratio).astype(int)
        B = np.ceil(b_ / self.ratio).astype(int)
        dm = np.clip(B - A, 1, self.ctc[k].shape[1] - 1)
        A = np.minimum(A, self.ctc[k].shape[0] - 1)
        letter = self.ctc[k][A, dm]
        sec = d * HOP
        r = math.log(sec / self.exp[k]) if self.exp[k] > 0 else 0.0
        sg = self.sig_long[k] if r > 0 else w["sig_short"]
        dur = -w["dur"] * r * r / (2 * sg * sg)
        cut = self.qsk[k][np.minimum(a_, self.T - 1)] + self.qe[np.minimum(b_, self.T - 1)]
        sc = w["letter"] * letter + dur + cut
        if w["inner"]:
            sc = sc - w["inner"] * (self.cws[b_] - self.cws[np.minimum(a_ + self.lead_win[k], b_)])
        if self.v4s[k] is not None:
            sc = sc + w["v4"] * np.exp(-((a_ - self.v4s[k]) * HOP / w["v4_s"]) ** 2)
        if self.v4e[k] is not None:
            sc = sc + w["v4"] * np.exp(-((b_ - self.v4e[k]) * HOP / w["v4_s"]) ** 2)
        # hard rules
        core = self.cv[b_] - self.cv[a_]
        quiet = self.cq[b_] - self.cq[a_]
        ca = self.ca_hold if self.held[k] else self.ca
        anch = ca[np.maximum(b_ - 1, a_)] - ca[np.minimum(a_ + 1, b_)]
        bad = (~ok) | (core * HOP < w["core"]) | (quiet > 0.5 * d) | (anch > 0)
        if k in self.pins:
            bad = bad | (np.abs(a - self.pins[k]) > 1)
        return np.where(bad, NEG, sc)

    def search(self):
        """Forward/backward semi-Markov DP. Returns starts, ends (local
        frames), total score, and per-word start/end score curves."""
        n, T = len(self.words), self.T
        # per word: search lengths up to ~4x expected (and the cap)
        lmax = [min(self.maxlen, max(int(1.2 / HOP), int(4.0 * e / HOP))) for e in self.exp]
        gapf = self.gapf
        G = np.full((n + 1, T + 1), NEG)   # words <k placed, free from a
        E = np.full((n, T + 1), NEG)       # word k ends at b
        argA = np.zeros((n, T + 1), int)
        G[0, 0] = 0.0
        for a in range(1, T + 1):
            G[0, a] = G[0, a - 1] + gapf[a - 1]
        band = getattr(self, "band", None)
        for k in range(n):
            smin, smax, emin, emax = band[k] if band and band[k] else (0, T, 0, T)
            b = np.arange(emin, emax + 1)
            Ek, Ak = E[k, emin:emax + 1], argA[k, emin:emax + 1]
            for d in range(max(self.minlen, emin - smax), min(lmax[k], emax - smin) + 1):
                a = b - d
                valid = (a >= smin) & (a <= smax)
                if not valid.any():
                    continue
                sc = np.where(valid, G[k, np.clip(a, 0, T)] + self.span(k, a, d), NEG)
                better = sc > Ek
                Ek[:] = np.where(better, sc, Ek)
                Ak[:] = np.where(better, a, Ak)
            g = G[k + 1]
            g[0] = E[k, 0]
            for a in range(1, T + 1):
                g[a] = max(E[k, a], g[a - 1] + gapf[a - 1])
        # backward
        Hg = np.full((n + 1, T + 1), NEG)  # words >=k, previous ended at b
        Hs = np.full((n, T + 1), NEG)      # word k starts at a
        tail = np.r_[np.cumsum(gapf[::-1])[::-1], 0.0]
        Hg[n] = tail
        for k in range(n - 1, -1, -1):
            smin, smax, emin, emax = band[k] if band and band[k] else (0, T, 0, T)
            a = np.arange(smin, smax + 1)
            Hk = Hs[k, smin:smax + 1]
            for d in range(max(self.minlen, emin - smax), min(lmax[k], emax - smin) + 1):
                b = a + d
                valid = (b >= emin) & (b <= emax)
                if not valid.any():
                    continue
                sc = np.where(valid, self.span(k, a, d) + Hg[k + 1, np.clip(b, 0, T)], NEG)
                Hk[:] = np.maximum(Hk, sc)
            h = Hg[k]
            h[T] = Hs[k, T]
            for x in range(T - 1, -1, -1):
                h[x] = max(Hs[k, x], gapf[x] + h[x + 1])
        total = float(Hg[0, 0])
        # traceback
        ends, starts = [0] * n, [0] * n
        b = int(np.argmax(E[n - 1] + tail))
        for k in range(n - 1, -1, -1):
            ends[k] = b
            a = int(argA[k, b])
            starts[k] = a
            if k:
                # previous word ends at the best b' <= a with gap up to a
                cand = np.arange(a + 1)
                gs = E[k - 1, :a + 1] + np.r_[np.cumsum(gapf[:a][::-1])[::-1], 0.0]
                b = int(cand[np.argmax(gs)])
        Sstart = G[:n] + Hs                 # [n, T+1]
        Send = E + Hg[1:]
        return starts, ends, total, Sstart, Send


class _FastLine:
    """What the steps after the search read from a Line, for the quick pass."""

    def __init__(self, F, a0, a1, sung, pace, w):
        sl = slice(a0, a1)
        self.T = a1 - a0
        self.minlen = max(2, int(round(w["min_len"] / HOP)))
        self.exp = np.array([max(0.12, syllable_weight(s) * pace) if s else 0.0 for s in sung])
        c = lambda x: np.r_[0, np.cumsum(x[sl].astype(float))]
        self.cv = c(F.voiced)
        self.cq = c(F.quiet)
        self.anch = anchors_mask(F, a0, a1, w["anchor"])
        self.ws_prob = np.zeros(self.T)


def curve_candidates(curve, best_i, total, sep=5, k=3):
    """Top-k separated maxima of a score curve and the margin of the best
    over the best position at least sep frames away."""
    c = curve.copy()
    far = c.copy()
    far[max(0, best_i - sep):best_i + sep + 1] = NEG
    margin = float(total - far.max()) if far.max() > NEG / 2 else 99.0
    out = []
    for _ in range(k):
        i = int(np.argmax(c))
        if c[i] <= NEG / 2:
            break
        out.append((i, float(total - c[i])))
        c[max(0, i - sep):i + sep + 1] = NEG
    return margin, out


# ------------------------------------------------------------------ job

def _pause_after(word):
    return word.rstrip().endswith((";", ",", ".", "।"))


def _toks(L):
    return [x["word"] for x in L["words"]]


# The only unwritten refrain in SGGS: written once after the first pauri of
# the Vaar on Angs 947-956, sung after every pauri. (The other repeat, SGGS's
# last line sung again on Ang 1430, is plan_repeats.)
WAAHO = "ਵਾਹੁ ਵਾਹੁ ਸਚੇ ਪਾਤਿਸਾਹ"


def find_refrains(data, prev_angs=()):
    """Lines after which the reciter sings a Vaar's refrain that is not
    written there: {line index: [refrain words]}. Only the ਵਾਹੁ ਵਾਹੁ ਸਚੇ
    ਪਾਤਿਸਾਹ refrain counts; any other ਰਹਾਉ line is never inserted.

    A Vaar may write its refrain once (ਵਾਹੁ ਵਾਹੁ ਸਚੇ ਪਾਤਿਸਾਹ ਤੂ ਸਚੀ ਨਾਈ
    ॥੧॥ ਰਹਾਉ); it is then sung after every pauri. A pauri ends at the line
    of its ਪਉੜੀ section whose closing marker has a number. The refrain is
    the nearest ਰਹਾਉ line before it, back to the Vaar's title. prev_angs:
    earlier jobs' data, nearest first, to carry the refrain and the open
    section across pages. The audio decides in the search whether the
    refrain is really there: unsung refrain words collapse to the
    smallest spans in the gap."""
    seq = [(None, L) for L in reversed(data["lines"])]
    pool = []
    for d in prev_angs:
        pool += [L for L in reversed(d["lines"])]

    def back(lines_before):
        refrain, section = None, None
        for L in lines_before:
            t = _toks(L)
            if not t:
                continue
            # a shabad's closing marker (॥੪॥੨॥: verse and shabad numbers) ends
            # the search: a ਰਹਾਉ before it belongs to another shabad
            if is_marker(t[-1]) and len(re.findall("[੦-੯]+", t[-1])) >= 2:
                break
            j = " ".join(t)
            if section is None:
                if t[0].startswith("ਪਉੜੀ"):
                    section = "pauri"
                elif t[0].startswith(("ਸਲੋਕ", "ਸਲੋਕੁ")) or "ਵਾਰ" in t:
                    section = "other"
            if "ਰਹਾਉ" in t and refrain is None:
                k = next((i for i, x in enumerate(t) if is_marker(x)), None)
                refrain = [x for x in t[:k] if not is_marker(x)] if k else None
            # the Vaar's title (the word ਵਾਰ itself, not ਅਸਵਾਰੁ) ends it
            if "ਵਾਰ" in t and len(t) <= 8:
                break
            if refrain and section:
                break
        return refrain, section

    out = {}
    lines = data["lines"]
    # cheap gate: the refrain must be written on this Ang or the ones before
    WAAHO_SEEN = any(WAAHO in " ".join(_toks(L)).replace(";", "")
                     for L in list(lines) + pool)
    for li, L in enumerate(lines):
        t = _toks(L)
        while t and t[-1] in ("ਸੁਧੁ", "ਸੁਧ"):  # editorial note after the last pauri
            t = t[:-1]
        if not t or not is_marker(t[-1]) or not any(c in "੦੧੨੩੪੫੬੭੮੯" for c in t[-1]):
            continue
        if "ਰਹਾਉ" in t:
            continue
        if not WAAHO_SEEN:
            break
        before = list(reversed(lines[:li])) + pool
        refrain, section = back(before)
        if refrain and section == "pauri" and \
                " ".join(refrain).replace(";", "").startswith(WAAHO):
            out[li] = refrain
    return out


def plan_repeats(data, rules):
    """Repeats that V4 hid by stretching a word. Returns (data, {line index:
    {"words": [...], "span": (t0, t1)}}).

    When a line's last word runs far past its length, the extra sound is
    either the following lines sung earlier than V4 placed them (their V4
    spans then hold the second singing), as at the end of SGGS where the
    last two lines are sung twice, or this line sung again. If the
    stretch matches the following lines up to the next numbered verse
    marker, those lines are moved onto the stretch and their V4 spans become
    a repeat for that marker. The line's own repeat is left to align_job."""
    d = json.loads(json.dumps(data))
    lines = d["lines"]
    rates = []
    sp_all = []
    for L in lines:
        sp = [x for x in L["words"] if not silent(x) and x.get("start") is not None]
        sp_all.append(sp)
        sg = sung_forms(sp, rules) if sp else []
        for x, s_ in zip(sp, sg):
            wt = syllable_weight(s_) if s_ else 0
            if wt > 0 and 0.1 < x["end"] - x["start"] < 3:
                rates.append((x["end"] - x["start"]) / wt)
    pace = float(np.median(rates)) if rates else 0.25
    out = {}
    for li, sp in enumerate(sp_all):
        if not sp:
            continue
        last = sp[-1]
        sg = sung_forms(sp, rules)
        e_last = max(0.3, syllable_weight(sg[-1]) * pace) if sg[-1] else 0.5
        own_end = last["start"] + 1.5 * e_last
        stretch = last["end"] - own_end
        if stretch < max(6.0, 3 * e_last):
            continue
        grp = []
        for lj in range(li + 1, len(lines)):
            if sp_all[lj]:
                grp.append(lj)
            t = [x["word"] for x in lines[lj]["words"]]
            if t and is_marker(t[-1]) and any(c in "੦੧੨੩੪੫੬੭੮੯" for c in t[-1]):
                break
        if not grp:
            continue
        g0 = sp_all[grp[0]][0]["start"]
        g1 = sp_all[grp[-1]][-1]["end"]
        G = g1 - g0
        if not (0.6 < (stretch + (g0 - last["end"])) / max(G, 1e-6) < 1.5):
            continue
        delta = own_end + 0.3 - g0
        for lj in grp:
            for x in lines[lj]["words"]:
                if x.get("start") is not None:
                    x["start"] = round(x["start"] + delta, 2)
                    x["end"] = round(x["end"] + delta, 2)
        last["end"] = round(own_end, 2)
        words = []
        for lj in grp:
            words += [s_ for s_ in sung_forms(sp_all[lj], rules) if s_]
        out[grp[-1]] = {"words": words, "span": (round(g0, 2), round(g1, 2))}
    return d, out


def _trim_end(lv, s, e, db=20.0, minrun=0.05, pad=0.02):
    """Where a word's body sound ends: the last 10 ms frame within db of its loud level (80th
    percentile), when at least minrun of quieter sound follows inside the word."""
    i0, i1 = int(round(s / 0.01)), int(round(e / 0.01))
    if i1 - i0 < 8:
        return e
    seg = lv[i0:i1]
    idx = np.nonzero(seg >= np.percentile(seg, 80) - db)[0]
    if not len(idx) or (len(seg) - 1 - idx[-1]) < int(minrun / 0.01):
        return e
    ne = round(float((i0 + idx[-1] + 1) * 0.01 + pad), 2)
    return ne if ne - s >= 0.08 else e


def align_job(data, wav, sess, rules, w=None, v4=None, sentinel=True, report_curves=True, pins=None, F=None, refrains=None, stem=None):
    """Align every line of one job. data: the V4 final (app_data shape).
    pins: {(line index, word index): start} from a person (overrides);
    those starts are kept. Returns (new_data, report)."""
    w = dict(W, **(w or {}))
    pins = pins or {}
    F = F if F is not None else Features(wav)
    d = json.loads(json.dumps(data))
    from rules.reading import annotate
    annotate(d, rules.__name__.rsplit('.', 1)[-1], stem=stem)  # what is read: the reading layer
    lines = d["lines"]
    spoken = []
    for L in lines:
        sp = [k for k, x in enumerate(L["words"]) if not silent(x) and x.get("start") is not None]
        spoken.append(sp)
    # Ang pace from V4 (seconds per weight unit), robust median per line
    rates = []
    sungs = []
    for L, sp in zip(lines, spoken):
        sg = sung_forms(L["words"], rules)
        sungs.append(sg)
        # the sung form rides on a word whose written form is not what is sung
        # (੫ → ਪੰਜਵਾ, ਮਃ → ਮਹਲਾ, ੴ → ਇਕ ਓਅੰਕਾਰ), for readers that follow a voice
        for x, f in zip(L["words"], sg):
            if f and f != x["word"].rstrip(".;,"):
                x["sung"] = f
        for k in sp:
            x = L["words"][k]
            wt = syllable_weight(sg[k]) if sg[k] else 0
            if wt > 0 and x["end"] - x["start"] > 0.1:
                rates.append((x["end"] - x["start"]) / wt)
    ang_pace = float(np.median(rates)) if rates else 0.25
    report = {"lines": [], "weights": w, "ang_pace": ang_pace}
    prev_end = 0.0
    prev_brk = None
    prev_sent = None
    total_T = len(wav) / SR
    for li, (L, sp) in enumerate(zip(lines, spoken)):
        if not sp:
            report["lines"].append(None)
            continue
        ws = [L["words"][k] for k in sp]
        sung = [sungs[li][k] for k in sp]
        nref = 0
        rep = None
        if w["repeat"] and not (refrains and li in refrains):
            # a line sung again where Gurbani (or a section) ends: V4 stretched
            # the last word over the second singing. The words are placed on
            # the first singing and the repeat goes to the verse marker.
            lastw = ws[-1]
            e_last = max(0.3, syllable_weight(sung[-1]) * ang_pace) if sung[-1] else 0.5
            if lastw["end"] - lastw["start"] > max(w["repeat_min"], 4 * e_last) and any(
                    silent(x) for x in L["words"]):
                rep = [x for x in sung if x]
                rep_end = lastw["end"]
                lastw["end"] = round(lastw["start"] + 1.5 * e_last, 2)
        refr_li = (refrains or {}).get(li) or rep
        rspan = None
        if isinstance(refr_li, dict):
            rspan, refr_li = refr_li["span"], refr_li["words"]
        if refr_li:
            # the refrain sung after this pauri belongs to its closing marker:
            # each refrain word rides as an extra word between the last
            # written word and the next line, so the last word keeps only
            # its own sound
            mk = max(k for k, x in enumerate(L["words"]) if silent(x))
            # the refrain is sung right after the marker: a written word after
            # it (ਸੁਧੁ closing a Vaar) is sung after the refrain
            pos = sum(1 for k in sp if k < mk)
            tail = ws[pos:]
            t_end = ws[pos - 1]["end"]
            t_next = None
            for lj in range(li + 1, len(lines)):
                if spoken[lj]:
                    t_next = lines[lj]["words"][spoken[lj][0]]["start"]
                    break
            t_next = t_next if t_next is not None else t_end + 1.5 * len(refr_li) + 1.0 * len(tail)
            if rspan is not None:
                t_end, t_next = max(t_end, rspan[0]), rspan[1]
            t_ref = max(t_end + 0.2 * len(refr_li), t_next - 1.0 * len(tail))
            step = max(0.2, (t_ref - t_end) / len(refr_li))
            rws = [{"word": rw, "start": round(t_end + j * step, 2), "end": round(t_end + (j + 1) * step, 2), "_ref": mk}
                   for j, rw in enumerate(refr_li)]
            for j, x in enumerate(tail):   # V4's guess for the tail moves after the refrain
                x["start"], x["end"] = round(t_ref + j * 1.0, 2), round(t_ref + (j + 1) * 1.0, 2)
            ws = ws[:pos] + rws + tail
            sung = sung[:pos] + list(refr_li) + sung[pos:]
            sp = sp[:pos] + [mk] * len(refr_li) + sp[pos:]
            nref = len(refr_li)
        v4s = [x["start"] for x in ws]
        v4e = [x["end"] for x in ws]
        pa = [_pause_after(x["word"]) for x in ws]
        pa[-1] = True
        # sentinel: next line's first spoken word, so it can claim its sound
        nxt = None
        for lj in range(li + 1, len(lines)):
            if spoken[lj]:
                nxt = (lj, spoken[lj])
                break
        t0 = max(prev_end, ws[0]["start"] - w["lead_room"])
        if prev_brk is not None and prev_brk[1] < ws[0]["start"]:
            t0 = max(prev_end, min(t0, prev_brk[1] - 0.05))
        if prev_brk is not None and w["after_break"]:
            # a line starts after the breath that closed the line before
            t0 = max(t0, prev_brk[1] - 0.05)
        # the line before already found this line's first word (its sentinel):
        # V4's start can be late by a whole word, so the search opens there
        if w["sent_open"] and prev_sent is not None and prev_sent < t0 + w["lead_room"]:
            t0 = max(prev_end, min(t0, prev_sent - 0.1))
        # line break: reciters breathe between lines. The longest quiet run
        # near V4's line boundary closes this line's region, so the last word
        # cannot reach over the breath into the next line (and the next
        # line's first word cannot take this line's tail).
        brk = None
        if nxt and w["line_break"]:
            nstart = lines[nxt[0]]["words"][nxt[1][0]]["start"]
            b_v4 = 0.5 * (ws[-1]["end"] + nstart)
            lo_, hi_ = F.i(min(ws[-1]["end"] - 1.2, nstart - w["break_back"])), F.i(nstart + 0.5)
            lo_ = max(lo_, F.i(ws[-1]["start"] + 0.3))
            q = F.quiet[lo_:hi_]
            runs, i = [], 0
            while i < len(q):
                if q[i]:
                    j = i
                    while j < len(q) and q[j]:
                        j += 1
                    if (j - i) * HOP >= w["line_break"]:
                        runs.append((i, j))
                    i = j
                else:
                    i += 1
            if w["break_unvoiced"]:
                # an inhale is often hiss-like (noise, unvoiced) with only a
                # little silence in it; take the stretch from its first to
                # its last quiet frame when no voicing interrupts it
                uv = ~F.voiced[lo_:hi_]
                # a voicing blip of 50 ms or less does not end an inhale
                k_ = 0
                while k_ < len(uv):
                    if not uv[k_]:
                        m_ = k_
                        while m_ < len(uv) and not uv[m_]:
                            m_ += 1
                        if k_ > 0 and m_ < len(uv) and (m_ - k_) * HOP <= 0.05:
                            uv[k_:m_] = True
                        k_ = m_
                    else:
                        k_ += 1
                qb = q
                i = 0
                while i < len(uv):
                    if uv[i]:
                        j = i
                        while j < len(uv) and uv[j]:
                            j += 1
                        idx = np.nonzero(qb[i:j])[0]
                        if len(idx):
                            c0, c1 = i + int(idx[0]), i + int(idx[-1]) + 1
                            if (c1 - c0) * HOP >= w["line_break"] and qb[c0:c1].mean() >= 0.4 and (c0, c1) not in runs:
                                runs.append((c0, c1))
                        i = j
                    else:
                        i += 1
            if runs:
                # the next line starts after its breath with its own first
                # letter: prefer the run that the model's start of that
                # letter follows; V4's boundary is only a weak guide (it can
                # be off by a whole word, as at Ang 1356 line 24)
                nfirst = sungs[nxt[0]][nxt[1][0]] or ""
                ids = set()
                for sp_ in (spellings(nfirst, 6) if nfirst else []):
                    ids.add(sp_[0])
                toks_, tid_ = _tokens()
                for t_ in list(ids):
                    nm = toks_[t_]
                    alt = nm[1:] if nm.startswith("▁") else "▁" + nm
                    if alt in tid_:
                        ids.add(tid_[alt])
                plp, psh = posteriors(sess, F.wav, lo_ * HOP, hi_ * HOP + 0.6)
                pfirst = np.exp(plp[:, sorted(ids)]).sum(1) if ids else np.zeros(len(plp))

                def score(r):
                    t_end = (lo_ + r[1]) * HOP
                    m0 = int((t_end - lo_ * HOP) / psh)
                    m1 = int((t_end + 0.45 - lo_ * HOP) / psh) + 1
                    pf = float(pfirst[max(0, m0):max(m0 + 1, m1)].max()) if m1 > m0 else 0.0
                    centre = (lo_ + 0.5 * (r[0] + r[1])) * HOP
                    return (r[1] - r[0]) * HOP + w["break_letter"] * pf - 0.3 * abs(centre - b_v4)
                best = max(runs, key=score)
                b0, b1 = lo_ + best[0], lo_ + best[1]
                # a stop that opens the next line (ਕ ਪ ਤ ...) is a silent
                # closure and a pop, and its release can read as breath: the
                # breath ends just before the first strong pop late in it,
                # so the word keeps its pop
                if w["break_burst"]:
                    need_ = int(round(w["line_break"] / HOP))
                    lo_j = max(b0 + need_, b1 - int(round(0.3 / HOP)))
                    j_ = min(b1 + 2, len(F.burst) - 1)
                    while j_ >= lo_j and F.burst[j_] < w["break_burst"]:
                        j_ -= 1
                    if j_ >= lo_j:
                        while j_ - 1 >= lo_j and F.burst[j_ - 1] >= w["break_burst"]:
                            j_ -= 1
                        b1 = min(b1, j_ - 2)
                brk = (b0 * HOP, b1 * HOP)
        # a breath that closes before the line's window has room to open
        # (a short title line such as ਅਸਟਪਦੀ or ਪਉੜੀ whose audio the line
        # before already reached into) is not this line's break: the next
        # line's first word bounds it instead, so the window is never empty
        if brk is not None and brk[0] - t0 < w["brk_room"]:
            brk = None
        if nxt and sentinel and brk is None:
            nw = lines[nxt[0]]["words"]
            sk = nxt[1][0]
            ws_s = ws + [nw[sk]]
            sung_s = sung + [sungs[nxt[0]][sk]]
            v4s_s, v4e_s = v4s + [nw[sk]["start"]], v4e + [nw[sk]["end"]]
            pa_s = pa + [True]
            t1 = min(total_T, max(nw[sk]["end"], ws[-1]["end"] + 1.0) + 0.5)
            if len(nxt[1]) > 1:
                t1 = min(t1, max(nw[nxt[1][1]]["start"], nw[sk]["end"]) + 0.3)
        else:
            ws_s, sung_s, v4s_s, v4e_s, pa_s = ws, sung, v4s, v4e, pa
            t1 = min(total_T, ws[-1]["end"] + 2.0) if brk is None else brk[0] + 0.05
        a0, a1 = F.i(t0), F.i(t1)
        # pass 1 with the line's V4 pace, pass 2 with the phrase pace
        wt = [syllable_weight(s) if s else 0 for s in sung]
        v4dur = sum(max(0.0, x["end"] - x["start"]) for x in ws)
        pace = min(max(v4dur / max(sum(wt), 1e-6), 0.6 * ang_pace), 1.8 * ang_pace)
        fast = None
        if w["fast"] and not any((li, x) in pins for x in sp):
            import fastalign
            fast = fastalign.fast_line(F, sess, sung_s, a0, a1, pace, w)
        if fast is not None and w["fast_band"] and fast.get("starts") is not None:
            fast_band = True
        else:
            fast_band = False
        if fast is not None and fast["ok"] and not w["fast_band"]:
            # the quick pass is sure of every word: no full search
            Lx = _FastLine(F, a0, a1, sung_s, pace, w)
            starts, ends = fast["starts"], fast["ends"]
            total, Ss, Se = 0.0, None, None
            n = len(ws)
            dp_starts, dp_ends = list(starts), list(ends)
            fast_used = True
        else:
            fast_used = False
        if not fast_used:
          Lx = Line(F, sess, ws_s, sung_s, a0, a1, v4s_s, v4e_s, pa_s, pace, w)
          if fast_band:
              # v5's scoring, searched only within a band around the quick
              # pass's cuts
              B_ = int(round(w["fast_band"] / HOP))
              T_ = a1 - a0
              Lx.band = [(max(0, fast["starts"][k] - B_), min(T_, fast["starts"][k] + B_),
                          max(0, fast["ends"][k] - B_), min(T_, fast["ends"][k] + B_)) if sung_s[k] else None
                         for k in range(len(sung_s))]
          Lx.pins = {k: int(round(pins[(li, x)] / HOP)) - a0 for k, x in enumerate(sp) if (li, x) in pins}
          starts, ends, total, Ss, Se = Lx.search()
          # phrase pace: split the chosen spans at anchors
          n = len(ws)
          groups, cur = [], [0]
          for k in range(1, n):
              gap = Lx.anch[ends[k - 1]:starts[k]].any() if starts[k] > ends[k - 1] else False
              if gap:
                  groups.append(cur); cur = [k]
              else:
                  cur.append(k)
          groups.append(cur)
          exp2 = Lx.exp.copy()
          for g in groups:
              dur = sum((ends[k] - starts[k]) * HOP for k in g)
              wsum = sum(wt[k] for k in g)
              if wsum > 0 and len(g) >= 2:
                  p2 = min(max(dur / wsum, 0.6 * pace), 1.6 * pace)
                  for k in g:
                      exp2[k] = max(0.12, wt[k] * p2)
          Lx.exp[:n] = exp2[:n]
          starts, ends, total, Ss, Se = Lx.search()
          dp_starts, dp_ends = list(starts), list(ends)
        # a nasal or liquid onset (ਮ ਨ ਵ ਲ ...) is heard where the sound
        # opens into the vowel: the steepest rise in level just after the
        # model's word-start spike. Before it is still the word before (its
        # vowel or mukta); "ਆ ਮਿਤ੍ਰਾ" must not become "ਆਮਿਤ੍ਰਾ".
        if w["nas_rise"]:
            ws_p = Lx.ws_prob
            for k in range(1, n):
                if first_class(sung[k]) != "nas" or pins.get((li, sp[k])) is not None:
                    continue
                s0 = starts[k]
                lo, hi = max(0, s0 - 5), min(Lx.T - 1, s0 + 15)
                if hi <= lo:
                    continue
                spk = lo + int(np.argmax(ws_p[lo:hi]))
                if ws_p[spk] < 0.3:
                    continue
                g0 = a0 + spk
                seg = F.v[g0:g0 + 9]
                if len(seg) < 4:
                    continue
                slope = seg[2:] - seg[:-2]
                j = int(np.argmax(slope))
                if slope[j] < 2.0:
                    continue
                new_s = spk + j + 1
                if new_s <= s0 or ends[k] - new_s < Lx.minlen:
                    continue
                if ends[k - 1] >= s0 - 1:
                    ends[k - 1] = new_s
                starts[k] = new_s
        # stop-initial words take their closure (and the cut moves with it
        # when the word before ends there)
        for k in range(n if w["closure"] else 0):
            if pins.get((li, sp[k])) is not None:
                continue
            first = next((c for c in sung[k] if unicodedata.category(c)[0] == "L"), "") if sung[k] else ""
            if first not in STOPS:
                continue
            j = closure_start(F, a0 + starts[k])
            if j is None:
                continue
            j -= a0
            lo = (starts[k - 1] + Lx.minlen) if k else 0
            if j == starts[k] or j < lo or ends[k] - j < Lx.minlen:
                continue
            if k and j < ends[k - 1]:
                ends[k - 1] = j
            starts[k] = j
        # a glide or nasal (ਵ ਯ ਮ ਨ ਣ) sung straight on from the word before
        # has no pop or silence: its consonant is a dip in level inside
        # continuous voicing, and the word is heard from the bottom of that
        # dip (your timings of ਵਾਵਣਹਾਰੇ, ਮਿਤ੍ਰਾ, ਮਹਲਾ, ਮੇਰੇ sit there). The
        # model marks the letter where it opens into its vowel, a little
        # later. Without this the word before ends with the consonant ("ਕੀ
        # ਵਾਰ" heard as "ਕੀਵ ਵਾਰ").
        for k in range(1, n if w["glide_cut"] else 0):
            if not sung[k] or sung[k][0] not in w["dip_letters"] or pins.get((li, sp[k])) is not None:
                continue
            if ends[k - 1] != starts[k]:
                continue
            g1 = a0 + starts[k]
            g0 = g1 - int(round(0.2 / HOP))
            g2 = g1 + int(round(0.2 / HOP))
            seg = F.v[g0:g2 + 1]
            if len(seg) < 10 or not F.voiced[g0:g2 + 1].all():
                continue
            # the dip nearest the cut: local minima at least 2 dB below the
            # level on both sides within 100 ms
            here = g1 - g0
            mins = []
            for j in range(1, len(seg) - 1):
                l_ = seg[max(0, j - 10):j]
                r_ = seg[j + 1:j + 11]
                if seg[j] <= seg[max(0, j - 5):j + 6].min() and min(l_.max(), r_.max()) - seg[j] >= 2.0:
                    mins.append(j)
            if not mins:
                continue
            jm = min(mins, key=lambda j: abs(j - here))
            jc = jm
            while jc + 1 < len(seg) and seg[jc + 1] <= seg[jm] + 0.5:
                jc += 1
            new_s = g0 + jc - a0
            if new_s - starts[k - 1] < Lx.minlen or ends[k] - new_s < Lx.minlen or new_s == starts[k]:
                continue
            ends[k - 1] = new_s
            starts[k] = new_s
        out = []
        for k in range(n):
            if Ss is None:
                ms, cs, me, ce = 9.0, [], 9.0, []
            else:
                ms, cs = curve_candidates(Ss[k], dp_starts[k], total)
                me, ce = curve_candidates(Se[k], dp_ends[k], total)
            out.append(dict(k=sp[k], word=ws[k]["word"], sung=sung[k],
                            start=round((a0 + starts[k]) * HOP, 2), end=round((a0 + ends[k]) * HOP, 2),
                            v4=[ws[k]["start"], ws[k]["end"]], exp=round(float(Lx.exp[k]), 2),
                            margin_start=round(ms, 2), margin_end=round(me, 2),
                            closure=round((starts[k] - dp_starts[k]) * HOP, 2),
                            cand_start=[(round((a0 + i) * HOP, 2), round(c, 2)) for i, c in cs],
                            cand_end=[(round((a0 + i) * HOP, 2), round(c, 2)) for i, c in ce],
                            quiet_frac=round(float((Lx.cq[ends[k]] - Lx.cq[starts[k]]) / max(1, ends[k] - starts[k])), 2),
                            voiced_frac=round(float((Lx.cv[ends[k]] - Lx.cv[starts[k]]) / max(1, ends[k] - starts[k])), 2)))
        for o, x in zip(out, ws):
            if "_ref" in x:
                o["refrain"] = True
                continue
            x["start"], x["end"] = o["start"], o["end"]
        if nref:
            mx = L["words"][next(o["k"] for o in out if o.get("refrain"))]
            rs = [o for o in out if o.get("refrain")]
            mx["start"], mx["end"] = rs[0]["start"], rs[-1]["end"]
            mx["sung"] = " ".join(refr_li)
        prev_end = out[-1]["end"]
        prev_brk = brk
        prev_sent = (a0 + starts[n]) * HOP if len(starts) > n else None
        report["lines"].append(dict(line=li + 1, words=out, total=round(total, 2), pace=round(pace, 3), path="fast" if fast_used else ("v5 band" if fast_band else "v5") if (not w["fast"] or fast_band) else ("v5" if not w["fast"] else "v5 (fast unsure: " + ", ".join(f"{sung_s[k] if k >= 0 else 'line'} {'/'.join(b)}" for k, b in (fast or {}).get("why", [])) + ")"),
                                    region=[round(t0, 2), round(t1, 2)]))
    if w["end_trim"]:
        # a word ends where its body sound ends: the level falls 20 dB below the word's loud
        # level and stays down 50 ms (the test page's trim, so the data plays what Karam
        # ticks). Done after every line is placed, so no window moves
        lvl = getattr(F, "trim_db", None)
        if lvl is None:
            lvl = _trim_level(wav)
        for L, rl in zip(lines, report["lines"]):
            for o in (rl or {}).get("words", []):
                if o.get("refrain"):
                    continue
                e = _trim_end(lvl, o["start"], o["end"])
                if e < o["end"]:
                    o["end"] = e
                    L["words"][o["k"]]["end"] = e
    _park(lines)
    return d, report



def fix_line_cuts(data, sess, rules, F, w=None, only=None, skip=(), log=None):
    """Line-break fix-up. V4's line cuts come from one letter-only pass and
    can slide a whole word. For each line break, the last two words of the
    line and the first two of the next are placed by the same search as
    words (letters, lengths, breaths, cut cues) in a few seconds around V4's
    guess, with no pull toward V4; if a word reaches the window's edge the
    window grows once. Where the cut moved, those four words' times become
    the seeds for the word search. data is changed in place.
    only: line indices li whose break (li, next) to fix; skip: line indices
    to leave alone (refrains, repeats)."""
    w = dict(W, **(w or {}))
    lines = data["lines"]
    spoken = [[k for k, x in enumerate(L["words"]) if not silent(x) and x.get("start") is not None]
              for L in lines]
    sungs = [sung_forms(L["words"], rules) for L in lines]
    rates = []
    for L, sp, sg in zip(lines, spoken, sungs):
        for k in sp:
            x = L["words"][k]
            wt = syllable_weight(sg[k]) if sg[k] else 0
            if wt > 0 and x["end"] - x["start"] > 0.1:
                rates.append((x["end"] - x["start"]) / wt)
    pace = float(np.median(rates)) if rates else 0.25
    total_T = len(F.wav) / SR
    moved = {}
    for li in range(len(lines)):
        if only is not None and li not in only:
            continue
        if not spoken[li] or li in skip:
            continue
        lj = next((j for j in range(li + 1, len(lines)) if spoken[j]), None)
        if lj is None:
            continue
        nfx = int(w["fix_n"])
        A = [(li, k) for k in spoken[li][-nfx:]]
        B = [(lj, k) for k in spoken[lj][:nfx]]
        quad = A + B
        wd = [lines[a]["words"][k] for a, k in quad]
        sg = [sungs[a][k] for a, k in quad]
        if not all(sg):
            continue
        lo = wd[0]["start"] - w["fix_pad"]
        hi = wd[-1]["end"] + w["fix_pad"]
        best = None
        for it in range(2):
            a0, a1 = F.i(max(0.0, lo)), F.i(min(total_T, hi))
            pa = [False] * len(quad)
            pa[len(A) - 1] = True
            wv = dict(w, v4_s=w["fix_v4s"], v4=w["fix_v4"])
            v4s_ = [x["start"] for x in wd] if w["fix_v4"] else [None] * len(quad)
            v4e_ = [x["end"] for x in wd] if w["fix_v4"] else [None] * len(quad)
            Lx = Line(F, sess, wd, sg, a0, a1, v4s_, v4e_, pa, pace, wv)
            st, en, tot, _, _ = Lx.search()
            best = (a0, st, en)
            edge = int(round(0.1 / HOP))
            grow_l = st[0] <= edge and lo > 0
            grow_r = en[-1] >= Lx.T - edge and hi < total_T
            if not (grow_l or grow_r) or it:
                break
            lo -= w["fix_grow"] if grow_l else 0
            hi += w["fix_grow"] if grow_r else 0
        a0, st, en = best
        cut_old = wd[len(A)]["start"]
        cut_new = (a0 + st[len(A)]) * HOP
        if abs(cut_new - cut_old) < w["fix_min"]:
            continue
        # only move when the cues clearly prefer the new cut: the same search
        # with the cut held at V4's guess must score clearly worse
        Lx.pins = {len(A): int(round(cut_old / HOP)) - a0}
        if 0 <= Lx.pins[len(A)] < Lx.T:
            tot_v4 = Lx.search()[2]
        else:
            tot_v4 = -1e9
        gain = tot - tot_v4
        if log is not None:
            log.setdefault("_gain", {})[li] = round(gain, 2)
        if gain < w["fix_gain"]:
            continue
        for (a, k), s_, e_ in zip(quad, st, en):
            x = lines[a]["words"][k]
            x["start"], x["end"] = round((a0 + s_) * HOP, 2), round((a0 + e_) * HOP, 2)
        moved[li] = (round(cut_old, 2), round(cut_new, 2))
    if log is not None:
        log.update(moved)
    return moved

def _park(lines):
    for L in lines:
        last = None
        for x in L["words"]:
            if silent(x):
                if x.get("sung"):
                    last = x["end"]
                    continue
                if last is not None:
                    x["start"] = x["end"] = last
            elif x.get("start") is not None:
                last = x["end"]
        if L["words"]:
            st = [x["start"] for x in L["words"] if x.get("start") is not None]
            en = [x["end"] for x in L["words"] if x.get("end") is not None]
            if st:
                L["start"], L["end"] = min(st), max(en)


def load_pins(path, data):
    """overrides/<stem>.json ([[line, word_prefix, start], ...], as stage 7
    reads it) -> {(line index, word index): start}."""
    if not path or not os.path.exists(path):
        return {}
    pins = {}
    for ln, wp, ns in json.load(open(path)):
        for k, x in enumerate(data["lines"][ln - 1]["words"]):
            if x["word"].startswith(wp) and x.get("start") is not None:
                pins[(ln - 1, k)] = float(ns)
                break
    return pins


def misplaced_first_line(data, rules, ratio=0.5):
    """True when the job's first spoken line does not fit its own recording:
    V4 squeezed it into the opening second or two (the reciter sang it at the
    end of the previous page's recording). Its span is under `ratio` of what
    its syllables need at the job's pace."""
    lines = data["lines"]
    rates, first = [], None
    for li, L in enumerate(lines):
        sp = [x for x in L["words"] if not silent(x) and x.get("start") is not None]
        if not sp:
            continue
        sg = [s for s in sung_forms(sp, rules)]
        wts = [syllable_weight(s) if s else 0 for s in sg]
        if first is None:
            first = (li, sp, sum(wts))
            continue
        for x, wt in zip(sp, wts):
            if wt > 0 and x["end"] - x["start"] > 0.1:
                rates.append((x["end"] - x["start"]) / wt)
    if first is None or not rates:
        return None
    pace = float(np.median(rates))
    li, sp, wsum = first
    span = sp[-1]["end"] - sp[0]["start"]
    return li if span < ratio * wsum * pace else None


def align_in_previous(data, li, prev_data, prev_wav, sess, rules, w=None, F=None):
    """Align line li of this job in the previous job's recording, after that
    job's last line. Returns the report line (times in the previous
    recording) or None."""
    plines = prev_data["lines"]
    last = max((i for i, L in enumerate(plines)
                if any(not silent(x) for x in L["words"])), default=None)
    if last is None:
        return None
    L = json.loads(json.dumps(data["lines"][li]))
    dur = len(prev_wav) / SR
    pl = plines[last]
    t_last = max(x["start"] for x in pl["words"] if not silent(x))
    sp = [x for x in L["words"] if not silent(x)]
    # spread the line over the previous recording's tail as its rough V4
    t0 = t_last + 0.6
    step = max(0.2, (dur - t0) / max(1, len(sp)))
    for j, x in enumerate(sp):
        x["start"], x["end"] = round(t0 + j * step, 2), round(t0 + (j + 1) * step, 2)
    sub = {"lines": [dict(pl), L]}
    out, rep = align_job(sub, prev_wav, sess, rules, w=w, F=F)
    r = rep["lines"][1]
    if r is not None:
        r["line"] = li + 1
    return r
