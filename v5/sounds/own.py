"""Ownership hybrid: keep live's cut unless the sound match gives a stretch of voice to the other word;
then cut at that stretch's edge (end of voice / onset back over hiss)."""
import json,os,glob,shutil,sys,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cfg
from markers import is_marker
from refine import silent
import v5align as V
from crest import crests,sylrange
from phon import sounds
import detect_ic as DI
TOK=DI.load_tokens()
CONS={'T','Th','D','Dh','s','z','h','n','r','l','v','y'}
def heard(lp,t0,t1,thr=.3):
    out=[]
    for k in range(int(t0*100),int(t1*100)):
        r=lp[k%4,min(k//4,lp.shape[1]-1)]; i=r[:-1].argmax()
        if r[i]>r[-1] and np.exp(r[i])>thr:
            sd=sounds(TOK[i].replace('\u2581',''))
            if sd: out.append(sd[0][0])
    return out
def edge(word,last):
    sd=[x for x,o in sounds(word) if not o]
    if not sd: return None
    if last:
        c=[x for x in sd if x in CONS]; return c[-1] if c else sd[-1]
    return sd[0]
D=sys.argv[1]; os.makedirs(D,exist_ok=True)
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
    for f in glob.glob(f'{cfg.PHD}/ang*.json'):
        a=int(os.path.basename(f)[3:-5]); P=json.load(open(f))
        if not os.path.exists(f'{cfg.FEAT}/ang{a}.feat.npz'): continue
        F=cfg.feat(a); hs=F.hiss
        lpf=f'{cfg.LPD}/ang{a}.lp.npz'
        LP=-np.load(lpf)['q'].astype(float)/12 if os.environ.get('VETO','1') and os.path.exists(lpf) else None
        d=json.load(open(f'{cfg.BASE}/ang{a}.v5.json'))
        for L,p in zip(d['lines'],P):
            if not p: continue
            ws=[w for w in L['words'] if not silent(w)]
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
            def veto(i,frm,to):
                # the model's own letters in and just before the stretch: it stays where they match the word's edge sounds better
                if LP is None or frm is None or to is None: return False
                G={'aa':'a','Th':'T','D':'T','Dh':'T','o':'u','au':'u','z':'s'}   # the model's letters are loose about these
                h={G.get(x,x) for x in heard(LP,I[i][0]-.12,I[i][1])}
                def sc(word,tail):
                    sd=[x for x,o in sounds(word)]; sd=sd[-2:] if tail else sd[:2]
                    return sum(1 for x in sd if G.get(x,x) in h)
                x,y=sc(ws[frm]['word'],frm<to),sc(ws[to]['word'],to<frm)
                return x>y or (os.environ.get('TIE')=='1' and x==y and x>0)
            # a stretch sung over three or more syllables in one breath is too long to move whole
            CCs=crests(F,max(.2,t0),t1,5.0) if os.environ.get('MAXSYL','3')!='0' else []
            for i,(x,y) in enumerate(I):
                if sum(1 for c in CCs if x-.02<=(c[0]+c[1])/2<=y+.02)>int(os.environ.get('MAXSYL','3')): split.add(i)
            def changed(k):  # boundary before word k
                for i in range(len(I)):
                    if i in split: continue
                    if oL[i] is not None and oP[i] is not None and oL[i]!=oP[i] and veto(i,oL[i],oP[i]): continue
                    if oL[i] is None and oP[i] is not None:
                        other=oP[i]+1 if I[i][0]>=lv[oP[i]][1]-.05 else oP[i]-1
                        if 0<=other<K and veto(i,other,oP[i]): continue
                    if oL[i]!=oP[i] and ({oL[i],oP[i]}-{None})<= {k-1,k} and ({oL[i],oP[i]}-{None}): 
                        if oL[i] is None:  # orphan given to a word: only if it lies at this boundary
                            if oP[i]==k and k<K and I[i][1]<=lv[k][0]+.05: return True
                            if oP[i]==k-1 and k>0 and I[i][0]>=lv[k-1][1]-.05: return True
                        elif oP[i] is None: continue
                        else: return True
                return False
            new=[list(x) for x in lv]
            dipcut={}
            if os.environ.get('DIPCUT','3'):
                C2=crests(F,max(.2,t0),t1,float(os.environ.get('DIPCUT','3')))
                dips=[c[3] for c in C2 if c[2]=='dip']
                for k in range(1,K):
                    c=ph[k-1][1]
                    if abs(ph[k][0]-c)>.05 or abs(c-lv[k-1][1])<=.2: continue
                    if not ws[k]['word'].startswith('ਹ'): continue   # only a ਹ opening: its breathy dip is the cut (nasal dips are not)
                    near=[x for x in dips if abs(x-c)<=.06]
                    if near: dipcut[k]=round(min(near,key=lambda x:abs(x-c)),2)
            inner=set()
            for k in range(1,K):
                c=ph[k-1][1]
                for x,y in I:
                    if os.environ.get("INNER") and x+.15<=c<=y-.15 and abs(c-lv[k-1][1])>.2 and abs(ph[k][0]-c)<.05:
                        inner.add(k); new[k-1][1]=c; new[k][0]=c
            for k in range(K+1):
                n+=1
                if k in dipcut:
                    m+=1; new[k-1][1]=dipcut[k]; new[k][0]=dipcut[k]; continue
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
            # syllable check: a move that leaves one word with more crests than its sung syllables allow and its
            # neighbour with fewer, where live's cut did not, is undone
            if os.environ.get('SYLCHECK'):
                CC=crests(F,max(.2,t0),t1,5.0)
                def cnt(s0,e0): return sum(1 for c in CC if s0-.03<=(c[0]+c[1])/2<=e0+.03)
                for k in range(1,K):
                    if abs(new[k-1][1]-lv[k-1][1])<=.05 and abs(new[k][0]-lv[k][0])<=.05: continue
                    la,ha=sylrange(ws[k-1]['word']); lb,hb=sylrange(ws[k]['word'])
                    def bad(A_,B_):
                        na,nb=cnt(*A_),cnt(*B_)
                        return (na>ha and nb<lb) or (na<la and nb>hb)
                    if bad(new[k-1],new[k]) and not bad(lv[k-1],lv[k]):
                        new[k-1][1]=lv[k-1][1]; new[k][0]=lv[k][0]
            # a move may never leave a word with (almost) no sound: keep live for that word and its neighbours
            for k in range(K):
                if new[k][1]-new[k][0]<.12:
                    for j in (k-1,k,k+1):
                        if 0<=j<K: new[j]=list(lv[j])
            for k in range(1,K):
                if new[k][0]<new[k-1][1]: new[k][0]=new[k-1][1]
            for w,x in zip(ws,new): w['start'],w['end']=x
        json.dump(d,open(f'{D}/ang{a}.v5.json','w'),ensure_ascii=False)
        r=f'{cfg.BASE}/ang{a}.v5.rep.json'
        if os.path.exists(r): shutil.copy(r,f'{D}/ang{a}.v5.rep.json')
    print('boundaries',n,'changed',m)
    
if __name__=='__main__': _main()
