"""Turn line-by-line test outputs (run_test.py, out/<run>/ang<N>.json) into a whole-run folder that
compare_runs.py can score: every file from LIVE, with the tested lines' words replaced (word ends
trimmed as the data trims them).
usage: overlay.py LIVE_DIR TEST_OUT_DIR NEW_DIR AUDIO_DIR"""
import json, os, sys, glob, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
import numpy as np
import v5align as V
LIVE, TEST, NEW, AU = sys.argv[1:5]
if os.path.exists(NEW):
    shutil.rmtree(NEW)
shutil.copytree(LIVE, NEW, symlinks=False)
for f in glob.glob(f'{TEST}/ang*.json'):
    a = int(os.path.basename(f)[3:-5])
    R = json.load(open(f))['rep']['lines']
    p = f'{NEW}/ang{a}.v5.json'
    d = json.load(open(p))
    lvl = V._trim_level(V.load_audio(f'{AU}/ang{a}.mp3'))
    for i, r in enumerate(R):
        if not r or r.get('audio'):
            continue
        from markers import is_marker
        ws = [w for w in r['words'] if not w.get('refrain') and not is_marker(w['word'])]
        L = [x for x in d['lines'][i]['words'] if not is_marker(x['word'])]
        if [w['word'] for w in L] != [w['word'] for w in ws]:
            continue
        for x, w in zip(L, ws):
            x['start'], x['end'] = w['start'], V._trim_end(lvl, w['start'], w['end'], db=20, minrun=0.05, pad=0.02)
    os.remove(p); json.dump(d, open(p, 'w'), ensure_ascii=False)
