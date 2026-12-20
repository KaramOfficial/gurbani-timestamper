import sys, pickle, glob, numpy as np
sys.path[:0]=['/home/claude/gurbani-timestamper/lib','/home/claude/gurbani-timestamper']
import v5align as V
a=int(sys.argv[1]); t0=float(sys.argv[2]); t1=float(sys.argv[3])
best=None
for p in glob.glob(f'/home/claude/work/cache/ang{a}_*.pkl'):
    s,e=map(float,p.split('_')[-2:][0:1]+[p.split('_')[-1][:-4]])
    if s<=t0 and e>=t1 and (best is None or e-s<best[1]-best[0]): best=(s,e,p)
lp,sh=pickle.load(open(best[2],'rb')); toks,_=V._tokens()
for m in range(int((t0-best[0])/sh),int((t1-best[0])/sh)):
    r=np.exp(lp[m]); o=np.argsort(-r)[:3]
    print(f"{best[0]+m*sh:.2f}",' '.join(f"{toks[i] if i<len(toks) else 'BL'}:{r[i]:.2f}" for i in o))
