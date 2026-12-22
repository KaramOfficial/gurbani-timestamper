> Line-by-line test tools (quick experiments). The scores that count come from whole runs:
> `v5/run/compare_runs.py`, see [../../GUIDE.md](../../GUIDE.md).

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

## Round 5 (20 Dec): ear checks as a regression set
- The owner's ear verdicts are now checked alongside his final timings. The full learned set broke ਓਟ ਗਹੀ (cut 8), so only dur 3 is kept; cut, sig_short and gap_voiced are hand-set again. 300/340 within 50 ms of the finals, all ear checks pass.
- Line breaks: the breath that ends a line is picked by the next line's first letter right after it (V4's boundary can be a word off: Ang 1356 line 24).
- anchor 0.30 s (a 0.25 s pause inside ਚ in ਖਰਚੁ split the word).
- plan_repeats: when a line's last word is stretched over the following lines' first singing (end of SGGS, Ang 1430 lines 56-57 sung twice), those lines move onto it and the V4 span becomes a repeat for the last line's verse marker.

## Round 6
- ਸਭੈ (Ang 1430 line 57) started late because V4's line cut was a whole word late and the search opened at V4's start − 0.8 s. Now each line's search opens where the line before found it (the next line's first word rides along in each line's search). Weight `sent_open`. Only that line moved; finals 300/340 unchanged.
- Tried a small-window line-break fix-up (`fix_line_cuts`, weight `fix`, off): with 1+1 or 2+2 words it found ਸਭੈ and ਬਿਚਰਤੇ but slid a whole word on 8 of 28 breaks (title lines: ਪੰਜਵਾ and ਪਹਿਲੈ both open on ਪ). The rest of the line is what holds a break in place.
- V4's first pass (lib/chunk_align.py) drops digits; v5 reads the typed-out forms everywhere (sung_forms / rules.sggs).
- New set new50.json: 51 lines from 14 untuned Angs (pick_new.py). Run time 2 min 45 s for all 51 here.
- Page: grey sung-only words and a ॥ verse marker that plays the whole line.

## Round 7 (Karam's flags on 548/19 and 466/17, fixed as general rules)
- `break_unvoiced`: an inhale is hiss-like with a little silence; an unvoiced stretch (voicing blips ≤50 ms ignored) whose quiet/breath frames span ≥0.2 s and fill ≥40% of it counts as a line break. `after_break`: the next line's search opens at the end of that break. (ਚਉਥਾ no longer takes ਇਕ.)
- `piece_lead`: a merged first piece (▁ਵਿਚ) spikes at its end, so the lead penalty starts 4 model frames (160 ms) later per extra letter in it. (ਵਿਚਿ from 144.14.)
- `glide_cut`: a ਵ/ਯ word sung straight on (no gap, voiced throughout) starts at the end of the level trough before the model's spike, if the trough is ≥2 dB deep. Matches Karam's final for ਵਾਵਣਹਾਰੇ (288.57 vs 288.59) and fixes ਕੀ ਵਾਰ.
- Finals 306/340 (was 300); 17 boundaries closer to finals, 6 further; earcheck.py all OK. 114 lines in 2 min 42 s.

## Round 8 (Karam: ਕਾਨੜਾ's ਕ slightly cut)
- Cause: the ਕ's pop and release noise (read as breath) sat inside the breath chosen before the line, and `after_break` opened the line after it.
- `break_burst=0.6`: the breath ends 20 ms before the onset of the last strong pop in its final 0.3 s. ਕਾਨੜਾ 319.81 (was 319.88).
- Side effect: ਵਾਰ|ਮਹਲਾ (548/19) was a near-tie that flipped. Extended the dip rule to nasals (`dip_letters="ਵਯਮਨਣ"`): a word sung straight on starts at the bottom of the level dip nearest the model's cut (local minima ≥2 dB within ±100 ms, window −0.2/+0.2 s). Karam's finals for adjacent nasals sit at the dip bottom.
- Finals 306/340; earcheck all OK; changed lines on the page with Listen marks.

- Page: a word slice now plays past its end only through quiet, never into the next sound (w[8] cap). The last word of a line had nothing to stop it and played 0.22 s on into the next line (ਪੰਜਵਾ into ਭਈ, Ang 12).

## Fast pipeline (branch claude/v5-fast)
- `lib/fastalign.py`: one CTC Viterbi pass per line over the typed-out text (O(frames x letters)), with breath and inhale stretches as walls (only the gap between words may sit there), each letter held at least 60 ms (a chain of states), starts chosen by the first-letter cue near the model's mark with v5's lead penalty (free lead grows for merged pieces), ends where the word's own sound drops away. Weight `fast=1` turns it on inside `align_job`; all of v5's line handling (breaks, sentinels, repeats, refrains, neighbouring Ang) and the post rules (dip rule, which now covers voiced stops ਗ ਜ ਡ ਦ ਬ) run on its output.
- v5's full search runs only where the quick pass finds no path or a word's length is far off (ratio < 0.25 or > 5); none of the 114 test lines needed it. `fast_band` (off) searches v5's scoring only near the fast cuts.
- Results: original 23 lines 305/340 within 50 ms of finals (v5 306, V4 142); all ear checks hold (ਖਰਚੁ ends 90 ms earlier, inside the silence). 114 lines: 39 s vs 3 min 21 s. Timing step alone (posteriors cached): ~0.01 s/line vs ~5 s/line.
- Transliteration: none in gurbani-timestamper or gurbani-checker data; gurbani-reader-v5 has only a romanized-to-Gurmukhi search helper. The fast pass doesn't use length estimates, so it wouldn't speed it up.

## Candidate cuts (Karam's idea, 2026-12-20)
- `lib/candidates.py` lists every place the sound changes: silence edges, pops, hiss starts, voice on/off, level dips (≥2 dB), spectral-change peaks. About 11 per second.
- Karam's finals sit within 20 ms of a candidate 88–90% of the time (chance, at times shifted 0.15–0.4 s: 26–38%); within 50 ms 98–99% (chance 46–59%). `cand_cover.py`.
- Limiting the fast pass's starts/ends to candidates (`fast_cand=1`) scores 304/340 vs 305 without: the fast pass already lands on these same changes. Of the 35 cuts still off, most are on a candidate, just a neighbouring one (wrong pick, not a missing candidate); a few are word-end tails. `fast_tail` (snap ends to the next silence edge) made it worse (301); both stay off.
- Anchors by full-word matching: the fast pass's Viterbi already fits the whole stream of sung Gurmukhi letters (final ਔਂਕੜ/ਸਿਹਾਰੀ kept) onto the model output in order, which is the sliding-window fit; breaths are walls.

## Pause rule (Karam: why was ਵਿਚਿ ਆਪੁ missed?)
- Cause: the voice start at 145.37 was on the candidate list, but the model marks ਆਪ as one merged piece at its ਪ (145.74); the start pick pays for distance from that mark, so it stayed at 145.77, and ਵਿਚਿ's end ran up to it.
- `fast_pause_start=1` (on): a word sung after a pause of 120 ms or more starts where its sound comes back (voice for vowel, nasal and voiced starts; hiss or pop for sibilants and voiceless stops) when that sound runs unbroken to the model's mark (within 0.8 s). The word before ends at the pause, unless the silence is a stop's closure inside the word (ends in a pop or hiss, at most 0.3 s, and the next word doesn't start right after it).
- Finals: Fast 309/340 (was 305), Candidate 308, v5 306. Ear checks hold. 114 lines 38 s.
- Tried and left off: no start inside silence (`fast_no_silent_start`), decay counted as a pause (`fast_pause_db`): no change.
