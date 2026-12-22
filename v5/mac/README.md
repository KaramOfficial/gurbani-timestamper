# v6 fast run: exact steps (as run on the Mac, 21 Dec 2026)

This produced the v6 fast data now live in the Checker (`data/backup/v6fast/`,
`reader-v6fast/`) and the Reader (build t65). The model is not run again: the timing
pass reads the saved model output, which lives on **Google Drive** in `MyDrive/gts_v5/lp`
(the Drive account the Colab GPU pass wrote to; it is not in a GitHub release).

## 1. Code

```bash
git clone https://github.com/KaramOfficial/gurbani-timestamper && cd gurbani-timestamper
git checkout claude/mac-run-scripts      # claude/v5-fast + the files below
```

The live data was timed with `claude/v5-fast` at **75f6999**. This branch is based on
d3b2460 (one commit later); for a byte-identical repeat, use `git checkout 75f6999 -- lib`.

What this branch adds:
- `v5/full/driver.py`: `TIMING_DIR` (output folder) and lp-presence check for the timing stage.
- `v5/full/timing.py`: `FEAT_DIR` feature cache (each Ang's sound-feature lanes, ~2 MB, so
  reruns skip mp3 decode and features: ~0.7 s/Ang instead of ~3.5 s); a guard for empty
  line windows; `GTS_CLAMP=1` one retry with widened windows when a window comes out reversed
  (marked `clamped: true` in the `.rep.json`; no Ang needed it at 75f6999).
- `v5/full/banis.py`, `v5/full/start.py`: the Bani job and the Colab launcher (from
  `claude/v5-testset`).
- `v5/mac/`: these notes, `run_v6fast.sh`, `lp_manifest.json`, `to_checker.sh`, `compare_runs.py`,
  `check_markers.py`, `requirements.txt`.

## 2. Environment

Python 3.12.3 in a venv; packages in `v5/mac/requirements.txt` (numpy 2.5.5,
onnxruntime 1.32.0, librosa 1.0.1, scipy 1.18.1, soundfile 0.14.0, soxr 1.2.0,
numba 0.68.1). ffmpeg 9.1 on PATH. CPU only; on an M1 Mac, 6 shards.
onnxruntime is needed by the imports only: the timing pass doesn't run the model.

## 3. Inputs

| What | Where from |
|---|---|
| Model output `lp/ang<N>.lp.npz`, `lp/<bani>.lp.npz` | Drive `MyDrive/gts_v5/lp` (1430 Ang files + 8 Bani files + `progress.json`, ~12 GB); copy into `$W/lp`. In Colab, mount Drive and point `W` at `/content/drive/MyDrive/gts_v5`. `v5/mac/lp_manifest.json` has every file's size and sha256 to check a copy |
| Ang audio `audio/ang<N>.mp3` | fetched by `driver.py` from `karamofficial.github.io/gurbani-audio-{1,2,3}` (Angs 1–500, 501–1000, 1001–1430) |
| Bani mp3 + json `banis/<stem>.{mp3,json}` | fetched by `banis.py` from `karamofficial.github.io/gurbani-checker/data/<folder>/` |
| V4 files (text, line cuts) | Checker repo, `data/backup/v4-files/` (`V4D`) |
| Feature cache `audio_features_cache/` | optional; built on the first run |

Checked 21 Dec: Drive holds all 1438 `.lp.npz` files, by name and size, the same as the Mac's.
The release `model-output-v6` on this repo was started and stopped: it holds only
manifests, no model output, and is unused.

## 4. Run

```bash
W=$HOME/v6work OUT=v6fast3 V4D=/path/to/gurbani-checker/data/backup/v4-files N=6 \
  PY=$HOME/v6work/venv/bin/python v5/mac/run_v6fast.sh
```

