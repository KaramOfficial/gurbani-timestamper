import json,sys,os,pickle,numpy as np
sys.path[:0]=['/home/claude/ph','/home/claude/gurbani-timestamper/lib','/home/claude/gurbani-timestamper']
import v5align as V
from rules import get_rules
from hmm import *
from markers import is_marker
RU=get_rules('sggs'); M=pickle.load(open('/home/claude/ph/model.pkl','rb'))
OUT='/home/claude/ph/out'; os.makedirs(OUT,exist_ok=True)
for a in map(int,sys.argv[1:]):
    X=angfeat(a); d=json.load(open(f'/home/claude/gts_work/live/ang{a}.v5.json')); res=[]; pend=0.0
    LS=[[w for w in L['words'] if not is_marker(w['word'])] for L in d['lines']]
    for i,L in enumerate(d['lines']):
        sg=V.sung_forms(L['words'],RU); idx=[j for j,s in enumerate(sg) if s is not None]
        ws=[L['words'][j] for j in idx]
        if not ws: res.append(None); continue
        nxt=next((x[0]['start'] for x in LS[i+1:] if x),None)
        t0=max(0,pend,ws[0]['start']-.6); t1=ws[-1]['end']+.6
        if nxt is not None: t1=min(t1,max(nxt+.3,ws[-1]['end']+.1))
        f0=int(t0*100)
        lab,cuts,p,ex=align(M,X[f0:min(len(X),int(t1*100))],[sg[j] for j in idx])
        r=[c for c in cuts if c]
        if r: pend=(f0+r[-1][1])/100
        res.append([[ws[k]['word'],round((f0+c[0])/100,2),round((f0+c[1])/100,2)] if c else [ws[k]['word'],None,None] for k,c in enumerate(cuts)])
    json.dump(res,open(f'{OUT}/ang{a}.json','w'),ensure_ascii=False)
    print(a,flush=True)
