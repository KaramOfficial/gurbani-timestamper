"""Build the Old (V4) / New (v5) test-set checker page. usage: build_page.py SUFFIX OUTDIR"""
import json, sys, os, subprocess, re
import numpy as np, librosa
sys.path.insert(0, '/home/claude/gurbani-timestamper/lib')
from markers import is_marker
sys.path.insert(0, '/home/claude/work/scripts')
from trim import level, trim_word
TDB = float(os.environ.get('TDB', '20')); TMR = float(os.environ.get('TMR', '0.05'))
WK = '/home/claude/work'; TS = '/home/claude/testset'
V4D = '/home/claude/karamofficial/gurbani-checker/data/backup/v4-files'
SUF, OUT = sys.argv[1], sys.argv[2]
LOWC = float(os.environ.get('LOWC', '2.0'))
os.makedirs(OUT + '/clips', exist_ok=True)
sets = [('original', 'Your original test lines', 'Original'), ('hard22', 'Stage 8 hard lines', 'Hard'), ('harder23', 'Harder lines', 'Harder'), ('new50', 'New hard lines', 'New')]
if os.environ.get('SETS'): sets = [x for x in sets if x[0] in os.environ['SETS'].split(',')]
ONLY = {tuple(x) for x in json.load(open(os.environ['ONLY']))} if os.environ.get('ONLY') else None
EX, stats = [], dict(orig_b=0, orig_v5=0, orig_v4=0, words=0, low=0, bounds=0, breath_v5=0, breath_v4=0, skipped=[])
audio = {}
def env_of(y, sr):
    hop = int(sr * 0.01)
    r = librosa.feature.rms(y=y, frame_length=hop * 3, hop_length=hop, center=True)[0]
    db = 20 * np.log10(np.maximum(r, 1e-6))
    return db
