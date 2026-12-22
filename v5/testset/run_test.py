"""Run the v5 aligner on test lines only. usage: run_test.py SUFFIX ang:l1,l2 [ang:l...]
Env WJ: JSON weight overrides. Default {"fast": 1}, the pass that makes the live data; an
override must keep "fast": 1, or the lines are timed by the old v5 search (306/340, not 316)."""
import sys, json, time, os, pickle, hashlib
REPO = '/home/claude/gurbani-timestamper'
sys.path.insert(0, REPO + '/lib'); sys.path.insert(0, REPO)
import numpy as np
import v5align as V, detect_ic
from rules import get_rules
WK = '/home/claude/work'
V4D = '/home/claude/karamofficial/gurbani-checker/data/backup/v4-files'
_orig = V._posteriors
CUR = {'ang': None}
def cached(sess, wav, t0, t1):
    p = f"{WK}/cache/ang{CUR['ang']}_{t0:.2f}_{t1:.2f}.pkl"
    if os.path.exists(p):
        return pickle.load(open(p, 'rb'))
    r = _orig(sess, wav, t0, t1)
    pickle.dump(r, open(p, 'wb'))
    return r
V._posteriors = cached
suffix = sys.argv[1]
wj = json.loads(os.environ.get('WJ', '{"fast": 1}'))
sess = None
for spec in sys.argv[2:]:
    a, ls = spec.split(':'); a = int(a); lines = [int(x) for x in ls.split(',')]
    CUR['ang'] = a
    if sess is None:
        sess = detect_ic.make_session(WK + '/model/indicconformer-pa-ctc-fp32.onnx')
    d = json.load(open(f'{V4D}/ang{a}.v4.json'))
    wav = V.load_audio(f'{WK}/audio/ang{a}.mp3')
    fp = f'{WK}/cache/ang{a}.feat.pkl'
    if os.path.exists(fp):
        F = pickle.load(open(fp, 'rb'))
    else:
        F = V.Features(wav); pickle.dump(F, open(fp, 'wb'))
    pins = V.load_pins(f'{REPO}/overrides/ang{a}.json', d)
    prev = [json.load(open(f'{V4D}/ang{b}.v4.json')) for b in range(a - 1, max(0, a - 15), -1)]
    refr = V.find_refrains(d, prev)
    d, reps = V.plan_repeats(d, get_rules('sggs'))
    refr.update(reps)
    if reps: print('repeats', {k + 1: v['span'] for k, v in reps.items()}, flush=True)
    if V.W.get('fix') and wj.get('fix', 1):
        mv = V.fix_line_cuts(d, sess, get_rules('sggs'), F, w=wj, only={x for l in lines for x in (l - 3, l - 2, l - 1)}, skip=set(refr))
        if mv: print('line cuts moved', {k + 1: v for k, v in mv.items()}, flush=True)
    t = time.time(); out = None; rep = {'lines': [None] * len(d['lines'])}
    for l in lines:
        sub = dict(d); sub['lines'] = [L if i + 1 in ((l - 1, l, l + 1) if os.environ.get('PREV', '1') == '1' else (l, l + 1)) else dict(L, words=[]) for i, L in enumerate(d['lines'])]
        o, r = V.align_job(sub, wav, sess, get_rules('sggs'), w=wj, pins=pins, F=F, refrains=refr)
        rep['lines'][l - 1] = r['lines'][l - 1]; rep['weights'] = r['weights']
    mis = V.misplaced_first_line(d, get_rules('sggs'))
    if mis is not None and (mis + 1) in lines and os.path.exists(f'{WK}/audio/ang{a - 1}.mp3'):
        pd = json.load(open(f'{V4D}/ang{a - 1}.v4.json'))
        pw = V.load_audio(f'{WK}/audio/ang{a - 1}.mp3')
        pfp = f'{WK}/cache/ang{a - 1}.feat.pkl'
        if os.path.exists(pfp):
            PF = pickle.load(open(pfp, 'rb'))
        else:
            PF = V.Features(pw); pickle.dump(PF, open(pfp, 'wb'))
        CUR['ang'] = a - 1
        r = V.align_in_previous(d, mis, pd, pw, sess, get_rules('sggs'), w=wj, F=PF)
        CUR['ang'] = a
        if r is not None:
            r['audio'] = f'ang{a - 1}'
            rep['lines'][mis] = r
            print('line', mis + 1, 'found in', r['audio'], flush=True)
    os.makedirs(f'{WK}/out/{suffix}', exist_ok=True)
    json.dump({'lines': lines, 'rep': rep}, open(f'{WK}/out/{suffix}/ang{a}.json', 'w'), ensure_ascii=False)
    print(a, round(time.time() - t, 1), flush=True)
