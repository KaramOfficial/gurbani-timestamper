# Sound-by-sound word cuts (prototype, 22 Dec)

Each word is written as the sounds it is sung with (phon.py: vowels from the vowel signs, ਿ and ੁ always sung,
mukta a after a bare letter expected but skippable, ੴ and digits through the sung forms). The whole line's
sound sequence is matched to the audio in one ordered pass (hmm.py: one Gaussian per sound on MFCCs, Viterbi,
optional pause between words). A word starts at its first sound and ends at its last.

- train.py N: trains the sound signatures from line text alone (live t65 line windows of N Angs, no hand cuts), 6 passes.
- runall.py ANG...: cuts every line of an Ang, lines in order, each window starting where the last line's cut ended.
- evalo.py: scores against Karam's approved cuts (a third held back by line hash) and against live, Round 2, Round 3b.
- Features: MFCC from one read of the recording, cached per Ang (feat/). The model output (lp) is not used.
Paths are still the cloud work folders; wire into v5/full before a Mac run.
