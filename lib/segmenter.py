#!/usr/bin/env python3
"""Word-boundary segmentation: one dynamic programme per line.

Why this exists
---------------
CTC posteriors are *peaky*: a token fires on one or two frames and the
rest of the word is "blank". Taking a word's start/end from the frames
where its tokens fire therefore squeezes words (the held vowel and the
trailing mukta sound are blank frames) and clips line ends (the held
last syllable before a verse marker is all blank). Every earlier stage
inherited that, and the V4 fixes were patches on top of it.

Here the boundaries are never read off the spikes. A line is segmented
into   lead | w1 [gap] w2 [gap] ... wK | trail   by a semi-Markov
dynamic programme that maximises ONE score:

  sum over words  w_ac  * CTC log-likelihood of the word's spoken tokens
                          over ALL frames of its segment (blanks included:
                          blank frames belong to the word that contains
                          them, not to a gap)
                + w_dur * log-normal duration prior, expected duration =
                          syllable weight of the spoken form x the line's
                          pace (estimated from the line itself, twice)
                + w_b   * boundary evidence at both edges (energy dip +
                          spectral change)
                - w_in  * silence inside the word
  + sum over gaps / edge tails   w_sil * silence evidence of each frame
                - w_gap per gap

The spikes still matter: a word cannot contain another word's token
spike without paying for it, so the spikes order and confine the words;
the duration, boundary and silence terms decide where in the blank
stretch between two spikes the boundary goes.

The weights are not hand-set: tools/seg_learn.py fits them to ear-checked
lines (weights live in boundary_weights.json).

Max-marginals from a forward and a backward pass give, for every word
edge, the best total score with that edge at each frame; the softmax of
those scores is the edge's confidence, and its separated local maxima
are the candidates a reviewer sees.
"""
import json
import os
import sys
import unicodedata

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))

H = 0.02                 # analysis grid (s); model frames are 40 ms -> x2
SR = 16000
NEG = -1e9
MIN_D = 6                # 120 ms

DEFAULT_WEIGHTS = {
    "w_ac": 0.5,       # per 20 ms frame; the model frame is counted twice
    "floor": 1e-4,     # posterior floor: a misheard token can't veto a segment
    "w_dur": 2.0,      # log-normal duration prior (sigma folded in)
    "r_last": 0.25,    # log multiplier on the last word's expected duration
    "r_title": 0.0,    # log multiplier for sung title digits / ਮਃ
    "w_dip": 1.5,      # energy-dip evidence at a boundary
    "w_flux": 1.0,     # spectral-change evidence at a boundary
    "w_sil": 1.0,      # silence evidence of each gap / tail frame
    "sil_thr": -22.0,  # dB below the line's speech level that counts as silence
    "w_in": 0.5,       # silence inside a word
    "w_gap": 1.0,      # cost per gap
    "conf_t": 1.0,     # temperature of the max-marginal softmax
    "tail_s": 0.4,     # a word's own ring-out / lead-in next to the line edge
    "w_far": 0.4,      # rate for loud edge frames further out than tail_s
    "far_max": 25.0,   # ... up to this much in all: beyond ~1 s it is another
                       # line or a repeat of this one, not this line's sound
    "w_lead": 0.0,     # per second of blank before a word's first token fires
    "w_trail": 0.0,    # per second of blank after its last token (held vowel, mukta)
}


# ---------------------------------------------------------------- text

def _strip():
    from rules.sggs import STRIP
    return STRIP


LONG = set("ਾੀੂੇੈੋੌ")
SHORT = set("ਿੁ")
NASAL = set("ਂੰ")
VOWELS = set("ਅਆਇਈਉਊਏਐਓਔ")
HALANT = "੍"


