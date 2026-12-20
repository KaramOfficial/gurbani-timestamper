#!/usr/bin/env python3
"""Word-boundary refinement — the pass after stage 7.

The V4 finals (stages 1-7: IndicConformer char map + onset pass +
marker parking) stay the base. This pass only nudges boundaries, and
only where the audio gives a clear reason:

1. Expected length. Each word gets a rough syllable weight from its
   letters and vowel signs (a consonant ~1, a long vowel sign adds,
   a subjoined letter adds half, a final mukta less). Title digits
   are weighed by their sung form (ਮਹਲਾ ੫ -> ਪੰਜਵਾ), ੴ as ਇਕ ਓਅੰਕਾਰ,
   ਮਃ as ਮਹਲਾ. The reciter's pace (seconds per weight unit) is the
   median over the line's confident words, so expected length =
   weight x pace. It is a guide, not a rule: reciters stretch words
   at pauses and line ends, so a long word is never "fixed" and a
   line's last word never sets the pace.

2. Audio strip. A boundary moves only to a clear energy dip close by
   (default +-0.10 s). A word that is squeezed (much shorter than
   expected) may take time back from a neighbour that can spare it,
   but still only up to a clear dip. A line's last spoken word ends
   where the voice trails off (per-recording level, not a fixed dB),
   never past the next spoken word.

3. Disagreement queue. Where the signals disagree — a squeezed word
   with no dip in reach, two dips that score alike, a big move, a
   long line-end extension — the boundary is NOT decided here. It is
   written to the review list with 2-3 candidates, for a reviewer
   (Claude looking at the spectrogram crop, then the owner for what
   is still unsure). A reviewed decision is applied by
   apply_decisions(); anything undecided stays V4 and stays flagged.

Everything is numpy; audio is decoded once with ffmpeg.
"""
import json, os, subprocess, unicodedata
import numpy as np

try:
    from markers import is_marker
except ImportError:  # imported as lib.refine
    from lib.markers import is_marker

SR = 16000
HOP = 0.01   # 10 ms frames
WIN = 0.025

# ---------------------------------------------------------------- audio

