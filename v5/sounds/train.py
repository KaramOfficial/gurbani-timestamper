import json,sys,os,glob,random,numpy as np,pickle
sys.path[:0]=['/home/claude/ph','/home/claude/gurbani-timestamper/lib','/home/claude/gurbani-timestamper']
import v5align as V
from rules import get_rules
RU=get_rules('sggs')
def sung_of(words):
    return [s for s in V.sung_forms(words,RU) if s is not None]
from hmm import *
from data import lines as appr_lines, audio
from markers import is_marker
A=appr_lines()
angs=sorted({int(os.path.basename(p)[3:-8]) for p in glob.glob('/home/claude/gts_work/live/ang*.v5.json')} )
angs=[a for a in angs if audio(a)]
random.seed(1); random.shuffle(angs); angs=angs[:int(sys.argv[1]) if len(sys.argv)>1 else 40]
data=[]
for a in angs:
    X=angfeat(a)
    for i,L in enumerate(json.load(open(f'/home/claude/gts_work/live/ang{a}.v5.json'))['lines']):
        if (a,i+1) in A: continue
        ws=[w for w in L['words'] if not is_marker(w['word'])]
        if not ws or len(ws)>14 or len(sung_of(L['words']))!=len(ws): continue
        t0,t1=ws[0]['start']-.3,ws[-1]['end']+.3
        f0,f1=int(max(0,t0)*100),min(len(X),int(t1*100))
        if f1-f0<50: continue
        data.append((X[f0:f1],sung_of(L['words'])))
print('lines',len(data),'angs',len(angs),flush=True)
M=Model()
# flat start: uniform segmentation
pairs=[]
for X,ws in data:
    ex=graph(ws); S=len(ex); idx=np.minimum((np.arange(len(X))*S)//len(X),S-1)
    pairs.append((X,np.array([SI[ex[i][0]] for i in idx])))
M.fit(pairs)
for it in range(6):
    pairs=[];tot=0
    for X,ws in data:
        lab,cuts,p,ex=align(M,X,ws); pairs.append((X,lab))
    M.fit(pairs); print('iter',it,flush=True)
pickle.dump(M,open('/home/claude/ph/model.pkl','wb'))