def syllable_weight(spoken):
    """Rough length of a spoken Gurmukhi form in 'short syllable' units.
    A consonant carries a short vowel (or a mukta release) = 1; a long
    matra adds 1; a short matra adds 0.3; independent vowels count as a
    long syllable; a pairin (halant + consonant) merges into the cluster;
    nasals and addak add a little. Sung digits use their spoken form."""
    w = 0.0
    prev_halant = False
    for ch in unicodedata.normalize("NFC", spoken):
        if ch == HALANT:
            prev_halant = True
            continue
        if ch in VOWELS:
            w += 1.6
        elif ch in LONG:
            w += 1.0
        elif ch in SHORT:
            w += 0.3
        elif ch in NASAL:
            w += 0.3
        elif ch == "ੱ":
            w += 0.4
        elif "\u0a15" <= ch <= "\u0a39" or ch in "ਖ਼ਗ਼ਜ਼ੜਫ਼ਲ਼ਸ਼":
            w += 0.4 if prev_halant else 1.0
        prev_halant = False
    return max(w, 0.8)


class Tokenizer:
    def __init__(self, toks):
        self.toks = toks
        self.tid = {t: i for i, t in enumerate(toks)}
        self.blank = len(toks) - 1
        self.strip = _strip()

    def word_ids(self, w):
        w = "".join(ch for ch in unicodedata.normalize("NFC", w) if ch not in self.strip)
        ids, pos, first = [], 0, True
        while pos < len(w):
            best, bestlen = None, 0
            for L in range(min(6, len(w) - pos), 0, -1):
                piece = w[pos:pos + L]
                cand = ("▁" + piece) if first else piece
                if cand in self.tid and L > bestlen:
                    best, bestlen = self.tid[cand], L
            if best is None and first:
                ids.append(self.tid["▁"])
                first = False
                continue
            if best is None:
                pos += 1
                continue
            ids.append(best)
            pos += bestlen
            first = False
        return ids

    def segmentations(self, w, first=True, limit=6):
        """All ways to spell w with vocabulary pieces (the model may use
        any of them: ਨਾਨਕ fires as ▁ਨ ਾਨ ਕਾ, not the longest-match
        ▁ਨਾ ਨ ਕ). Shortest first, at most `limit`, within +1 token of
        the shortest. Characters no piece covers are skipped."""
        w = "".join(ch for ch in unicodedata.normalize("NFC", w) if ch not in self.strip)
        from functools import lru_cache

        @lru_cache(maxsize=None)
        def rec(pos, fst):
            if pos >= len(w):
                return [()]
            outs = []
            for L in range(min(6, len(w) - pos), 0, -1):
                piece = w[pos:pos + L]
                cand = ("▁" + piece) if fst else piece
                if cand in self.tid:
                    for rest in rec(pos + L, False):
                        outs.append((self.tid[cand],) + rest)
            if not outs:
                if fst:
                    outs = [(self.tid["▁"],) + r for r in rec(pos, False)]
                else:
                    outs = rec(pos + 1, False)
            outs = sorted(set(outs), key=len)[:40]
            return outs
        segs = rec(0, first)
        if not segs:
            return []
        m = len(segs[0])
        return [list(x) for x in segs if len(x) <= m + 1][:limit]

    def spoken_variants(self, spoken, limit=8):
        """Spellings of a whole spoken form (several sung words)."""
        parts = spoken.split()
        variants = [[]]
        for part in parts:
            segs = self.segmentations(part) or [[]]
            variants = [v + s for v in variants for s in segs][:limit]
        return [v for v in variants if v]

    def spoken_ids(self, spoken):
        """Token ids of a spoken form; spaces separate sung words
        (ੴ -> ਇਕ ਓਅੰਕਾਰ, ਦੇਵਗੰਧਾਰੀ੫ -> ਦੇਵਗੰਧਾਰੀ ਪੰਜਵਾ)."""
        ids = []
        for part in spoken.split():
            ids.extend(self.word_ids(part))
        return ids


def spoken_form(word, sung, prev=None, prev2=None, nxt=None):
    """What is actually recited for a written word: the explicit sung
    form when the data has one, the granth grammar for a bare title
    digit, else the word itself with print marks stripped."""
    if sung:
        return sung
    raw = unicodedata.normalize("NFC", word)
    if raw == "ੴ":
        return "ਇਕ ਓਅੰਕਾਰ"
    from rules.sggs import ORDINAL, spoken_form as sggs_form
    bare = "".join(ch for ch in raw if ch not in "।॥;,.·—-() ")
    if "॥" not in raw and "।" not in raw and bare in ORDINAL:
        f = sggs_form(bare, prev, prev2, nxt)
        return f or ""
    if raw in ("ਮਃ",):
        return "ਮਹਲਾ"
    return raw


