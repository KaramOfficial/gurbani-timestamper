# Round r8: a short first syllable given back to its word, and Karam's Dec 30 marks (Dec 30, 2026)

Karam, 30 Dec (a friend's screenshot): Ang 1087's last line, ਚਖਾ lights late. Measured: ਚ released 458.57, ਖ's closure
silent 458.71-458.86, live ਚਖਾ starts 458.83 and ਰਸੁ holds the ਚ (ends 458.72).

## Cause
The fast aligner (lib/fastalign.py) takes the silence of a stop's closure inside a word for the space between two
words. ਚਖਾ has started at 458.83 in every v6 fast build since the first one (20 Dec); v5 had 458.42. The same fault in
the Dasam Banis was fixed on 28 Dec with hold weights (need model output) and bani_hold.py.

## Fix (v5/decide/firstsyl.py, run by apply.py before the pins)
From the sound alone, so it runs on every Ang and Bani without the model: a word opening on one short syllable that ends
on a stop, with short silence | brief voiced sound | silence just before its start, starts at that sound; the word
before ends where its sound last fell. Not when the 0.08 s before is voiced (still the word before), and not when the
word before ends in ੁ/ਿ and the classifier hears that vowel in the brief sound (it may be that vowel after its
consonant's closure: ਏਕੁ ਭਤਾਰੋ, ਹਰਿ ਰੰਗਿ). His pinned cuts win.

## Karam's marks (30 Dec) folded in
- First-syllable page: 14 of 15 moves right (finals 1087:47, 1421:10, 523:34, 76:9; Banis Jaap 175, 386, 411, Rehraas
  121, Chaupai 53). Wrong: Rehraas ਸੰਤਾਪ ਉਤਰੇ ("pa-utre"): the brief sound was ਸੰਤਾਪ's final ਪ released after its
  closure. firstsyl.py now skips a word opening on a vowel letter after a word ending on a stop (drops 4 Ang moves:
  124:12, 523:30, 597:7, 884:31; Banis: Rehraas ਉਤਰੇ, Anand ਇਕੋ, Sukhmani ਅਤੋਲੈ).
- t92 page: finals 1024:33, 1061:40, 1296:32; t91's cut back on 815:29 and 1121:26; 481:1 (ਇਹ 0.66-1.50 plus the
  audit page's ਤਾ ਕੀ ਕੀਤੀ); 575:19 (ਹਰਿ 170.65-171.47). All in v5/testset/ticks.json ("dec30"). Where his own
  marks disagree: 99:12 his Dec 19 final, 296:30 the version he ticked (v5/testset/choices.json, read by apply.py).
- move.py: a ਹ start moves earlier onto a pause (no voice in the 0.1 s before the model's start; 200 starts), his
  after-a-silence rule (Correct issue on 575:19). Before ਰ ਲ ਵ ਨ ਮ the model's start is taken (he picked it on
  1063:18 and 1170:21; 237 moves that t92 left out as breath). ਹ starts later are still never moved.
- ੧੦ in the Dasam titles (Jaap, Chaupai, Tav Prasad, Rehraas): ਦਸਵੀਂ ("It's dasveen correctly sung as dasveen").

## Build
move.py (new rules) on r6t with doubt_r6 -> r8m; the vishraam marks of Angs 1-8 and 11 (added after r6) copied
from r7 (text only, checked); apply.py (firstsyl + pins) -> r8_full. Banis: firstsyl.py on the live files.

## Against live (r7, reader t92 data)
- First syllable 101 Ang starts (and 4 more held by his cuts), ਹ after a pause 200, model start before
  ਰ ਲ ਵ ਨ ਮ 237, his new pins; 563 starts moved on 432 Angs. Also the sung 15 on 327:28, decisions 201:9, 202:8.
- compare_runs.py: finals 296/340 (same), ticked versions 864/893 -> 891/893, no line worse; failing approved line
  951:8 only (as before). score_marks.py before pins: r8m equals r7m on every approved mark (the new moves touch none
  of his cuts).
- Banis: Sukhmani 9, Jaap 6, Chaupai 1, Rehraas 1, Tav Prasad 2; Japji, Sohila, Asa, Anand none.
- Lists: firstsyl_moves.json; ਹ and breath moves in gts_work/r8m/moves.log.json.

## Still open from his notes (not in r8)
Jaap 187 ਫਿਰੈ starts late, ਪੁਰ maybe early; Jaap 179 ਹੁਇ maybe late; Jaap 381 ਕਰਨ ਹੈਂ heard "kar nahain"; Tav
Prasad ਸੱਤ੍ਰ start cut ("tatra"), ਸਾਜ s late; Rehraas ਦੂਖ ਰੋਗ (kh cut off); 575:19 last ਹਰਿ ਰੰਗਾ, ਹਰਿ ends late;
1421:10 ਕਟੀਐ maybe a little earlier. His ask: check risky end-sound x start-sound pairs and risky starts (ਫ, ਸ)
in general, usage-efficient.

## Not done
The hold weights (fastalign) on the Angs need model output for all Angs: a Mac run, on his yes.

## Published (Dec 30, 18:2x UTC, on Karam's "Put it live")
Checker af3b2f14 (data/backup/v6fast and reader-v6fast: 432 Angs + Sukhmani, Jaap, Rehraas, Chaupai, Tav Prasad).
The reader loads it from the checker's site; reader code unchanged (build t129). Live check: Ang 1087 ਚਖਾ 458.57.
Rollback: checker 9d8434ba.
