import json,sys,numpy as np
sys.path[:0]=['/home/claude/ph','/home/claude/gurbani-timestamper/lib']
from data import lines; from markers import is_marker
A=lines(); runs=sys.argv[1:]
def rw(d,a,l):
    try: L=json.load(open(f'/home/claude/gts_work/{d}/ang{a}.v5.json'))['lines'][l-1]
    except Exception: return None
    return [(w['word'],w['start'],w['end']) for w in L['words'] if not is_marker(w['word'])]
rows=[]
for (a,l),v in sorted(A.items()):
    ws=v['words']
    for k in range(1,len(ws)):
        if not ws[k][0].startswith('ਹ'): continue
        if v['cuts'] is not None and (k,'s') not in v['cuts'] and (k-1,'e') not in v['cuts']: continue
        P={d:rw(d,a,l) for d in runs}
        if any(p is None or len(p)!=len(ws) for p in P.values()): continue
        rows.append(((a,l),ws[k-1][0]+'|'+ws[k][0],ws[k][1],{d:round(P[d][k][1]-ws[k][1],3) for d in runs},{d:round(P[d][k-1][2]-ws[k-1][2],3) for d in runs}))
print(len(rows),'ਹ boundaries')
for d in runs:
    s=np.array([r[3][d] for r in rows]); e=np.array([r[4][d] for r in rows])
    print(f'{d:8s} start: within50 {np.sum(abs(s)<=.05)} within100 {np.sum(abs(s)<=.1)} off>0.2 {np.sum(abs(s)>.2)} median signed {np.median(s):+.3f} | prev end within50 {np.sum(abs(e)<=.05)} off>0.2 {np.sum(abs(e)>.2)}')
if len(runs)>=2:
    b,n=runs[0],runs[1]
    better=[r for r in rows if abs(r[3][n])+.02<abs(r[3][b])]; worse=[r for r in rows if abs(r[3][n])>abs(r[3][b])+.02]
    print(f'{n} vs {b}: start better {len(better)} worse {len(worse)}')
    for r in worse: print('  worse',r[0],r[1],r[2],r[3])
    for r in better: print('  better',r[0],r[1],r[2],r[3])
