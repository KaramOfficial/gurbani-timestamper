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
                lo=max(s-.30,W[k-1]['start']+.15); hi=min(s+.12,w['end']-.15)
                i0,i1=int(round(lo*100)),int(round(hi*100))
                if i1-i0>4:
                    R=[(x+i0,y+i0) for x,y in runs(~vo[i0:i1]) if y-x>=2]
                    t=None
                    if R:
                        x,y=min(R,key=lambda r:abs(r[0]/100-s))
                        sl=[j for j in range(x,y) if F.sil[j]]
                        if sl:  # vowel fades into silence: the ਹ starts where its breath rises to its level
                            j=sl[-1]+1; pl=float(np.median(F.v[j:j+10])) if j+3<len(F.v) else F.v[j]
                            while j<y+10 and F.v[j]<pl-4: j+=1
                            x=j
                        else:   # inside the unvoiced stretch, the ਹ starts with its breath noise if there is any
                            b=[j for j in range(x,y) if F.hiss[j] or F.hf[j]>=-60]
                            if b and b[0]-x<=8: x=b[0]
                        t=x/100
                    else:
                        j0,j1=int(round(max(lo,s-.15)*100)),i1; t=(j0+int(np.argmin(F.v[j0:j1])))/100
                    if t is not None and abs(t-s)>.02:
                        log.append((a,li+1,W[k-1]['word'],w['word'],'h',s,t)); w['start']=round(t,2)
                        if W[k-1]['end']>t or s-pe<=.03: W[k-1]['end']=round(t,2)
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
    json.dump(D,open(f'{DST}/ang{a}.v5.json','w'),ensure_ascii=False)
    r=f.replace('.v5.json','.v5.rep.json')
    if os.path.exists(r): shutil.copy(r,DST)
json.dump(log,open(f'{DST}.onsets.json','w'),ensure_ascii=False)
print('onsets: h',sum(1 for x in log if x[4]=='h'),'s',sum(1 for x in log if x[4]=='s'))
