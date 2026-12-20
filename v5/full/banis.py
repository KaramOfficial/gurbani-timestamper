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
BANIS = [('japji-sahib', 'japji_sahib', 'sggs'), ('jaap-sahib', 'jaap_sahib', 'dasam'),
         ('tav-prasad-savaiye', 'tav_prasad_savaiye', 'dasam'), ('chaupai-sahib', 'chaupai_sahib', 'dasam'),
         ('anand-sahib', 'anand_sahib', 'sggs'), ('rehraas-sahib', 'rehraas_sahib', 'sggs'),
         ('kirtan-sohila', 'kirtan_sohila', 'sggs'), ('sukhmani-sahib', 'sukhmani_sahib', 'sggs')]


def paths(work, stem):
    d = f'{work}/banis'; os.makedirs(d, exist_ok=True)
    return f'{d}/{stem}.mp3', f'{d}/{stem}.json'


def fetch(work, folder, stem):
    mp3, js = paths(work, stem)
    for u, p in ((f'{PAGES}/{folder}/{stem}.mp3', mp3), (f'{PAGES}/{folder}/{stem}.json', js)):
        if not os.path.exists(p):
            urllib.request.urlretrieve(u, p + '.part'); os.replace(p + '.part', p)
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
            out = f'{work}/banis/{stem}.v5.json'
            if os.path.exists(out) and not os.environ.get('FORCE'): print(stem, 'timed already'); continue
            mp3, js = fetch(work, folder, stem); t = time.time()
            bani = json.load(open(js)); refs = flat_refs(bani)
            d = {'lines': [copy.deepcopy(L[i]) for L, i in refs], 'duration': bani.get('duration')}
            wav = V.load_audio(mp3); T.wav_ang[id(wav)] = stem
            rules = get_rules(granth)
            refr = V.find_refrains(d, [])
            d2, reps = V.plan_repeats(d, rules); refr.update(reps)
            o, rep = V.align_job(d2, wav, S, rules, F=V.Features(wav), refrains=refr)
            res = copy.deepcopy(bani)
            for (L, i), nl in zip(flat_refs(res), o['lines']):
                L[i]['words'] = nl['words']; L[i]['start'] = nl.get('start', L[i]['start']); L[i]['end'] = nl.get('end', L[i]['end'])
            res['method'] = 'v5 (timestamper v5, letter probabilities + sound measures)'
            json.dump(res, open(out, 'w'), ensure_ascii=False)
            json.dump(rep, open(f'{work}/banis/{stem}.v5.rep.json', 'w'), ensure_ascii=False)
            print(f'{stem} | {time.time()-t:.0f} s | {len(o["lines"])} lines', flush=True)


if __name__ == '__main__':
    main()
