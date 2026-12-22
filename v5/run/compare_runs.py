#!/usr/bin/env python3
"""Compare two full v6 fast runs (OLD, NEW dirs of ang<N>.v5.json) before replacing data.

1. Finalized lines (v5/testset/testset.json "original": Karam's final word timings, spoken words only;
   the run's verse markers are left out before scoring): per line, boundaries
   (word starts and ends) within 50 ms of the final, and mean |error|. A line is WORSE when it
   loses a within-50 ms boundary or its mean error grows by more than 10 ms.
2. The 114 test lines (specs_all.txt): every line whose words moved more than 20 ms, with
   warning signs that need no reference: a spoken word shorter than 80 ms or squeezed to under
   half its old length, or text that changed.
3. Karam's ticked versions (v5/testset/ticks.json, exported from the test page's "finals"): per
   line, boundaries within 50 ms of any version he ticked for it. WORSE when a line loses one.
4. Karam's ear verdicts (v5/testset/ear_checks.json): OK/BAD per checked boundary. WORSE on OK -> BAD.
5. Approved cuts: every word of every final and ticked line against his cut itself (not against
   the old run): WORSE on a start or end off by more than 0.2 s, or on two neighbouring words
   where one grew and the other shrank by more than 0.2 s (one took the other's sound).
6. Whole SGGS: Angs whose text or line count changed, verse markers (॥N॥) held 2 s or longer,
   and neighbouring words whose cut moved over 0.3 s against the old run (listed, for a listen).
7. Banis: per Bani, lines and words that moved, the biggest moves (for a listen); WORSE only on
   changed text or a missing Bani.
The last line reads RESULT: OK when nothing above is WORSE; anything else blocks a data update.
This is the one scoring script: it scores whole runs, the timings that go live.
usage: compare_runs.py OLD NEW
"""
import json, os, sys, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
from markers import is_marker

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'testset')  # testset.json, specs_all.txt
OLD, NEW = sys.argv[1], sys.argv[2]


def lines(d, a):
    return json.load(open(f'{d}/ang{a}.v5.json'))['lines']


def bounds(ws):
    return [x for w in ws for x in (w[1], w[2])]


def words(L):
    return [(w.get('word', ''), w['start'], w['end']) for w in L['words']]


def spoken(L):
    # the finals hold spoken words only, no verse markers (॥N॥): score those
    return [w for w in words(L) if not is_marker(w[0])]


def sung_words(d, a, ln, want):
    """The line's spoken words; where a final holds the refrain sung after the line (Ang 951
    line 8), the words with the refrain from the run's report (.rep.json), which times each
    refrain word that the data folds into the verse marker."""
    ws = spoken(lines(d, a)[ln - 1])
    rp = f'{d}/ang{a}.v5.rep.json'
    if len(ws) != want and os.path.exists(rp):
        r = json.load(open(rp))['lines'][ln - 1]
        if r and len(r['words']) == want:
            return [(w['word'], w['start'], w['end']) for w in r['words']]
    return ws


ts = json.load(open(f'{HERE}/testset.json'))
print('== Finalized lines (Karam\'s final timings), boundaries within 50 ms')
tot = [0, 0, 0]; worse = []
for e in ts['original']:
    a, ln, fin = e['ang'], e['line'], e['final']
    o, n = sung_words(OLD, a, ln, len(fin)), sung_words(NEW, a, ln, len(fin))
    fb = bounds(fin)
    def score(ws):
        b = bounds(ws)
        if len(b) != len(fb):
            return 0, 9.9
        err = [abs(x - y) for x, y in zip(b, fb)]
        return sum(x <= 0.05 for x in err), sum(err) / len(err)
    (ko, mo), (kn, mn) = score(o), score(n)
    tot[0] += len(fb); tot[1] += ko; tot[2] += kn
    tag = ''
    if kn < ko or mn > mo + 0.010:
        tag = '  <-- WORSE'; worse.append((a, ln))
    elif kn > ko or mn < mo - 0.010:
        tag = '  better'
    if tag or o != n:
        print(f'  Ang {a} line {ln}: old {ko}/{len(fb)} (mean {mo*1000:.0f} ms), new {kn}/{len(fb)} (mean {mn*1000:.0f} ms){tag}')
print(f'  all: old {tot[1]}/{tot[0]}, new {tot[2]}/{tot[0]}; worse lines: {worse or "none"}')