# ------------------------------------------------------------ acoustics

def _frame_rms_db(wav, hop):
    n = len(wav) // hop
    x = wav[: n * hop].reshape(n, hop).astype(np.float64)
    return 10 * np.log10((x ** 2).mean(axis=1) + 1e-10)


def acoustic_features(wav):
    """Energy (dB, 20 ms grid, relative to the line's speech level),
    boundary evidence (dip, spectral change) on the same grid."""
    import librosa
    hop = int(H * SR)
    e = _frame_rms_db(wav, hop)
    T = len(e)
    # smoothed energy (3 frames)
    es = np.convolve(e, np.ones(3) / 3, mode="same")
    level = np.percentile(es, 90) if T else 0.0
    erel = es - level
    # dip: how far this frame sits below the louder of its two flanks
    # (each flank = max over 120 ms), in 10 dB units
    w = 6
    pad = np.concatenate([np.full(w, es[0] if T else 0), es, np.full(w, es[-1] if T else 0)])
    left = np.array([pad[i:i + w + 1].max() for i in range(T)])
    right = np.array([pad[i + w:i + 2 * w + 1].max() for i in range(T)])
    dip = np.clip((np.minimum(left, right) - es) / 10.0, 0, 3)
    # spectral change between the 60 ms before and after a boundary
    mel = librosa.feature.melspectrogram(y=wav.astype(np.float32), sr=SR, n_fft=640,
                                         hop_length=hop, n_mels=40, center=False)
    lm = np.log(mel + 1e-8)[:, :T]
    if lm.shape[1] < T:
        lm = np.pad(lm, ((0, 0), (0, T - lm.shape[1])), mode="edge")
    lm = (lm - lm.mean(axis=1, keepdims=True))
    k = 3
    cs = np.concatenate([np.zeros((lm.shape[0], 1)), np.cumsum(lm, axis=1)], axis=1)
    flux = np.zeros(T)
    for t in range(k, T - k):
        a = (cs[:, t] - cs[:, t - k]) / k
        b = (cs[:, t + k] - cs[:, t]) / k
        flux[t] = 1 - (a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)
    flux = np.clip(flux / (np.percentile(flux, 95) + 1e-9), 0, 2)
    # loudness for silence decisions: a sibilant (ਸ, ਸ਼, ਛ...) is quiet in
    # total energy but as strong above 3.5 kHz as anything in the line, and
    # stronger there than below. Such frames count as speech (high band
    # relative to its own 90th percentile, less 10 dB). Breath and room
    # noise are weaker up high than below, so the tilt gate leaves them
    # out. Without this a leading ਸ is cut off.
    S = np.abs(librosa.stft(wav.astype(np.float32), n_fft=640, hop_length=hop, center=False)) ** 2
    fr = librosa.fft_frequencies(sr=SR, n_fft=640)

    def band(m):
        b = 10 * np.log10(S[m].sum(axis=0) + 1e-10)[:T]
        if len(b) < T:
            b = np.pad(b, (0, T - len(b)), mode="edge")
        return np.convolve(b, np.ones(3) / 3, mode="same")
    hf, lf = band(fr >= 3500), band(fr < 3500)
    if T:
        sib = (hf - lf) > -3.0
        loud = np.where(sib, np.maximum(erel, hf - np.percentile(hf, 90) - 10.0), erel)
    else:
        loud = erel
    return {"erel": erel, "loud": loud, "dip": dip, "flux": flux, "T": T}


def ctc_logp(sess, wav):
    """IndicConformer log posteriors (40 ms) for a clip, upsampled to the
    20 ms grid by repetition."""
    from detect_ic import featurize
    feats = featurize(wav.astype(np.float32))
    lp = sess.run(None, {"audio_signal": feats[None], "length": np.array([feats.shape[1]], dtype=np.int64)})[0][0]
    return np.repeat(lp, 2, axis=0)


