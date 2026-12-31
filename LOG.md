# Round log

One entry a round: date, what changed, scores, the Reader build that went live.
Scores: whole run against Karam's finals (of 340 boundaries) and ticks, unless noted.
Newest first. See [GUIDE.md](GUIDE.md) for how each step is run.

## 2026-12-22: Round 3 fixes (branch claude/round3, on top of round 2)
- Karam's weak-spot marks: 9 suggested timings he called good are now ticked versions
  (`ticks.json`, ver "weak").
- A short word (under 6 letters) never holds a breath: when one runs on across a breath of
  0.2 s or more and the sound after it runs into the next word (or into a breath the next word
  holds), that sound opens the next word (ਜੋ ਆਪਿ, ਵੇਖਦਾ ਆਪੇ, ਵਿਚਹੁ ਆਪੁ, ਨਿਰੰਜਨ ਪੁਰਖੁ,
  ਭਗਤੁ ਭਗਤੁ). A silent hold right after voice in a word ending on a stop is its closure.
  Breaths under 0.2 s are left alone (464:31, 452:21 not fixed: their breaths are 0.13-0.15 s,
  and a shorter breath test broke finals on 92:10 and 951:8).
- Long-island rule narrowed: stretches up to 1.5 s and no longer than the word; no more end
  extension over an unowned stretch (Kirtan Sohila and Sukhmani moves in r2).