def load_audio(path, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


class Strip:
    """Per-recording energy strip at 10 ms: voice-band level (dB),
    smoothed, and the recording's own floor/loud levels."""

    def __init__(self, wav, sr=SR):
        self.sr = sr
        hop, win = int(HOP * sr), int(WIN * sr)
        n = max(1, (len(wav) - win) // hop)
        idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
        frames = wav[idx] * np.hanning(win)[None, :]
        spec = np.abs(np.fft.rfft(frames, n=512, axis=1)) ** 2
        f = np.fft.rfftfreq(512, 1 / sr)
        band = (f >= 250) & (f <= 3500)
        self.vdb = 10 * np.log10(spec[:, band].mean(axis=1) + 1e-10)
        hfb = (f >= 4000) & (f <= 7800)
        k = np.ones(3) / 3
        self.s = np.convolve(self.vdb, k, mode="same")   # 30 ms smoothing
        # frication band (ਸ, ਸ਼, a released ਤ/ਟ): invisible in the voice band
        self.hf = np.convolve(10 * np.log10(spec[:, hfb].mean(axis=1) + 1e-10), k, mode="same")
        self.floor = float(np.percentile(self.s, 5))
        self.loud = float(np.percentile(self.s, 95))
        rng = self.loud - self.floor
        # voice "on": a quarter of the way up from this recording's floor.
        # (The fixed 0 dB of stage 7 sat ~16 dB above a fading tail here.)
        self.on = self.floor + 0.25 * rng
        self.silent = self.floor + 0.12 * rng
        self.n = len(self.s)
        self.spec = None
        self._wav = wav

    def i(self, t):
        return int(min(self.n - 1, max(0, round(t / HOP))))

    def t(self, i):
        return i * HOP

    def level(self, t):
        return float(self.s[self.i(t)])

    def dips(self, a, b, reach=0.15):
        """Local minima in [a, b] with depth = min(left peak, right peak) - value,
        peaks searched within `reach` s each side."""
        ia, ib = self.i(a), self.i(b)
        r = int(reach / HOP)
        out = []
        for j in range(max(1, ia), min(self.n - 1, ib + 1)):
            v = self.s[j]
            if v <= self.s[j - 1] and v <= self.s[j + 1]:
                lp = self.s[max(0, j - r):j].max() if j > 0 else v
                rp = self.s[j + 1:j + 1 + r].max() if j + 1 < self.n else v
                depth = min(lp, rp) - v
                out.append((self.t(j), float(depth), float(v)))
        # collapse plateau duplicates (keep the deepest per 30 ms)
        out.sort(key=lambda x: -x[1])
        kept = []
        for d in out:
            if all(abs(d[0] - k[0]) > 0.03 for k in kept):
                kept.append(d)
        return sorted(kept)

    def trail_off(self, t_from, t_limit, hold=0.08):
        """First time after t_from where the voice drops below `on` and
        stays below it for `hold` s (or t_limit). Returns that time."""
        i, il = self.i(t_from), self.i(t_limit)
        h = int(hold / HOP)
        while i < il:
            if self.s[i] < self.on and (self.s[i:i + h] < self.on).all():
                return self.t(i)
            i += 1
        return t_limit

    def onset_before(self, t_from, t_limit, hold=0.08):
        """Walking back from t_from, the first time the voice has been
        below `on` for `hold` s (or t_limit): where the sound began."""
        i, il = self.i(t_from), self.i(t_limit)
        h = int(hold / HOP)
        while i > il:
            if self.s[i] < self.on and (self.s[max(0, i - h):i + 1] < self.on).all():
                return self.t(i + 1)
            i -= 1
        return t_limit

    def voiced_between(self, a, b):
        ia, ib = self.i(a), self.i(b)
        if ib <= ia:
            return 0.0
        return float((self.s[ia:ib] >= self.on).mean() * (b - a))


# ------------------------------------------------------- expected length

_LONG = set("ਾੀੂੇੈੋੌ")
_SHORT = set("ਿੁ")
_NASAL = set("ੰਂ")
_ADHAK = "ੱ"
_HALANT = "੍"
_INDEP_SHORT = set("ਅਇਉ")
_INDEP_LONG = set("ਆਈਊਏਐਓਔ")
_SUBJ = set("ੵ")  # yakash
_PUNCT = set("।॥;:,.·—-()'\"")


def _is_consonant(ch):
    return "\u0A15" <= ch <= "\u0A39" or ch in "\u0A59\u0A5A\u0A5B\u0A5C\u0A5E"


def syllable_weight(word):
    """Rough sung-length weight of a Gurmukhi word."""
    w = unicodedata.normalize("NFC", word or "")
    w = "".join(ch for ch in w if ch not in _PUNCT and not ch.isspace())
    if not w:
        return 0.0
    wt = 0.0
    chars = list(w)
    for j, ch in enumerate(chars):
        prev = chars[j - 1] if j else ""
        nxt = chars[j + 1] if j + 1 < len(chars) else ""
        if _is_consonant(ch) or ch == "\u0A3C":
            if ch == "\u0A3C":
                continue
            if prev == _HALANT:
                wt += 0.5          # pairin / subjoined letter
            elif j == len(chars) - 1:
                wt += 0.6          # final mukta: released, short
            else:
                wt += 1.0
        elif ch in _LONG:
            wt += 0.7
        elif ch in _SHORT:
            wt += 0.2 if j == len(chars) - 1 else 0.15
        elif ch in _NASAL:
            wt += 0.3
        elif ch == _ADHAK:
            wt += 0.4
        elif ch in _INDEP_SHORT:
            wt += 1.0
        elif ch in _INDEP_LONG:
            wt += 1.6
        elif ch in _SUBJ:
            wt += 0.4
        elif ch == "ੴ":
            wt += syllable_weight("ਇਕ") + syllable_weight("ਓਅੰਕਾਰ")
        elif ch == "ਃ":
            wt += 0.0
    return max(wt, 0.6)


def sung_forms(words, rules=None):
    """The sung form of each written token of one line: digits through
    the granth grammar, ੴ and ਮਃ expanded, markers None."""
    out = []
    bare = lambda s: "".join(c for c in unicodedata.normalize("NFC", s) if c not in _PUNCT)
    for j, w in enumerate(words):
        tok = w["word"]
        if is_marker(tok):
            out.append(None)
            continue
        b = bare(tok)
        if b and all(c in "੦੧੨੩੪੫੬੭੮੯" for c in b):
            sung = None
            if rules is not None:
                prev = words[j - 1]["word"] if j >= 1 else None
                prev2 = words[j - 2]["word"] if j >= 2 else None
                nxt = words[j + 1]["word"] if j + 1 < len(words) else None
                sung = rules.spoken_form(b, prev=prev, prev2=prev2, nxt=nxt)
            out.append(sung or "ਪੰਜਵਾ")  # unknown digit: a typical ordinal's weight
        elif b and b[-1] in "੦੧੨੩੪੫੬੭੮੯" and b.rstrip("੦੧੨੩੪੫੬੭੮੯"):
            # digits written onto a word (ਦੇਵਗੰਧਾਰੀ੫): the word, then the digit
            # sung as its own ordinal (ਦੇਵਗੰਧਾਰੀ ਪੰਜਵਾ)
            head = b.rstrip("੦੧੨੩੪੫੬੭੮੯")
            dig = b[len(head):]
            sung = None
            if rules is not None:
                prev2 = words[j - 1]["word"] if j >= 1 else None
                nxt = words[j + 1]["word"] if j + 1 < len(words) else None
                sung = rules.spoken_form(dig, prev=head, prev2=prev2, nxt=nxt)
            out.append(head + " " + (sung or "ਪੰਜਵਾ"))
        elif b == "ਮਃ":
            out.append("ਮਹਲਾ")
        elif b == "ੴ":
            out.append("ਇਕ ਓਅੰਕਾਰ")
        else:
            out.append(b)
    return out


# ------------------------------------------------------------ refinement

P = dict(
    near=0.10,          # an ordinary boundary moves only this far
    clear_db=6.0,       # a valley this deep (dB below both sides) is "clear"
    squeeze=0.55,       # dur < squeeze * expected -> squeezed
    stretch=1.4,        # dur > stretch * expected (and +0.4 s) -> stretched
    spare=0.85,         # a neighbour keeps at least spare * its expected
    group_snap=0.35,    # a redistributed boundary snaps to a valley this close
    big_move=0.15,      # automatic moves above this go to review instead
    tail_max=1.20,      # longest line-end extension considered
    tail_gap=0.06,      # a quiet gap this long inside a tail = maybe another sound
    min_word=0.08,
    min_move=0.03,      # smaller moves are within the strip's own noise
)

# a word starting with these owns the frication before its voicing
_FRIC_START = set("ਸਸ਼ਖਫਛਚਹਖ਼ਫ਼ਜ਼ਝ")


def _letters(word):
    return [c for c in unicodedata.normalize("NFC", word) if _is_consonant(c) or c in "ਅਆਇਈਉਊਏਐਓਔੴ"]


def _spoken_idx(words):
    return [k for k, w in enumerate(words) if not is_marker(w["word"])]


def valley_edges(strip, a, b, clear_db):
    """Clear valleys in [a, b], each as (cut, depth, minimum): the cut is
    the valley's rising edge, where the next sound comes up halfway out
    of the valley -- the next word's onset, not the middle of the
    previous word's fading tail."""
    out = []
    for t, depth, v in strip.dips(a, b):
        if depth < clear_db:
            continue
        j = strip.i(t)
        target = v + 0.5 * depth
        while j + 1 < strip.n and strip.s[j] < target and (j - strip.i(t)) * HOP < 0.12:
            j += 1
        out.append((round(strip.t(j), 2), float(depth), round(t, 2)))
    return out


def frication_end(strip, t, reach=0.10):
    """If the sound at t is frication (the 4-8 kHz band within 25 dB of
    the voice band, with no strong voicing), the time it stops, else
    None. Voiced harmonics also reach 4-8 kHz, so the band alone is
    not enough."""
    def fric(j):
        return strip.hf[j] >= strip.s[j] - 25.0 and strip.s[j] < strip.loud - 10.0
    i = strip.i(t)
    if not (fric(i) or fric(max(0, i - 1))):
        return None
    j = i
    while j < strip.n and fric(j) and (j - i) * HOP < reach:
        j += 1
    return strip.t(j)


def _ends_in_fricative(word):
    """Spoken form ends in a fricative consonant (optionally with a
    short final ਿ/ੁ, often silent), e.g. ਜਿਸ, ਮਾਣਸੁ."""
    w = unicodedata.normalize("NFC", word or "").rstrip("ਂੰ")
    if w and w[-1] in "ਿੁ":
        w = w[:-1]
    if w and w[-1] == "਼":
        return len(w) > 1 and w[-2] in "ਸਖਫਜ"
    return bool(w) and w[-1] in "ਸਸ਼ਖਫਛਖ਼ਫ਼ਜ਼"


def refine_job(data, strip, rules=None, params=None):
    """Refine one final JSON (dict, app_data shape). Returns
    (refined_data, report): report has per-word info and the review
    list. The input is not modified."""
    p = dict(P, **(params or {}))
    d = json.loads(json.dumps(data))
    lines = d["lines"]
    report = {"words": [], "review": [], "params": p,
              "levels": {"floor": strip.floor, "loud": strip.loud, "on": strip.on}}

    flat = []
    for li, line in enumerate(lines):
        ws = line["words"]
        sung = sung_forms(ws, rules)
        sp = _spoken_idx(ws)
        for pos, k in enumerate(sp):
            w = ws[k]
            if w.get("start") is None:
                continue
            flat.append(dict(li=li, k=k, w=w, sung=sung[k],
                             weight=syllable_weight(sung[k]) if sung[k] else 0.0,
                             first=pos == 0, last=pos == len(sp) - 1,
                             s0=w["start"], e0=w["end"]))
    for j, f in enumerate(flat):
        f["nxt"] = flat[j + 1] if j + 1 < len(flat) else None
        f["prv"] = flat[j - 1] if j > 0 else None
        f["flags"], f["moves"] = [], []

    # ---- pace: median seconds per weight unit over the line's confident
    #      words (both edges at a clear valley or in quiet; never a
    #      line-final word, which reciters stretch)
    def edge_ok(t):
        return strip.level(t) < strip.on or any(x[1] >= p["clear_db"] for x in strip.dips(t - 0.04, t + 0.04))

    allrates, by_line = [], {}
    for f in flat:
        dur = f["e0"] - f["s0"]
        if not f["last"] and f["weight"] > 0 and dur > 0.05 and edge_ok(f["s0"]) and edge_ok(f["e0"]):
            by_line.setdefault(f["li"], []).append(dur / f["weight"])
            allrates.append(dur / f["weight"])
    ang_pace = float(np.median(allrates)) if allrates else 0.2
    for f in flat:
        rs = by_line.get(f["li"], [])
        f["pace"] = float(np.median(rs)) if len(rs) >= 3 else ang_pace
        f["exp"] = f["weight"] * f["pace"]

    def dur(f):
        return f["w"]["end"] - f["w"]["start"]

    def squeezed(f):
        return f["exp"] > 0 and dur(f) < p["squeeze"] * f["exp"]

    def stretched(f):
        return f["exp"] > 0 and dur(f) > p["stretch"] * f["exp"] and dur(f) - f["exp"] > 0.4

    for f in flat:
        f["sq0"] = squeezed(f)

    def set_boundary(f, g, t, why):
        """Move the f|g boundary to t, unless the move is noise-sized or
        would squeeze a word that was not squeezed. Returns True if moved."""
        t = round(t, 2)
        b = f["w"]["end"]
        if abs(t - b) < p["min_move"]:
            return False
        if t - f["w"]["start"] < p["squeeze"] * f["exp"] and not squeezed(f):
            return False
        if g is not None and g["w"]["end"] - t < p["squeeze"] * g["exp"] and not squeezed(g):
            return False
        f["moves"].append((why, f["w"]["end"], t))
        f["w"]["end"] = t
        if g is not None:
            g["w"]["start"] = t
        return True

    def joined(f, g):
        return g is not None and g["li"] == f["li"] and abs(f["w"]["end"] - g["w"]["start"]) < 0.015

    # ---- 1) squeezed runs beside a stretched word: redistribute by
    #      expected length, snap each boundary to a valley edge, and send
    #      every one to review (these are the title-line failures: a sung
    #      digit or ਮਃ parked after the stretch that really holds it)
    in_group = set()
    by_li = {}
    for f in flat:
        by_li.setdefault(f["li"], []).append(f)
    for li, ws in by_li.items():
        j = 0
        while j < len(ws):
            if not squeezed(ws[j]):
                j += 1
                continue
            r0 = j
            while j + 1 < len(ws) and squeezed(ws[j + 1]) and joined(ws[j], ws[j + 1]):
                j += 1
            r1 = j
            j += 1
            grp = None
            if r0 > 0 and stretched(ws[r0 - 1]) and joined(ws[r0 - 1], ws[r0]):
                grp = ws[r0 - 1:r1 + 1]
            elif r1 + 1 < len(ws) and stretched(ws[r1 + 1]) and joined(ws[r1], ws[r1 + 1]):
                grp = ws[r0:r1 + 2]
            if not grp:
                continue
            g0, g1 = grp[0]["w"]["start"], grp[-1]["w"]["end"]
            if grp[-1]["last"]:
                # the run may sit past the line's real end: measure it
                lim = grp[-1]["nxt"]["w"]["start"] if grp[-1]["nxt"] else g1
                g1 = min(g1, strip.trail_off(g0 + 0.2, lim) + 0.03)
            W = sum(x["weight"] for x in grp) or 1.0
            acc = 0.0
            for x, y in zip(grp[:-1], grp[1:]):
                acc += x["weight"]
                target = g0 + (g1 - g0) * acc / W
                edges = valley_edges(strip, target - p["group_snap"], target + p["group_snap"], p["clear_db"])
                edges.sort(key=lambda e: -(e[1] - 20.0 * abs(e[0] - target)))
                cands = _dedupe([(e[0], f"valley {e[1]:.0f} dB") for e in edges[:3]]
                                + [(round(target, 2), "by expected length")])[:3]
                report["review"].append(dict(
                    kind="internal", a=x, b=y, t0=x["w"]["end"], reason="squeezed run beside a stretched word",
                    group=[z["w"]["word"] for z in grp], cands=cands, proposal=cands[0][0]))
                in_group.add(id(x)); in_group.add(id(y))

    # ---- 2) line-final words (before any squeeze check: a short
    #      line-final word is usually cut off, not squeezed): end where the voice trails off
    for f in flat:
        if not f["last"] or id(f) in in_group:
            continue
        g = f["nxt"]
        s, e = f["w"]["start"], f["w"]["end"]
        limit = (g["w"]["start"] - 0.02) if g else strip.t(strip.n - 1)
        limit = min(limit, e + p["tail_max"]) if e < limit else limit
        if limit <= s + p["min_word"]:
            continue
        walk_from = min(max(s + 0.12, e - 0.25), limit)
        off = strip.trail_off(walk_from, limit)
        new_e = round(min(limit, off + 0.03), 2)
        if new_e > e + 0.02:
            # continuous voice from the old end to the new one = the same
            # held sound: extend. A quiet gap inside = maybe another sound
            i0, i1 = strip.i(e), strip.i(new_e - 0.03)
            quiet = strip.s[i0:i1] < strip.on
            run, longest = 0, 0
            for q in quiet:
                run = run + 1 if q else 0
                longest = max(longest, run)
            if longest * HOP < p["tail_gap"]:
                f["moves"].append(("tail", e, new_e))
                f["w"]["end"] = new_e
            else:
                report["review"].append(dict(kind="tail", a=f, b=g, t0=e, reason="line-end sound after a gap",
                                             cands=[(new_e, "trail-off"), (round(e + longest * 0 + (new_e - e) / 2, 2), "halfway")],
                                             proposal=new_e))
        # a V4 end later than the trail-off is kept: the decay past the
        # 'on' level is still audible, and the playback pads it anyway

    # ---- 3) a squeezed word beside unclaimed time (a gap V4 left
    #      between words, often where a sung digit was dropped): take the
    #      voiced part of the gap. Unbroken voice = automatic, else review
    def longest_quiet(a, b):
        run = best = 0
        for q in strip.s[strip.i(a):strip.i(b)] < strip.on:
            run = run + 1 if q else 0
            best = max(best, run)
        return best * HOP

    for f in flat:
        if id(f) in in_group or not squeezed(f):
            continue
        g, h = f["nxt"], f["prv"]
        s, e = f["w"]["start"], f["w"]["end"]
        if g is not None and g["w"]["start"] - e > 0.10 and not f["last"]:
            limit = g["w"]["start"] - 0.02
            new_e = round(min(limit, strip.trail_off(max(e, s + 0.05), limit) + 0.03), 2)
            if new_e > e + p["min_move"]:
                if longest_quiet(e, new_e - 0.03) < p["tail_gap"]:
                    f["moves"].append(("gap", e, new_e)); f["w"]["end"] = new_e
                else:
                    exp_e = round(min(limit, s + f["exp"]), 2)
                    report["review"].append(dict(kind="tail", a=f, b=g, t0=e, reason="squeezed word beside a gap",
                                                 cands=_dedupe([(new_e, "trail-off"), (exp_e, "by expected length")]),
                                                 proposal=new_e))
                continue
        if h is not None and s - h["w"]["end"] > 0.10 and not f["first"]:
            limit = h["w"]["end"] + 0.02
            new_s = round(max(limit, strip.onset_before(min(s, e - 0.05), limit) - 0.02), 2)
            if new_s < s - p["min_move"]:
                if longest_quiet(new_s + 0.02, s) < p["tail_gap"]:
                    f["moves"].append(("gap-start", s, new_s)); f["w"]["start"] = new_s
                else:
                    report["review"].append(dict(kind="start", a=f, b=None, t0=s, reason="squeezed word beside a gap",
                                                 cands=_dedupe([(new_s, "onset"), (round(max(limit, e - f["exp"]), 2), "by expected length")]),
                                                 proposal=new_s))

    # ---- 4) ordinary joined boundaries
    for f in flat:
        g = f["nxt"]
        if not joined(f, g) or id(f) in in_group or id(g) in in_group:
            continue
        b = g["w"]["start"]
        # 2a) never cut inside the previous word's release noise
        nf = _letters(g["sung"] or "")
        if _ends_in_fricative(f["sung"]) and not (nf and nf[0] in _FRIC_START):
            fe = frication_end(strip, b)
            if fe is not None and fe - b > 0.015 and fe + 0.01 < g["w"]["end"] - p["min_word"]:
                if set_boundary(f, g, fe + 0.01, "release"):
                    continue
        # 2b) a cut inside loud sound moves to a clear valley edge close by
        if strip.level(b) >= strip.on and not any(abs(e[2] - b) <= 0.03 or abs(e[0] - b) <= 0.03
                                                  for e in valley_edges(strip, b - 0.05, b + 0.05, p["clear_db"])):
            lo = max(f["w"]["start"] + p["min_word"], b - p["near"])
            hi = min(g["w"]["end"] - p["min_word"], b + p["near"])
            edges = valley_edges(strip, lo, hi, p["clear_db"])
            if squeezed(f):
                edges = [e for e in edges if e[0] > b]
            if squeezed(g):
                edges = [e for e in edges if e[0] < b]
            if edges:
                best = max(edges, key=lambda e: e[1] - 40.0 * abs(e[0] - b))
                if set_boundary(f, g, best[0], "valley"):
                    continue
        # 2c) a squeezed word with a neighbour that can spare time
        if squeezed(f) != squeezed(g):
            sq, other = (f, g) if squeezed(f) else (g, f)
            spare = dur(other) - max(p["spare"] * other["exp"], 2 * p["min_word"])
            if spare > 0.05:
                if sq is f:
                    edges = [e for e in valley_edges(strip, b + 0.02, b + spare, p["clear_db"])]
                else:
                    edges = [e for e in valley_edges(strip, b - spare, b - 0.02, p["clear_db"])]
                edges.sort(key=lambda e: -(e[1] - 20.0 * abs(e[0] - b)))
                if edges and abs(edges[0][0] - b) <= p["near"] and set_boundary(f, g, edges[0][0], "squeezed"):
                    pass
                else:
                    reason = "squeezed word, valley beyond reach" if edges else "squeezed word, no clear valley"
                    cands = [(e[0], f"valley {e[1]:.0f} dB") for e in edges[:2]]
                    if not edges:
                        # weaker valleys, and where the expected lengths put it
                        lo_, hi_ = (b + 0.02, b + spare) if sq is f else (b - spare, b - 0.02)
                        weak = sorted(valley_edges(strip, lo_, hi_, 3.0), key=lambda e: -e[1])
                        cands = [(e[0], f"weak valley {e[1]:.0f} dB") for e in weak[:1]]
                    want = (f["w"]["start"] + f["exp"]) if sq is f else (g["w"]["end"] - g["exp"])
                    want = min(max(want, b - spare), b + spare)
                    cands.append((round(want, 2), "by expected length"))
                    cands = _dedupe(cands)[:3]
                    report["review"].append(dict(kind="internal", a=f, b=g, t0=b, reason=reason,
                                                 cands=cands, proposal=cands[0][0]))

    _park_markers(lines)

    # ---- 5) per-word report and confidence
    review_ids = {}
    for r in report["review"]:
        review_ids.setdefault(id(r["a"]), r["reason"])
        if r["b"] is not None and r["kind"] == "internal":
            review_ids.setdefault(id(r["b"]), r["reason"])
    for f in flat:
        conf = 1.0
        sq1 = squeezed(f)
        if sq1:
            f["flags"].append("squeezed too short"); conf -= 0.4
        if id(f) in review_ids:
            f["flags"].append("signals disagree: " + review_ids[id(f)]); conf -= 0.3
        if strip.level(f["w"]["end"]) >= strip.on and not (f["nxt"] and joined(f, f["nxt"])):
            f["flags"].append("ends in sound"); conf -= 0.2
        report["words"].append(dict(
            line=f["li"] + 1, k=f["k"], word=f["w"]["word"], sung=f["sung"],
            weight=round(f["weight"], 2), pace=round(f["pace"], 3), exp=round(f["exp"], 2),
            v4=[f["s0"], f["e0"]], new=[f["w"]["start"], f["w"]["end"]], last=f["last"],
            squeezed_v4=f["sq0"], squeezed_new=sq1, flags=f["flags"], moves=f["moves"],
            conf=round(max(0.0, conf), 2)))
    rv = []
    for r in report["review"]:
        a, b = r["a"], r["b"]
        rv.append(dict(kind=r["kind"], line=a["li"] + 1, reason=r.get("reason"),
                       word=a["w"]["word"], k=a["k"], sung=a["sung"],
                       next_word=b["w"]["word"] if b else None, next_sung=b["sung"] if b else None,
                       next_k=b["k"] if b else None, next_line=(b["li"] + 1) if b else None,
                       boundary=r["t0"], proposal=r.get("proposal"), cands=r["cands"], group=r.get("group"),
                       word_v4=[a["s0"], a["e0"]], next_v4=[b["s0"], b["e0"]] if b else None,
                       exp=round(a["exp"], 2), next_exp=round(b["exp"], 2) if b else None))
    report["review"] = rv
    report["ang_pace"] = ang_pace
    return d, report


def _dedupe(cands, sep=0.04):
    out = []
    for t, note in cands:
        if all(abs(t - u) >= sep for u, _ in out):
            out.append((t, note))
    return out


def _park_markers(lines):
    """Markers sit zero-width at the previous spoken word's end; line
    start/end follow their words."""
    for line in lines:
        last_end = None
        for w in line["words"]:
            if is_marker(w["word"]):
                if last_end is not None:
                    w["start"] = w["end"] = last_end
            elif w.get("start") is not None:
                last_end = w["end"]
        if line["words"]:
            line["start"] = line["words"][0]["start"]
            line["end"] = max(x["end"] for x in line["words"] if x.get("end") is not None)


def apply_decisions(data, decisions):
    """Apply reviewed boundary decisions: a list of
    {"line": L, "k": K, "kind": "internal"|"tail"|"start", "t": seconds | null, ...}
    (t null = 'none fits', boundary stays). Internal: word K's end and
    the next spoken word's start move to t. Tail: word K's end -> t and
    trailing markers follow. Start: word K's start -> t."""
    d = json.loads(json.dumps(data))
    for dec in decisions:
        if dec.get("t") is None:
            continue
        ws = d["lines"][dec["line"] - 1]["words"]
        k, t = dec["k"], round(float(dec["t"]), 2)
        # a decision that would leave either word under 50 ms is not
        # applied (it stays open for a listener)
        if dec["kind"] == "start" and t > ws[k]["end"] - 0.05:
            continue
        if dec["kind"] != "start" and t < ws[k]["start"] + 0.05:
            continue
        if dec["kind"] == "internal":
            nw = d["lines"][dec.get("next_line", dec["line"]) - 1]["words"][dec["next_k"]]
            if t > nw["end"] - 0.05:
                continue
        if dec["kind"] == "start":
            ws[k]["start"] = t
            continue
        ws[k]["end"] = t
        if dec["kind"] == "internal":
            nl = dec.get("next_line", dec["line"])
            nws = d["lines"][nl - 1]["words"]
            nws[dec["next_k"]]["start"] = t
        for w in ws[k + 1:]:
            if is_marker(w["word"]):
                w["start"] = w["end"] = t
            else:
                break
    for line in d["lines"]:
        if line["words"]:
            line["start"] = line["words"][0]["start"]
            line["end"] = max(x["end"] for x in line["words"] if x.get("end") is not None)
    return d