print('\n== 114 test lines: lines that moved more than 20 ms')
spec = [(int(a), int(l)) for tok in open(f'{HERE}/specs_all.txt').read().split() for a, ls in [tok.split(':')] for l in ls.split(',')]
moved = flags = 0
for a, ln in spec:
    o, n = words(lines(OLD, a)[ln - 1]), words(lines(NEW, a)[ln - 1])
    if [w[0] for w in o] != [w[0] for w in n]:
        print(f'  Ang {a} line {ln}: TEXT CHANGED'); flags += 1; continue
    d = max((max(abs(x[1] - y[1]), abs(x[2] - y[2])) for x, y in zip(o, n)), default=0)
    if d <= 0.02:
        continue
    moved += 1
    warn = []
    for (w, s0, e0), (_, s1, e1) in zip(o, n):
        if is_marker(w):
            continue
        if e1 - s1 < 0.08 and e0 - s0 >= 0.08:
            warn.append(f'{w} now {1000*(e1-s1):.0f} ms')
        elif (e1 - s1) < 0.5 * (e0 - s0):
            warn.append(f'{w} squeezed {e0-s0:.2f}->{e1-s1:.2f} s')
    if warn:
        flags += 1
    print(f'  Ang {a} line {ln}: max move {d:.2f} s' + (f'  <-- CHECK: {"; ".join(warn)}' if warn else ''))
print(f'  {moved} of {len(spec)} lines moved; {flags} flagged')

print('\n== Ticked versions (the test page ticks), boundaries within 50 ms of any ticked version')
ticks = json.load(open(f'{HERE}/ticks.json'))
by = {}
for t in ticks.values():
    # a weak-spot approval counts only for the cuts it moved ('cuts'); a tick counts whole
    m = {(k, 1 if e == 's' else 2) for k, e in t['cuts']} if 'cuts' in t else None
    by.setdefault((t['ang'], t['line']), []).append((t['words'], m))
tt = [0, 0, 0]; tworse = []
for (a, ln), vs in sorted(by.items()):
    def tscore(ws):
        ws = [w for w in ws if not is_marker(w[0])]; k = 0
        n = 0
        for i, w in enumerate(ws):
            for e in (1, 2):
                rel = [v for v, m in vs if i < len(v) and (m is None or (i, e) in m)]
                if rel:
                    n += 1; k += any(abs(w[e] - v[i][e]) <= 0.05 for v in rel)
        return k, n
    (ko, n_), (kn, _) = tscore(words(lines(OLD, a)[ln - 1])), tscore(words(lines(NEW, a)[ln - 1]))
    tt[0] += n_; tt[1] += ko; tt[2] += kn
    if kn < ko:
        tworse.append((a, ln)); print(f'  Ang {a} line {ln}: old {ko}/{n_}, new {kn}/{n_}  <-- WORSE')
    elif kn > ko:
        print(f'  Ang {a} line {ln}: old {ko}/{n_}, new {kn}/{n_}  better')
print(f'  all: old {tt[1]}/{tt[0]}, new {tt[2]}/{tt[0]} ({len(by)} lines); worse lines: {tworse or "none"}')
worse += tworse

def pair_shifts(ref, ws, thr=0.2):
    """Neighbouring words where the cut between them moved by more than thr s with one word
    growing and the other shrinking (one took its neighbour's sound): (k, text)."""
    out = []
    for k in range(min(len(ref), len(ws)) - 1):
        (w0, a0, b0), (w1, a1, b1) = ref[k], ref[k + 1]
        (_, c0, d0), (_, c1, d1) = ws[k], ws[k + 1]
        g0, g1 = (d0 - c0) - (b0 - a0), (d1 - c1) - (b1 - a1)
        cut = ((d0 + c1) - (b0 + a1)) / 2
        if abs(cut) > thr and g0 * g1 < 0 and min(abs(g0), abs(g1)) > thr:
            out.append((k, f'{w0} {b0 - a0:.2f}->{d0 - c0:.2f} s, {w1} {b1 - a1:.2f}->{d1 - c1:.2f} s'))
    return out


print('\n== Approved cuts (your finals and every version you ticked), new run against them')
appr = {}
for e in ts['original']:
    appr.setdefault((e['ang'], e['line']), []).append(([tuple(w) for w in e['final']], None))