- Full Fateh check of all 9 Bani recordings (model letters at each start and end, and Sukhmani's one long gap): only Jaap Sahib has the unwritten full Fateh, at its end (2465.6 s to the end). No word was on it before or now. Jaap's closing couplet is sung twice: now the Bani-end repeat (words on the first singing, the second in ॥੧੯੯॥); before, the last line was timed on the second singing.
- Kirtan Sohila: lines 1-4 searched from 87 s (the recording opens with two saloks not in the
  text). Asa di Vaar added to the Banis; timed once its model output exists in lp/.
- Line-by-line: finals 316/340, ticks 422/428, ear 9/10; 114 lines: 465:1 and 8:1 move.
  Cloud trial (14 Angs): finals 318/340, weak-spot ticks 579 -> 589 of 606; 3 lines lose one
  word end each (452:21, 464:31, 926:21): round 2's word-end trim ends them 60-130 ms before the
  approved timing.

## 2026-12-22: Round 1 report, round 2 fixes (branch claude/round2)
- Round 1 (main 8717ab0, run on the Mac): RESULT OK, but the word-end trim never ran: with the
  feature cache, timing.py gives the aligner a silent stand-in wav and the trim measured nothing.
  Fixed: the cache keeps the trim's level lane (`trim_db`); old caches are decoded once; a
  stand-in wav now stops the run. Checked on Ang 92: 4 ends shorter than live, as the Mac's
  no-cache test found. Round 1 not published; round 2 carries its changes.
- ਸਾਧਸੰਗੇਣ (Ang 1355 line 3): a long sung stretch the path left to no word goes to the nearer
  word, from the hiss before it (starts 18.52).
- ਵਿਚਿ (Ang 466 line 17): a sung island after a breath opens the next word (nobody sings a
  word's end across a breath); not a stop's release after its hold (ਵੇਦੁ ਹਥੀਆਰੁ kept).
  Whole run 144.14, heard 144.14.
- ਸੁਧੁ (Ang 956) left at 413.93: a rule giving it the hiss inside the breath before it (413.66)
  cost Karam's tick on ਸਤ੍ਰੁ (Ang 1356 line 24), where that hiss is breath. Dropped.
- Round report: Bani changes listed per Bani (lines and words moved, biggest moves); count of
  starts moved and ends trimmed over all Angs.
- Line-by-line: 114 lines unchanged against round 1, 316/340, ticks 422/428, ear 9 of 10.
  Cloud trial on Angs 92, 466, 956: finals 318/340, ticks 469/476 (466:17 better), RESULT OK.

## 2026-12-22: ਸੁਧੁ order, ਭਵ ਸਾਗਰੁ, repo tidy-up
- Ang 956 pauri 21: the ਵਾਹੁ ਵਾਹੁ refrain goes in ॥੨੧॥੧॥ right after ਵਡਿਆਈ and is sung before
  the closing ਸੁਧੁ (Karam's note); it had been placed after ਸੁਧੁ.
- A ਸ whose hiss is split by a voicing blip of 60 ms or less starts at the first hiss run
  (ਭਵ ਸਾਗਰੁ, Ang 92 line 4: ਭਵ ended inside the ਸ).
- Short title lines (ਅਸਟਪਦੀ, ਆਸਾ, ਪਉੜੀ on Angs 288, 482, 551) no longer get an empty window
  (in t65 already).
- Word ends in the data trimmed as the test page trims them (`end_trim`): what Karam ticks is
  what the Reader plays.
- Line-by-line test: 114 lines unchanged, 316/340, ticks 422/428.
- Whole-run scoring fixed: the refrain on Ang 951 line 8 now scores from the run's report.
  Live t65 rescored: finals 318/340, ticks 467/476, ear checks 8 of 10 (726:20 accepted by ear,
  466:17 ਵਿਚਿ start open).
- Cloud trial of `round.sh` on Angs 92 and 956 (model output made on CPU): RESULT OK; only
  those two Angs change.
- Repo: `main` brought up to the current timer; `v5/run/` commands work on any machine;
  `compare_runs.py` scores finals, ticks and ear checks; `round.sh` (whole round on the Mac,
  report into `rounds/`) and `publish.sh` (Checker and Reader, only on RESULT: OK); this guide
  and log. Model output stays on Karam's Drive and Mac (not uploaded).
- 17 new test lines on the test page (marked New) from the spots the Mac run flagged.

## 2026-12-21 (night): Reader t65
- Whole rerun on the Fast pass with only the two known repeats (ਵਾਹੁ ਵਾਹੁ on Angs 947–956,
  SGGS's last line on 1430), sung forms on every word that is written differently
  (੫ → ਪੰਜਵਾ, ਮਃ → ਮਹਲਾ, ੴ), and the title-line window fix. Run on the Mac.
- 36 wrong verse-marker times gone (they came from the old ਰਹਾਉ search). Markers with time: 21,
  all in 947–956 and 1430.
- Finals 318/340 (rescored Dec 22; reported then as 291), 114 test lines unmoved.

## 2026-12-21: Reader t62–t64
- t62: whole rerun with the ਰਹਾਉ search stopped at a shabad's end (45 Angs changed; long
  markers 382 → 55).
- t63: verse markers holding sung words drawn in the theme gold; Follow me follows the sung
  text underneath the written text (refrain, repeated last line, ordinals).
- t61: a verse marker with no time of its own is never lit.
- t64 (other work): reading by hand, the line highlight waits for a touch.

## 2026-12-20–21: the Fast pass and v6 fast
- Fast pass (CTC Viterbi with breath walls, minimum length per letter, start cues) replaces the
  slower v5 search; v5 is used only where Fast is unsure. 5× faster.
- Round 4 rules: ordinals glued to a word, ਹ starts, ਸ starts at its hiss, voiced-stop dips,
  stop-final words keep their release.
- Line-by-line: Fast 316/340, Candidate 315, v5 306; ticks 422/428.
- Model output saved per Ang on the GPU (Colab on the Mac), then the timing pass over it on
  CPU: the "v6 fast" dataset, live in the Reader from t60.

## 2026-12-19–20: v5 design and the test set
- One search per line over model letter posteriors, syllable lengths and sound cues, weights
  from Karam's finals; 114 test lines with Listen marks and a tick per line.

## 2026-12-22 Round 3b: one ownership decision per word pair
- New `_own_by_length` (lib/fastalign.py, on by default, runs after the breath split): the sound from one word's start to the next word's end is split at pauses of 0.1 s or more; the cut goes in the pause that makes both words' lengths most plausible for their syllables, and replaces today's cut only when clearly better (margin 0.7), or when a voiced stretch of 0.2 s or more was left to neither word. Close calls are listed when GTS_UNSURE names a file.
- 31 Angs (weak-spot Angs + test Angs), against Karam's cuts: approved lines failing 22 (no rule) -> 16 (flagged breath split) -> 6 (both, this order). Approved cuts newly broken: 0. Finals 318/340 unchanged, ticked cuts 485 -> 510 of 532, ear verdicts unchanged.
- 114 test lines: identical to q16 except 1132:17 (ਦੁਖੁ keeps its last syllable, ends 186.80 not 186.06).
- Still off: 180:4, 562:39, 569:26, 898:53, 926:21, 1290:10 (short pauses broken up by hiss, so no clean pause to cut in).
- 43 neighbouring pairs moved over 0.3 s in the 31 Angs, mostly short words (ਆਪੇ, ਆਪਿ, ਵਿਚਿ) getting back their first syllable. Needs Karam's ear before a full run. Timing only; no new model pass.

## 2026-12-22 Round 4 prototype: sound-by-sound match of the whole line (branch claude/round4-sounds)
- Karam's design: write each word as its sung sounds and match the line in order; ਿ/ੁ never silent; mukta a expected.
- Approved cuts off by more than 0.2 s: live t65 52 of 674, Round 3b 33 of 176 (its 31 Angs), new 12 of 674. Held-back third: live 24, new 1 of 172.
- All 6 lines Round 3b left off and all 6 faults it introduced are right. Still off: line starts on 1:1 (ੴ), 77:3, 96:24, 1046:27, small ones.
- Moves vs live: 831 of 31,530 cuts (57 Angs) differ by more than 0.2 s; not yet heard.
- 50 ms score (compare_runs, 57 Angs, live vs new): pure new design finals 292/340 (live 318), ticks 412/532 (live 485): it finds the right syllables but its cut point is coarse (±50–150 ms). Hybrid (v5/sounds/hybrid.py 0.3: keep live's cut unless the new one differs by more than 0.3 s): finals 316/340, ticks 508/532, 9 approved cuts off; regressions vs live only 1:1 (ੴ, ਅਕਾਲਮੂਰਤਿ start) and 77:3 (ਕਹੁ|ਨਾਨਕ). 548 cuts in 329 lines move. Sample page: https://claude.ai/artifact/VPj6GDUwKrV9d3CM7hFiAy
- Ownership version (v5/sounds/own.py, VMIN=5 model): keep live's cut unless a stretch of voice changes owner in the sound match; a stretch the match splits inside is never moved; a move may not leave a word near-empty; each line's window stops at the next line. 57 Angs: finals 318/340 (= live), ticks 507/532 (live 485), approved cuts off >0.2 s 8 of 674 (live 52); no approved cut that live gets right is lost. Read ~75 of the ~190 changed lines by strip and model letters: about 1 in 10 wrong (final short syllable given to the next word; a vowel-initial word's opening given to the word before; two words in one breath). Page: https://claude.ai/artifact/C2xmEbbf3AWBPv7z1j1DUA
- 22 Dec evening, round 4 test version (v5/sounds/run.sh): sound match per line, then stretch ownership (own.py) with a check against the model's own letters (a stretch stays with the word whose edge sounds the model heard in it), and a ਹ step (rebal.py: where the words touch and the next opens on ਹ, the cut goes where the ਹ's breath or dip begins). 57 Angs vs Karam's 699 approved cuts: 6 off by more than 0.2 s (t65 52, Round 2 51, Round 3b 33), 0 that t65 gets right; held-back third 2 off (t65 24). Finals 318/340 and ticks 507/532 at 50 ms (t65 318, 485). All 3 of his ਹ notes and ਤਿਸ|ਹੀ right. 292 lines / 586 cuts differ from t65. A stretch spanning more than 3 syllable crests is never moved (own.py MAXSYL=3), so 1272:25 (ਜਨ ਨਾਨਕ in one breath) stays as in t65, still not fixed. Known still wrong: 1272:25, 180:4, 1046:27 start, 1290:37, 562:22 (off in t65 too). Speed: about 1.5 s per Ang with 4 jobs, first run included (reads each recording once into GTS_MFCC, ~1 MB per Ang). Tried and dropped: syllable-crest rebalancing and nasal openings (broke approved cuts), a final-vowel length floor (no effect).
- Three random moves read by strip after the last change (464:39 ਭੈ|ਵਿਚਿ, 366:24 ਨਾਨਕ|ਕਾ, 580:9 ਵੇਖੈ|ਆਪੇ): all right.
- 22 Dec, after Karam's marks on the round 4 check page (283:25 and 917:7 final at t65's cuts; both were the ਹ step starting the ਹ word on the earlier word's fade): the ਹ step in rebal.py is now off by default (SOFT=0). On the 13 approved boundaries before a ਹ word, the start is within 50 ms on 12 without it, 9 with it, 11 in t65; his earlier ਹ notes are fixed by own.py's dip cut, not by this step. 57 Angs: approved cuts off >0.2 s 6 of 721 (t65 52), within 50 ms 670 (t65 637, with the step 664), none worse than t65 at 0.2 s or at 50 ms; finals 318/340, ticks 507/532. Changes vs t65: 163 lines, 309 cuts over 50 ms (with the step 292 lines). 1272:25: ਨ hum begins at 225.47 (vowel band drops there, ਨਾ opens at 225.60); a one-line candidate on the check page, not in the run.
- 23 Dec, from Karam's notes on the risky-lines page and reader line 302:7: new step v5/sounds/onsets.py (in run.sh after rebal). ਹ: a word opening on ਹ (previous word not ending in ਸ) starts where the vowel before it stops voicing, at its breath noise if any, after a silence where the breath comes up to its level, or at the level dip's bottom when nothing is unvoiced. ਸ/ਛ after a pause or at a line start: starts where its hiss comes within 12 dB of its loudest frame (at most 0.35 s earlier). On his notes: 262:8, 466:18, 947:10, 466:41, 594:9 move the way he asked; 889:21 moves 0.07 s later; 296:39 unchanged (he asked ~0.03 s later); 302:6 and 302:7 ਸਤਿਗੁਰੁ start on the hiss. 917:7 (final at 70.23) now starts 0.08 s earlier: the one disagreement. 61 Angs: 328 ਹ and 103 ਸ starts move; approved cuts within 50 ms 689 of 743 (round 4 before 688, t65 655), off >0.2 s 8 (same; incl. 44:20, now final), finals 321/340, ticks 507/532. 239 lines change against round 4 before. 13 sampled moves on a listening page.
- 23 Dec afternoon (Karam's yes in the main chat): ਹ starts by pitch roughness (onsets.py hstart). The ਹ is the rough stretch between two clean vowels (pitch clarity below 0.70); the cut goes a third of the way in. After a silence: where the sound rises to its level (his 77:2 and 77:3 finals), breath or not. Finals added: 917:7 (ਹੋਆ 70.15), 274:35 (ਹੋਵੈ 254.49). 15 approved ਹ starts: within 50 ms t65 10, previous step 14, this 14; the one off is 44:20 (final ੁ sung after a pause; not fixed). Slightly later than the previous step on 77:6, 274:35, 594:11 (+0.04, +0.04, -0.05) and 283:25 (-0.03), all within 50 ms. All 755 approved cuts: within 50 ms t65 664, previous step 703, this 703; off >0.2 s 8 in both. 343 ਹ starts move (257 rough, 85 after a silence, 1 with breath noise); 131 lines differ from the previous step. Rough-stretch numbers from the main chat hold to ~0.02 s. Fade-in (0.03 s) for comparison only, on a page.
- 23 Dec 3:35 PM: Karam: "After silence is good" (rule kept); fade "sounds similar" (left out); 208:31 (364.63) and 452:11 (104.23) final. Where ਹ starts after a vowel: only 7 approved cases (ੁ 3, mukta 2, ਿ 1, ੇ 1) plus 9 noted. Tested markers on those 16: a third into the rough stretch puts 14 of 16 within 30 ms; vowel colour (spectrum) changing 7 of 15, level dip 9, pitch-clarity minimum 5, hiss peak 4. The colour change comes 0.04 to 0.11 s before his cuts after ਿ, ੇ, ਾ and some mukta. The fraction that fits each cut spreads 0.14 to 0.53 inside every vowel group, with no group pattern, so no split by vowel. 366:8 ਹਰਿ "rough cut": the level rises 33 dB in 0.06 s (74.19 to 74.25), a hard attack in the singing, not a misplaced cut. Breath-into-ਹ: no case where the rule fired; 47 cases of breath noise right before a ਹ after a silence, all left with the start after the noise (as live). Page v1: https://claude.ai/artifact/RZpYnjJYrrMvjSMhDDQTNX. All 795 approved cuts: within 50 ms t65 701, x_p 743; off >0.2 s 56 vs 8.
- 23 Dec 4:20 PM, last ਹ iteration from his notes (test run x_q = onsets.py on x_noh; not live). (1) After a vowel the cut goes 40% into the rough stretch (HFRAC 0.4; was 0.3); after ਾ it stays 0.3 (HFRAC_AA; 1094:37 and 956:25 ਹਥਿ want earlier there). 12 approved after-vowel ਹ starts: within 50 ms 12 at 0.3, 11 at 0.35, 10 at 0.4; conflicts 274:35 (+0.076) and 77:6 ਹੋਵਹੁ (+0.058). Note lines move later 0.016–0.04 s. (2) Breath rule (BSTEP, bstart): breath noise after a silence running straight into a ਹ word starts the word where the noise begins (his 274:21, 954:43). 68 starts move (median 0.075 s, max 0.27 s). Fixes 274:21, 954:43, 77:6 ਹਰਿ; conflicts with older finals 1102:3 (−0.09), 12:7 (−0.07), 640:1 (−0.12) and a tick on 99:12 (−0.05); nothing in the sound separates them. (3) 1094:37 kept as an exception. (4) Page player: 10 ms fade-in on every word (pagekit.soft_start); magnified view gets "play both across the cut" and a dip (30 ms down, 60 ms silence, 30 ms up). onsets.py now trims the previous line's last word when a line-start word moves into it (one change: Ang 302 line 5). Scores, all 881 approved cuts: within 50 ms t65 777, x_p 827, x_q 825; off >0.2 s 59 / 9 / 8; finals 321/340 in both; nothing worse than t65. Page: https://claude.ai/artifact/WDmBLgNpHF1p7f5Xy4YijR (21 lines).
- 24 Dec 10:43 AM: one fade shape for page playback (pagekit.soft_start): in = quarter sine over 15 ms (keeps the quiet start of a ਹ), out = raised cosine (12 ms at word ends, 40 ms before a dip), dip silence 60 ms. Used by strips, magnified view and dips. Listening only; cuts unchanged. Not heard by me.
- 24 Dec 11:05 AM: 1368:36 ਸੁਨੁਹੋ (Karam: plays as 'sunu', no 'ho'): sung sunu 397.05-398.20, pause, h 398.40, ho 398.60-399.30, in-breath, ਬੀਰ 399.87. t65 ends it at 398.22 (the pause). Ang 1368 has no model output in the cloud, so round 4 left it at t65; round 4's sound match fixes this kind elsewhere: gaps >=0.4 s holding >=0.2 s of singing (gaps.py), t65 39 on 62 Angs, round 4 5 (1046:27, 1102:44, 1253:28 on model Angs; 1355:3, 1368:36 without). Expect the full Mac run to fix 1368:36; not confirmed. Features for 1368 added (audio from gurbani-audio-3).
- 25 Dec: first full run stopped in the Banis step: Jaap Sahib needs rules/dasam.py (not settled). round4.sh now times only Asa di Vaar (a failure there leaves it on live and never stops the Angs); Jaap's end only with JAAP=1.
- 25 Dec 9:15 PM Toronto: round r4 live as reader t84 (finals 321/340, ticks 502/532). Checker: new 'Round 4 (live)' button reads data/backup/v6fast. Karam's first live faults (1370:27 ਜਿਉ|ਸੋਨ, 1370:28 ਗਾਡਿਓ|ਸੋਝਾਈ): the ਸ hiss after a short silence that the word before kept. New onsets.py step (SGAP, sgap): when a ਸ/ਛ word touches the word before, and a silence of 0.03 s+ within 0.3 s before it is followed by hiss (70%+) up to the cut, the ਸ starts where the hiss leaves the silence. Both faults land on the measured cuts (298.82, 310.03). 21 such starts on the 63 Angs here (14 Angs), all read by sound lanes as silence then hiss; no approved cut changes (825 of 881 within 50 ms, same). Waits for the next full run.
- 25 Dec 9:09 PM Toronto, Karam: "Run the affected Angs and fix reader". The ਸ step needs only the live timings and each Ang's sound features, so it ran in the cloud: recordings of all 1,430 Angs from gurbani-audio-1/2/3 (public git), features with fillfeat.py, then sgap_apply.py on the live r4 files (only this step; every other cut as it was). 410 starts moved on 331 Angs (387 ਸ, 23 ਛ; 0.08–0.29 s earlier, median 0.18 s). Approved cuts: none changed (825 of 881 within 50 ms). Published as reader t85 (checker data has the 331 Angs). Banis (Asa di Vaar etc.) not touched: their recordings aren't in the Ang audio repos. sgap() moved to v5/sounds/sgap.py (onsets.py imports it; same output).
- 25 Dec 11:02 PM Toronto, Karam: "Yes, fix the Banis too". Each Bani has one joined track (checker data/<bani>/<bani>.mp3); features with bfeat.py (7-minute pieces so long tracks fit in memory; on Kirtan Sohila 99.4%+ of frames match a whole-track pass). sgap_apply.py on the live Bani files (SKIP="jaap_sahib:-2" keeps Jaap's last two lines as they are): 10 starts moved (Sukhmani 4, Japji 3, Rehraas 2, Jaap 1; Anand, Asa di Vaar, Chaupai, Kirtan Sohila, Tav Prasad 0). The Bani timings mostly already start ਸ at the hiss (e.g. the 27 Sukhmani Angs words the Ang pass moved sit right in the Bani files). Live as reader t86.
- 25 Dec 5:23 PM Toronto, Karam on t86: 1374:12 "Lee usaas sounds like Lee eusaas". Measured: ਲੇਇ's ਇ holds to ~132.30, a short breath dip (bottom 132.44), ਉ rises at 132.50; live ਉਸਾਸ starts 132.21, inside ਇ. New step vstart.py / vstart_apply.py: a word opening on a vowel after a word ending in a held vowel (not mukta), cut in steady sound, a clear dip (silence/breath, 12 dB+ below) within 0.35 s after it that rises straight into voicing (no hiss): start at the rise (halfway back to the vowel's level). On live t86: 71 starts on 68 Angs, all later (0.1–0.4 s, most ~0.3). No approved line touched; the 17 approved vowel-opening starts after a touching word are all left as they are. NOT live: waits for Karam's yes. (A first try that also moved starts earlier and allowed mukta endings caught consonant closures, e.g. 32:6 ਉਤਰੈ, 607:10 ਆਈ; dropped.)
- 26 Dec: Karam wants one pipeline version behind everything live, run on all, regressions judged, then published. steps.py holds the two passes after onsets' main loop (s-gap, vowel start); onsets.py and r5_apply.py both use it. Equivalence and verdicts in rounds/r5/REPORT.md. The vowel rule as published in t89 regressed (32 of 71 worse: dips that were a stop inside the vowel word); now skips vowel words whose next sound is a stop. r5 = r4 + s-gap + vowel (12 words). Published as reader t90.
- 26 Dec: boundary audit (v5/audit). A frame classifier of this voice (log-mel + level lanes, MLP, trained on word-start/end middles of 160 non-test Angs from live data) scores every start cut: the 80 ms before should sound like the end of the word before (or a gap), the 80 ms after like the start of the word; searches +-0.4 s for the best cut; plus singing left in gaps. Test: catches 1370:27/28 (t84) and 1374:12 (t86) within 0.07 s, 1368 ਸੁਨੁਹੋ (gap singing, real t65 = checker 5ead157f), 23/34 wrong t65 starts; flags 14/341 approved right starts at gain>=1 (2/341 at >=3). On r5 (t90): 335,222 boundaries; strict (gain>=3) 4,885 flagged: A consonant after a pause left in word before 1,425; B consonant with no break left in word before 1,234; C last syllable after an inner stop given to next word 534; D vowel word's first vowel left in word before 292; E vowel word starting in the pause 318; other 1,082; 55 gaps with singing. 30 random passed boundaries read: 28 right, 2 doubtful. Bani tracks: classifier doesn't fit (other recording/bitrate). Page: https://claude.ai/artifact/PjDaCybZtAPnp3zu96K8Kq (20 lines, db ticks).
- 26 Dec, Karam: Ang 23:21 ਸਿਰੀਰਾਗੁ ਮਹਲਾ ੧ ਘਰੁ ਦੂਜਾ ੨: one ਦੂਜਾ is sung; live gave its ਜਾ to ੨ (ਦੂਜਾ 180.95–181.67, ੨ 181.67–182.19; sound: ਦੂ 180.95–181.6, ਜਾ 181.67–182.19). Text prep (rules/sggs.py spoken_form): after ਘਰੁ, a digit twin of a spelled ordinal is not sung; after ਮਹਲਾ it stays sung twice (Ang 14, heard). Census: these are the only two such titles in the Granth; none in the Banis. Needs Ang 23's model output (Mac) for the next full version: expected ਦੂਜਾ 180.95–182.19, ੨ unsung. Audit addition v5/audit/unsung.py: 74 words with almost no singing in their span (class H, 3 on the page), 2 digit twins.

## Dec 26: round r6, reading rules from the books, silent title numbers (reader t91)
Read Baal Updesh and the Vishraam Pothi (rules/READING_RULES.md). Every title-number rule in them was already in
rules/sggs.py, and the recording agrees at every doubled ordinal. One gap: a number the rules leave unsung still
held time from the model (lib/refine.sung_forms gives it "ਪੰਜਵਾ" weight). Census of all Angs and Banis: 6 lines
(23:21 ਘਰੁ ਦੂਜਾ ੨, and ਸਵਈਏ ਮਹਲੇ … ਕੇ N on 1389, 1391, 1392, 1396, 1406). New step 0 after the main loop
(steps.unsung_pass): the word before takes the number's time; at 1392:27 ਕੇ had been pushed one word left and now
starts at its own burst. Applied to round 4 output: 11 words on those 6 lines change, the other 418,669 are the
same as r5. None of the 6 lines is in Karam's regression set. This dataset is round r6 (rounds/r6/REPORT.md),
live as reader t91.

## Dec 27: the Banis' text checked against their recordings (reader t97)
Karam: Kirtan Sohila's text lacked the first verse of the ਰੱਖਿਆ ਦੇ ਸਬਦ, so its opening was wrongly aligned; "figure out if
there are any such issues with other Baanis"; "Rest fix the text in the baani"; Jaap Sahib's ending stays "in verse marker".
- New check, v5/audit/bani_text.py: hears a whole Bani once and lays its consonants beside the page's. All nine read start to end.
- **Kirtan Sohila**: 0-87 s are two saloks, ਸਿਰ ਮਸ੍ਤਕ ਰਖੵਾ ... ॥੫੨॥ (Ang 1358) and ਘੋਰ ਦੁਖੵੰ ... ॥੧੮॥ (Ang 1355). Six lines added
  from Gursevak's Ang text (80 -> 86 lines), timed with banis.py on Sohila's own model output (made in the cloud, 4 min).
  The first shabad's lines 1-4 (30-93 s before) are now at 87.0-105.3 s; every line after them is as it was.
  LINE_STARTS is empty: the text does its job now.
- **Sukhmani Sahib**: 10.9-153.7 s is the ਗੁਰਦੇਵ salok and ਏਹੁ ਸਲੋਕੁ ਆਦਿ ਅੰਤਿ ਪੜਣਾ (Ang 262, same recording). Eleven lines
  added with Ang 262's live timings (2027 -> 2038). 0-10.3 s is the previous Bani's last line (the joined Ang) and stays out,
  as do Thiti after 14638 s and So Dar after Japji's 2843 s.
- **Jaap Sahib**: last line on its first singing (2451.0-2455.0, cuts carried from the second singing by matching the two);
  ॥੧੯੯॥ holds the couplet again and the full Fateh, 2455.83-2470.28. END_REPEATS now has the unwritten words too.
- Asa di Vaar: two bindis were a private-use letter (ਸੰਤੋਖੀੲਂੀ, ਗੁਰਸਿਖਂੀ), now as on Angs 466 and 450. Japji, Anand, Rehraas,
  Chaupai, Tav Prasad and Asa: nothing missing, nothing extra.
- Seen, not changed: Japji's ਐਸਾ ਨਾਮੁ ਨਿਰੰਜਨੁ (Ang 3 line 30) is about 2.5 s late in the Bani file; Ang 3 has it right.
- **Next full run**: take the Bani text files from the Checker's data/<bani>/ as they are now; an old copy in $W/banis has
  the old text (delete it so banis.py fetches again). Bani line numbers moved: Sohila +6, Sukhmani +11.


## Dec 28: words that hold a silence inside them (Jaap, Tav Prasad, Chaupai, Rehraas)
Karam, Dec 27: "I see Jaap Sahib has issues with words in timestamper"; Dec 28 on the fix: "Put it live".
- **Cause**: the timer took any silence of 0.2-0.3 s for the space between two words. Slow singing goes silent before a stop
  letter inside a word too: ਚੱ|ਤ੍ਰ, ਤ੍ਵ|ਪ੍ਰਸਾਦਿ, ਨਮਸ|ਤ੍ਵੰ, ਅ|ਕਾਸ. The Angs' text has no ੱ, so it showed only in the Dasam Banis.
  The sound model also never writes ੱ (0 of about 140 words), and the timer asked for one.
- **Fix**: v5align/fastalign weights `hold` (longest silence a word may hold before an inner stop letter, 0.45 s) and `hold_cost`
  (2 per model frame, nothing before a letter written double), GTS_UNHEARD=1 (ੱ not asked of the model). All off by default, so
  the Angs' runs are as before. `v5/full/bani_hold.py` then takes from that run only the starts that land closer to where the
  model hears the word's first letter, and starts a word at its short first syllable (ਅ|ਕਾਸ) when that sat with the word before.
- **Against live**: starts moved Jaap 61 (49 lines), Rehraas 19, Chaupai 5, Tav Prasad 3; none lands further from the model's
  mark. Starts more than 0.3 s off: Jaap 67 -> 34 of 2,235 (most of the rest are ਹੈਂ, which the model marks late), Rehraas
  32 -> 25, Chaupai 16 -> 12, Tav Prasad 6 -> 3. Kirtan Sohila: nothing to gain, not touched. Not heard by ear.
- **Tried and dropped**: a held silence of any length up to 0.6 s with no cost (short words reached over real pauses); moving every
  ਅ word off the sound before a silence (moved 120 good starts by 0.1 s).
- **Still off**: the ਤ੍ਵਪ੍ਰਸਾਦਿ of ਭਗਵਤੀ ਛੰਦ, Jaap 1356.5 s (sung at 1357.1).
- **Not tried on the Angs**: turning `hold` on there needs a run compared with live first.

## Dec 30: a short first syllable given back to its word (round r8, not live)
Karam, 30 Dec: Ang 1087 ਚਖਾ late (friend's screenshot). The fast aligner since 20 Dec takes a stop's closure inside a
word for the gap between words (ਚ|ਖਾ). v5/decide/firstsyl.py (in apply.py, before the pins) gives the brief first
syllable back, from the sound alone: 109 starts on the Angs, 22 in the Banis, no approved cut worse. rounds/r8/REPORT.md.
- Dec 30, later: his marks on both listen pages folded into r8 (14 of 15 first-syllable moves right; Rehraas ਸੰਤਾਪ ਉਤਰੇ
  wrong -> no move onto a final stop's release before a vowel word); ਹ starts earlier onto a pause; model start before
  ਰ ਲ ਵ ਨ ਮ; ੧੦ = ਦਸਵੀਂ in Dasam titles; pins in ticks.json and choices.json. 563 starts on 432 Angs, none worse. Not live.
- Dec 30 ~18:20 UTC: r8 LIVE (checker af3b2f14, reader code t129 unchanged; rollback checker 9d8434ba).
- Dec 30 ~18:45 UTC: r9 Bani sound pairs LIVE (checker 1f17c3ea, rollback af3b2f14; reader code t129).
- Dec 31: r10 Bani test version from his r9 page marks (not live): rounds/r10/REPORT.md.
- Dec 31 ~05:30 UTC: r10 Banis LIVE (checker 9847a430, rollback 1f17c3ea; reader code t129). Angs unchanged by his choice.
