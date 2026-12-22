import json,os,sys,numpy as np,librosa
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import cfg
from phon import sounds,PH
from markers import is_marker
SYM=PH+['sil']; SI={s:i for i,s in enumerate(SYM)}
FD=cfg.MFCC; os.makedirs(FD,exist_ok=True)
def angfeat(a):
    p=f'{FD}/ang{a}.mfcc.npz'
    if os.path.exists(p): m=np.load(p)['m'].astype(np.float32)
    else:
        y,sr=librosa.load(cfg.audio(a),sr=16000)
        m=librosa.feature.mfcc(y=y,sr=sr,n_mfcc=13,n_fft=400,hop_length=160,n_mels=40)
        le=np.log(librosa.feature.rms(y=y,frame_length=400,hop_length=160)[0]+1e-5); m[0]=le[:m.shape[1]]
        np.savez_compressed(p,m=m.astype(np.float16))
    return _norm(m)
def _norm(m):
    X=np.vstack([m,librosa.feature.delta(m),librosa.feature.delta(m,order=2)]).T.astype(np.float32)
    X=(X-X.mean(0))/(X.std(0)+1e-6); return X
MIND={'sil':1}
import os
SKIP={'a':float(os.environ.get('MUKTA_PEN','0'))}
def graph(words):
    """states: list of (sym, word index or -1, optional, mindur); between words an optional sil"""
    st=[('sil',-1,True,False)]
    VOWS={'a','aa','i','u','e','ai','o','au'}
    for k,w in enumerate(words):
        sw=sounds(w); lastv=max([j for j,(s,o) in enumerate(sw) if s in VOWS and not o],default=-1)
        for j,(s,opt) in enumerate(sw): st.append((s,k,opt,j==lastv))
        st.append(('sil',-1,True,False))
    ex=[]  # expand min duration
    for s,k,opt,fin in st:
        d=MIND.get(s,int(os.environ.get('CMIN','2')) if s in ('T','Th','D','Dh','h','r','l','v','y','n','s','z') else int(os.environ.get('VMIN','5')))
        if fin: d=max(d,int(os.environ.get('FMIN','0')))
        for j in range(d): ex.append((s,k,opt,j==0,j==d-1))
    return ex
def viterbi(LL,ex,pen=2.0):
    """LL: T x nsym loglik. ex: expanded states. returns state index per frame"""
    T=len(LL);S=len(ex);NEG=-1e18
    sym=np.array([SI[e[0]] for e in ex]); E=LL[:,sym]
    # allowed predecessor: self (if last sub-state), j-1, or skip over optional whole sounds
    first=[e[3] for e in ex]; last=[e[4] for e in ex]; opt=[e[2] for e in ex]
    # skip arcs: from last substate of sound A to first substate of sound C, skipping optional sound B entirely
    starts=[i for i in range(S) if first[i]]; ends={}
    for i in starts:
        j=i
        while not last[j]: j+=1
        ends[i]=j
    skip=[]  # (from_end_state, to_first_state)
    for a,i in enumerate(starts):
        b=a+1
        cost=0.0
        while b<len(starts) and opt[starts[b]]:
            cost+=SKIP.get(ex[starts[b]][0],0.0)
            if b+1<len(starts): skip.append((ends[i],starts[b+1],cost))
            b+=1
    D=np.full(S,NEG); D[0]=E[0,0]
    # allow starting by skipping leading optional sil
    if opt[0]: D[starts[1]]=E[0,starts[1]]
    BP=np.zeros((T,S),np.int32)
    selfok=np.array(last)
    sk_from=np.array([x for x,_,_ in skip],int); sk_to=np.array([y for _,y,_ in skip],int); sk_c=np.array([c for _,_,c in skip])
    for t in range(1,T):
        stay=np.where(selfok,D,NEG); adv=np.r_[NEG,D[:-1]-pen*np.array(first[1:])]
        best=np.maximum(stay,adv); bp=np.where(stay>=adv,np.arange(S),np.arange(S)-1)
        if len(skip):
            v=D[sk_from]-pen-sk_c
            for f,to,vv in zip(sk_from,sk_to,v):
                if vv>best[to]: best[to]=vv; bp[to]=f
        D=best+E[t]; BP[t]=bp
    # end: last state or last non-optional end
    cand=[S-1]+[ends[starts[-2]]] if opt[starts[-1]] else [S-1]
    s=max(cand,key=lambda i:D[i]); path=np.zeros(T,int)
    for t in range(T-1,-1,-1):
        path[t]=s; s=BP[t,s]
    return path
class Model:
    def __init__(self,d=39):
        self.mu=np.zeros((len(SYM),d)); self.var=np.ones((len(SYM),d))
    def ll(self,X):
        return -0.5*(((X[:,None,:]-self.mu[None])**2/self.var[None]).sum(2)+np.log(self.var).sum(1)[None])
    def fit(self,pairs):
        acc={i:[] for i in range(len(SYM))}
        for X,lab in pairs:
            for i in range(len(SYM)):
                m=lab==i
                if m.any(): acc[i].append(X[m])
        for i,v in acc.items():
            if v:
                Z=np.vstack(v); self.mu[i]=Z.mean(0); self.var[i]=Z.var(0)+0.05
def align(model,X,words,pen=2.0):
    ex=graph(words); p=viterbi(model.ll(X),ex,pen)
    lab=np.array([SI[ex[i][0]] for i in p]); wk=np.array([ex[i][1] for i in p])
    cuts=[]
    for k in range(len(words)):
        f=np.nonzero(wk==k)[0]
        cuts.append((f[0],f[-1]+1) if len(f) else None)
    return lab,cuts,p,ex
