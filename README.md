# Gurbani Timestamper

> **Working on the timer now? Start with [GUIDE.md](GUIDE.md)** (setup, runs, the regression
> check, updating the Checker and Reader) and [LOG.md](LOG.md) (one entry a round). The live
> timings come from the Fast pass in `lib/fastalign.py` over saved model output; the seven-stage
> pipeline below is the earlier version, kept for history.

Per-word timestamps for Gurbani recitation audio — the pipeline behind
the word highlighting in the
[Gurbani Checker](https://karamofficial.github.io/gurbani-checker/) and
[Gurbani Reader](https://karamofficial.github.io/gurbani-reader/).

Give it a recitation — the written text plus the audio — and it
produces a JSON where **every written word carries the second it is
sung**, including the words that are only implied: title digits are
expanded to what the reciter actually says (ਮਹਲਾ ੫ → ਪੰਜਵਾ), and
unspoken print markers (॥੧॥, subscript digits) are parked at zero
width so they can never steal sound from a real word.

It was built for one Ang (page) of Sri Guru Granth Sahib Ji at a
time, but nothing in the stages is Ang-shaped: any audio+text pair
whose text JSON follows the app_data shape can be timestamped, and
SGGS Angs and Nitnem Banis are presets over the same machinery.

## The pipeline

Seven stages, each a readable script in `stages/`, orchestrated by
`timestamp.py` (`run.py` is a back-compatible wrapper with the flags
it always had). Every stage's output is a file in `output/`, named by
the job's stem; a stage whose output exists is skipped, so runs
resume where they stopped.

| # | Stage | What it does |
|---|-------|--------------|
| 1 | `1_emissions.py` | wav2vec2 CTC posteriors for the whole text, cached to disk |
| 2 | `2_align_v2.py` | Per-line forced alignment (MID/WIDE windows) + energy snap → **V2** |
| 3 | `3_detect.py` | Free decode of the whole audio (IndicConformer) → detector anchors |
| 4 | `4_onsets.py` | Acoustic onset correction: a word after a pause starts where its sound starts, verified against its own pause and the stage-3 anchors → **V3** |
| 5 | `5_famap.py` | Ordered Viterbi char-map alignment (IndicConformer) with the granth grammar from `rules/` — title digits get their **sung** words here; verse markers get no token path at all |
| 6 | `6_build_v5.py` | Merge: words whose onset stage 4 verified keep V3; all others take the stage-5 start, shifted by the measured median FA lag; monotonic order enforced over spoken words (markers are transparent — see below) |
| 7 | `7_finalize.py` | Optional human overrides (`overrides/<stem>.json`) + the unspoken-marker zero-width pass → **final** |

### Verse markers own no time

A verse marker (॥੧॥, ॥੪॥੮੧॥੧੫੦॥, ।) is print, not speech — like a
comma, it gets no time stretch. The rule is enforced in one place,
`lib/markers.py`, and every stage honours it: markers receive no
tokens in the stage-5 char map, are never rescued and never take or
impose a minimum gap in the stage-6 merge, and are parked zero-width
(start == end == the previous spoken word's measured end) in the
final JSON. `compare_finals.py` likewise reports marker deltas
separately and keeps them out of accuracy accounting.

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

# --- SGGS Ang preset (data as in "Data and models" below):
#   app_data/ang<N>.json   audio/ang<N>.mp3
python timestamp.py --ang 216
# -> output/ang216.final.json      (python run.py --ang 216 works too)
#    output/ang216.refined.json    stage 8: boundaries refined against the audio
#    output/ang216.review.json     per-word report + boundaries still open for review

# also drop the Checker/Reader file straight into a checker checkout:
python timestamp.py --angs 14,216,323 --checker-dir ../gurbani-checker-repo/data  # writes ang<N>.v4.json + updates datasets.json

# --- Bani preset: the workdir holds the Bani's joined mp3 and its
# written lines, laid out exactly like an Ang's files:
#   app_data/japji.json   audio/japji.mp3
python timestamp.py --bani japji
# -> output/japji.final.json

# --- Any audio+text pair: the text JSON is app_data-shaped
# ({"lines": [{"line", "start", "end", "text", "words": [...]}, ...]} —
# written lines with a rough baseline timing per word). The pair is
# staged into the workdir under a job stem (--name, default: the
# audio file's basename) and the final JSON lands at --out:
python timestamp.py --audio kirtan.mp3 --text kirtan.json --out kirtan.final.json --name sohila
```

On Google Colab: open `colab/gurbani_timestamper_colab.ipynb` and
follow it top to bottom. For the GPU build of the IndicConformer
runtime, install `onnxruntime-gpu` after the requirements — the
pipeline picks CUDA providers automatically when they are offered
(and falls back to CPU exactly as before when they are not).

Sanity checks (no models needed):

```bash
python tests/test_grammar_sggs.py    # granth grammar routing
python tests/test_markers.py         # verse-marker rule
python tests/test_cli_routing.py     # entry-point routing
python tests/test_w2v_device.py      # wav2vec2 device selection
python tests/test_refine.py          # stage-8 refinement (synthetic audio, no models)
```

## Data and models

Nothing large lives in git. A run needs, inside the workdir
(`--workdir`, default = this repo), two files per job stem:

- `app_data/<stem>.json` — the written lines with baseline word
  timings, in the app_data shape (`lines[].words[]` with `word`,
  `start`, `end`). For SGGS Angs this is the published Checker data,
  reassembled per Ang; for a Bani, the Bani's lines in the same
  shape; for any other pair, the same shape built from whatever
  baseline produced it.
- `audio/<stem>.mp3` — the recitation. The SGGS recordings used here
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

## Stage 8: boundary refinement and review

Stage 8 (`stages/8_refine.py`, logic in `lib/refine.py`) keeps the
stage-7 timings as the base and only moves a boundary when the audio
backs it:

- **Expected length.** Each word's sung form (digits and ਮਃ expanded
  through the granth rules) gets a syllable weight from its letters
  and vowel signs. Times the reciter's pace (median seconds per unit
  over the line's confident words) gives an expected length. It is a
  guide: reciters stretch words at pauses and line ends.
- **Line ends** extend to where the voice trails off, automatically
  when the voice is unbroken, otherwise into the review list.
- **Squeezed words** (under 0.55 x expected) take time from a
  neighbour that can spare it, or from a gap stage 7 left unassigned,
  but only to a clear energy valley close by.
- **Ordinary boundaries** inside loud sound move to the rising edge of
  a clear valley within 0.1 s; a word-final ਸ-type hiss stays with its
  word. No move under 30 ms, and no move that would squeeze a word.
- **Disagreements** (a squeezed run beside a stretched word, a valley
  out of reach, a line-end sound after a gap) are not moved: they go
  to `output/<stem>.review.json` with 2-3 candidate times.
  `lib/review_crop.py` renders a spectrogram + waveform + energy crop
  with the candidates marked; a reviewer picks one, keeps the old
  boundary, or leaves it open. Decisions live in
  `reviews/<stem>.json` (`{"line", "k", "kind", "t", "verdict",
  "note"}`; `t` null = still open) and are applied on the next run.
  Open items stay flagged for a listener.

## Layout

```
timestamp.py            orchestrator (resumable; any pair + --ang/--bani presets)
run.py                  back-compatible wrapper over timestamp.py
compare_finals.py       A/B compare of two finals (spoken vs marker deltas)
stages/                 the eight stages, in order (8 = boundary refinement)
lib/                    model + alignment support code (incl. markers.py)
rules/                  per-granth spoken-form grammar
tests/                  grammar, marker, CLI-routing and device tests
overrides/              ear-verified word starts, per job stem
reviews/                reviewed boundary decisions for stage 8, per job stem
colab/                  ready-to-run Colab notebook
```
