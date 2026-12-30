# Round r9: the Banis' word starts by sound pair (Dec 30, 2026; NOT live)

Karam, 30 Dec: his 10 noted faults were all in the Banis (Jaap ਫਿਰੈ, ਪੁਰ, ਹੁਇ, ਕਰਨ ਹੈਂ; Tav Prasad ਸੱਤ੍ਰ, ਸਾਜ;
Rehraas ਦੂਖ ਰੋਗ), which the Dec 26 end x start audit and the Angs' ਹ rules never covered (the ਸ-after-silence
step did reach them, 10 words, Dec 25). "Do it": the same audit on the Banis, listen page first.

## Check
- Sound classifier trained on the live Bani timings (v5/audit/train.py; held-out frames 92%), score.py on every
  join: 21,010 joins, 1,019 flagged (gain >= 1, move >= 0.08 s, sound >= 3 frames). All 7 of his notes point the
  way he heard them.
- Listen page (https://claude.ai/artifact/9hQkT3LSoZH5tFMrdFVVWV): 5 of his 6 lines final (Rehraas ਦੂਖ ਰੋਗ still
  off: "arog"); kinds right: vowel after silence or breath (Anand ਸਭ ਇਕੋ too), ਹ after a voice, ਸ, ਨ after a
  pause, stop after a breath; "both ok": ਹ with no pause, stop or vowel later in a silence or breath; ਰ: the guess
  took a bit of the vowel before (Rehraas ਦੇਦਾ ਰਹੈ "arahai", Sukhmani ਦਿਨੁ ਰਾਤਿ "araate").

## Fix (v5/decide/bani_pairs.py)
Approved kinds moved; ਰ sung straight on starts where r is first heard (p >= 0.5), at most 0.2 s; ਰ after a pause
left; ਹ/ਸ earlier only over a mostly unvoiced stretch; no start the Dec 28 hold fix set; his page finals pinned
(v5/testset/bani_ticks.json).

## Against live (checker af3b2f14, reader t129 data)
408 starts move: Sukhmani 109, Asa 85, Rehraas 65, Jaap 50, Japji 44, Anand 20, Chaupai 15, Tav Prasad 14,
Sohila 6 (earlier 373, ਰ 21, ਹ later 14). Text and vishraam marks unchanged; no word out of order or under 0.05 s.
Banis have no approved cuts but today's page finals, which hold. Read by me: 14 moves, 3 wrong kinds guarded after.

## Still open
Rehraas ਦੂਖ ਰੋਗ: the kh hiss ends 2457.88 and r begins 2457.89, the live cut; "kharog" then "arog" not found.
Japji ਨਾਨਕ (pauri 38 salok) ends on a breath: a held end, not moved (trimmed ends were turned down on Dec 22).

## Published (Dec 30, ~18:45 UTC, on Karam's "Put it live")
Checker 1f17c3ea (nine Bani files and their reader files); reader code unchanged (t129). Live check: Rehraas ਦੇਦਾ ਰਹੈ
476.17. No approved Bani cuts exist but today's page finals (ear checks are all Angs). Rollback: checker af3b2f14.
Review page of the least certain moves: https://claude.ai/artifact/XZ1MDf2dsfXSWDzGz6WTLE (16 lines).