def segment_tables(logp, variants_list, blank, dmax, floor):
    """Per word: log-sum over its spellings of the single-spelling table."""
    out = []
    for vs in variants_list:
        if not vs:
            out.append(None)
            continue
        tabs = _segment_tables(logp, vs, blank, dmax, floor)
        t = tabs[0]
        for x in tabs[1:]:
            t = np.logaddexp(t, x)
        out.append(t.astype(np.float32))
    return out


def _segment_tables(logp, ids_list, blank, dmax, floor):
    """For each word k: table[k][s, d-1] = CTC log-likelihood of the
    word's tokens over frames s .. s+d-1 (all alignments, blanks
    anywhere inside). Vectorised over start frames."""
    T = logp.shape[0]
    lp = np.logaddexp(logp + np.log1p(-floor), np.log(floor / logp.shape[1]))
    tables = []
    for ids in ids_list:
        if not ids:
            tables.append(None)
            continue
        S = [blank]
        for t in ids:
            S += [t, blank]
        S = np.array(S)
        L = len(S)
        skip = np.zeros(L, dtype=bool)
        for i in range(2, L):
            skip[i] = S[i] != blank and S[i] != S[i - 2]
        em = lp[:, S]                     # [T, L]
        tab = np.full((T, dmax), NEG, dtype=np.float32)
        alpha = np.full((T, L), NEG)
        alpha[:, 0] = em[:, 0]
        alpha[:, 1] = em[:, 1]
        fin = np.logaddexp(alpha[:, L - 1], alpha[:, L - 2]) if L > 2 else alpha[:, L - 1]
        tab[:, 0] = fin
        for d in range(1, dmax):
            valid = np.arange(T) + d < T
            idx = np.minimum(np.arange(T) + d, T - 1)
            a1 = np.full_like(alpha, NEG)
            a1[:, 1:] = alpha[:, :-1]
            a2 = np.full_like(alpha, NEG)
            a2[:, 2:] = np.where(skip[2:], alpha[:, :-2], NEG)
            alpha = np.logaddexp(np.logaddexp(alpha, a1), a2) + em[idx]
            fin = np.logaddexp(alpha[:, L - 1], alpha[:, L - 2])
            tab[:, d] = np.where(valid, fin, NEG)
        tables.append(tab)
    return tables


# ----------------------------------------------------------- the DP

class LineProblem:
    """Everything about one line that does not depend on the weights:
    posteriors -> segment tables, acoustic features, spoken forms."""

    def __init__(self, logp, wav, words, tokenizer, dmax_s=6.0, floor=1e-4):
        self.words = words  # list of dicts: word, spoken, refrain, title, last
        self.ac = acoustic_features(wav)
        T = min(self.ac["T"], logp.shape[0])
        self.T = T
        for k in ("erel", "loud", "dip", "flux"):
            self.ac[k] = self.ac[k][:T]
        self.ids = [tokenizer.spoken_ids(w["spoken"]) if w["spoken"] else [] for w in words]
        self.variants = [tokenizer.spoken_variants(w["spoken"]) if w["spoken"] else [] for w in words]
        for k in range(len(words)):
            if self.ids[k] and not self.variants[k]:
                self.variants[k] = [self.ids[k]]
        self.sw = np.array([syllable_weight(w["spoken"]) if w["spoken"] else 0.0 for w in words])
        self.dmax = int(round(dmax_s / H))
        self.floor = floor
        self.tables = segment_tables(logp[:T], self.variants, tokenizer.blank, self.dmax, floor)
        # where each word's first / last token fires (max over spellings)
        pr = np.exp(logp[:T])
        self.p_first, self.p_last = [], []
        for vs in self.variants:
            if not vs:
                self.p_first.append(None)
                self.p_last.append(None)
                continue
            self.p_first.append(pr[:, sorted({v[0] for v in vs})].max(axis=1))
            self.p_last.append(pr[:, sorted({v[-1] for v in vs})].max(axis=1))
        self.active = [k for k in range(len(words)) if self.ids[k]]
        # how much the model hears in the clip against what the line holds
        # (tokens emitted by greedy decoding / the line's own tokens): about
        # 1 normally, 2 or more when the line is sung twice or the clip runs
        # into the next line. Tokens, not words: a slow singer splits
        # compounds (ਸਤਿ ਨਾਮੁ), which would inflate a word count. Sets the
        # first-pass pace, so a repeat does not read as one slow rendition.
        am = logp[:T].argmax(axis=1)
        new = np.concatenate([[True], am[1:] != am[:-1]])
        heard = int(((am != tokenizer.blank) & new).sum())
        # per frame, the best any token does: the yardstick for "fit" below
        self.best = logp[:T].max(axis=1)
        self.heard_ratio = float(np.clip(heard / max(sum(len(self.ids[k]) for k in self.active), 1), 1.0, 4.0))


