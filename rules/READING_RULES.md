# Reading rules from Baal Updesh and the Vishraam Pothi, against the timer (Dec 26, 2026)

Written in my own words from the gursevak.com editions (the reader's pothi pack). "p." is the page in that
edition (the page a section starts on, since the book runs Ang by Ang); Ang numbers are given where the book ties
a rule to a place. Karam's word wins over a book.

## Rules that change what is sung (timing)

| Rule | Book | Timer |
|---|---|---|
| A bare number in a title is read as a word: an ordinal after ਮਹਲਾ / ਮਃ / ਘਰੁ (ਮਹਲਾ ੪ = ਚਉਥਾ) | Vishraam p. 101, p. 109 | in (rules/sggs.py) |
| ਘਰੁ N ਕੇ is read ਘਰੁ ਦੂਜੇ ਕੇ, ਤੀਜੇ ਕੇ … | Vishraam p. 109 | in |
| ਮਹਲਾ ਪਹਿਲਾ ੧: the ordinal twice (Ang 14) | Vishraam p. 101, p. 109 | in, and the recording agrees |
| ਮਹਲਾ ੩ ਤੀਜਾ, ਮਹਲਾ ੪ ਚਉਥਾ, ਮਹਲਾ ੧ ਪਹਿਲਾ ਦੁਤੁਕੀ: the number before the spelled word is read too, so the ordinal twice (Angs 163, 492, 604, 636, 664, 1169) | Vishraam p. 101, p. 109; Ang 492 (from p. 260), Ang 636 (from p. 281) | in; the recording has two words at all six, and at 524:21 (ਘਰੁ ੨ ਦੂਜਾ) |
| ਘਰੁ ਦੂਜਾ ੨: the number after the spelled word is not read (Ang 23) | Vishraam, Ang 23 (from p. 109) | in since Dec 26 (Karam's ear) |
| ਸਵਈਏ ਮਹਲੇ ਪਹਿਲੇ … ਪੰਜਵੇ ਕੇ N: the number is not read (Angs 1389, 1391, 1392, 1396, 1406) | Vishraam p. 26, p. 434–445 | rule in, but the number still held time; fixed Dec 26 (steps.unsung_pass) |
| A count after a tuk noun is a cardinal (ਕਬੀਰ ਜੀਉ ਕੇ ਚਉਪਦੇ ੧੪ = ਚੌਦਾਂ) | Vishraam, Ang 323 (from p. 69) | in |
| Numbers written at the foot of a word, verse numbers and ਰਹਾਉ's number are not read; ਰਹਾਉ ਦੂਜਾ is read | Vishraam from p. 69 and p. 101 | in (markers carry no time; ਰਹਾਉ ਦੂਜਾ timed at all 25) |
| ਜੋੜੁ after a run of totals is read, the totals are not | Vishraam, Ang 875 (from p. 327) | in (all 4 ਜੋੜੁ timed) |
| ਮਃ = ਮਹਲਾ; ਃ elsewhere is an h sound (ਦ੍ਰਿੜੰਤਣਃ) | Vishraam p. 27 and from p. 69 | in |
| ਪਉੜੀ ੫ = ਪੰਜਵਾਂ (Ang 315) | Vishraam, Ang 315 (from p. 151) | the text source writes no number there |

## Rules about pauses and joins

| Rule | Book | Timer |
|---|---|---|
| ; is a half pause: stop there | Vishraam p. 27 | not used; cuts follow the sound |
| , and . : no stop, but the words either side are read apart | Vishraam p. 27 | not used |
| A word ending in the letter the next word starts with: say both in full | Vishraam from p. 69 | no special handling; the audit flags these joins at half the usual rate (23 of 3,049) |

## Rules about how a word sounds (no cut moves)

Sihari and aunkar at a word's end are short but sounded (matches Karam's "never silent"); bihari and kanna long;
mukta letters short; adhak doubles a consonant even where unwritten (ਸਤਿਗੁਰ, ਮਹਲਾ read ਸੱਤਿਗੁਰ, ਮਹੱਲਾ); ਓੁ between
o and u; half letters said lightly. Vishraam from p. 54, p. 69, p. 91 and p. 101. These shape the sound sequence inside a
word, not where words meet.
