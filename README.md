# Gurbani Timestamper

Per-word timestamps for Gurbani recitation audio — the pipeline behind
the word highlighting in the
[Gurbani Checker](https://karamofficial.github.io/gurbani-checker/) and
[Gurbani Reader](https://karamofficial.github.io/gurbani-reader/).

Give it one Ang (page) of Sri Guru Granth Sahib Ji — the written text
plus the recitation mp3 — and it produces a JSON where **every written
word carries the second it is sung**, including the words that are
only implied: title digits are expanded to what the reciter actually
says (ਮਹਲਾ ੫ → ਪੰਜਵਾ), and unspoken print markers (॥੧॥, subscript
digits) are parked at zero width so they can never steal sound from a
real word.

## The pipeline

Seven stages, each a readable script in `stages/`, orchestrated by
`run.py`. Every stage's output is a file in `output/`; a stage whose
output exists is skipped, so runs resume where they stopped.

| # | Stage | What it does |
|---|-------|--------------|
| 1 | `1_emissions.py` | wav2vec2 CTC posteriors for the whole Ang, cached to disk |
| 2 | `2_align_v2.py` | Per-line forced alignment (MID/WIDE windows) + energy snap → **V2** |
| 3 | `3_detect.py` | Free decode of the whole Ang (IndicConformer) → detector anchors |
| 4 | `4_onsets.py` | Acoustic onset correction: a word after a pause starts where its sound starts, verified against its own pause and the stage-3 anchors → **V3** |
| 5 | `5_famap.py` | Ordered Viterbi char-map alignment (IndicConformer) with the granth grammar from `rules/` — title digits get their **sung** words here |
| 6 | `6_build_v5.py` | Merge: words whose onset stage 4 verified keep V3; all others take the stage-5 start, shifted by the measured median FA lag; monotonic order enforced |
| 7 | `7_finalize.py` | Optional human overrides (`overrides/ang<N>.json`) + the unspoken-marker zero-width pass → **final** |

The method in one paragraph: never trust a single aligner. The CTC
baseline says roughly where each line is; forced alignment refines it
per line; the onset pass re-anchors every post-pause word on measured
sound (band-energy walk-back from the following sound, not a forward
guess); the char-map pass provides an independent, grammar-aware
reading; and the merge keeps whichever source was *verified* for each
word. Anything the aligners reject goes to a review list — it is
never silently dropped.

## Quickstart

```bash
pip install -r requirements.txt

# data for the Angs you want (see "Data and models" below):
#   app_data/ang<N>.json   audio/ang<N>.mp3

python run.py --ang 216
# -> output/ang216.final.json

# also drop the Checker/Reader file straight into a checker checkout:
python run.py --angs 14,216,323 --checker-dir ../gurbani-checker-repo/data  # writes ang<N>.v4.json + updates datasets.json
```

On Google Colab (GPU makes stages 1–2 fast): open
`colab/gurbani_timestamper_colab.ipynb` and follow it top to bottom.

Grammar sanity check (no models needed):

```bash
python tests/test_grammar_sggs.py
```

## Data and models

Nothing large lives in git. A run needs, inside the workdir
(`--workdir`, default = this repo):

- `app_data/ang<N>.json` — the written lines of the Ang with the CTC
  baseline word timings. This is the published Checker data,
  reassembled per Ang.
- `audio/ang<N>.mp3` — the recitation. The SGGS recordings used here
  (Bhagat Jaswant Singh Ji's Sehaj Paath) are mirrored byte-identical
  at `karamofficial.github.io/gurbani-audio-1` (Ang 1–500), `-2`
  (501–1000), `-3` (1001–1430) as `ang<N>.mp3`.

Two models:

- **wav2vec2-large-xlsr-punjabi** (`manandey/wav2vec2-large-xlsr-punjabi`
  on Hugging Face) — stages 1–2. Downloaded to the standard HF cache.
- **IndicConformer Punjabi CTC** (ONNX, fp32) — stages 3 and 5.
  Point `GTS_MODEL` at the file:
  `GTS_MODEL=/path/to/indicconformer-pa-ctc-fp32.onnx python run.py --ang 216`

## The grammar lives in `rules/`

The pipeline stages are granth-agnostic. Everything that depends on
*which scripture this is* lives in one module per granth:

- `rules/sggs.py` — the settled SGGS title-digit grammar: position →
  ordinal (ਮਹਲਾ ੫ = ਪੰਜਵਾ), count → cardinal (ਪੰਚਪਦੇ ੯ = ਨੌ), oblique
  after ਮਹਲੇ, feminine after ਗਉੜੀ/ਪੂਰਬੀ, silence for the ਸਵਈਏ
  set-numbers, subscripts never spoken. Every rule was settled with
  the recitation audio, the Vishraam Pothi, and the owner's ear; the
  case registry with audio clips lives at
  [karamofficial.github.io/gurbani-edge-cases](https://karamofficial.github.io/gurbani-edge-cases/).
- `rules/base.py` — the two-function interface a rules module provides.
- `rules/dasam.py` — a stub for Dasam Granth, with the known starting
  points (ਪਾਤਸ਼ਾਹੀ ਦਸਵੀਂ) and the method for settling its cases. It
  raises rather than guess.

**Another SGGS recording** (a different reciter/source) needs no code
change at all: same `app_data/`, new `audio/`, run.

**Another granth**: write `rules/<name>.py` exposing the `base.py`
interface, register it in `rules/__init__.py`, run with
`--granth <name>`. Settle its edge cases first, the same way SGGS was
settled — grammar by ear and source, never by assumption.

## Human overrides

If a human has verified a specific word's start by ear (as was done
for Ang 196), record it in `overrides/ang<N>.json`:

```json
[[38, "ਜਲਿ", 231.17]]
```

`[line, word-prefix, start-seconds]` — applied at stage 7, before the
marker pass. Overrides are trace-verified facts, not tuning knobs:
one entry per ear-checked word, each traceable to a review.

## Layout

```
run.py                  orchestrator (resumable, per-Ang)
stages/                 the seven stages, in order
lib/                    model + alignment support code
rules/                  per-granth spoken-form grammar
tests/                  grammar routing tests
overrides/              ear-verified word starts, per Ang
colab/                  ready-to-run Colab notebook
```
