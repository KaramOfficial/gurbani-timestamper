# Round log

One entry a round: date, what changed, scores, the Reader build that went live.
Scores: whole run against Karam's finals (of 340 boundaries) and ticks, unless noted.
Newest first. See [GUIDE.md](GUIDE.md) for how each step is run.

## 2026-12-22: ਸੁਧੁ order, ਭਵ ਸਾਗਰੁ, repo tidy-up
- Ang 956 pauri 21: the ਵਾਹੁ ਵਾਹੁ refrain goes in ॥੨੧॥੧॥ right after ਵਡਿਆਈ and is sung before
  the closing ਸੁਧੁ (Karam's note); it had been placed after ਸੁਧੁ.
- A ਸ whose hiss is split by a voicing blip of 60 ms or less starts at the first hiss run
  (ਭਵ ਸਾਗਰੁ, Ang 92 line 4: ਭਵ ended inside the ਸ).
- Short title lines (ਅਸਟਪਦੀ, ਆਸਾ, ਪਉੜੀ on Angs 288, 482, 551) no longer get an empty window
  (in t65 already).
- Line-by-line test: 114 lines unchanged, 316/340, ticks 422/428.
- Repo: `main` brought up to the current timer; `v5/run/` commands work on any machine;
  `compare_runs.py` scores finals, ticks and ear checks; this guide and log.
- 17 new test lines on the test page (marked New) from the spots the Mac run flagged.

## 2026-12-21 (night): Reader t65
- Whole rerun on the Fast pass with only the two known repeats (ਵਾਹੁ ਵਾਹੁ on Angs 947–956,
  SGGS's last line on 1430), sung forms on every word that is written differently
  (੫ → ਪੰਜਵਾ, ਮਃ → ਮਹਲਾ, ੴ), and the title-line window fix. Run on the Mac.
- 36 wrong verse-marker times gone (they came from the old ਰਹਾਉ search). Markers with time: 21,
  all in 947–956 and 1430.
- Finals 291/340 (unchanged), 114 test lines unmoved.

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
