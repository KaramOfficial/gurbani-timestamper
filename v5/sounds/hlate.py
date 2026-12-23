import json,sys,numpy as np
sys.path[:0]=['/home/claude/ph','/home/claude/gurbani-timestamper/v5/sounds','/home/claude/gurbani-timestamper/lib']
import cfg; from data import lines; from hvow import vowel_before
ns={};exec(open('/home/claude/ph/hcol.py').read().split('C=[')[0],ns);rough=ns['rough']
A=lines();R=[]
for (a,l),v in sorted(A.items()):
    ws=v['words']
    for k in range(1,len(ws)):
        if not ws[k][0].startswith('ਹ'): continue
        if v['cuts'] is not None and (k,'s') not in v['cuts']: continue
        s=ws[k][1];pe=ws[k-1][2];F=cfg.feat(a);i=int(round(s*100))
        if s-pe>.1 or F.sil[i-10:i+3].any(): continue
        r=rough(F,s)
        if not r: print('no rough',a,l,ws[k][0]);continue
        R.append((a,l,ws[k-1][0],ws[k][0],vowel_before(ws[k-1][0]),s,r[0]/100,r[1]/100))
# notes lines: x_p start as reference, "later" wanted
N=[(208,26,'ਹੋਰੀ'),(208,26,'ਹੀ;'),(594,6,'ਹਮਾਰਾ;'),(594,6,'ਹਰਿ'),(1355,1,'ਹੀਨੰ'),(283,43,'ਹਿਰਦੈ;'),(452,2,'ਹੋਆ.'),(302,17,'ਹੈ;'),(1094,37,'ਹਭੋ'),(956,47,'ਹੀ'),(947,26,'ਹੈ;'),(954,25,'ਹੈ;')]
print('approved after-vowel ਹ starts',len(R))
opts=[('f',f) for f in (.3,.35,.4,.45,.5,.55)]+[('s',d) for d in (.01,.02,.03,.04)]
def cut(r0,r1,o): return r0+o[1]*(r1-r0) if o[0]=='f' else r0+.3*(r1-r0)+o[1]
for o in opts:
    E=[round(cut(r0,r1,o)-s,3) for a,l,w0,w1,vb,s,r0,r1 in R]
    print(o,'within50',sum(abs(e)<=.05 for e in E),'/',len(E),'within30',sum(abs(e)<=.03 for e in E),'worst',max(E,key=abs))
for a,l,w0,w1,vb,s,r0,r1 in R: print(a,l,w0,w1,vb,'final',s,'f.3 %+.3f f.4 %+.3f f.45 %+.3f f.5 %+.3f'%tuple(cut(r0,r1,('f',f))-s for f in (.3,.4,.45,.5)))
print('notes lines (x_p start = f.3):')
for a,l,w in N:
    W=[x for x in json.load(open(f'/home/claude/gts_work/x_p/ang{a}.v5.json'))['lines'][l-1]['words'] if x['word']==w][0]
    F=cfg.feat(a);r=rough(F,W['start'])
    if not r: print(a,l,w,'no rough');continue
    r0,r1=r[0]/100,r[1]/100
    print(a,l,w,'x_p',W['start'],'rough %.2f-%.2f L%.2f'%(r0,r1,r1-r0),' f.4 %.3f f.45 %.3f f.5 %.3f'%tuple(cut(r0,r1,('f',f)) for f in (.4,.45,.5)))
