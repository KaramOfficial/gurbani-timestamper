# Sound-by-sound word cuts (prototype, 22 Dec)

Each word is written as the sounds it is sung with (phon.py: vowels from the vowel signs, ਿ and ੁ always sung,
mukta a after a bare letter expected but skippable, ੴ and digits through the sung forms). The whole line's
sound sequence is matched to the audio in one ordered pass (hmm.py: one Gaussian per sound on MFCCs, Viterbi,
optional pause between words). A word starts at its first sound and ends at its last.

- train.py N: trains the sound signatures from line text alone (live t65 line windows of N Angs, no hand cuts), 6 passes.
- runall.py ANG...: cuts every line of an Ang, lines in order, each window starting where the last line's cut ended.
- evalo.py: scores against Karam's approved cuts (a third held back by line hash) and against live, Round 2, Round 3b.
- own.py: keeps live's cuts; a stretch of voice moves to another word only when the sound match gives it there, the model's own letters agree, and it spans at most 3 syllable crests. rebal.py: the ਹ opening step.
- run.sh OUT ANG...: the three steps over chosen Angs; round4.sh: a whole round on the Mac (Banis, all Angs, check). Paths from the environment (cfg.py).