for t in ticks.values():
    m = {(k, 1 if e == 's' else 2) for k, e in t['cuts']} if 'cuts' in t else None
    appr.setdefault((t['ang'], t['line']), []).append(([tuple(w) for w in t['words'] if not is_marker(w[0])], m))
nb = nf = 0; bad_lines = []
for (a, ln), vs in sorted(appr.items()):
    want = max(len(v) for v, m in vs)
    ws = sung_words(NEW, a, ln, want)
    far, near, ps = [], 0, []
    whole = [v for v, m in vs if m is None and len(v) == len(ws)]
    if whole:  # a whole approved version: the nearest one, every cut, and neighbour pairs
        best = min(whole, key=lambda v: sum(abs(x - y) for x, y in zip(bounds(v), bounds(ws))))
        far = [f'{w[0]} {"start" if i == 1 else "end"} {w[i]:.2f} (yours {v[i]:.2f})' for w, v in zip(ws, best) for i in (1, 2) if abs(w[i] - v[i]) > 0.2]
        near = sum(1 for w, v in zip(ws, best) for i in (1, 2) if 0.05 < abs(w[i] - v[i]) <= 0.2)
        ps = pair_shifts(best, ws)
    else:  # approved cuts only: each one against its approved time
        for v, m in vs:
            if m is None or len(v) != len(ws):
                continue
            for k, i in sorted(m):
                d_ = abs(ws[k][i] - v[k][i])
                if d_ > 0.2:
                    far.append(f'{ws[k][0]} {"start" if i == 1 else "end"} {ws[k][i]:.2f} (yours {v[k][i]:.2f})')
                elif d_ > 0.05:
                    near += 1
        if not any(len(v) == len(ws) for v, m in vs):
            far.append('word count differs from your cut')
    nb += near; nf += len(far)
    if far or ps:
        bad_lines.append((a, ln))
        print(f'  Ang {a} line {ln}: ' + '; '.join(far + [p[1] for p in ps]) + '  <-- WORSE')
print(f'  {len(appr)} approved lines; cuts off by more than 0.2 s: {nf}; off by 50-200 ms: {nb}; failing lines: {bad_lines or "none"}')
worse += bad_lines

print('\n== Ear verdicts')
for c in json.load(open(f'{HERE}/ear_checks.json'))['checks']:
    def ear(d):
        w = next((w for w in words(lines(d, c['ang'])[c['line'] - 1]) if w[0] == c['word']), None)
        return None if w is None else (w[1] if c['edge'] == 's' else w[2])
    vo, vn = ear(OLD), ear(NEW)
    okd = lambda v: v is not None and abs(v - c['t']) <= 0.05
    tag = '  <-- WORSE' if okd(vo) and not okd(vn) else ''
    if tag: worse.append((c['ang'], c['line']))
    print(f"  {'OK ' if okd(vn) else 'BAD'} Ang {c['ang']} line {c['line']} {c['word']} {c['edge']}: new {vn}, old {vo}, heard {c['t']}{tag}")

print('\n== All Angs')
ch_text = []; mk = {'old': [], 'new': []}; changed = 0; chg = []; nst = nend = 0
for a in range(1, 1431):
    O, N = lines(OLD, a), lines(NEW, a)
    if len(O) != len(N) or any([w.get('word') for w in x['words']] != [w.get('word') for w in y['words']] for x, y in zip(O, N)):
        ch_text.append(a)
    if json.dumps(O) != json.dumps(N):
        changed += 1; chg.append(a)
        for x, y in zip(O, N):
            for u, v in zip(x['words'], y['words']):
                if abs(v['start'] - u['start']) > 0.02: nst += 1
                elif v['end'] < u['end'] - 0.02: nend += 1
    for d, LL in (('old', O), ('new', N)):
        for i, L in enumerate(LL):
            for w in L['words']:
                if is_marker(w.get('word', '')) and w['end'] - w['start'] >= 2.0:
                    mk[d].append((a, i + 1, round(w['end'] - w['start'], 1)))
print(f'  Angs with any change: {changed}; text/line count changed: {ch_text or "none"}')
shifts = []
for a in chg:
    for i, (x, y) in enumerate(zip(lines(OLD, a), lines(NEW, a))):
        o, n = spoken(x), spoken(y)
        if [w[0] for w in o] == [w[0] for w in n]:
            shifts += [(abs(((n[k][2] + n[k + 1][1]) - (o[k][2] + o[k + 1][1])) / 2), a, i + 1, t) for k, t in pair_shifts(o, n, 0.3)]
