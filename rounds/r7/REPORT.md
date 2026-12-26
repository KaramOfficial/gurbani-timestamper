# Round r7: the reading layer, doubtful cuts moved by kind, the owner's cuts pinned (Dec 26, 2026)

Built from r6 (reader t91) in the cloud, no new model run:
1. **Reading layer** (rules/reading.py): one place decides what each written token is when sung. Labels
   change on 7 titles to the Vishraam Pothi's spelling (537:2 ਦੂਜੇ, 337:17 ਨਾਵੀਂ, 368:2 and 531:35 ਤਿੰਨ,
   390:35 and 479:7 ਨੌਂ, 369:2 ਅੱਠਵੇਂ); unread tokens carry `read: false` and hold no time. No timing change
   (30 Angs rebuilt identical). tests/pothi_notes.json: 72 of 72.
2. **Cut confidence** (v5/decide/doubt.py) on all 1,430 Angs: 452,000 cuts, 7,530 doubtful (1.7%).
3. **Moves by kind** (v5/decide/move.py): 6,150 cuts on 1,398 Angs (at most 18 on one Ang; the top tenth
   of Angs hold about a fifth): start earlier 3,289, line end later 1,705, start later 880, line start 276.
   Never: a word starting with ਹ, a line end earlier, a line start later.
4. **Pins** (v5/decide/apply.py): the owner's approved cuts where all his marks agree (338 cuts set), and
   my 14 earlier reads (decisions.json).

Banis: unchanged (t91's), the sound model doesn't fit their recordings.

## Check (compare_vs_r6.txt)
- Finals 294 → 296 of 340, ticked versions 714 → 766 of 768, no line worse.
- Approved lines failing: 13 in t91 → 1 (951:8, whose words differ from his mark; failing in t91 too).
- Marks held back from tuning (score_marks.py, before pins): 195 of 208 within 50 ms, same as t91.
- Blind sample of moved cuts: SAMPLE_BLIND.md (each kind clearly better: 12-3, 12-3, 10-0, 11-2).

## Rollback
Checker 795336e5, reader t91 (2b86d3f).
