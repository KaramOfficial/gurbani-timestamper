# Round r8: a short first syllable given back to its word (Dec 30, 2026)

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

## Against live (r7, reader t92 data), built in the cloud from r7_full, no model run
- 109 starts on about 96 Angs move earlier, 0.06-0.29 s (median 0.14). 50 of them took the syllable back from the word
  before; the rest had it in a gap no word owned.
- Also in this build (waiting since t92): the sung 15 on 327:28, decisions 201:9 and 202:8.
- compare_runs.py: finals 296/340 (same), ticks 766/768 (same), no line worse; failing approved line 951:8 only (as
  before). score_marks.py: tune 641/655, held 206/208, same as r7. None of the 218 first candidates touched his cuts.
- Read by me (sound and classifier lanes): 35 of 35 kept moves look right; 5 good ones are left out by the guards
  (834:2, 1395:20, 1032:18, 124:12, 460:38).
- Banis (live files + feat_banis): Sukhmani 10, Jaap 6, Rehraas 2, Tav Prasad 2, Anand 1, Chaupai 1; Japji, Sohila,
  Asa none. In Jaap, Rehraas, Chaupai and Tav Prasad these 11 are ones bani_hold.py's model check had turned down.
  Still off and a different fault: Jaap 1356.5 s (sung 1357.1).
- Lists: firstsyl_moves.json. Not heard by ear.

## Not done
The hold weights (fastalign) on the Angs need model output for all Angs: a Mac run, on his yes.