shifts.sort(reverse=True)
print(f'  neighbouring words where one took the other\'s sound (cut moved over 0.3 s), against the old run: {len(shifts)}')
for d_, a, ln, t in shifts[:30]:
    print(f'    Ang {a} line {ln}: {t}')
print(f'  changed Angs: {chg}')
print(f'  words whose start moved: {nst}; words that only ended earlier (word-end trim): {nend}')
print(f'  verse markers held >= 2 s: old {len(mk["old"])}, new {len(mk["new"])}')
fixed = sorted({x[0] for x in mk['old']} - {x[0] for x in mk['new']})
new_ = sorted({x[0] for x in mk['new']} - {x[0] for x in mk['old']})
print(f'  Angs whose long markers all went away: {fixed}')
print(f'  Angs with long markers only in the new run: {new_ or "none"}')
def bani_lines(d):
    # every line (a dict holding a word list) in file order: sections/lines, or head_lines/paudis
    out = []
    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get('words'), list) and x['words'] and isinstance(x['words'][0], dict):
                out.append(x); return
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(d)
    return out


print('\n== Banis (not scored: no finals for them; shows what changed for a listen)')
BO = f'{OLD}/banis'
BN = next((d for d in (f'{NEW}/banis', f'{NEW}_banis') if os.path.isdir(d)), None)
if not BN or not os.path.isdir(BO):
    print(f'  no Bani files to compare (old {BO}, new {BN})')
else:
    for f in sorted(glob.glob(f'{BO}/*.v5.json')):
        b = os.path.basename(f); g = f'{BN}/{b}'
        if not os.path.exists(g):
            print(f'  {b[:-8]}: missing in the new run  <-- WORSE'); worse.append((b[:-8], 'missing')); continue
        LO, LN = bani_lines(json.load(open(f))), bani_lines(json.load(open(g)))
        if len(LO) != len(LN) or any([w['word'] for w in x['words']] != [w['word'] for w in y['words']] for x, y in zip(LO, LN)):
            print(f'  {b[:-8]}: text or line count changed  <-- WORSE'); worse.append((b[:-8], 'text')); continue
        mv = []; nl = 0; ends_in = st = 0
        for i, (x, y) in enumerate(zip(LO, LN)):
            m = [(i + 1, wo['word'], round(wn['start'] - wo['start'], 2), round(wn['end'] - wo['end'], 2), round(wn['end'] - wn['start'], 2))
                 for wo, wn in zip(x['words'], y['words'])
                 if abs(wn['start'] - wo['start']) > 0.02 or abs(wn['end'] - wo['end']) > 0.02]
            nl += bool(m); mv += m
            st += sum(1 for _, _, ds, _, _ in m if abs(ds) > 0.02)
            ends_in += sum(1 for _, _, ds, de, _ in m if abs(ds) <= 0.02 and de < 0)
        short = [x for x in mv if x[4] < 0.08 and not is_marker(x[1])]
        print(f'  {b[:-8]}: {nl} of {len(LO)} lines moved, {len(mv)} words ({ends_in} only ended earlier, {st} starts moved)'
              + (f'; words under 80 ms: {short[:5]}' if short else ''))
        for x in sorted(mv, key=lambda x: -max(abs(x[2]), abs(x[3])))[:3]:
            print(f'    line {x[0]} {x[1]}: start {x[2]:+}, end {x[3]:+}')
    for g in sorted(glob.glob(f'{BN}/*.v5.json')):
        b = os.path.basename(g)
        if not os.path.exists(f'{BO}/{b}'):
            LN = bani_lines(json.load(open(g))); ws = [w for L in LN for w in L['words'] if not is_marker(w['word'])]
            short = sum(1 for w in ws if w['end'] - w['start'] < 0.08)
            print(f'  {b[:-8]}: new (no live file to compare), {len(LN)} lines, {len(ws)} words, {short} under 80 ms')
errs = sorted(glob.glob(f'{NEW}/*error.json'))
if errs:
    print(f'\n{len(errs)} failed Angs in the new run: {[os.path.basename(e) for e in errs][:20]}'); worse.append(('failed', len(errs)))
print(f'\nRESULT: {"OK" if not worse else "WORSE on " + str(sorted(set(worse)))}')
