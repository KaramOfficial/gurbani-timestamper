"""Census of the reading layer over a whole dataset: every token that is not plain text, what the
reading layer says, and what the dataset carries now (its sung form, or no time). Lists tokens
no rule covers (UNKNOWN) and every line whose reading changes.
usage: census.py DATA_DIR BANI_DIR OUT.json"""
import sys, os, json, glob, collections
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')); sys.path[:0] = [R, f'{R}/lib']
from rules.reading import read_line, _bare, FOOT, lines_of
from markers import is_marker
D, B, OUT = sys.argv[1:4]
GR = {'jaap_sahib': 'dasam', 'tav_prasad_savaiye': 'dasam', 'chaupai_sahib': 'dasam'}
jobs = [(f, 'ang' + os.path.basename(f).split('.')[0][3:], 'sggs') for f in glob.glob(f'{D}/ang*.v6fast.json')]
jobs += [(f, os.path.basename(f).split('.')[0], GR.get(os.path.basename(f).split('.')[0], 'sggs')) for f in glob.glob(f'{B}/*.v6fast.json')]
rows, unknown, changed = [], [], []
kinds = collections.Counter()
for f, stem, gr in sorted(jobs):
    data = json.load(open(f))
    LL = lines_of(data)
    for li, L in enumerate(LL):
        toks = [x['word'] for x in L['words']]
        rd = read_line(toks, gr, f'{stem}:{li + 1}', strict=False)
        for k, (x, r) in enumerate(zip(L['words'], rd)):
            if r.reason in ('plain', 'verse marker'):
                continue
            now_time = x.get('start') is not None and x.get('end') is not None and x['end'] - x['start'] > 0.005
            now = (x.get('sung') or _bare(x['word']).rstrip(FOOT)) if now_time else None
            row = dict(where=f'{stem}:{li + 1}', k=k + 1, word=x['word'], form=r.form, reason=r.reason, now=now,
                       ctx=' '.join(toks[max(0, k - 3):k + 2]))
            kinds[r.reason] += 1
            rows.append(row)
            if r.reason == 'UNKNOWN':
                unknown.append(row)
            elif (r.form or None) != (now or None) and not (r.form and now and r.form.replace(' ', '') == now.replace(' ', '')):
                changed.append(row)
json.dump(dict(kinds=kinds, unknown=unknown, changed=changed, rows=rows), open(OUT, 'w'), ensure_ascii=False, indent=0)
print('tokens not plain:', len(rows)); [print(' ', v, k) for k, v in kinds.most_common()]
print('UNKNOWN:', len(unknown)); [print(' ', u['where'], u['ctx']) for u in unknown[:30]]
print('CHANGED vs dataset:', len(changed)); [print(' ', c['where'], c['ctx'], '| now', c['now'], '-> reading', c['form']) for c in changed[:60]]
