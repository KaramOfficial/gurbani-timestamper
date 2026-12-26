# Round r5: the one timer version behind reader t90

Pipeline (timer main), in order:
1. Round 4 (v5/sounds/run.sh / round4.sh): sound sequences, sound match per line, ownership, onsets main loop (ਹ starts, ਸ after a pause or at a line start).
2. ਸ after a short silence (steps.sgap_pass; Karam's 1370:27 ਜਿਉ|ਸੋਨ, 1370:28 ਗਾਡਿਓ|ਸੋਝਾਈ).
3. Vowel start (steps.vstart_pass; Karam's 1374:12 ਲੇਇ|ਉਸਾਸ), only for vowel words whose next sound is not a stop.
Steps 2 and 3 run after onsets' main loop and touch only a word's start and the end of the word before, so the saved
round 4 output + steps 2 and 3 (v5/sounds/r5_apply.py) equals running onsets.py from the start: on the 55 development
Angs, 31,542 of 31,548 cuts are the same; the other 6 (8:15, 530:9, 951:9) differ already before these steps (older saved
cloud model work vs the Mac's), not because of them. Banis: their stored timings + steps 2 and 3 (Jaap's last two lines kept).

Dataset: all 1,430 Angs + 9 Banis. Against round 4 (t84): 715 cuts moved on the Angs (s-gap 410 words, vowel 12 words),
10 Bani words (s-gap). Karam's approved cuts: 881, 825 within 50 ms before and after, none worse.

Verdicts on every moved word, from a sound classifier trained on this voice (v5/audit), then my own reading of the ones it
called worse or unsure:
- s-gap, Angs: 408 better, 2 called worse (245:5 ਸੁਭਾਏ, 811:9 ਛਡਿ), both better on reading (the hiss after the silence is the ਸ/ਛ).
- vowel, as first published in t89 (71 Angs + 9 Banis): 34 better, 32 worse, 5 unsure. The worse ones are words like ਆਪਿ, ਇਕ, ਅਧਾਰਾ:
  the dip after the cut is the stop inside the vowel word (Japji ਜਾਣੈ ਆਪੁ: the ਆ came before the dip). Fixed: skip vowel words
  whose next sound is a stop. Kept 12: 9 better, 2 unsure (374:8 and 621:35, ਿ|ਇ: same sound both sides), 1 (934:2 ਜੋ|ਉਸਾਰੇ,
  o|u) called worse, plausible on reading (o, a dip, then u before the ਸ). Banis: 0 vowel moves left.
- s-gap, Banis: the classifier doesn't fit the Bani tracks (other recording or bitrate); all 10 read by hand: silence, then the hiss.
