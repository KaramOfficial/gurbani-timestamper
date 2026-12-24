import json,sys,glob,os,numpy as np
sys.path[:0]=['/home/claude/gurbani-timestamper/v5/sounds','/home/claude/gurbani-timestamper/lib']
import cfg; from markers import is_marker
RUN=sys.argv[1] if len(sys.argv)>1 else 'x_q'
def runs(m):
    d=np.diff(np.r_[0,m.astype(int),0]); return list(zip(np.nonzero(d==1)[0],np.nonzero(d==-1)[0]))
out=[]
for f in sorted(glob.glob(f'/home/claude/gts_work/{RUN}/ang*.v5.json')):
    a=int(os.path.basename(f)[3:].split('.')[0])
    if not os.path.exists(f'{cfg.FEAT}/ang{a}.feat.npz'): continue
    F=cfg.feat(a); D=json.load(open(f))
    for li,L in enumerate(D['lines'],1):
        W=[w for w in L['words'] if not is_marker(w['word'])]
        for k in range(len(W)-1):
            e,s=W[k]['end'],W[k+1]['start']
            if s-e<.4: continue
            i0,i1=int(round(e*100)),int(round(s*100))
            R=[(x+i0,y+i0) for x,y in runs(F.voiced[i0:i1].astype(bool)) if y-x>=20]
            if not R: continue
            v=sum(y-x for x,y in R)/100
            out.append((a,li,W[k]['word'],W[k+1]['word'],e,s,round(v,2),R[0][0]/100,R[-1][1]/100))
print(len(out),'gaps >0.4 s holding >=0.2 s of voiced singing')
for o in sorted(out,key=lambda o:-o[6])[:40]: print(o)
json.dump(out,open(f'/tmp/gaps_{RUN}.json','w'),ensure_ascii=False)
