"""Stored cut decisions, applied as the last step of every run, so a rerun never undoes them.
Two kinds, both kept in the line by word (word text checked, so a changed text drops the decision):
  owner   his finals (whole lines) and his approved cuts (v5/testset/*.json, v5/audit ticks): never move
  claude  my reading of a doubtful cut's strip (v5/decide/decisions.json): time and reason
An owner cut wins over mine. A moved start also moves the end of the word before when the two
touched (one cut), and never lets the word before end after it.
Before the stored cuts: firstsyl.py (a short first syllable left with the word before goes back to its word).
usage: apply.py IN_DIR OUT_DIR [ANG...]   (files ang<N>.v6fast.json)"""
import sys, os, json, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '../..'))
sys.path[:0] = [HERE, f'{R}/v5/sounds', f'{R}/lib', R]
from rules.reading import annotate, silent
DEC = os.path.join(HERE, 'decisions.json')


def owner_cuts():
    """(ang, line) -> {(k, 's'|'e'): (word, t, 'owner')} from the owner's marks. A line can carry several of
    his marks (a final, then versions he ticked later, then a review page's final); a cut is pinned only
    where all of them agree within 50 ms, so no mark of his is ever moved away from."""
    import data
    from markers import is_marker
    TS = os.path.join(R, 'v5', 'testset')
    marks = collections.defaultdict(list)          # (a, l) -> [(words, cuts or None, source)]
    for e in json.load(open(f'{TS}/testset.json'))['original']:
        marks[(e['ang'], e['line'])].append(([tuple(w) for w in e['final']], None, 'final'))
    for key, t in json.load(open(f'{TS}/ticks.json')).items():
        ws = [tuple(w) for w in t['words'] if not is_marker(w[0])]
        marks[(t['ang'], t['line'])].append((ws, {tuple(c) for c in t['cuts']} if 'cuts' in t else None, key))
    for k, v in data.lines().items():
        marks[k].append((v['words'], v['cuts'], 'hand'))
    # where his marks disagree, the one he picked on a review page (choices.json: "ang:line" -> source)
    CH = os.path.join(TS, 'choices.json')
    for key, src in (json.load(open(CH)) if os.path.exists(CH) else {}).items():
        a, l = map(int, key.split(':'))
        marks[(a, l)] = [m for m in marks[(a, l)] if m[2] in (src, 'hand')]
    out = collections.defaultdict(dict)
    for key, ms in marks.items():
        times = collections.defaultdict(list)
        for ws, cuts, _ in ms:
            for k, (w, s, e) in enumerate(ws):
                for edge, t in (('s', s), ('e', e)):
                    if cuts is None or (k, edge) in cuts:
                        times[(k, edge)].append((w, t))
        for ke, wt in times.items():
            ts = [t for w, t in wt]
            if len({w for w, t in wt}) == 1 and max(ts) - min(ts) <= 0.05:
                out[key][ke] = (wt[-1][0], wt[-1][1], 'owner')
    return out


def claude_cuts():
    out = collections.defaultdict(dict)
    for d in json.load(open(DEC))['decisions'] if os.path.exists(DEC) else []:
        if d.get('t') is not None:
            out[(d['ang'], d['line'])][(d['k'], d['edge'])] = (d['word'], d['t'], 'claude')
    return out


def first_syllables(a, D, cuts, log):
    """firstsyl.py: a short first syllable left with the word before goes back to its word. Needs the Ang's
    sound features; a word or edge that one of the stored cuts sets is left for that cut."""
    sys.path.insert(0, f'{R}/v5/audit'); from common import cfg, AUDIO
    if not os.path.exists(f'{cfg.FEAT}/ang{a}.feat.npz'):
        log.append(dict(a=a, by='firstsyl', skipped='no sound features')); return
    import firstsyl
    pin = set()
    for li, L in enumerate(D['lines']):
        W = [w for w in L['words'] if not silent(w) and w.get('start') is not None]
        for (k, edge) in (cuts.get((a, li + 1)) or {}):
            if k < len(W): pin.add((id(W[k]), edge))
    fl = []; F = cfg.feat(a)
    firstsyl.apply(D['lines'], F, lambda w, e: (id(w), e) in pin, fl, heard=firstsyl.classifier(f'{AUDIO}/ang{a}.mp3', F))
    log += [dict(a=a, by='firstsyl', **x) for x in fl]


def apply_ang(a, D, cuts, log):
    annotate(D, 'sggs', stem=f'ang{a}')
    if any(x.get('foot') for L in D['lines'] for x in L['words']):
        from foot import apply_feet
        sys.path.insert(0, f'{R}/v5/audit'); from common import cfg
        apply_feet(D, cfg.feat(a), log, a)
    first_syllables(a, D, cuts, log)
    for li, L in enumerate(D['lines']):
        c = cuts.get((a, li + 1)) or {}
        if not c and not any(x.get('foot') for x in L['words']):
            continue
        W = [w for w in L['words'] if not silent(w) and w.get('start') is not None]
        for (k, edge), (word, t, by) in sorted(c.items()):
            if k >= len(W) or W[k]['word'].rstrip(';,.') != word.rstrip(';,.'):  # vishraam marks aside
                log.append(dict(a=a, l=li + 1, k=k, edge=edge, by=by, skipped='text differs')); continue
            x = W[k]; key = 'start' if edge == 's' else 'end'
            old = x[key]
            if abs(old - t) < 0.005:
                continue
            x[key] = round(t, 2)
            if edge == 's' and k > 0:
                p = W[k - 1]
                if abs(p['end'] - old) < 0.005 or p['end'] > x['start']:
                    if (k - 1, 'e') not in c:
                        p['end'] = x['start']
            if edge == 'e' and k + 1 < len(W):
                nx = W[k + 1]
                if (abs(nx['start'] - old) < 0.005 or nx['start'] < x['end']) and (k + 1, 's') not in c:
                    nx['start'] = x['end']
            log.append(dict(a=a, l=li + 1, k=k, edge=edge, by=by, word=word, old=old, new=x[key]))
        # markers and unread tokens sit at the end of the spoken word before them
        last = None
        for x in L['words']:
            if silent(x) and not x.get('sung') and last is not None:
                x['start'] = x['end'] = last
            elif not silent(x) and x.get('start') is not None:
                last = x['end']
        st = [x['start'] for x in L['words'] if x.get('start') is not None]
        if st:
            L['start'], L['end'] = min(st), max(x['end'] for x in L['words'] if x.get('end') is not None)


def main():
    IN, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
    angs = [int(x) for x in sys.argv[3:]] or sorted(int(os.path.basename(f)[3:].split('.')[0]) for f in glob.glob(f'{IN}/ang*.v6fast.json'))
    cuts = claude_cuts()
    for k, v in owner_cuts().items():
        cuts[k] = {**cuts.get(k, {}), **v}  # the owner's cut wins
    log = []
    for a in angs:
        D = json.load(open(f'{IN}/ang{a}.v6fast.json'))
        apply_ang(a, D, cuts, log)
        json.dump(D, open(f'{OUT}/ang{a}.v6fast.json', 'w'), ensure_ascii=False)
    json.dump(log, open(f'{OUT}/decisions.log.json', 'w'), ensure_ascii=False, indent=0)
    c = collections.Counter((x['by'], 'skipped' if 'skipped' in x else 'moved') for x in log)
    print('decisions applied:', dict(c))


if __name__ == '__main__':
    main()
