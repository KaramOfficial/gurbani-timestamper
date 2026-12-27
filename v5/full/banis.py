"""Nitnem Banis through v5, both stages. Each Bani runs whole (its joined mp3 from the Checker site).
usage: banis.py gpu|timing WORK [slug ...]
  gpu:    download mp3 + V4 json, save WORK/lp/<slug>.lp.npz (needs GTS_MODEL)
  timing: WORK/banis/<slug>.v5.json, the Checker's sectioned layout with v5 word times
"""
import sys, os, json, time, urllib.request, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import numpy as np
PAGES = 'https://karamofficial.github.io/gurbani-checker/data'
RAW = 'https://raw.githubusercontent.com/KaramOfficial/gurbani-checker/main/data'
BANIS = [('japji-sahib', 'japji_sahib', 'sggs'), ('jaap-sahib', 'jaap_sahib', 'dasam'),
         ('tav-prasad-savaiye', 'tav_prasad_savaiye', 'dasam'), ('chaupai-sahib', 'chaupai_sahib', 'dasam'),
         ('anand-sahib', 'anand_sahib', 'sggs'), ('rehraas-sahib', 'rehraas_sahib', 'sggs'),
         ('kirtan-sohila', 'kirtan_sohila', 'sggs'), ('sukhmani-sahib', 'sukhmani_sahib', 'sggs'),
         ('asa-di-vaar', 'asa_di_vaar', 'sggs')]
# where the recording sings a Bani's first lines, when the source's (V4) line windows are wrong:
# {stem: [start of line 1, line 2, ...]} in seconds, the last entry where the next line starts.
# Empty since Dec 27: Kirtan Sohila's entry stood in for two saloks its text lacked; the text has them now.
LINE_STARTS = {}
# a Bani's last lines sung again (the Bani-end repeat: words on the first singing, the second
# singing folded into the closing verse marker, as SGGS's last line on Ang 1430):
# {stem: (number of last lines, [start of the first of them, ..., end of the last], (repeat start, end),
#         unwritten words after the repeat)}
# Jaap Sahib's closing couplet (॥੧੯੯॥) is sung twice, then the full Fateh, which is not in the text:
# the marker holds both (Karam, Dec 27: "we fixed by putting it in verse marker").
END_REPEATS = {'jaap_sahib': (2, [2446.2, 2450.8, 2455.6], (2455.8, 2470.3),
                              'ਵਾਹਿਗੁਰੂ ਜੀ ਕਾ ਖਾਲਸਾ ਵਾਹਿਗੁਰੂ ਜੀ ਕੀ ਫਤਹ')}


def fix_end_repeat(stem, lines):
    """Put a Bani's repeated last lines on their first singing (END_REPEATS)."""
    if stem not in END_REPEATS:
        return None
    n, starts = END_REPEATS[stem][:2]
    for i, L in enumerate(lines[-n:]):
        a, b = L['start'], L['end']
        na, nb = starts[i], starts[i + 1]
        f = lambda t: na + (t - a) * (nb - na) / (b - a) if b > a else na
        for w in L['words']:
            w['start'], w['end'] = f(w['start']), f(w['end'])
        L['start'], L['end'] = na, nb
    return n


def fix_windows(stem, lines):
    """Move the first lines' windows (and their word guesses, scaled) to LINE_STARTS."""
    ls = LINE_STARTS.get(stem)
    if not ls:
        return
    for i in range(len(ls)):
        L = lines[i]
        a, b = L['start'], L['end']
        na = ls[i]; nb = ls[i + 1] if i + 1 < len(ls) else max(b, na + 0.5)
        f = lambda t: na + (t - a) * (nb - na) / (b - a) if b > a else na
        for w in L['words']:
            w['start'], w['end'] = f(w['start']), f(w['end'])
        L['start'], L['end'] = na, nb


def paths(work, stem):
    d = f'{work}/banis'; os.makedirs(d, exist_ok=True)
    return f'{d}/{stem}.mp3', f'{d}/{stem}.json'


def fetch(work, folder, stem):
    mp3, js = paths(work, stem)
    for f, p in ((f'{folder}/{stem}.mp3', mp3), (f'{folder}/{stem}.json', js)):
        if not os.path.exists(p):
            for base in (PAGES, RAW):  # the Pages site, or the same file from the repo itself
                try:
                    urllib.request.urlretrieve(f'{base}/{f}', p + '.part'); os.replace(p + '.part', p); break
                except Exception as e:
                    print('fetch retry', f, e, flush=True)
            else:
                raise RuntimeError(f'cannot fetch {f}')
    return mp3, js


def flat_refs(bani):
    """(container list, index) for every line, in document order (as bani_prep.flatten)."""
    out = []
    for key, val in bani.items():
        if not isinstance(val, list) or not val or not isinstance(val[0], dict):
            continue
        if 'text' in val[0] and 'words' in val[0]:
            out += [(val, i) for i in range(len(val))]
        elif 'lines' in val[0]:
            for sec in val:
                L = sec.get('lines', []); out += [(L, i) for i in range(len(L))]
    return out


