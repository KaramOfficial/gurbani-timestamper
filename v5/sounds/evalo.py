import json,sys,os,numpy as np
sys.path[:0]=['/home/claude/ph','/home/claude/gurbani-timestamper/lib']
from data import lines as appr_lines, held
from markers import is_marker
A=appr_lines(); OUT=sys.argv[1] if len(sys.argv)>1 else '/home/claude/ph/out'
A31={92,956,466,143,1094,1276,274,415,580,464,452,1040,283,926,465,1021,569,898,180,1107,44,122,1423,954,1290,562,366,218,1088,1430,1046}
def run_words(d,a,l):
    try: L=json.load(open(f'/home/claude/gts_work/{d}/ang{a}.v5.json'))['lines'][l-1]
    except Exception: return None
    return [(w['word'],w['start'],w['end']) for w in L['words'] if not is_marker(w['word'])]
R2={}
res={n:{} for n in ('live','r2','r3b','ph')}; bad=[]
for (a,l),v in sorted(A.items()):
    ws=v['words']
    try: ph=json.load(open(f'{OUT}/ang{a}.json'))[l-1]
    except Exception: continue
    preds={'live':run_words('live',a,l),'ph':[tuple(x) for x in ph] if ph else None}
    if a in A31:
        preds['r3b']=run_words('x_aft',a,l)
        if os.path.exists(f'/home/claude/gts_work/r2trial/ang{a}.v5.json'): preds['r2']=run_words('r2trial',a,l)
    cs=[(k,i) for k in range(len(ws)) for i in (1,2)] if v['cuts'] is None else [(k,1 if e=='s' else 2) for k,e in v['cuts'] if k<len(ws)]
    for n,P in preds.items():
        if not P or len(P)!=len(ws): continue
        err=[abs(P[k][i]-ws[k][i]) if P[k][i] is not None else 9 for k,i in cs]
        res[n][(a,l)]=(err,held((a,l)))
        if n=='ph': bad+= [((a,l),ws[k][0],'s' if i==1 else 'e',ws[k][i],P[k][i]) for (k,i),e in zip(cs,err) if e>.2]
def summ(n,h,sub=None):
    E=np.array([e for k,(errs,hh) in res[n].items() if hh==h and (sub is None or k in sub) for e in errs])
    return f"{len(E)} cuts, off>0.2s {np.sum(E>.2)}, within 0.1s {np.sum(E<=.1)}"
for h in (False,True):
    print('HELD' if h else 'TUNE')
    for n in ('live','ph'): print('  all',n,summ(n,h,set(res['ph'])&set(res['live'])))
    sub=set(res['r3b'])&set(res['ph'])
    for n in ('live','r3b','ph'): print('  31-Ang',n,summ(n,h,sub))
    sub2=set(res['r2'])&set(res['ph'])
    for n in ('live','r2','ph'): print('  r2 Angs',n,summ(n,h,sub2))
print('ph off:'); [print(' ',b) for b in bad]
