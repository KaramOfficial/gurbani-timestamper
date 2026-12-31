# Round r10: the Bani fix after Karam's marks on the r9 words page (31 Dec)
Test version only, from the data live before r9 (baudit/live_files) with v5/decide/bani_pairs.py. Not live.

His marks (16 lines, the least sure move of each kind):
- final: Tav 35, Sukhmani 650, Asa 616 (now in v5/testset/bani_ticks.json); both ok: Asa 183, Japji 28
- before was better: Rehraas 71 (late ਹ), Jaap 55 (vowel), Rehraas 271 (ਨ/ਮ), Sohila 74 (ਹ after breath)
- ਰ sung straight on, all four: the word before is better with the new earlier end, the ਰ word with the old later start
- older faults: Asa 303 (ਪਾਏ timed on the next line), Jaap 282 ("saa jahain")
- Anand 62 ਆਪੁ: right catch, still a little late (kept as r9 has it)

What changed (general, all nine Banis):
1. a move of more than 0.22 s needs classifier gain >= 1.5: 42 of r9's moves go back (41 earlier, 1 later ਹ)
2. ਰ sung straight on: the word before ends where r is first heard; the ਰ word keeps the model's start (21 words)
3. ਹ after a word ending in a stop, sung straight on: start at the steady h (Jaap 282, Rehraas 229)
4. a line's last word running into the next line: re-split before it at the longest silence when both words hold
   sound (Asa 303 ਸੋ 2402.63-2403.44, ਪਾਏ 2403.61-2404.34). Two more lines overlap the next and are left: Asa 150
   ਸਿਰ and Asa 439 ਉਤਾਰਿਆ (the whole line looks shifted there; needs his ear).

Against live r9: of 408 moves, 344 kept, 63 back (42 by rule 1, 21 ਰ starts), 1 replaced (Asa 303). 108 words on
66 lines differ; text and marks unchanged; no word out of order. His 16 verdicts all hold as tests.

Angs, finding only: 4,246 of 12,756 Ang ਰ words touch the word before. Their ਰ start is already the model's (r8),
so the finding would only end the word before earlier, where r is first heard; that needs the Ang sound check.

## Published (Dec 31, ~05:30 UTC, on Karam's "Only the Banis")
Checker 9847a430 (nine Bani files and their reader files); reader code unchanged (t129). Live check: Anand ਮਿਲਿ ends
1741.64, ਰਹੈ starts 1741.76. Rollback: checker 1f17c3ea. No Ang version: he chose the Banis only.
