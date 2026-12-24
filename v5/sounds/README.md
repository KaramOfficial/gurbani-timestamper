# Round 4: sound-by-sound word cuts (current timer, 24 Dec)

How the timer places words now, and the rules behind it. The story of how it got here is in
[TIMELINE.md](../../TIMELINE.md).

## Design

Round 4 runs on top of an existing timing run (live t65's Fast timings) and only moves a cut when the
sound says so.

1. **Sung text** (`phon.py`). Each word is written as the sounds it is sung with. Vowels come from
   the vowel signs; ੴ, digits and short forms go through their sung forms (ੴ = ਇਕ ਓਅੰਕਾਰ,
   ੫ = ਪੰਜਵਾ, ਮਃ = ਮਹਲਾ).
2. **Sound match** (`hmm.py`, `runall.py`). The whole line's sound sequence is matched to the
   recording in one ordered pass: one learned sound signature per sound, on MFCCs, with an optional
   pause between words. The signatures are trained from line text alone (`train.py`), with no hand
   cuts. Each line's window starts where the last line's cut ended and stops at the next line.
3. **Ownership** (`own.py`). Live's cuts stay, unless a stretch of voice changes owner in the sound
   match. A stretch moves to another word only when all of these hold:
   - the model's own letters agree;
   - it spans at most 3 syllable crests;
   - the match didn't split it;
   - no word is left near-empty.
4. **ਹ and ਸ starts** (`onsets.py`):
   - **ਹ after a vowel:** the ਹ is the rough stretch between two clean vowels (pitch clarity below
     0.70). The word starts 40% of the way in (`HFRAC`), or a third of the way in after ਾ
     (`HFRAC_AA`). Skipped when the word before ends in ਸ/z.
   - **ਹ after a silence:** starts where the soft h reaches its level.
   - **Breath into ਹ:** breath noise after a silence that runs straight into a ਹ word belongs to it.
     The word starts where the noise begins (`BSTEP`).
   - **ਸ/ਛ after a pause or at a line start:** starts where its hiss comes within 12 dB of its
     loudest point (at most 0.35 s earlier). A line-start move trims the previous line's last word.
5. **Sound features** (`fillfeat.py`). Each recording is decoded once into the feature lanes the
   steps read (level, pitch clarity, voicing, hiss, breath, silence). Angs with no features keep
   live's cuts.

## Rules from Karam

- **Final ਿ and ੁ are never silent.** Where BaniDB marks them silent, BaniDB is wrong. Sound
  sequences go by the Gurmukhi spelling.
- **Mukta** (a bare last letter) is a normal "a" when the word stands alone, and a small "a" when
  sung into the next word. It's mostly like this and can be flexible, so bring him the exceptions.
- **A long vowel before a short final one is stretched:** ਨੇਹੁ = long ne, short hu; ਆਪਿ = long aa,
  short pi. ਆਪੇ has aa and pe of similar length. ਆਪੇ starts on "aa"; ਹਾਰ starts on h or haa.
- **Only two repeats exist:** the ਵਾਹੁ ਵਾਹੁ refrain on Angs 947–956 and the last line of Ang 1430.
  A line sung again at a Bani's end is folded into its verse marker. A verse marker gets time only
  when it holds lines that are sung but not written.
- **Regressions:** his finals, ticks, ear verdicts and hand-set cuts are the regression set. Fixes
  must be general, not word-by-word. Nothing he approved may get worse.
- **Data:** the checker and reader always carry the best version. Reports name the live reader
  build, not commit hashes.
- **Runs:** full runs and all-Ang tests run on the Mac (Collab Run), doing timing and number
  comparison only. Small trials run in the cloud. Model output stays on Drive and the Mac.

## Files

| File | What it does |
|---|---|
| `run.sh OUT ANG...` | sound match → ownership → (rebal, off) → ਹ/ਸ starts, over chosen Angs |
| `round4.sh` | a whole round on the Mac: Asa di Vaar's model pass and timing, Jaap Sahib's end, missing features, every Ang, `compare_runs` report |
| `score.py`, `hscore.py`, `hlate.py`, `hvow.py`, `hcol.py`, `gaps.py` | cloud checks against approved cuts (all cuts; ਹ starts; later ਹ cut points; vowel groups; markers; words that end before clear singing) |
| `data.py` | Karam's approved cuts from every page |
| `pages/` | review page builders; `pages/kit/` adds the hold-to-move cutter and the shared fades |

## Settings (environment)

| Variable | What it sets |
|---|---|
| `GTS_BASE` | the run to build on |
| `GTS_LP` | model output |
| `GTS_FEAT` | sound features |
| `GTS_AUDIO` | recordings |
| `GTS_MFCC` | MFCC cache |
| `HFRAC` (0.4), `HFRAC_AA` (0.3), `HPER` (0.70) | ਹ cut points and the pitch-clarity threshold |
| `HSTEP`, `SSTEP`, `BSTEP` | turn the ਹ, ਸ and breath steps on or off (all on) |
| `JOBS` | parallel workers |
