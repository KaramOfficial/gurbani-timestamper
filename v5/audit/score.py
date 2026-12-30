"""Check every word boundary of a dataset with the sound classifier.
usage: score.py MODEL.pkl DATA_DIR PATTERN OUT_DIR ANG...   (PATTERN e.g. ang{a}.v6fast.json)
For each start cut: the 80 ms before should sound like the end of the word before (or a gap), the 80 ms after
like the start of the word. Searches +-0.4 s for the cut that fits best; also flags singing left in gaps."""
import sys,json,pickle,numpy as np
from common import *
M=pickle.load(open(sys.argv[1],'rb')); DATA,PAT,OUT=sys.argv[2],sys.argv[3],sys.argv[4]; os.makedirs(OUT,exist_ok=True)
clf,mu,sd=M['clf'],M['mu'],M['sd']; IDX=list(clf.classes_)
Wn=8
def probs(a):
    F=cfg.feat(a); V=(frames(mel(f'{AUDIO}/ang{a}.mp3'),F)-mu)/sd
    p=np.full((len(V),len(CLASSES)),1e-4,np.float32); p[:,IDX]=np.maximum(clf.predict_proba(V),1e-4); return F,np.log(p)
def join(F,c,lo,hi):
    seg=range(max(lo,c-12),min(hi,c+12))
    if any(F.sil[j] for j in seg): return 'silence'
    if any(F.breath[j] or F.quiet[j] for j in seg): return 'breath'
    if min(F.v[j] for j in seg)<F.v[c]-10: return 'dip'
    return 'unbroken'
for a in [int(x) if x.isdigit() else x for x in sys.argv[5:]]:
    D=json.load(open(f'{DATA}/{PAT.format(a=a)}')); F,LP=probs(a); n=len(LP); res=[]
    G=LP[:,CI['gap']]
    for li,W in ang_words(D):
        for k in range(1,len(W)):
            A,B=W[k-1],W[k]; eA,sB=last_sound(A['word']),first_sound(B['word'])
            if not eA or not sB: continue
            c=int(round(B['start']*100)); lo=max(int(round(A['start']*100))+10,c-40); hi=min(int(round(B['end']*100))-Wn,c+40)
            if hi-lo<4 or c<lo or c>hi or hi+Wn>=n: continue
            before=np.maximum(LP[:,CI[eA]],G); after=LP[:,CI[sB]]
            cb=np.r_[0,np.cumsum(before)]; ca=np.r_[0,np.cumsum(after)]
            def sc(x): return (cb[x]-cb[x-Wn])+(ca[x+Wn]-ca[x])
            cand=list(range(lo,hi+1)); s=[sc(x) for x in cand]; b=cand[int(np.argmax(s))]
            # how well the two sounds are told apart here (0 when the end and start sounds are the same class)
            x0,x1=sorted((b,c)); snd=int(sum(1 for j in range(x0,x1) if G[j]<np.log(.5)))   # frames of sound that change hands
            res.append(dict(a=a,l=li,k=k,A=A['word'],B=B['word'],eA=eA,sB=sB,cut=c/100,best=b/100,snd=snd,
                gain=round(float((max(s)-sc(c))/(2*Wn)),3),fit=round(float(sc(c)/(2*Wn)),3),gap=round(B['start']-A['end'],2),
                join=join(F,c,lo,hi)))
        # singing left in gaps between words (>=0.3 s gap): voiced frames the classifier hears as a sound, not a gap
        for k in range(1,len(W)):
            g0,g1=int(round(W[k-1]['end']*100)),int(round(W[k]['start']*100))
            if g1-g0<30: continue
            sung=[j for j in range(g0+2,g1-2) if F.voiced[j] and LP[j].argmax()!=CI['gap']]
            run=0;best=0
            for j in range(g0+2,g1-2):
                run=run+1 if j in sung else 0; best=max(best,run)
            if best>=10: res.append(dict(a=a,l=li,k=k,A=W[k-1]['word'],B=W[k]['word'],kind='gap-singing',g0=g0/100,g1=g1/100,sung=best/100))
    json.dump(res,open(f'{OUT}/ang{a}.json','w'),ensure_ascii=False); print(a,len(res),flush=True)