def main():
    mode, work = sys.argv[1], sys.argv[2]
    want = sys.argv[3:] or [b[0] for b in BANIS]
    jobs = [b for b in BANIS if b[0] in want]
    if mode == 'gpu':
        import detect_ic
        from gpu_pass import ang_logp
        from refine import load_audio
        sess = detect_ic.make_session(os.environ['GTS_MODEL'])
        for folder, stem, _ in jobs:
            out = f'{work}/lp/{stem}.lp.npz'
            if os.path.exists(out): print(stem, 'saved already'); continue
            mp3, _ = fetch(work, folder, stem); t = time.time()
            q = ang_logp(sess, load_audio(mp3))
            np.savez_compressed(out + '.tmp.npz', q=q); os.replace(out + '.tmp.npz', out)
            print(f'{stem} | {time.time()-t:.0f} s | {q.shape[1]*0.04/60:.1f} min audio', flush=True)
    else:
        import timing as T, v5align as V
        from rules import get_rules
        S = T.Saved(f'{work}/lp'); V._posteriors = T.make_posteriors(S)
        for folder, stem, granth in jobs:
            OUTD = os.environ.get('BANIS_OUT', f'{work}/banis'); os.makedirs(OUTD, exist_ok=True); out = f'{OUTD}/{stem}.v5.json'
            if os.path.exists(out) and not os.environ.get('FORCE'): print(stem, 'timed already'); continue
            if not os.path.exists(f'{work}/lp/{stem}.lp.npz'):
                print(f'{stem}: no model output in {work}/lp, skipped (make it once: banis.py gpu {work} {folder})', flush=True); continue
            mp3, js = fetch(work, folder, stem); t = time.time()
            bani = json.load(open(js)); refs = flat_refs(bani)
            lines = [copy.deepcopy(L[i]) for L, i in refs]
            fix_windows(stem, lines)
            n_rep = fix_end_repeat(stem, lines)
            full = V.load_audio(mp3); rules = get_rules(os.environ.get('GTS_GRANTH') or granth)
            from rules.reading import annotate
            annotate({'lines': lines}, rules.__name__.rsplit('.', 1)[-1], stem=stem)  # the reading layer, with this Bani's overrides
            # long Banis run in pieces of ~20 min, cut at line starts (one 4-hour run does not fit in memory)
            pieces, cur = [], []
            for ln in lines:
                if cur and ln['start'] - cur[0]['start'] > 1200 and ln['words']:
                    pieces.append(cur); cur = []
                cur.append(ln)
            pieces.append(cur)
            o = {'lines': []}; rep = {'lines': [], 'pieces': []}
            for pc in pieces:
                st = [x['start'] for x in pc if x['words']]
                off = max(0.0, (min(st) if st else pc[0]['start']) - 5.0); off = round(off / 0.04) * 0.04
                end = min(len(full) / 16000, max(x['end'] for x in pc) + 10.0)
                wav = full[int(off * 16000):int(end * 16000)]; T.wav_ang[id(wav)] = (stem, off)
                sh = lambda x: dict(x, start=x['start'] - off, end=x['end'] - off)
                d = {'lines': [dict(sh(x), words=[sh(w) for w in x['words']]) for x in pc], 'duration': end - off}
                refr = V.find_refrains(d, [])
                d2, reps = V.plan_repeats(d, rules); refr.update(reps)
                if n_rep and pc is pieces[-1]:
                    from markers import is_marker
                    r0, r1 = END_REPEATS[stem][2]
                    ws = [x for L in pc[-n_rep:] for x in L['words'] if not is_marker(x['word'])]
                    refr[len(pc) - 1] = {'words': [s_ for s_ in V.sung_forms(ws, rules) if s_] + END_REPEATS[stem][3].split(),
                                         'span': (round(r0 - off, 2), round(r1 - off, 2))}
                po, pr = T.align_safe(d2, wav, S, rules, F=V.Features(wav), refrains=refr)
                for x in po['lines']:
                    x['start'] = x.get('start', 0) + off; x['end'] = x.get('end', 0) + off
                    for w in x['words']:
                        w['start'] += off; w['end'] += off
                o['lines'] += po['lines']; rep['lines'] += pr.get('lines', []); rep['pieces'].append([off, end])
                print(f'  {stem}: piece at {off:.0f} s, {len(pc)} lines', flush=True)
            res = copy.deepcopy(bani)
            for (L, i), nl in zip(flat_refs(res), o['lines']):
                L[i]['words'] = nl['words']; L[i]['start'] = nl.get('start', L[i]['start']); L[i]['end'] = nl.get('end', L[i]['end'])
            res['method'] = 'v5 (timestamper v5, letter probabilities + sound measures)'
            json.dump(res, open(out, 'w'), ensure_ascii=False)
            json.dump(rep, open(f'{OUTD}/{stem}.v5.rep.json', 'w'), ensure_ascii=False)
            print(f'{stem} | {time.time()-t:.0f} s | {len(o["lines"])} lines', flush=True)


if __name__ == '__main__':
    main()
