# Round r6: silent title numbers (live as reader t91, Dec 26, 2026)

## Pipeline
r6 = r5 + one step that runs first after onsets.py's main loop (v5/sounds/steps.py):
0. **unsung_pass** (new): a title number the granth rules leave unsung holds no time. The word before takes the
   number's time; where that word had been pushed one word left, its start moves to its own onset.
1. sgap_pass (r5)
2. vstart_pass (r5)

Like r5, every step only touches a word's start and the end of the word before, after the main loop, so
`v5/sounds/r5_apply.py` on saved round 4 output gives the same result as running onsets.py from the start.
unsung_pass runs on the Angs only; the Banis have no unsung title number (96 title numbers checked).

## Why
Karam heard 23:21 ਘਰੁ ਦੂਜਾ ੨ sung with one ਦੂਜਾ. Reading Baal Updesh and the Vishraam Pothi (rules/READING_RULES.md)
showed every title-number rule was already in rules/sggs.py, but lib/refine.sung_forms gives an unsung number the
weight of "ਪੰਜਵਾ", so the model output still gave it time. The Vishraam Pothi also says the number after
ਸਵਈਏ ਮਹਲੇ … ਕੇ isn't read.

## Census and changes against r5 (reader t90)
All Angs and Banis: 6 lines, 11 words; the other 418,669 Ang words and all Bani words are the same as r5.

| Line | Before (r5) | After (r6) |
|---|---|---|
| 23:21 | ਦੂਜਾ 180.95–181.67, ੨ 181.67–182.19 | ਦੂਜਾ 180.95–182.19, ੨ no time |
| 1389:14 | ੧ 175.79–175.97 (breath) | ੧ no time |
| 1391:1 | ਕੇ 5.43–5.65, ੨ 5.65–6.25 | ਕੇ 5.43–6.25 |
| 1392:27 | ਤੀਜੇ –343.03, ਕੇ 343.03–343.55, ੩ 343.58–344.25 | ਤੀਜੇ –343.41, ਕੇ 343.60–344.25 |
| 1396:14 | ੪ 190.93–191.10 (breath) | ੪ no time |
| 1406:27 | ਕੇ 431.30–431.51, ੫ 431.51–432.06 | ਕੇ 431.30–432.06 |

None of the 6 lines is in Karam's regression set (finals, ticks, ear verdicts, hand-set cuts), so those scores are
the same as r5. Verdicts from the sound: 23:21 matches Karam's ear; at 1391 and 1406 ਕੇ's vowel runs to the end; at
1392 ਤੀਜੇ ends at the break and ਕੇ starts at its burst; at 1389 and 1396 the number held only breath.

## Live
Checker commit 795336e5 (data/backup/v6fast and reader-v6fast), reader t91. Rollback: checker fba06460, reader t90.
