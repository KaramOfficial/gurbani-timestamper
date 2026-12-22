# Gurbani timestamper: the working guide

Start here. This guide takes a fresh session (cloud or a laptop) from nothing to a live
Reader build with new word timings. **Update it, and add an entry to [LOG.md](LOG.md), every
round.** Older notes ([README.md](README.md), [v5/NOTES.md](v5/NOTES.md), `v5/testset/README.md`)
describe earlier versions and are kept for history only.

## 1. What lives where

| What | Where | Notes |
|---|---|---|
| Timing code | this repo, `main` | `lib/fastalign.py` (the Fast pass), `lib/v5align.py` (line windows, refrains, repeats, sung forms), `lib/refine.py`, `rules/` |
| Run scripts | `v5/full/` (workers), `v5/run/` (one-machine commands) | `v5/mac` is a link to `v5/run`, kept for older notes |
| Model | release [`model-v1`](https://github.com/KaramOfficial/gurbani-timestamper/releases/tag/model-v1) | `indicconformer-pa-ctc-fp32.onnx`; needed only to make new model output |
| Model output (lp) | release [`model-output-v6`](https://github.com/KaramOfficial/gurbani-timestamper/releases/tag/model-output-v6) | one `ang<N>.lp.npz` per Ang and one per Bani, ~12 GB in 9 tars; `MANIFEST.txt` says which Angs each tar holds |
| Ang audio | repos `KaramOfficial/gurbani-audio-1` (Angs 1–500), `-2` (501–1000), `-3` (1001–1430) | the scripts fetch from the Pages site and fall back to `raw.githubusercontent.com` |
| Text and V4 line cuts | `gurbani-checker`, `data/backup/v4-files/` | the input text the timer aligns |
| Live timings | `gurbani-checker`, `data/backup/v6fast/` (full files) and `reader-v6fast/` (the Reader's slim files) | built by the Checker's `pipeline/build_reader_v6fast.py` |
| Reader app | `gurbani-reader`, `main` | loads `reader-v6fast/ang/<N>.json` and `reader-v6fast/bani/<id>.json` from the Checker (`js/config.js`) |
| Test data | `v5/testset/` | `testset.json` (Karam's finals: `original`), `ticks.json` (versions he ticked on the test page), `ear_checks.json` (boundaries he judged by ear), `specs_all.txt` (the 114 test lines) |
| Test page | claude.ai artifact "Timestamper: fast pipeline, all 114 lines" | Karam listens, flags and ticks there; its ticks export to `ticks.json` |

Nothing in the Checker or the Reader loads files from this repo. The Checker's data and the
Reader change only through steps 5 and 6.

## 2. Set up

```bash
git clone https://github.com/KaramOfficial/gurbani-timestamper && cd gurbani-timestamper
pip install -r v5/run/requirements.txt          # numpy, onnxruntime, librosa, scipy, soundfile, soxr, numba
# ffmpeg on PATH (mp3 decode)
export W=$HOME/gts_work                          # work folder: lp/, audio/, runs; outside the repo
# the Checker, sparse: only what the timer reads and writes
git clone --filter=blob:none --sparse https://github.com/KaramOfficial/gurbani-checker $W/gurbani-checker
git -C $W/gurbani-checker sparse-checkout set --no-cone /data/backup/v4-files /data/backup/v6fast /reader-v6fast /reader/ /pipeline/
export GC=$W/gurbani-checker V4D=$W/gurbani-checker/data/backup/v4-files
# the model output: all of it, or only the tars a round needs (ONLY='lp-ang0001-0187.tar ...')
W=$W v5/run/fetch_lp.sh
```

`fetch_lp.sh` uses `curl` (no `gh` sign-in needed), checks every file's sha256 against the
manifest and unpacks into `$W/lp`. An Ang is timed only if its own `.lp.npz` is there.

## 3. Run

```bash
# every Ang and the 8 Nitnem Banis (~3.5 s an Ang per worker on a cold start)
W=$W OUT=v6fast_new V4D=$V4D N=6 v5/run/run_v6fast.sh
# only some Angs, no Banis
W=$W OUT=v6fast_new V4D=$V4D ANGS="92 956" BANIS=0 v5/run/run_v6fast.sh
```

Output: `$W/$OUT/ang<N>.v5.json` (+ `.rep.json`, the per-word report), Banis in
`$W/${OUT}_banis/`. A failed Ang leaves `ang<N>.error.json`. The settings are fixed in
`run_v6fast.sh`: `GTS_W='{"fast": 1}'` (the Fast pass), `GTS_CLAMP=1`, `GTS_GRANTH=sggs`.

After a run of chosen Angs, make the folder whole again with the live files for the rest:

```bash
W=$W GC=$GC v5/run/live_dir.sh            # $W/live: the timings live now, named as a run
W=$W OUT=v6fast_new v5/run/fill_run.sh    # copies live files for every Ang not rerun
```

## 4. Check: what counts as worse

```bash
W=$W GC=$GC v5/run/live_dir.sh
python3 v5/run/compare_runs.py $W/live $W/v6fast_new
python3 v5/run/check_markers.py $W/live $W/v6fast_new 92:4 956:50
```

`compare_runs.py` is the one scoring script. It scores whole runs, which is what goes live,
always the new run against the live one. Its last line is `RESULT: OK` or `RESULT: WORSE on [...]`.

- **Karam's finals** (`testset.json`, 23 lines, 340 boundaries): a boundary counts within 50 ms.
  A line is worse when it loses a boundary or its mean error grows by more than 10 ms.
- **Karam's ticks** (`ticks.json`): a boundary counts within 50 ms of any version he ticked for
  that line. A line is worse when it loses one.
- **Ear verdicts** (`ear_checks.json`): a check that was OK and is now BAD is worse.
- **114 test lines**: lines that moved more than 20 ms are listed, with words squeezed to under
  half their length or under 80 ms flagged. These are for listening, not a pass/fail.
- **Verse markers**: only Angs 947–956 (the ਵਾਹੁ ਵਾਹੁ refrain after pauris 2–21) and Ang 1430's
  last line (sung again) may give a ॥N॥ time. Any other is a bug.

Any `WORSE` blocks the data update until it is fixed or Karam accepts it by ear (then record it
in `ear_checks.json` or `ticks.json` and in LOG.md).

Scores to expect (Dec 22): finals 291/340, ticks 467/476, ear checks 8 of 10 OK
(726:20 ਖਰਚੁ end accepted by ear; 466:17 ਵਿਚਿ start is a known miss in whole runs).

### Why line-by-line tests score higher

`v5/testset/run_test.py` times each test line with only its neighbours (CPU model, cached), and
the old `score_fold.py` trims word ends before scoring. That gives 316/340 on the same finals,
against 291/340 for whole runs. Use it for quick experiments; judge a change by a whole run.
(The Mac's earlier "151/340" was a bug: it scored verse markers too. Fixed.)

## 5. Update the Checker

Only after `RESULT: OK`.

```bash
git -C $GC log --oneline -1                 # note this commit: the one to go back to
W=$W OUT=v6fast_new GC=$GC v5/run/to_checker.sh
cd $GC && git add --sparse data/backup/v6fast reader-v6fast && \
  git -c user.name=KaramOfficial -c user.email=karam421996@gmail.com commit -m "v6 fast rerun ..." && \
  git -c http.postBuffer=524288000 push
```

`to_checker.sh` copies the run into `data/backup/v6fast/` (`.v5.` becomes `.v6fast.`) and
runs `pipeline/build_reader_v6fast.py`, which rewrites only the Reader files that changed
(words `[word, start, end(, sung)]`). To go back: `git revert` the commit and push.

## 6. Build the Reader

```bash
git clone https://github.com/KaramOfficial/gurbani-reader && cd gurbani-reader
grep -o 'reader-build:t[0-9]*' index.html        # live build; take the next number
# SPEC.md §2.1: note the data's Fast version
python3 stamp.py tNN                              # rewrites every ?v= token
```

Boot check: serve the reader with a link to the Checker (`ln -s ../gurbani-checker _gc`, never
committed), open `http://localhost:8765/?selftest` in a browser and read the self-check list.
Without a browser (cloud sessions): `node --check` every `js/*.js` file, check the module
imports resolve, and say plainly that the self-check didn't run. Commit `SPEC.md index.html js`
as Karam and push `main`. Then confirm the push reached GitHub (the commit on `main`, the new
`reader-build` token in `index.html`) and report the build number.

## 7. Names

The dataset is `v6fast` (Checker `data/backup/v6fast/`, `reader-v6fast/`). Reruns of the same
method keep the name: the Checker's history holds every version. A new name only for a new
method; then publish it beside the old one, switch the Reader's `js/config.js`, and keep the old
folder serving, because devices with an older cached Reader still ask for it.

## 8. New model output (GPU, rare)

Only when the model or audio changes. `colab/timestamper_v5_full.ipynb` runs
`v5/full/gpu_pass.py` on a Colab GPU (the cloud browser can't hold a Colab runtime; run it from
Karam's Mac). Upload the result as a new release (`model-output-v7`) with a manifest, as
`model-output-v6` was, and point `fetch_lp.sh` at it.

## 9. Every round

1. Fix in code (general rules, not word patches); quick checks with `run_test.py`.
2. Whole run (all Angs, or the Angs the change can touch plus `fill_run.sh`), `compare_runs.py`.
3. Karam's new flags and ticks: export the test page's finals to `v5/testset/ticks.json`.
4. Checker, then Reader (steps 5 and 6).
5. Add a LOG.md entry (date, what changed, scores, Reader build) and update this guide.
