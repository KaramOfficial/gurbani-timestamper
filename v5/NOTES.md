> Old handoff notes (Dec 19). The current guide is [../GUIDE.md](../GUIDE.md).

# v5 aligner: handoff notes (work in progress)

Code: `lib/v5align.py`. Not wired into `timestamp.py` yet; stage 8 (`stages/8_refine.py`) is still the live stage.
Scripts here were scratch tools. Their hard-coded paths (model, audio, `/tmp/...`) need changing before reuse.
`tune.py` has never completed a run.

## What it does
- Sung text from `refine.sung_forms`. `VARIANTS` adds alternatives: for ੴ, "ਏਕ ਓਅੰਕਾਰ", the ੴ glyph token, and others. The letter score is the best variant.
- IndicConformer posteriors (ONNX, 40 ms frames) per line region, and a CTC score for every word span (`ctc_table`).
- 10 ms features (`Features`): voicing/pitch, quiet (silence or breath), hiss, flux, stop bursts after a closure, fricative onsets, voice on/off, mid-vowel.
- Anchors: quiet runs ≥ 0.15 s split the line. A silent run of under 0.25 s that ends in a burst is a stop closure, not an anchor.
- Semi-Markov DP per line, with the next line's first word as a sentinel. The span score combines:
  - letter match, with a leading-blank cost (`lead`);
  - a log-normal duration prior (syllable weight × pace, loose before pauses);
  - cut quality;
  - a V4 nearness bonus.
- Hard rules on spans: voiced core ≥ 40 ms, at most 50% quiet, no anchor inside.
- Two passes: line pace from V4, then phrase pace from pass 1.
- Per-cut margins and top-3 candidates come from the forward/backward curves.
- Pins: `load_pins(overrides/<stem>.json)` keeps human-verified starts fixed.
- `CACHE` (a dict) reuses posteriors and letter tables while tuning.

## Current weights
See `W` in `lib/v5align.py`:
- letter 1, dur 6, sig_short .40, sig_long .60, sig_pause 1.10, cut 4;
- burst 1, fric .8, von .6, voff .8, quiet .8, mid 1.2;
- v4 1, v4_s .12, gap_voiced .8, gap_hiss .25;
- min_len .08, max_len 4.5, core .04, anchor .15, lead 1, closure 0.

These are hand-set, not learned.

## What works (spot checks)
| Line | Result |
|---|---|
| 491/24 Gujri Mahalla Tija | ਤੀਜਾ starts at its ਤ release, 263.31. V4 had ਮਹਲਾ to 264.37 and ਤੀਜਾ in the breath. |
| 296/30 ੴ | Sung "ਏਕ ਓਅੰਕਾਰ"; fixed by the variants. |
| 196/25 ਸਿਮਰਉ, 196/31 ਰਹਾਉ | Held vowel kept with its own word; fixed by `lead`. |
| 92/9–10 ਮਰਣਾ / ਹੁਕਮੁ | The silent ਕ closure was taken for a breath and shifted every word. Fixed by the closure exception in `anchors_mask`. |

## What failed or is open
- **Closure rule** (`closure=1`: a stop-initial word starts halfway down the level fall into its closure). It brought the Ang 196 ੫ starts nearer the by-ear values, but scored worse on the ear marks: 22/35 against 28/35 in the earlier run. It is off.
- **Ang 196 by-ear starts:** 7/14 within 50 ms unpinned. The ੫ (ਪੰਜਵਾ) starts land 70–110 ms after the ear values, at the ਪ release. Plan: pin them.
- **The "35 checked words" marks** (`verdicts.py`) are stale. Notes piled up over iterations without being cleared, so the final timings on the original lines should be the reference, not the notes. Rescore against those before any tuning.
- **Fixed in the code but never rerun:** fix 1 below. The first five checks in the next steps have not been rerun since.
- **Not done:**
  - weight learning with a held-out split (planned held-out Angs: 96, 99, 296, 368, 594, and 196 lines 27 and up);
  - the review pass on low-margin cuts (crop renderer: `lib/review_crop.py`);
  - a stage script and tests;
  - the Old/New checker page.
- **Speed:** about 70–110 s per Ang on 4 CPUs, mostly the DP (`span`).

## Next-step checks, by line
After fix 1, recheck:
- 77/11 ਮਿਤ੍ਰਾ: started early, likely from `lead`;
- 208/18 ਕਾਟੀ and 96/24 ਮਹਲਾ / ਘਰੁ: missed by 10 ms;
- 92/10 ਹੁਕਮੁ, 296/30 ੴ, and 196 lines 25 and 31.

## Fixes made after the last full run
1. The closure rule's adjacency check was loosened.
2. Margins are now measured at the DP pick, not at the moved start.
