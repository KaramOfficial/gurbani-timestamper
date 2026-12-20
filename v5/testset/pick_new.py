import sys, json
REPO='/home/claude/gurbani-timestamper'; sys.path[:0]=[REPO+'/lib',REPO]
from refine import sung_forms, syllable_weight
from markers import is_marker
from rules import get_rules
import v5align as V
V4D='/home/claude/karamofficial/gurbani-checker/data/backup/v4-files'
R=get_rules('sggs'); out=[]
import pickle, os
import numpy as np
for a in [13,262,263,316,465,466,548,610,640,773,924,1091,1135,1299]:
    d=json.load(open(f'{V4D}/ang{a}.v4.json')); L=d['lines']
    fp=f'/home/claude/work/cache/ang{a}.feat.pkl'
    if os.path.exists(fp): F=pickle.load(open(fp,'rb'))
    else:
        F=V.Features(V.load_audio(f'/home/claude/work/audio/ang{a}.mp3')); pickle.dump(F,open(fp,'wb'))
    def breath(t):
        q=F.quiet[F.i(t-0.6):F.i(t+0.6)]; best=run=0
        for v in q:
            run=run+1 if v else 0; best=max(best,run)
        return best*V.HOP
    _, reps = V.plan_repeats(json.loads(json.dumps(d)), R)
    sp=[[x for x in l['words'] if not is_marker(x['word']) and x.get('start') is not None] for l in L]
    cand=[]
    for i,l in enumerate(L):
        if not sp[i]: continue
        ws=sp[i]; sg=sung_forms(ws,R); txt=' '.join(x['word'] for x in ws)
        rates=[(x['end']-x['start'])/max(syllable_weight(s),1e-3) for x,s in zip(ws,sg) if s]
        nxt=next((sp[j] for j in range(i+1,len(L)) if sp[j]),None)
        why=[]
        if any(c in x['word'] for x in ws for c in '੦੧੨੩੪੫੬੭੮੯ਃ'): why.append('title line with sung digits or ਮਃ')
        if nxt and breath(0.5*(nxt[0]['start']+ws[-1]['end']))<0.15: why.append('no breath at the line break')
        if len(rates)>2:
            med=sorted(rates)[len(rates)//2]
            if rates[-1]>2.0*med: why.append('long held last word')
        if i in reps: why.append('sung again at the end (repeat)')
        if i==next(k for k in range(len(L)) if sp[k]) and ws[0]['start']<2.0: why.append('first line of the Ang (may start in the previous recording)')
        if why: cand.append((len(why),i,why,txt))
    cand.sort(key=lambda c:(-c[0],c[1]))
    # spread categories: take the best 4, at least one of each kind seen
    pick=[]; seen=set()
    for c in cand:
        k=c[2][0]
        if k not in seen: pick.append(c); seen.add(k)
    for c in cand:
        if len(pick)>=4: break
        if c not in pick: pick.append(c)
    for n,i,why,txt in sorted(pick[:4],key=lambda c:c[1]):
        out.append(dict(ang=a,line=i+1,hard='; '.join(why),title=txt[:40]))
json.dump(out,open('/home/claude/testset/new50.json','w'),ensure_ascii=False,indent=0)
print(len(out)); 
from collections import Counter; print(Counter(w for o in out for w in o['hard'].split('; ')))
