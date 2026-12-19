#!/usr/bin/env python3
"""Render a review crop for one doubtful boundary: spectrogram (0-8 kHz),
waveform, and the energy strip, with the V4 boundary and 2-3 lettered
candidate boundaries marked, plus every word's span on top.

The reviewer (Claude, then the owner for what is still unsure) looks
at the picture together with the words and the numbers and picks a
letter, or says none fits. Needs matplotlib (review only; the
pipeline itself does not).
"""
import os
import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
except ImportError:  # pragma: no cover
    plt = None

LETTERS = "ABCD"
COLORS = ["#d62728", "#1f77b4", "#2ca02c", "#9467bd"]


def _font(path):
    if path and os.path.exists(path):
        font_manager.fontManager.addfont(path)
        return font_manager.FontProperties(fname=path, size=11)
    return None


def render(wav, sr, t0, t1, words, v4_t, cands, out_png, title="", strip=None,
           font_path=None):
    """words: [(label, start, end)], v4_t: the V4 boundary (or None),
    cands: [(t, note)] up to 4, lettered A.. in order."""
    if plt is None:
        raise RuntimeError("matplotlib is needed to render review crops")
    fp = _font(font_path)
    a, b = int(max(0, t0) * sr), int(min(len(wav) / sr, t1) * sr)
    seg = wav[a:b]
    tt = np.arange(len(seg)) / sr + a / sr
    fig, ax = plt.subplots(3, 1, figsize=(12, 7.2), sharex=True,
                           gridspec_kw=dict(height_ratios=[3, 1.2, 1.6], hspace=0.06))
    # spectrogram
    nfft, hop = 512, 80
    if len(seg) > nfft:
        idx = np.arange(nfft)[None, :] + hop * np.arange((len(seg) - nfft) // hop)[:, None]
        S = np.abs(np.fft.rfft(seg[idx] * np.hanning(nfft)[None, :], axis=1)) ** 2
        S = 10 * np.log10(S + 1e-10).T
        vmax = np.percentile(S, 99.5)
        ax[0].imshow(S, origin="lower", aspect="auto", cmap="magma", vmin=vmax - 70, vmax=vmax,
                     extent=[a / sr + nfft / 2 / sr, a / sr + (nfft / 2 + hop * S.shape[1]) / sr, 0, sr / 2])
    ax[0].set_ylim(0, 8000)
    ax[0].set_ylabel("Hz")
    # waveform
    ax[1].plot(tt, seg, lw=0.4, color="#333")
    ax[1].set_yticks([])
    # energy strip
    if strip is not None:
        i0, i1 = strip.i(t0), strip.i(t1)
        ts = np.arange(i0, i1) * 0.01
        ax[2].plot(ts, strip.s[i0:i1], color="#333", lw=1.2, label="voice band dB")
        if getattr(strip, "hf", None) is not None:
            ax[2].plot(ts, strip.hf[i0:i1], color="#999", lw=0.9, label="4-8 kHz dB")
        ax[2].axhline(strip.on, color="#2ca02c", lw=0.8, ls=":")
        ax[2].axhline(strip.floor, color="#999", lw=0.8, ls=":")
        ax[2].legend(loc="lower left", fontsize=8, frameon=False)
    ax[2].set_xlabel("seconds")
    # word spans on top of the spectrogram
    for j, (lab, s, e) in enumerate(words):
        if e < t0 or s > t1:
            continue
        y = 7300 if j % 2 == 0 else 6500
        ax[0].plot([max(s, t0), min(e, t1)], [y, y], color="white", lw=3, alpha=0.8)
        ax[0].text((max(s, t0) + min(e, t1)) / 2, y + 220, lab, ha="center", va="bottom",
                   color="white", fontproperties=fp, fontsize=11)
    # boundaries
    for axx in ax:
        if v4_t is not None:
            axx.axvline(v4_t, color="white" if axx is ax[0] else "#777", ls="--", lw=1.4)
        for n, (t, _) in enumerate(cands[:4]):
            axx.axvline(t, color=COLORS[n], lw=1.6)
    for n, (t, note) in enumerate(cands[:4]):
        ax[0].text(t, 400, f" {LETTERS[n]}", color=COLORS[n], fontsize=15, weight="bold",
                   bbox=dict(facecolor="white", alpha=0.75, lw=0, pad=1))
    if v4_t is not None:
        ax[0].text(v4_t, 1500, " V4", color="white", fontsize=11, weight="bold")
    ax[0].set_title(title, fontproperties=fp, fontsize=12, loc="left")
    ax[2].set_xlim(t0, t1)
    ax[2].xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.1))
    for lab in ax[2].get_xticklabels():
        lab.set_fontsize(7)
    fig.savefig(out_png, dpi=90, bbox_inches="tight")
    plt.close(fig)
    return out_png
