"""Onset step after own.py/rebal.py (22-23 Dec, from Karam's ear notes).
  ਹ: a word opening on ਹ starts where the vowel before it has stopped voicing (start of the ਹ breath),
     not on the falling edge and not at the end of the breath. With no unvoiced frames, the level dip's bottom.
  ਸ: a word opening on ਸ/ਸ਼/ਛ after a pause (or at a line start) starts at the beginning of its hiss.
usage: onsets.py SRC DST    env: HSTEP=1 SSTEP=1"""
import json,os,glob,re,shutil,sys,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cfg
from phon import sounds
def ends_fric(word):
    x=[c for c,o in sounds(word) if not o]
    return bool(x) and x[-1] in ('s','z')
from markers import is_marker
SRC,DST=sys.argv[1],sys.argv[2]; os.makedirs(DST,exist_ok=True)
HSTEP=os.environ.get('HSTEP','1')=='1'; SSTEP=os.environ.get('SSTEP','1')=='1'

KIND=['']
FRAC=float(os.environ.get('HFRAC','0.4')); FRAC_AA=float(os.environ.get('HFRAC_AA','0.3')); BSTEP=os.environ.get('BSTEP','1')=='1'; PTHR=float(os.environ.get('HPER','0.70'))
def ends_aa(word):
    x=sounds(word); return bool(x) and x[-1][0]=='aa'
def bstart(F,s,lo):
    """Breath noise after a silence running straight into a ਹ word belongs to it (Karam, 274:21 and 954:43):
    start where the noise begins."""
    si=int(round(s*100)); j=si-1; miss=0
    while j>max(int(lo*100),si-45):
        if F.breath[j]: miss=0
        elif F.sil[j]: break
        else:
            miss+=1
            if miss>1: break
        j-=1
    b0=j+1+miss
    while b0<si and not F.breath[b0]: b0+=1
    if si-b0<5 or not F.sil[max(0,b0-3):b0].any(): return None
    return b0/100
SGAP=os.environ.get('SGAP','1')=='1'
def sgap(F,s,ws):
    """Start of a ਸ word that touches the word before: a silence of 0.03 s or more within 0.3 s before the cut,
    then hiss from the silence's end up to the cut (at least 0.06 s, 70% of its frames hiss). None if not so."""
    si=int(round(s*100)); lo=max(int(round(ws*100))+15,si-30)
    j=si-1; end=None
    while j>=lo:
        if F.sil[j] and F.sil[j-1] and F.sil[j-2]: end=j+1; break
        j-=1
    if end is None: return None
    span=range(end,si-1)
    if len(span)<6 or si-end<8: return None
    if sum(1 for q in span if F.hiss[q])<.7*len(span): return None
    if any(F.voiced[q] for q in range(end,end+4)): return None
    return end/100
def hstart(F,s,pe,ws,we,frac=None):
    """Where a ਹ word starts. After a silence: where the sound first rises to its level. Otherwise the ਹ is the
    rough stretch between two clean vowels (pitch clarity F.per below PTHR); the cut goes FRAC of the way in,
    and a cut already in the middle of it stays."""
    lo,hi=max(s-.35,ws+.12),min(s+.25,we-.12); i0,i1=int(round(lo*100)),int(round(hi*100))
    if i1-i0<6: return None
    sl=[j for j in range(max(i0,int(round(pe*100))-2),int(round(s*100))+3) if F.sil[j]]
    if sl and s-pe>.06:   # after a pause: where the breath or the h rises from the silence
        j=sl[-1]+1; pl=float(np.median(F.v[j:j+10]))
        while j<i1+10 and F.v[j]<pl-4: j+=1
        v0=int(round(s*100)); br=sum(1 for q in range(j,max(j+1,v0)) if F.hiss[q] or F.breath[q] or F.hf[q]>=-60)
        KIND[0]='pause+breath' if br>=3 else 'pause'
        return j/100
    KIND[0]='rough'
    P=F.per; si=int(round(s*100)); best=None
    for r0 in range(i0+3,min(i1,si+15)):
        if P[r0]<PTHR and P[r0-1]>=PTHR and P[r0-3:r0].min()>=PTHR-.08 and (P[r0:r0+3]<PTHR).sum()>=2:
            if best is None or abs(r0-si)<abs(best-si) or r0<=si: best=r0 if (best is None or r0<=si or abs(r0-si)<abs(best-si)) else best
    if best is None: return None
    r0=best; r1=r0+1
    while r1<r0+40 and r1+2<len(P) and not (P[r1]>=PTHR and P[r1+1]>=PTHR and P[r1+2]>=PTHR): r1+=1
    L=r1-r0
    if os.environ.get('HKEEP','0')=='1' and r0+.2*L<=si<=r0+.4*L: return None
    return (r0+(frac if frac is not None else FRAC)*L)/100