def solve(prob, W, pace=None, want_marginals=False, pins=None):
    """Run the DP. Returns dict with per-word (start_frame, end_frame)
    (end exclusive) for active words, total score, pace used, and
    optionally max-marginal score arrays for each edge."""
    ac = prob.ac
    T = prob.T
    act = prob.active
    K = len(act)
    erel = ac["loud"]
    sil = np.clip((W["sil_thr"] - erel) / 6.0, -3, 3)    # >0 quiet, <0 loud
    silpos = np.clip(sil, 0, 3)
    bnd = W["w_dip"] * ac["dip"] + W["w_flux"] * ac["flux"]
    gap_frame = W["w_sil"] * sil
    Cg = np.concatenate([[0.0], np.cumsum(gap_frame)])          # Cg[t] = sum gap_frame[:t]
    Ci = np.concatenate([[0.0], np.cumsum(silpos)])

    # edge regions: contiguous sound adjacent to the line edges must be
    # explained by words or paid for as loud "tail"; sound beyond a real
    # silence (>=120 ms) is someone else's (previous/next line)
    quiet = erel < W["sil_thr"]
    run = 6
    # first frame of each quiet run of length >= run, scanning right
    next_sil = np.full(T + 1, T)
    cnt = 0
    for t in range(T - 1, -1, -1):
        cnt = cnt + 1 if quiet[t] else 0
        next_sil[t] = t if cnt >= run else next_sil[t + 1]
    prev_sil = np.zeros(T + 1, dtype=int)   # frame after the last quiet run ending before t
    cnt = 0
    last = 0
    for t in range(T):
        cnt = cnt + 1 if quiet[t] else 0
        if cnt >= run:
            last = t + 1
        prev_sil[t + 1] = last
    # trail(e): word chain ends at e; frames e..next_sil[e]-1 are tail
    # ... but only the TAIL_S next to the word: a word's own ring-out or
    # lead-in is short; sound further out with no silence in between is
    # the neighbouring line running on (clips are cut at line edges).
    cap = int(round(W.get("tail_s", 0.4) / H))
    # Every frame outside words scores the same way as a gap frame, so
    # silence is worth the same in a gap as at the line edges (otherwise
    # the DP squeezes edge words to turn edge silence into "gap").
    Cq = np.concatenate([[0.0], np.cumsum(np.maximum(gap_frame, 0))])
    Cl = np.concatenate([[0.0], np.cumsum(np.minimum(gap_frame, 0))])
    # Loud frames out at the edges cost w_far of the full rate: most of
    # it is the line's own sound, a little may be the neighbour's.
    far = W.get("w_far", 0.4)
    # ... and only when the clip holds clearly more words than the line
    # (a repeat, or the next line): otherwise the cap would let a slow line
    # drop its own opening or ending as "someone else's speech".
    fmax = W.get("far_max", 25.0) if getattr(prob, "heard_ratio", 1.0) >= 1.5 else np.inf
    trail = np.array([(Cq[T] - Cq[e]) + (Cl[min(next_sil[e], T, e + cap)] - Cl[e])
                      + max(far * (Cl[T] - Cl[min(next_sil[e], T, e + cap)]), -fmax) for e in range(T + 1)])
    lead = np.array([Cq[s] + (Cl[s] - Cl[max(prev_sil[s], s - cap)])
                     + max(far * Cl[max(prev_sil[s], s - cap)], -fmax) for s in range(T + 1)])

    if K == 0:
        return {"bounds": {}, "score": 0.0, "pace": pace}

    sw = prob.sw[act]
    if pace is None:
        voiced = (~quiet).sum() * H
        hr = getattr(prob, "heard_ratio", 1.0)
        pace = max(voiced, 0.5) / max(sw.sum() * (hr if hr >= 1.5 else 1.0), 1.0)
    mu = sw * pace
    for j, k in enumerate(act):
        if prob.words[k].get("title"):
            mu[j] *= np.exp(W["r_title"])
    mu[-1] *= np.exp(W["r_last"])

    D = prob.dmax
    d = np.arange(1, D + 1)
    spike_thr = 0.2
    cap_f = int(1.0 / H)

    def lead_blank(k):
        """seconds from each start frame to the word's first-token spike"""
        p = prob.p_first[k] > spike_thr
        nxt = np.full(T + 1, T + cap_f)
        for t in range(T - 1, -1, -1):
            nxt[t] = t if p[t] else nxt[t + 1]
        return np.minimum(nxt[:T] - np.arange(T), cap_f) * H

    def trail_blank(k):
        """seconds from the word's last-token spike to each end frame"""
        p = prob.p_last[k] > spike_thr
        last = np.full(T + 1, -cap_f, dtype=float)
        cur = -cap_f
        for t in range(T):
            if p[t]:
                cur = t
            last[t + 1] = cur + 1
        return np.minimum(np.arange(T + 1) - last, cap_f) * H
    # per word: W_k(s, d) = ac + dur + bnd(s) + bnd(s+d) - w_in*inner silence
    def word_scores(j):
        tab = prob.tables[act[j]]
        dur = -W["w_dur"] * 0.5 * (np.log(d * H) - np.log(mu[j])) ** 2
        s = np.arange(T)[:, None]
        e = np.minimum(s + d[None, :], T)
        inner = Ci[e] - Ci[s]
        be = bnd[np.minimum(e, T - 1)]
        k = act[j]
        lb = lead_blank(k)[:, None]
        tb = trail_blank(k)[e]
        sc = (W["w_ac"] * tab + dur[None, :] + bnd[:, None] + be - W["w_in"] * inner
              - W.get("w_lead", 0.0) * lb - W.get("w_trail", 0.0) * tb)
        sc[(s + d[None, :]) > T] = NEG
        sc[:, :MIN_D - 1] = NEG          # no spoken word is shorter than 120 ms
        k = act[j]
        if pins and (k, "start") in pins:
            keep = np.zeros(T, dtype=bool)
            keep[min(max(pins[(k, "start")], 0), T - 1)] = True
            sc[~keep, :] = NEG
        if pins and (k, "end") in pins:
            sc[(s + d[None, :]) != pins[(k, "end")]] = NEG
        return sc  # [T, D]

    scores = [word_scores(j) for j in range(K)]

    # forward: F[j][e] best score with words 0..j, word j ends at e (exclusive)
    F = np.full((K, T + 1), NEG)
    Fs = np.zeros((K, T + 1), dtype=np.int32)   # argmax start
    # entry into word 0 at s: lead[s]
    pre = lead.copy()
    for j in range(K):
        sc = scores[j]
        # cand[s, d] = pre[s] + sc[s, d] ; end e = s + d
        cand = pre[:T, None] + sc
        e_idx = np.arange(T)[:, None] + d[None, :]
        flat_e = e_idx.ravel()
        flat_v = cand.ravel()
        ok = flat_e <= T
        order = np.argsort(flat_v[ok], kind="stable")
        ee = flat_e[ok][order]
        vv = flat_v[ok][order]
        ss = np.repeat(np.arange(T), D)[ok][order]
        F[j][ee] = vv          # later (larger) values overwrite
        Fs[j][ee] = ss
        if j + 1 < K:
            # pre_next[s] = max( F[j][s] (no gap),  max_{e<s} F[j][e] + Cg[s]-Cg[e] - w_gap )
            g = F[j] - Cg
            run_max = np.maximum.accumulate(np.concatenate([[NEG], g[:-1]]))
            pre = np.maximum(F[j], Cg + run_max - W["w_gap"])
    total = F[K - 1] + trail
    e_best = int(np.argmax(total))
    best = float(total[e_best])
    # backtrack
    bounds = {}
    e = e_best
    for j in range(K - 1, -1, -1):
        s = int(Fs[j][e])
        bounds[act[j]] = (s, e)
        if j == 0:
            break
        # previous word end: e' == s (no gap) or argmax over e' < s
        g = F[j - 1] - Cg
        cand_nogap = F[j - 1][s]
        if s > 0:
            ep = int(np.argmax(g[:s]))
            cand_gap = g[ep] + Cg[s] - W["w_gap"]
        else:
            cand_gap = NEG
        e = s if cand_nogap >= cand_gap else ep
    out = {"bounds": bounds, "score": best, "pace": pace}
    if want_marginals:
        out["marg"] = _marginals(prob, W, scores, F, lead, trail, Cg, act, d, T, D)
    return out


