import json,sys,numpy as np,os
os.environ.setdefault('GTS_MFCC','/home/claude/ph/mfcc')
sys.path[:0]=['/home/claude/gurbani-timestamper/v5/sounds','/home/claude/gurbani-timestamper/lib']
import cfg,hmm
PTHR=.70
def rough(F,s):
    P=F.per; si=int(round(s*100)); best=None
    for r0 in range(si-30,si+15):
        if P[r0]<PTHR and P[r0-1]>=PTHR and P[r0-3:r0].min()>=PTHR-.08 and (P[r0:r0+3]<PTHR).sum()>=2:
            if best is None or r0<=si or abs(r0-si)<abs(best-si): best=r0
    if best is None: return None
    r1=best+1
    while r1<best+40 and not (P[r1]>=PTHR and P[r1+1]>=PTHR and P[r1+2]>=PTHR): r1+=1
    return best,r1
C=[(44,20,'u',194.32,'appr'),(77,6,'u',83.74,'appr'),(274,35,'mukta',254.49,'appr'),(283,25,'i',173.64,'appr'),(580,9,'e',77.63,'appr'),(594,11,'mukta',109.70,'appr'),(917,7,'u',70.15,'appr'),
   (262,8,'mukta',88.00,'note: later than 87.93'),(296,39,'ai',316.31,'note: ~316.31'),(466,18,'u',159.68,'note: earlier than 159.83'),(947,10,'u',97.25,'note: earlier than 97.39'),(466,41,'i',310.86,'note: a bit earlier than 310.94'),(594,9,'u',100.45,'note: earlier than 100.50'),(889,21,'mukta',137.62,'note: 137.60 good'),(956,25,'aa',182.65,'note: ਹਥਿ 182.63-67 good'),(956,25,'aa',186.86,'note: ਹੋਇ later than 186.76')]
out=[]
for a,l,vb,t,src in C:
    F=cfg.feat(a); X=hmm.angfeat(a)[:,1:13]
    r=rough(F,t)
    if not r: print(a,l,'no rough'); continue
    r0,r1=r; f=(t*100-r0)/(r1-r0)
    tpl=X[r0-12:r0-2].mean(0); sd=X[r0-12:r0-2].std(0).mean()+.3
    d=np.linalg.norm(X-tpl,axis=1)/np.sqrt(12)
    ce=None
    for j in range(r0-5,r1):
        if d[j]>1.2 and d[j+1]>1.2: ce=j; break
    out.append((a,l,vb,t,r0/100,r1/100,round(f,2),ce/100 if ce else None,src))
    print(f'{a}:{l} {vb:6s} target {t:.2f} rough {r0/100:.2f}-{r1/100:.2f} frac {f:.2f}  colour change {ce/100 if ce else None}  ({src})')
fr=[x[6] for x in out]; print('fracs median',np.median(fr),'appr only',np.median([x[6] for x in out if x[8]=='appr']))
print('\nmarker errors (s) vs target: f0.3, colour, per-min, level-min, hiss-peak, first frame per<0.6')
E=collections=__import__('collections').defaultdict(list)
for a,l,vb,t,r0,r1,f,ce,src in out:
    F=cfg.feat(a); i0,i1=int(round(r0*100)),int(round(r1*100))
    P=F.per[i0:i1]; V=F.v[i0:i1]; H=F.hiss[i0:i1]
    m={'f0.3':(i0+.3*(i1-i0))/100,'colour':ce,'permin':(i0+int(np.argmin(P)))/100,'levmin':(i0+int(np.argmin(V)))/100,'hisspk':(i0+int(np.argmax(H)))/100}
    j=next((k for k in range(len(P)) if P[k]<.6),None); m['per<.6']=(i0+j)/100 if j is not None else None
    row=[]
    for k,x in m.items():
        e=None if x is None else round(x-t,2); E[k].append((e,src)); row.append(f'{k} {e}')
    print(f'{a}:{l} {vb:6s}',' | '.join(row))
for k,v in E.items():
    ap=[abs(e) for e,s in v if e is not None and s=='appr']; al=[abs(e) for e,s in v if e is not None]
    print(k,'approved within 30ms',sum(x<=.03 for x in ap),'/',len(ap),' all within 30ms',sum(x<=.03 for x in al),'/',len(al),' mean',round(np.mean(al),3))