Settings it sets: `GTS_W='{"fast": 1}' GTS_CLAMP=1 GTS_GRANTH=sggs` (the Dasam Banis too
use the SGGS rules), `TIMING_DIR=$W/$OUT BANIS_OUT=$W/${OUT}_banis AUDIO=$W/audio
FEAT_DIR=$W/audio_features_cache PUSH=1000` (no `PUSH_CMD`: nothing is pushed from the run).
On the Mac with a warm cache: all 1430 Angs in ~3.5 min, Banis ~4 min alongside (Sukhmani 113 s).
A run with no cache fetches the audio and takes ~3.5 s/Ang per shard.

Today's result: 1430/1430 Angs, 8/8 Banis, no `error.json`, no `clamped`.

## 5. Checks before replacing data

```bash
python v5/mac/compare_runs.py $W/<live run> $W/$OUT
python v5/mac/check_markers.py $W/<live run> $W/$OUT 92:4 956:50
```

- **Finalized lines**: the 23 `original` lines in `v5/testset/testset.json`, field `final`
  (Karam's final word timings, in seconds of the Ang's own audio). A boundary counts when
  within 50 ms. The run's verse markers are dropped first, since the finals hold spoken
  words only. A line is worse if it loses a boundary or its mean error grows by >10 ms.
  Today: **291/340**, the same as the run before (no line worse).
  - Earlier reports said 151/340. That came from a bug in this check: it compared the
    markers too, so 9 lines scored 0. Fixed here.
  - Why the cloud session gets 316/340 on the same lines: its score comes from the test
    pipeline (`v5/testset/run_test.py` / `build_page.py`), which times each test line
    with the test-set settings and its tail trim (`trim.py`), and scores Ang 951 line 8
    word for word. Here the full run holds that line's sung ਵਾਹੁ ਵਾਹੁ refrain on ॥੯॥, so its
    28 boundaries can't be matched (comparable lines: 291/312). The other 21 misses are
    real, 50–180 ms, on 77/2, 77/6, 77/9, 92/10, 208/18, 296/30, 99/12 and a few others.
- **114 test lines** (`v5/testset/specs_all.txt`): none should move more than 20 ms
  without reason. Today: 0 moved.
- **Markers**: only Angs 947–956 (ਵਾਹੁ ਵਾਹੁ) and 1430's last line may give a ॥N॥ time.
  Today: 21 there (956's ॥੧੯॥ and ॥੨੦॥ now hold their refrain), 0 elsewhere (was 36).

## 6. Checker data

```bash
W=$HOME/v6work OUT=v6fast3 GC=/path/to/gurbani-checker v5/mac/to_checker.sh
cd $GC && git add --sparse data/backup/v6fast reader-v6fast && git commit && \
  git -c http.postBuffer=524288000 push
```

`to_checker.sh` copies `ang<N>.v5[.rep].json` to `data/backup/v6fast/ang<N>.v6fast[.rep].json`
(Banis under `banis/`), then runs the Checker's `pipeline/build_reader_v6fast.py`, which
writes `reader-v6fast/ang/<N>.json` and `reader-v6fast/bani/<id>.json` (words
`[word, start, end(, sung)]`, sung form from `build_reader_data.slim_line`). Asa di Vaar keeps
V4 (listed in `reader-v6fast/index.json`). The Checker checkout here is sparse: add
`/data/backup/v4-files /data/backup/v6fast /reader-v6fast /reader/ /pipeline/` paths.
Commits authored as Karam.

## 7. Reader

1. Pull `main`, take the next build number after the live one (`<!-- reader-build:tNN -->` in
   `index.html`).
2. Update `SPEC.md` §2.1 with the Fast commit.
3. `python3 stamp.py tNN` (rewrites every `?v=` token).
4. Boot check: serve the reader (`python3 -m http.server 8765 -d gurbani-reader`) with a
   symlink `gurbani-reader/_gc -> ../gurbani-checker` (the app loads `/_gc/...` on
   localhost; the symlink is never committed), open `http://localhost:8765/?selftest`, wait
   for the Self-check list. Today: 27 PASS, 1 FAIL (§7.5c notices stacking, also failing
   before this data change, in the app's browser pane).
5. Commit `SPEC.md index.html js` as Karam, push `main`.