def _marginals(prob, W, scores, F, lead, trail, Cg, act, d, T, D):
    """Max-marginals for each word's start and end: best total score of
    any full segmentation with that edge at frame t."""
    K = len(act)
    # backward: B[j][s] best score of words j..K-1 given word j starts at s
    B = np.full((K, T + 1), NEG)
    post = trail.copy()   # post[e] = best continuation after a word ending at e
    for j in range(K - 1, -1, -1):
        sc = scores[j]
        e_idx = np.minimum(np.arange(T)[:, None] + d[None, :], T)
        val = sc + post[e_idx]
        val[(np.arange(T)[:, None] + d[None, :]) > T] = NEG
        B[j][:T] = val.max(axis=1)
        if j > 0:
            # post_prev[e] = max( B[j][e] (no gap), max_{s>e} Cg[s]-Cg[e] - w_gap + B[j][s] )
            g = B[j] + Cg
            rev = np.maximum.accumulate(g[::-1])[::-1]
            nxt = np.concatenate([rev[1:], [NEG]])
            post = np.maximum(B[j], nxt - Cg - W["w_gap"])
    marg = []
    # start marginals: pre_j(s) + B[j][s]; end marginals: F[j][e] + post_{j+1}(e)
    pre = lead.copy()
    posts = []
    # recompute post arrays per j for end marginals
    post = trail.copy()
    post_list = [None] * K
    for j in range(K - 1, -1, -1):
        post_list[j] = post.copy()
        if j > 0:
            g = B[j] + Cg
            rev = np.maximum.accumulate(g[::-1])[::-1]
            nxt = np.concatenate([rev[1:], [NEG]])
            post = np.maximum(B[j], nxt - Cg - W["w_gap"])
    for j in range(K):
        ms = pre + B[j]
        me = F[j] + post_list[j]
        marg.append((ms, me))
        if j + 1 < K:
            g = F[j] - Cg
            run_max = np.maximum.accumulate(np.concatenate([[NEG], g[:-1]]))
            pre = np.maximum(F[j], Cg + run_max - W["w_gap"])
    return marg