for fn, label, short in sets:
    for e in json.load(open(f'{TS}/{fn}.json')):
        a, ln = e['ang'], e['line']
        if ONLY is not None and (fn != 'new50' or os.environ.get('ONLYALL')) and (a, ln) not in ONLY:
            continue
        if not isinstance(a, int):
            stats['skipped'].append(f'{a} line {ln}'); continue
        p = f'{WK}/out/{SUF}/ang{a}.json'
        if not os.path.exists(p):
            stats['skipped'].append(f'Ang {a} line {ln} (not run)'); continue
        R = json.load(open(p))
        rl = next((r for r in R['rep']['lines'] if r and r['line'] == ln), None)
        if rl is None:
            stats['skipped'].append(f'Ang {a} line {ln} (no result)'); continue
        v4L = json.load(open(f'{V4D}/ang{a}.v4.json'))['lines'][ln - 1]['words']
        ws = rl['words']
        stem = rl.get('audio', f'ang{a}')
        lvA = level(f'{WK}/audio/{stem}.mp3')
        for w in ws:
            w['dp_end'] = w['end']
            if TDB > 0:
                w['end'] = trim_word(lvA, w['start'], w['end'], TDB, TMR, lead=False)[1]
        fin = None
        if fn == 'original':
            fw = [w for w in e['new'] if not is_marker(w[0])]
            if len(fw) == len(ws):
                fin = fw
        own = stem == f'ang{a}'
        lo = min([w['start'] for w in ws] + ([w['v4'][0] for w in ws] if own else [])) - 0.6
        hi = max([w['end'] for w in ws] + ([w['v4'][1] for w in ws] if own else [])) + 0.8
        lo = max(0, lo)
        if stem not in audio:
            audio[stem] = librosa.load(f'{WK}/audio/{stem}.mp3', sr=16000, mono=True)[0]
        y = audio[stem]; sr = 16000
        seg = y[int(lo * sr):int(hi * sr)]
        hi = lo + len(seg) / sr
        i = len(EX)
        clip = f'clips/{i}.mp3'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{lo:.3f}', '-t', f'{hi - lo:.3f}', '-i', f'{WK}/audio/{stem}.mp3',
                        '-ac', '1', '-b:a', '64k', f'{OUT}/{clip}'], check=True)
        db = env_of(seg, sr)
        top = np.percentile(db, 98)
        envn = np.clip((db - (top - 50)) / 50 * 99, 0, 99).round().astype(int)
        quiet = db < top - 32  # near-silent (independent of the aligner's own features)
        def qfrac(s, t):
            i0, i1 = int((s - lo) / 0.01), int((t - lo) / 0.01)
            q = quiet[max(0, i0):max(i0 + 1, i1)]
            return float(q.mean()) if len(q) else 0.0
        ref, v4, finr = [], [], []
        nlow = 0
        for k, w in enumerate(ws):
            sung = w['sung'] if w['sung'] != re.sub(r'[.;,]', '', w['word']) else ''
            flags, why = [], []
            trimmed = w['end'] < w['dp_end']
            ls_, le_ = w['margin_start'] < LOWC, (w['margin_end'] < LOWC and not trimmed)
            if ls_: flags.append('start: low confidence')
            if le_: flags.append('end: low confidence')
            nlow += ls_ + le_
            qf = qfrac(w['start'], w['end']); qv = qfrac(*w['v4']) if own else 0
            if qf > 0.5: flags.append('mostly near-silent'); stats['breath_v5'] += 1
            if qv > 0.5: stats['breath_v4'] += 1
            why.append(f"V4 {w['v4'][0]:.2f}–{w['v4'][1]:.2f}")
            if trimmed: why.append(f"end moved in from {w['dp_end']:.2f} to where the word's sound drops off")
            if ls_ or le_:
                cs = [c[0] for c in (w['cand_start'] if ls_ else w['cand_end'])[1:3]]
                why.append(('other ' + ('start' if ls_ else 'end') + ' candidates ' + ', '.join(f'{c:.2f}' for c in cs)) if cs else 'close call')
            if fin:
                f = fin[k]; ds, de = w['start'] - f[1], w['end'] - f[2]
                okb = int(abs(ds) <= 0.05) + int(abs(de) <= 0.05)
                okv4 = (abs(w['v4'][0] - f[1]) <= 0.05) + (abs(w['v4'][1] - f[2]) <= 0.05)
                stats['orig_b'] += 2; stats['orig_v5'] += okb; stats['orig_v4'] += okv4
                why.append(f"your final {f[1]:.2f}–{f[2]:.2f} (start {ds:+.2f}, end {de:+.2f})")
                if okb < 2: flags.append('off your final by over 50 ms')
                finr.append([w['word'], f[1], f[2], 0, [], sung, 0])
            # playback cap: the slice may run on past the word's end only
            # through quiet, never into the next sound (the next line's
            # first word is not in this line to stop it)
            i0, i1 = int(round(w['start'] / 0.01)), int(round(w['end'] / 0.01))
            top = float(np.percentile(lvA[i0:max(i0 + 1, i1)], 80))
            cap = w['end'] + 0.22
            for j in range(i1, int(round(cap / 0.01))):
                if j < len(lvA) and lvA[j] >= top - 25 and j > i1 + 1:
                    cap = max(w['end'], j * 0.01 - 0.03); break
            cap = round(cap, 2)
            if w.get('refrain'):
                ref.append([w['word'], w['start'], w['end'], 0, flags, 'refrain, in the verse marker', 1, 'sung after the pauri, not written here; timed and given to the verse marker', cap])
                continue
            ref.append([w['word'], w['start'], w['end'], 0, flags, sung, 0, '; '.join(why), cap])
            v4.append([w['word'], w['v4'][0], w['v4'][1], 0, [], sung, 0])
        stats['words'] += len(ws); stats['low'] += nlow; stats['bounds'] += 2 * len(ws)
        v = {'ref': ref, 'v4': v4} if own else {'ref': ref}
        if finr: v['fin'] = finr
        txt = ' '.join(x['word'] for x in v4L if not is_marker(x['word']))
        title = e.get('title') or txt[:30]
        hard = f"{label}" + (f": {e['hard']}" if e.get('hard') else '')
        if not own:
            hard = f'{label}: sung at the end of the {stem.replace("ang", "Ang ")} recording, and v5 found it there; V4 had squeezed it into the first 2 s of its own Ang, so Old (V4) is left out here'
        EX.append(dict(title=title, hard=hard, set=short, ang=a, line=ln, text=txt, clip=clip, t0=round(lo, 3), t1=round(hi, 3),
                       env=envn.tolist(), v=v, nlow=nlow))
LI = {(x[0], x[1]): x for x in json.load(open(os.environ['LISTEN']))} if os.environ.get('LISTEN') else {}
for x in EX:
    li_ = LI.get((x['ang'], x['line']))
    if li_:
        x['listen'] = li_[3]
        for wd in x['v']['ref']:
            if wd[0] in li_[2]:
                wd[4] = ['listen'] + wd[4]
FL = json.load(open(os.environ['FLAGGED'])) if os.environ.get('FLAGGED') else []
first = []
for a_, l_, said, now in FL:
    for x in EX:
        if x['ang'] == a_ and x['line'] == l_:
            x['hard'] = f'You flagged: {said}. Now: {now}'; x['set'] = 'Flagged'; first.append(x)
EX = first + [x for x in EX if x not in first]
json.dump(EX, open(OUT + '/data.json', 'w'), ensure_ascii=False)
json.dump(stats, open(OUT + '/stats.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(stats, ensure_ascii=False))
