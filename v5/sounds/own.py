"""Ownership hybrid: keep live's cut unless the sound match gives a stretch of voice to the other word;
then cut at that stretch's edge (end of voice / onset back over hiss)."""
import json,os,glob,shutil,sys,numpy as np
sys.path[:0]=['/home/claude/gurbani-timestamper/lib','/home/claude/scr']
from markers import is_marker
import strip as S, v5align as V
D=f'/home/claude/gts_work/{sys.argv[1]}'; os.makedirs(D,exist_ok=True)
GAP=0.06; MN=0.08
def islands(F,t0,t1):
    i0,i1=int(round(t0/V.HOP)),int(round(t1/V.HOP)); m=F.voiced[i0:i1]
    d=np.diff(np.r_[0,m.astype(int),0]); r=list(zip(np.nonzero(d==1)[0],np.nonzero(d==-1)[0])); out=[]
    for x,y in r:
        if out and (x-out[-1][1])*V.HOP<=GAP: out[-1][1]=y
        else: out.append([x,y])
    return [((x+i0)*V.HOP,(y+i0)*V.HOP) for x,y in out if (y-x)*V.HOP>=MN]
def owner(W,I):
    o=[]
    for x,y in I:
        best=max(range(len(W)),key=lambda k:max(0,min(y,W[k][1])-max(x,W[k][0])))
        ov=min(y,W[best][1])-max(x,W[best][0])
        o.append(best if ov>.5*(y-x) else None)
    return o
def _main():
    n=m=0
    for f in glob.glob('/home/claude/ph/out/ang*.json'):
        a=int(os.path.basename(f)[3:-5]); P=json.load(open(f))
        if not os.path.exists(f'/home/claude/gts_work/audio_features_cache/ang{a}.feat.npz'): continue
        F=S.F_(a); hs=F.hiss
        d=json.load(open(f'/home/claude/gts_work/live/ang{a}.v5.json'))
        for L,p in zip(d['lines'],P):
            if not p: continue
            ws=[w for w in L['words'] if not is_marker(w['word'])]
            if len(ws)!=len(p) or any(x[1] is None for x in p): continue
            lv=[(w['start'],w['end']) for w in ws]; ph=[(x[1],x[2]) for x in p]
            t0=min(lv[0][0],ph[0][0])-.05; t1=max(lv[-1][1],ph[-1][1])+.05
            I=islands(F,t0,t1); oL,oP=owner(lv,I),owner(ph,I)
            K=len(ws)
            # a stretch that the sound match itself splits between two words (0.15 s or more each side) is
            # sung as one breath over the cut: its owner can't be decided whole, so it never moves a cut
            split=set()
            for i,(x,y) in enumerate(I):
                for k in range(1,K):
                    c=ph[k-1][1]
                    if x+.15<=c<=y-.15: split.add(i)
            def changed(k):  # boundary before word k
                for i in range(len(I)):
                    if i in split: continue
                    if oL[i]!=oP[i] and ({oL[i],oP[i]}-{None})<= {k-1,k} and ({oL[i],oP[i]}-{None}): 
                        if oL[i] is None:  # orphan given to a word: only if it lies at this boundary
                            if oP[i]==k and k<K and I[i][1]<=lv[k][0]+.05: return True
                            if oP[i]==k-1 and k>0 and I[i][0]>=lv[k-1][1]-.05: return True
                        elif oP[i] is None: continue
                        else: return True
                return False
            new=[list(x) for x in lv]
            inner=set()
            for k in range(1,K):
                c=ph[k-1][1]
                for x,y in I:
                    if os.environ.get("INNER") and x+.15<=c<=y-.15 and abs(c-lv[k-1][1])>.2 and abs(ph[k][0]-c)<.05:
                        inner.add(k); new[k-1][1]=c; new[k][0]=c
            for k in range(K+1):
                n+=1
                if k in inner or not changed(k): continue
                m+=1
                if k>0:  # end of word k-1: end of its last owned stretch in the sound match
                    own=[I[i] for i in range(len(I)) if oP[i]==k-1]
                    if own: new[k-1][1]=round(own[-1][1]+.02,2)
                if k<K:
                    own=[I[i] for i in range(len(I)) if oP[i]==k]
                    if own:
                        j=int(round(own[0][0]/V.HOP)); lo=j-25
                        if k>0: lo=max(lo,int(round(new[k-1][1]/V.HOP)))
                        while j-1>lo and hs[j-1]: j-=1
                        new[k][0]=round(j*V.HOP,2)
            for k in range(1,K):
                if new[k][0]<new[k-1][1]: new[k][0]=new[k-1][1]
            # a move may never leave a word with (almost) no sound: keep live for that word and its neighbours
            for k in range(K):
                if new[k][1]-new[k][0]<.12:
                    for j in (k-1,k,k+1):
                        if 0<=j<K: new[j]=list(lv[j])
            for k in range(1,K):
                if new[k][0]<new[k-1][1]: new[k][0]=new[k-1][1]
            for w,x in zip(ws,new): w['start'],w['end']=x
        json.dump(d,open(f'{D}/ang{a}.v5.json','w'),ensure_ascii=False)
        r=f'/home/claude/gts_work/live/ang{a}.v5.rep.json'
        if os.path.exists(r): shutil.copy(r,f'{D}/ang{a}.v5.rep.json')
    print('boundaries',n,'changed',m)
    
if __name__=='__main__': _main()
