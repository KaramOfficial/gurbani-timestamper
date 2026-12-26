"""Verdict on each cut a round moved: does the slice of sound that changed hands sound like the word it now belongs to?
usage: judge.py MODEL.pkl LOG.json OUT.json [FEAT_DIR AUDIO_DIR for Banis]
better: the slice sounds like its new word's sound (or a gap) clearly more than its old word's; worse: the reverse."""
import sys,json,pickle,collections,numpy as np
from common import *
M=pickle.load(open(sys.argv[1],'rb')); clf,mu,sd=M['clf'],M['mu'],M['sd']; IDX=list(clf.classes_)
moves=json.load(open(sys.argv[2]))['moves']; out=[]
by=collections.defaultdict(list)
for x in moves: by[x[0]].append(x)
for key,xs in by.items():
    F=cfg.feat(key); V=(frames(mel(f'{AUDIO}/ang{key}.mp3'),F)-mu)/sd
    LP=np.full((len(V),len(CLASSES)),1e-4,np.float32); LP[:,IDX]=np.maximum(clf.predict_proba(V),1e-4); LP=np.log(LP)
    for k,li,pw,w,kind,old,new in xs:
        eA,sB=last_sound(pw),first_sound(w); a,b=sorted((int(round(old*100)),int(round(new*100))))
        if b-a<3 or not eA or not sB: out.append(dict(key=key,l=li,A=pw,B=w,kind=kind,old=old,new=new,verdict='unsure',why='short')); continue
        sl=LP[a:b]; keep=sl[:,CI['gap']]<np.log(.5)          # frames that are sound, not a gap
        if keep.sum()<3:
            out.append(dict(key=key,l=li,A=pw,B=w,kind=kind,old=old,new=new,eA=eA,sB=sB,verdict='unsure',why='the slice is a gap')); continue
        sl=sl[keep]; pA=sl[:,CI[eA]].mean(); pB=sl[:,CI[sB]].mean()
        # the slice now belongs to B when the start moved earlier, to A when it moved later
        d=(pB-pA) if new<old else (pA-pB)
        v='unsure' if eA==sB else ('better' if d>.5 else ('worse' if d<-.5 else 'unsure'))
        out.append(dict(key=key,l=li,A=pw,B=w,kind=kind,old=old,new=new,eA=eA,sB=sB,margin=round(float(d),2),verdict=v,frames=int(keep.sum())))
    print(key,flush=True)
json.dump(out,open(sys.argv[3],'w'),ensure_ascii=False)
c=collections.Counter((o['kind'],o['verdict']) for o in out); print(dict(c))