log=[]
def runs(m):
    d=np.diff(np.r_[0,m.astype(int),0]); return list(zip(np.nonzero(d==1)[0],np.nonzero(d==-1)[0]))
for f in sorted(glob.glob(f'{SRC}/ang*.v5.json')):
    a=int(re.search(r'ang(\d+)\.v5',f).group(1))
    if not os.path.exists(f'{cfg.FEAT}/ang{a}.feat.npz'): shutil.copy(f,DST); continue
    F=cfg.feat(a); D=json.load(open(f)); vo=F.voiced.astype(bool); prev_end=0.0; lastw=None
    for li,L in enumerate(D['lines']):
        W=[w for w in L['words'] if not is_marker(w['word'])]
        for k,w in enumerate(W):
            s=w['start']; pe=W[k-1]['end'] if k else prev_end
            if HSTEP and k and w['word'].startswith('ਹ') and s-pe<=.35 and not ends_fric(W[k-1]['word']):
                t=hstart(F,s,pe,W[k-1]['start'],w['end'],FRAC_AA if ends_aa(W[k-1]['word']) else None)
                if t is not None and abs(t-s)>.02:
                    log.append((a,li+1,W[k-1]['word'],w['word'],'h',s,t,KIND[0])); w['start']=round(t,2)
                    if W[k-1]['end']>t or s-pe<=.03: W[k-1]['end']=round(t,2)
            if BSTEP and w['word'].startswith('ਹ') and (k==0 or s-pe>.06):
                s=w['start']; t=bstart(F,s,pe if k else max(prev_end,s-.6))
                if t is not None and s-t>.02 and (k==0 or t>=pe):
                    log.append((a,li+1,W[k-1]['word'] if k else '|',w['word'],'h',s,t,'breath')); w['start']=round(t,2)
                    if k==0 and lastw is not None and lastw['end']>t: lastw['end']=round(t,2)
            if SSTEP and SGAP and k and w['word'][:1] in 'ਸਛ' and s-pe<.25:
                # words that touch: the ਸ's hiss coming out of a short silence that the word before has kept
                # (1370:27 ਜਿਉ|ਸੋਨ, 1370:28 ਗਾਡਿਓ|ਸੋਝਾਈ, Karam on t84): the ਸ starts where the hiss leaves the silence
                t=sgap(F,w['start'],W[k-1]['start'])
                if t is not None:
                    s0=w['start']; log.append((a,li+1,W[k-1]['word'],w['word'],'s',s0,t,'s-gap')); w['start']=round(t,2)
                    if W[k-1]['end']>t or s0-pe<=.06: W[k-1]['end']=round(t,2)
            if SSTEP and w['word'][:1] in 'ਸਛ' and (k==0 or s-pe>=.25):
                i1=int(round(s*100)); i0=int(round((s-.5 if k==0 else max(pe+.05,s-.5))*100)); hs=F.hiss.astype(bool)
                if i1-i0>6:
                    R=[(x+i0,y+i0) for x,y in runs(hs[i0:i1+10]) if y-x>=4]
                    # the ਸ's own hiss: ends close to the cut, with no silence between it and the cut
                    R=[r for r in R if s-r[1]/100<=.18 and sum(F.sil[r[1]:i1])<5]
                    if R:
                        x,y=R[0]
                        # the ਸ starts where its hiss comes within 12 dB of its loudest frame (low noise before it is not the ਸ)
                        thr=float(F.v[x:y].max())-12; j=y-1; miss=0; first=y-1
                        while j>=x:
                            if F.v[j]>=thr and not F.sil[j]: first=j; miss=0
                            else:
                                miss+=1
                                if miss>2: break
                            j-=1
                        x=first
                        t=max(x/100,s-.35)
                        pause=k>0 or sum(1 for j in range(max(0,x-6),x) if F.sil[j] or F.quiet[j])>=3
                        if s-t>=.08 and pause:
                            log.append((a,li+1,W[k-1]['word'] if k else '|',w['word'],'s',s,t)); w['start']=round(t,2)
                            if k==0 and lastw is not None and lastw['end']>t: lastw['end']=round(t,2)
        if W and 'start' in L: L['start']=min(L['start'],W[0]['start'])
        if W: lastw=W[-1]; prev_end=W[-1]['end']
    json.dump(D,open(f'{DST}/ang{a}.v5.json','w'),ensure_ascii=False)
    r=f.replace('.v5.json','.v5.rep.json')
    if os.path.exists(r): shutil.copy(r,DST)
json.dump(log,open(f'{DST}.onsets.json','w'),ensure_ascii=False)
print('onsets: h',sum(1 for x in log if x[4]=='h'),'s',sum(1 for x in log if x[4]=='s'))
