# v5 test-set run and checker page

- `testset.json`: the 62 test lines (Ang, 1-based line). `original` holds the owner's final word timings, which are the reference (older listening notes are stale and are not used).
- `run_test.py SUFFIX ang:l1,l2 ...`: runs `lib/v5align.py` on each test line alone (the line plus the next as sentinel), caching IndicConformer posteriors and 10 ms features. About 4 s a line on 4 CPUs. Paths at the top point at the work folder, the checker repo's `data/backup/v4-files` and the model from release model-v1.
- `build_page.py SUFFIX OUTDIR`: scores against the finals (boundary within 50 ms), runs the breath check (word mostly 32 dB below the clip's loud level, a plain loudness measure separate from v5's features), flags cuts with margin below LOWC (default 2.0; the first page used 1.0), cuts mp3 clips.
- `make_html.py OUTDIR`: wraps the data in the earlier checker page's player (Old V4 / New v5 / Your final).

First run (20 Dec, hand-set weights `W`): original lines 240/312 boundaries within 50 ms of the finals (V4 134/312); no v5 word mostly near-silent (V4: 5); 78/872 cuts below margin 1.0.
