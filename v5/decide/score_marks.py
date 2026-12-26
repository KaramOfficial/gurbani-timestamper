"""Score datasets on the owner's approved cuts, split into tuning (2/3) and held-back (1/3) lines by a
fixed hash, with the 26 Dec audit page's lines kept apart (they came from the model's own guesses).
A cut counts within 50 ms of the mark, or off by more than 0.2 s.
usage: score_marks.py DIR [DIR ...]   (files ang<N>.v6fast.json)"""
import sys, os, json, collections
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '../..'))
sys.path[:0] = [f'{R}/v5/sounds', f'{R}/lib', R]
import data
from rules.reading import annotate, silent
AUDIT = {(t['ang'], t['line']) for t in json.load(open(f'{R}/v5/testset/ticks.json')).values() if str(t.get('ver', '')).startswith('audit')}


def score(d):
    res = collections.defaultdict(lambda: [0, 0, 0])
    cache = {}
    for (a, l), v in data.lines().items():
        p = f'{d}/ang{a}.v6fast.json'
        if not os.path.exists(p):
            continue
        if a not in cache:
            D = json.load(open(p)); annotate(D, 'sggs', stem=f'ang{a}'); cache = {a: D}
        D = cache[a]
        W = [w for w in D['lines'][l - 1]['words'] if not silent(w) and w.get('start') is not None]
        if [w['word'] for w in W] != [w for w, s, e in v['words']]:
            continue
        grp = 'audit' if (a, l) in AUDIT else ('held' if data.held((a, l)) else 'tune')
        for k, (w, s, e) in enumerate(v['words']):
            for edge, t in (('s', s), ('e', e)):
                if v['cuts'] is not None and (k, edge) not in v['cuts']:
                    continue
                x = W[k]['start' if edge == 's' else 'end']
                r = res[grp]; r[0] += 1; r[1] += abs(x - t) <= .05; r[2] += abs(x - t) > .2
    return res


if __name__ == '__main__':
    for d in sys.argv[1:]:
        r = score(d)
        print(os.path.basename(d.rstrip('/')), ' | '.join(f'{g}: {r[g][1]}/{r[g][0]} within 50 ms, {r[g][2]} off >0.2 s' for g in ('tune', 'held', 'audit')))
