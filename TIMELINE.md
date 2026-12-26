# How the timestamper got here

The story of the word timings from V4 to round 4, December 2026: what each iteration found, what it
fixed, and how the checking changed along the way. Newest at the bottom. For how to run things, see
[GUIDE.md](GUIDE.md); for the day-by-day detail, [LOG.md](LOG.md).

**How results are measured.** Karam's own timings are the yardstick:

- **Finals:** 23 lines he timed by ear (340 word boundaries), later joined by whole lines he ticked as final.
- **Ticks:** versions of a line he ticked as right on a test page.
- **Approved cuts:** single boundaries he confirmed, including ones he set by hand.

A cut counts as right when it is within 50 ms of his. "Off" means more than 0.2 s away. The one hard
rule: nothing he has approved may get worse.

---

## 1. Starting point: V4 (before 19 Dec)

- The checker's pipeline (V4) placed words by model letters only.
- **Score:** 142 of 340 final boundaries within 50 ms.
- **Problems Karam heard:** words starting inside the previous word, endings cut short, wrong times
  on verse markers.

## 2. The v5 design and the test set (19–20 Dec)

**Idea:** one search per line that weighs the model's letter guesses, syllable lengths and sound
cues (pauses, hiss, dips), with weights fitted to Karam's finals.

| Round | Found | Fixed | Finals |
|---|---|---|---|
| v5 r1–4 | ਮਿਤ੍ਰਾ, ਘਰ ਹੀ, ਆਸਾ, refrain on 951:8, ਸਦਾ ਦੁਖੁ, ਪੰਕਜੁ ਮੋਹ | weights fitted half and half on his finals | 307/340 |
| r6 | ਸਭੈ opened too early; digits dropped | line search opens at the previous line's end; ordinals typed out | 300 |
| r7–8 | ਚਉਥਾ took ਇਕ; ਕੀ ਵਾਰ heard as ਕੀਵ ਵਾਰ; ਸਤਿਗੁਰਵਿ ਚਿ | breaks at unvoiced stretches, bursts and nasal dips | 306 |

- **Tried and dropped** (worse on finals): nasal rise, merging small gaps, global lead, heavier
  letter weights.
- **Test set:** grew from 23 lines to 114, with a Listen mark and a tick on each line.

## 3. The Fast pass (20 Dec)

- **Why:** v5 was slow (201 s for the 114 lines).
- **What:** a CTC Viterbi with "breath walls", a minimum length per letter and start cues,
  using v5 only where it is unsure. 39 s for the 114 lines, 5× faster.

