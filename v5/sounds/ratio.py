import json,sys,pickle,numpy as np,collections
sys.path[:0]=['/home/claude/ph','/home/claude/gurbani-timestamper/lib','/home/claude/gurbani-timestamper']
import v5align as V
from rules import get_rules
from hmm import *
from data import lines as appr_lines
RU=get_rules('sggs'); M=pickle.load(open('/home/claude/ph/model.pkl','rb')); A=appr_lines()
LONG={'aa','e','ai','o','au'}; SHORT={'i','u','a'}; VOW=LONG|SHORT
R=collections.defaultdict(list)
for (a,l),v in A.items():
    if v['cuts'] is not None: continue
    Lw=json.load(open(f'/home/claude/gts_work/live/ang{a}.v5.json'))['lines'][l-1]
    sg=[s for s in V.sung_forms(Lw['words'],RU) if s is not None]; ws=v['words']
    if len(sg)!=len(ws): continue
    X=angfeat(a); t0=max(0,ws[0][1]-.6); f0=int(t0*100)
    lab,cuts,p,ex=align(M,X[f0:int((ws[-1][2]+.6)*100)],sg)
    for k,(w,s) in enumerate(zip(ws,sg)):
        if 'ੀ' in s or 'ੂ' in s or ' ' in s: continue
        c=cuts[k]
        if not c or abs((f0+c[0])/100-w[1])>.1 or abs((f0+c[1])/100-w[2])>.1: continue
        fr=list(range(c[0],c[1])); seq=[ex[p[f]][0] for f in fr]
        # runs of sounds
        runs=[]
        for sy in seq:
            if runs and runs[-1][0]==sy: runs[-1][1]+=1
            else: runs.append([sy,1])
        vi=[j for j,(sy,n) in enumerate(runs) if sy in VOW]
        if len(vi)!=2: continue
        j1,j2=vi
        # syllable 1 = up to the consonant(s) before vowel 2; syllable 2 = those consonants + vowel 2 + after
        cstart=j1+1
        s1=sum(n for _,n in runs[:cstart]); s2=sum(n for _,n in runs[cstart:])
        v1,v2=runs[j1][0],runs[j2][0]
        R[('deeragh' if v1 in LONG else 'laghu')+'+'+('laghu' if v2 in SHORT else 'deeragh')].append(s1/s2)
for k,v in sorted(R.items()):
    v=np.array(v); print(k,len(v),'syllable1/syllable2 median %.2f  (25%% %.2f, 75%% %.2f)'%(np.median(v),*np.percentile(v,[25,75])))
