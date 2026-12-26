# Doubtful cuts read by hand (26 Dec 2026)

Each line: Ang:line, the cut and the word, what the strip shows, and the verdict on the sound model's place
(**better**, **worse**, or **even**). The strip is read from the voicing, hiss, breath and silence lanes and the
model's per-frame hearing (v5/audit/look.py).

## First sample (14, from Angs 23, 202, 481, 506, 860, 1061, 1081, 1296, 1392, lines on the audit page left out)
- 506:23 ਬੀਚਾਰੀ start: the ਬ starts at the short dip after ਤਤੁ. better
- 1296:15 ਸਾਥ end: singing goes on until the breath. better
- 1081:24 ਨਰਕਾ end: the held aa goes on past the cut. better
- 860:23 ਮਹਿ start: silence before the cut; ਮ starts where the voice returns. worse
- 1081:10 ਦੀਤਾ end: the voice ends at the cut. worse
- 1392:14 ਰੰਗਿ line start: a short voiced blip may be the ਰ tap. even
- 1081:19 ਖੇਲਣਹਾਰੇ end: only breath after the cut. even
- 1081:30 ਭਾਰਾ end: 50 ms of fading voice after the cut. even
- 860:19 ਅਪਨਾ start: its first vowel sounds before the ਪ closure. better
- 860:20 ਸਸਿ start: the ਸ hiss starts 0.14 s before the cut; the model went too far back. even (set by hand to 267.24)
- 23:5 ਹੈ start: the t and i of ਪਤਿ come after the cut. better
- 202:15 ਰਹਾਉ start: the ਰ starts at the cut. worse
- 860:22 ਸਭ start: the ਸ hiss starts before the cut. better
- 1081:6 ਰਸੁ start: the ਰ starts after the ਤ closure, before the cut. better (set by hand to 56.13)

## Second sample (32, 8 per class, from 30 random Angs)
start earlier (the next word's first sound before its cut): 7 better, 1 even
- 1122:17 ਬਿਨੁ, 891:23 ਬੀਚਾਰਾ, 1374:5-like murmur: the voiced lead of ਬ after a silence. better
- 751:16 ਦਾਤਾ: the cut was 0.17 s into the vowel. better
- 1035:37 ਨ, 1428:1 ਨਹੀ, 268:17 ਲੇ: the hum of ਨ / ਲ before the cut. better
- 1035:18 ਅਪਣਾ: the first vowel before the ਪ closure. better
- 458:32 ਦੇਖਉ: the cut is late, but the model's place takes the h of ਜਹ. even
line end later (singing after the line's last cut): 7 better, 1 even
- 298:1 ਸੇਖ, 354:28 ਆਸ: the final kh / s hiss. better; 298:27 ਮੰਤ: the t release. better
- 1284:23, 995:11, 298:34, 1409:3: the held vowel or r goes on. better
- 1374:29 ਏਕ: a long breath after the k release. even
line start earlier: 3 better, 5 worse
- 458:16 ਹਰਿ (h hiss), 1374:5 ਗੁਰ, 801:47 ਗੁਰਪਰਸਾਦਿ (voiced lead of ਗ). better
- 458:8 ਲਪਟਿ, 885:53 ਰਾਮ, 1238:2 ਆਪਿ, 842:60 ਆਪੇ, 60:3 ਰੇ: the stretch is an in-breath before a voiced
  sound. worse. So a line start moves only when the stretch is voiced or the word starts with a hiss sound.
start later (the word before still sounds after the cut): 8 better
- 995:15 ਜਪਤ|ਉਗ੍ਰਸੈਣਿ, 1359:26 ਅਨਿਤ|ਆਸਾ: the t release belongs to the word before.
- 423:20 ਸਤਿਗੁਰ|ਭੇਟੇ, 1374:22 ਅੰਮ੍ਰਿਤੁ|ਲੋਨੁ: the last syllable was given to the next word.
- 268:28, 1238:13, 423:37 (vowel words), 1359:10 ਸੰਖੰ (ਸ hiss after the held vowel).

## Totals (46)
start earlier 11 better, 1 worse, 2 even; start later 9 better, 1 worse; line end later 9 better, 1 worse,
3 even; line start earlier with the rule above 3 better, 0 worse (1 even).