| Fast round | Found (Karam's notes) | Fixed |
|---|---|---|
| 1 | — | 305/340 straight away |
| 2 | ੴ lost its ਇ; ਪਰਗਟੁ lost ਟੁ; ਕਰਤਾਪੁਰਖੁ split | a sung island left to no word goes to the nearer word ("orphans"); long words may hold a breath |
| 3 | ਘਰੁ ਪਹਿਲਾ, ਸੈਨਾ started late | a stop-initial word starts at its pop after the hold; a ਸ word gets its hiss |
| 4 | ordinals, ਹ starts, voiced stops | ordinal glued to its word, a first ਹ rule, deepest-dip rule for voiced stops |

- **Score:** finals 316/340, ticks 422/428.
- **Production:** model output saved per Ang on the GPU (Colab on the Mac), then timing on CPU.
  This became the **v6 fast** dataset, live in the reader from t60.

## 4. Reader issues and the repeats (21 Dec)

**Found:** verse markers lit up in the reader, and ਹਮ ਅਪਤਹ was off.

**Causes:**
- A refrain search crossed shabad ends and gave markers 2–5 s each. It made 349 wrong folded lines
  over 45 Angs.
- The reader lit an empty marker during pauses.

**Fixed:**
- **Karam's rule:** only two repeats exist, the ਵਾਹੁ ਵਾਹੁ refrain (Angs 947–956) and the last line
  of Ang 1430. The general ਰਹਾਉ search is gone.
- **Sung forms:** every word written differently from how it's sung gets its sung form
  (੫ → ਪੰਜਵਾ, ਮਃ → ਮਹਲਾ, ੴ).
- **Title lines:** no longer get an empty window (Angs 288, 482, 551).

**Reader builds:**
- t61: an empty marker is never lit.
- t62: the rerun with the refrain search stopped at shabad ends.
- t63: markers that hold sung words drawn in gold, and Follow me follows the sung text.
- t65: the whole rerun with only the two repeats. 36 wrong marker times gone; finals 318/340.
  **This is the live timing data until round 4 is published.**

## 5. Rounds 1–3b: rules on top of Fast (22 Dec)

The repo got one home (`main`), one command for a round on the Mac (`round.sh`) and one for
publishing (`publish.sh`, refused unless the check passes).

| Round | Found | Fixed | Result |
|---|---|---|---|
| Ang 956, Ang 92 | ਸੁਧੁ sung after the refrain; ਭਵ ended inside the ਸ of ਸਾਗਰੁ | refrain goes in ॥੨੧॥ before ਸੁਧੁ; a ਸ split by a voicing blip starts at its first hiss | — |
| 1 | the word-end trim never ran on the Mac (a cached run gave it a silent stand-in recording) | the cache keeps the trim's level lane; a stand-in recording now stops the run | not published |
| 2 | ਸਾਧਸੰਗੇਣ 1.4 s late (1355:3); ਵਿਚਿ late (466:17) | a long sung stretch left to no word goes to the nearer word; a sung island after a breath opens the next word | finals 318, OK |
| 3 | a short word "holding" a breath; long islands added to word ends | a short word never holds a breath; long-island rule narrowed; Asa di Vaar added; Jaap's last couplet as the Bani-end repeat | 3 word ends 60–130 ms short |
| 3b | words owning the wrong syllable across a pause | one ownership decision per word pair, by syllable length | approved cuts off: 52 → 33 |

**What the audit of 3b found:** deciding by length alone moved syllables the wrong way. ਆ of ਆਪੇ/ਆਪਿ
stayed with the word before, and 6 lines that were right in t65 went wrong. That led to round 4.

## 6. Round 4: Karam's sound-by-sound design (22 Dec)

**Karam's idea:** write each word as the sounds it is sung with (ਆਪੇ = aa-p-e, ਹਾਰ starts on h/haa)
and match the whole line in order.

**His rules for the sung text:**
- Final ਿ and ੁ are never silent. Where BaniDB marks them silent, BaniDB is wrong.
- **Mukta** (a bare last letter) is a normal "a" when the word stands alone, and a small "a" when
  sung into the next word.
- A long vowel before a short final one is stretched (ਨੇਹੁ, ਆਪਿ). ਆਪੇ has aa and pe of similar length.

**Steps:**

| Step | What happened |
|---|---|
| Pure sound match | found the right syllables, but its cut point was coarse (±50–150 ms): finals 292/340 |
| Hybrid | keep t65's cut unless the match differs by over 0.3 s: 316/340, but 1:1 (ੴ) and 77:3 regressed |
| **Ownership** (`own.py`) | keep t65's cuts; move a stretch of voice only when the match gives it to another word, the model's own letters agree, and it spans at most 3 syllables. Finals 318/340, ticks 507/532, approved cuts off 52 → 6 |
| ਹ opening step | tried, then **dropped**: Karam heard 283:25 and 917:7 start early (the ਹ word began on the earlier word's fade) |

**What the audit found still wrong:**
- A final short syllable given to the next word (954:36, 1430:37).
- A vowel-initial word's opening given to the word before (1046:27).
- Two words in one unbroken breath (1272:25).

## 7. ਹ and ਸ starts (22–24 Dec)

### ਸ after a pause or at a line start

- **Found:** in the reader, ਸਤਿਗੁਰੁ on 302:7 started 0.23 s late, skipping the quiet hiss. About
  4% of ਸ words after a pause did this.
- **Fixed:** start where the hiss comes within 12 dB of its loudest point (at most 0.35 s earlier).
- **Karam's verdict:** "S is good."

### ਹ: five iterations

| Iteration | Rule | What Karam heard | Outcome |
|---|---|---|---|
| 1 | start where the vowel before stops voicing | better, but "ha" regressed in places | replaced |
| 2 | find the rough stretch through the ਹ (pitch turns rough between two clean vowels); cut a third of the way in | 917:7 and 274:35 final at the new cut; ਹੋਇ on 956:25 sounded "ahoye" before, better after | kept |
| 3 | after a silence: start where the soft h reaches its level | "After silence is good" | kept |
| 4 | test by the vowel before (mukta, ੁ, ਿ, ੇ …): does the vowel's own sound fading mark the ਹ better? | no: the vowel's colour changes 0.04–0.11 s too early; a third into the rough stretch fits every group | one rule for all vowels |
| 5 | after a vowel, 40% in instead of a third (after ਾ it stays a third); breath noise after a silence that runs straight into a ਹ belongs to the word | "a tad later" on 6 lines; breath start chosen on 274:21 and 954:43 | in the full run |

**Known clashes he accepted for the full run:** the later cut lands 0.06–0.08 s after his finals on
274:35 and 77:6. The breath rule starts 0.05–0.12 s before his older cuts on 1102:3, 12:7, 640:1
and 99:12.

**Kept as exceptions:** 1094:37 (after ਾ, he prefers the earlier start) and the 44:20 kind (a final
ੁ sung after a pause is given to the next ਹ word, not fixed in general).

### Words that end before clear singing (24 Dec)

- **Found:** ਸੁਨੁਹੋ on 1368:36 played as "sunu" with no "ho". The singer pauses inside the word, and
  t65 ended it at the pause.
- On the 62 Angs checked, t65 has 39 such words and round 4 fixes 34. 1368 is fixed in the full
  run, because the model output for every Ang is on the Mac.

## 7a. After the full run: one pipeline, versions r5 and r6 (25–26 Dec)

- **t85, t86 (25 Dec):** the ਸ-after-silence step on the Angs, then the Banis (Karam's "Jyo plays the s from son").
- **t89 (26 Dec):** the vowel-start step (1374:12 ਲੇਇ ਉਸਾਸ). 59 Ang and 9 Bani moves were wrong: the dip was a stop
  inside the word (ਆਪਿ).
- **r5, t90 (26 Dec):** one pipeline, run on everything: round 4 + ਸ after a short silence + vowel start that skips a
  stop after the vowel. Took back the 68 wrong moves. rounds/r5/REPORT.md.
- **r6, t91 (26 Dec):** r5 + silent title numbers. Karam's 23:21 ਘਰੁ ਦੂਜਾ ੨ and the books (Baal Updesh, Vishraam
  Pothi) showed a number that isn't read still held time; 6 lines fixed, nothing else moved. rounds/r6/REPORT.md,
  rules/READING_RULES.md.
- **Boundary audit (26 Dec):** a sound classifier checks every word join (v5/audit); 4,885 of 335,222 joins
  flagged, clearest examples on Karam's marking page.

## 8. How the checking changed

1. **Karam's ear on a fixed test set (19–20 Dec).** 23 lines he timed himself, then 114 lines with a
   Listen mark and "Mark line final". He re-heard only Listen lines each round, so some regressions
   went unseen.
2. **Ticks per version (20 Dec).** Each line shows every version (Fast, Candidate, v5) with its own
   tick. A pre-final tick marks a line he wanted to hear again.
3. **Claude reads the sound as pictures (22 Dec).** I can't hear, so I read strips (loudness, hiss,
   voicing, the model's letters) and proposed a guess for lines I thought were off. Karam liked
   these audits. He found they name the right kind of fault, but an example line can hold a second
   fault. From then on:
   - **"Correct issue"** approves only the cuts the guess changed.
   - **"Guess is final"** makes the whole line final.
   - Only cuts he approved count, never a whole line by default.
4. **Numbers instead of detectors (22 Dec).** On Karam's word, the check is a comparison of cuts:
   approved lines against his cuts (failing when off, even if live is off too), and other lines
   against the last round, with big moves listed. `compare_runs.py` prints `RESULT: OK` or the
   lines that got worse, and publishing refuses anything else. Full runs do timing and numbers
   only, with no sound checks.
5. **Pages built to find what audits miss (22 Dec).**
   - **Risky lines:** chosen by signs of risk, not by my reading alone.
   - **Full Angs:** whole Angs with a strip under each line. Lines with a note become fixes, and the
     rest of an Ang he marks as heard become finals.
   - **Random samples** of changed lines, read by strip after each change.
6. **Focused A/B pages (23 Dec).** One question per page:
   - a fade test;
   - ਹ after a silence;
   - ਹ after each kind of vowel;
   - breath cases;
   - the last ਹ check, with the clashing finals put to his ear again.
7. **Karam sets cuts himself (23–24 Dec).**
   - **Hold to move:** hold a cut to open a magnified view, move it in 1 ms steps, play either word
     from the cut or both across it, and tick to save.
   - **Dip at the cut:** an optional silence at the cut plays the words separately.
   - **Hand-set cuts:** count as approved cuts and beat every guess.
   - **One fade shape everywhere:** a 15 ms quick-rise fade-in that keeps the quiet start of a ਹ, and a
     smooth fade-out.

**Lessons the checking taught:**
- **Player lead-in:** the page player once started 0.03 s before each word, so cuts sounded early.
  Found on 1272:25 ("naanak" heard as "anaa") and removed.
- **Hard starts:** a word starting abruptly in mid-sound can sound rough even when the cut is right
  (208:26). Smoother fades fixed the listening, not the data.
- **Test traps:**
  - A line test run without the Fast setting quietly scored the old v5.
  - A cached run gave the trim a silent recording.
  - Both now stop or warn.
- **Many small rules collide.** Each round 3 rule fixed some lines and broke others. Round 4's
  single ownership decision, driven by the sung sounds, replaced most of them.

## 9. Scores over time

| Version | Finals within 50 ms (of 340) | Approved cuts off >0.2 s | Approved cuts within 50 ms |
|---|---|---|---|
| V4 | 142 | — | — |
| v5 round 4 | 307 | — | — |
| Fast (20 Dec) | 316 | — | — |
| t65 (live) | 318 | 52 of 674 | 777 of 881 |
| Round 3b | 318 | 33 (31 Angs) | — |
| Round 4, ownership | 318 | 6 of 721 | 670 of 721 |
| Round 4 + ਹ/ਸ rules (full run, t84) | 321 | 8 of 881 | 825 of 881 |
| r5 (t90) and r6 (t91) | — | — | 825 of 881, none worse than t84 |

Approved cuts grew as Karam marked more pages, so the later counts are out of a larger total.

## 10. Still open

| Item | Why it's open |
|---|---|
| 44:20 kind | a final ੁ after a pause given to the next ਹ word |
| 1046:27, 180:4 | off in t65 too |
| 1102:44, 1253:28 | singing after the word left to no word |
| 1272:25 | ਨਾਨਕ starts slightly early |
| 1430:37 | ਜਾਨਾ's soft ਜ |
| 947:14 | still unsure |
| Risky lines and full Angs pages | partly marked |
| Other Banis | most stay on t65; need a layout converter and the Dasam sung forms |
| Neighbour-Ang lines, 22 titles | later work |

Karam reviews the full run live and notes any ਹ words still wrong.
