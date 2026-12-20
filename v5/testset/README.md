# v5 test-set run and checker page

- `testset.json`: the 62 test lines (Ang, 1-based line). `original` holds the owner's final word timings, which are the reference (older listening notes are stale and are not used).
- `run_test.py SUFFIX ang:l1,l2 ...`: runs `lib/v5align.py` on each test line alone (the line plus the next as sentinel), caching IndicConformer posteriors and 10 ms features. About 4 s a line on 4 CPUs. Paths at the top point at the work folder, the checker repo's `data/backup/v4-files` and the model from release model-v1.
- `build_page.py SUFFIX OUTDIR`: scores against the finals (boundary within 50 ms), runs the breath check (word mostly 32 dB below the clip's loud level, a plain loudness measure separate from v5's features), flags cuts with margin below LOWC (default 2.0; the first page used 1.0), cuts mp3 clips.
- `make_html.py OUTDIR`: wraps the data in the earlier checker page's player (Old V4 / New v5 / Your final).

First run (20 Dec, hand-set weights `W`): original lines 240/312 boundaries within 50 ms of the finals (V4 134/312); no v5 word mostly near-silent (V4: 5); 78/872 cuts below margin 1.0.

Tail rule (`trim.py`, applied in `build_page.py`): a word ends where its sound drops 20 dB below its loud part and stays down 50 ms. Most misses were ends running into the quiet tail. With it: 271/312 within 50 ms of the finals; 45/872 cuts below margin 1.0. It shortens line ends compared with stage 8, so the owner's ear on the hard lines decides the ending rule. Not yet moved into `lib/v5align.py`.

## Round 4 (20 Dec)
- Learned weights (`tune.py`, `tuned.json`): coordinate search on dur, cut, v4, lead, gap_voiced, sig_short, fitted to the owner's final timings on half the original Angs (210 -> 219 of 242), checked on the other half (86 -> 88 of 98). Against the finals: 11 boundaries better, 0 worse. Kept: dur 3, sig_short 0.2, cut 8, gap_voiced 0.4. Per-line time unchanged (all 63 lines in about 2 minutes on 4 CPUs).
- Lines sung in the previous Ang's recording: `misplaced_first_line` / `align_in_previous` (Ang 8 line 1 found at Ang 7 389.48-394.60).
- Original lines: 307/340 within 50 ms of the finals (V4 142). Low-confidence cuts 40/906.
- Open: ਤੇਰੇ ਵਾਵਣਹਾਰੇ (Ang 8 line 42), ਵਾਵਣਹਾਰੇ starts at the model's ਵ, maybe 30 ms early; the previous Ang's last word (e.g. Ang 7 ਅਨੰਦੁ) still needs trimming when the next Ang's first line sits in its recording.