def edge_confidence(m, t_best, temp=1.0, radius=2):
    """Softmax mass of the max-marginal within +-radius frames of the
    chosen edge, and the separated runner-up candidates (frames)."""
    v = (m - m.max()) / max(temp, 1e-6)
    p = np.exp(np.maximum(v, -50))
    p /= p.sum()
    lo, hi = max(0, t_best - radius), min(len(p), t_best + radius + 1)
    conf = float(p[lo:hi].sum())
    # candidates: the chosen edge, then real alternatives: local peaks of
    # the max-marginal at least 4 frames (80 ms) from every earlier pick.
    # A smooth slope is one answer with blurry edges, not several answers.
    n = len(m)
    peak = np.ones(n, bool)
    for d in (1, 2):
        peak[d:] &= m[d:] >= m[:-d]
        peak[:-d] &= m[:-d] >= m[d:]
    cands = [int(t_best)]
    for t in np.argsort(-m):
        if m[t] < m.max() - 12 or len(cands) >= 4:
            break
        if peak[t] and all(abs(int(t) - c) >= 4 for c in cands):
            cands.append(int(t))
    return conf, cands


def segment_line(prob, W, iters=2, marginals=True, pins=None):
    """Two passes: the second uses the pace measured from the first.
    pins: {(word index, "start"|"end"): frame} fixes edges (a reviewer's
    pick); the rest of the line is re-optimised around them."""
    r = solve(prob, W, pins=pins)
    for _ in range(iters - 1):
        act = prob.active
        if not act:
            break
        dur = sum((r["bounds"][k][1] - r["bounds"][k][0]) * H for k in act)
        pace = dur / max(prob.sw[act].sum(), 1.0)
        r = solve(prob, W, pace=pace, want_marginals=marginals, pins=pins)
    if marginals and "marg" not in r:
        r = solve(prob, W, pace=r["pace"], want_marginals=True, pins=pins)
    words = []
    act = prob.active
    for k, w in enumerate(prob.words):
        if k in r["bounds"]:
            s, e = r["bounds"][k]
            item = {"k": k, "start_f": s, "end_f": e}
            if marginals:
                j = act.index(k)
                ms, me = r["marg"][j]
                cs, cand_s = edge_confidence(ms[:prob.T], s, W["conf_t"])
                ce, cand_e = edge_confidence(me[:prob.T + 1], e, W["conf_t"])
                item.update(conf_start=cs, conf_end=ce, cand_start=cand_s, cand_end=cand_e)
            words.append(item)
        else:
            words.append({"k": k, "start_f": None, "end_f": None})
    # unspoken words (no tokens): zero width at the previous word's end
    lastend = None
    for it in words:
        if it["start_f"] is None:
            t = lastend if lastend is not None else 0
            it["start_f"] = it["end_f"] = t
            it["zero"] = True
        else:
            lastend = it["end_f"]
    # fit: how far, per frame, the words' own tokens fall short of the best
    # the model can say for those frames (nats / 20 ms). Lines that are
    # really there sit below ~0.25; a line not in this recording at all
    # (read in the previous Ang's audio, say) is forced onto other speech
    # and scores ~0.5. Above FIT_MAX the line is reported as not found and
    # should be left without timings rather than given made-up ones.
    gaps = []
    for it in words:
        k = it["k"]
        if it.get("zero") or prob.tables[k] is None:
            continue
        s0, d = it["start_f"], it["end_f"] - it["start_f"]
        if d < 1 or d > prob.tables[k].shape[1] or s0 >= prob.tables[k].shape[0]:
            continue
        gaps.append((prob.best[s0:s0 + d].sum() - prob.tables[k][s0, d - 1]) / d)
    fit = float(np.mean(gaps)) if gaps else 0.0
    return {"words": words, "pace": r["pace"], "score": r["score"], "fit": fit,
            "found": fit <= FIT_MAX}


FIT_MAX = 0.4


def load_weights(path=None):
    path = path or os.path.join(HERE, "..", "boundary_weights.json")
    W = dict(DEFAULT_WEIGHTS)
    if os.path.exists(path):
        W.update(json.load(open(path))["weights"])
    return W


def segment_in_windows(windows, words, tokenizer, W, floor=1e-4):
    """Lines at an Ang's edge are sometimes sung in the neighbouring Ang's
    recording: a shabad finishing just after the page turn, or the next
    Ang's shabad starting just before the recording ends. Try each window
    in order and keep the first that fits; if none fits, keep the best.

    windows: [(label, logp, wav, t0)], own recording first, then e.g. the
    previous Ang's last seconds (for a first line) or the next Ang's first
    seconds (for a last line). Returns (label, t0, result) where result is
    segment_line's, with result["found"] False if no window fits."""
    best = None
    for label, logp, wav, t0 in windows:
        prob = LineProblem(logp, wav, words, tokenizer, floor=floor)
        r = segment_line(prob, W)
        if r["found"]:
            return label, t0, r
        if best is None or r["fit"] < best[2]["fit"]:
            best = (label, t0, r)
    return best
