"""Post-pass on the ownership version:
1. Syllable rebalance: split the line's voice into crests (pauses and level dips of 5 dB). Where one word holds more
   crests than its sung syllables allow and its neighbour fewer, the crests at their shared edge move across until
   both fit. The cut goes at the pause, or at the start of the dip (where the consonant's own sound begins).
2. Soft opening: where two words touch and the second opens on ਹ or a nasal, the cut goes to the start of the dip
   that consonant makes (the first word ends while its vowel is still full)."""
import json,os,glob,shutil,sys,re,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cfg
from markers import is_marker
from refine import silent
import v5align as V
from crest import crests,sylrange
from phon import sounds
SRC,DST=sys.argv[1],sys.argv[2]; os.makedirs(DST,exist_ok=True)
STEP1=os.environ.get('REBAL','0')=='1'; STEP2=os.environ.get('SOFT','0')=='1'; SOFT=set(os.environ.get('SOFTSET','h').split(','))
log=[]
for f in glob.glob(f'{SRC}/ang*.v5.json'):
    a=int(re.search(r'ang(\d+)\.v5',f).group(1))
    if not os.path.exists(f'{cfg.FEAT}/ang{a}.feat.npz'):
        shutil.copy(f,f'{DST}/'); continue
    d=json.load(open(f)); F=cfg.feat(a); hs=F.hiss
    for li,L in enumerate(d['lines']):
        ws=[w for w in L['words'] if not silent(w)]
        if len(ws)<2 or ws[0]['start']<.2 or ws[-1]['end']*100>len(F.v)-30: continue
        C=crests(F,ws[0]['start']-.1,ws[-1]['end']+.1,5.0); C2=crests(F,ws[0]['start']-.1,ws[-1]['end']+.1,float(os.environ.get('SOFTPROM','3')))
        if STEP1:
            for k in range(len(ws)-1):
                A,B=ws[k],ws[k+1]
                ca=[i for i,c in enumerate(C) if A['start']-.03<=(c[0]+c[1])/2<=A['end']+.03]
                cb=[i for i,c in enumerate(C) if B['start']-.03<=(c[0]+c[1])/2<=B['end']+.03]
                if not ca or not cb: continue
                la,ha=sylrange(A['word']); lb,hb=sylrange(B['word'])
                na,nb=len(ca),len(cb)
                mv=0
                if na>ha and nb<lb: mv=-min(na-ha,lb-nb)   # crests move from A to B
                elif na<la and nb>hb: mv=min(la-na,nb-hb)  # crests move from B to A
                if not mv: continue
                if mv<0: first=ca[mv]                       # first crest that now belongs to B
                else: first=cb[mv]                          # first crest that stays in B
                c=C[first]; prev=C[first-1] if first>0 else None
                if c[2]=='pause':
                    j=int(round(c[0]/V.HOP)); lo=j-25
                    while j-1>lo and hs[j-1]: j-=1
                    s=round(j*V.HOP,2); e=round(prev[1]+.02,2) if prev else s
                    e=min(e,s)
                else:
                    s=e=round(c[3],2)
                log.append((a,li+1,A['word'],B['word'],round(A['end'],2),round(B['start'],2),e,s))
                A['end']=e; B['start']=s
        if STEP2:
            vo=F.voiced; lv=np.convolve(F.v,np.ones(3)/3,'same')
            for k in range(1,len(ws)):
                A,B=ws[k-1],ws[k]
                sd=sounds(B['word'])
                if not sd or sd[0][0] not in SOFT: continue
                if B['start']-A['end']>.05: continue   # only where the two words touch
                q=int(round(B['start']/V.HOP))
                # is the start inside the ਹ's own breath: an unvoiced gap, or a level dip below the vowel that follows?
                nxt=lv[q:q+30].max() if q+30<len(lv) else lv[q]
                inside=(not vo[q]) or lv[q]<nxt-float(os.environ.get('DIPDB','4'))
                if not inside: continue
                # walk back to the falling edge: the last frame of full voice before the gap or dip
                lim=max(int(round((A['start']+.1)/V.HOP)),q-25); p=q
                while p>lim and not F.sil[p-1] and (not vo[p-1] or lv[p-1]<nxt-float(os.environ.get('DIPDB','4'))): p-=1
                t=round(p*V.HOP,2)
                if B['start']-t<.03 or t<=A['start']+.1: continue
                log.append((a,li+1,A['word'],B['word'],round(A['end'],2),round(B['start'],2),t,t,'soft'))
                B['start']=t
                if A['end']>t: A['end']=t
    json.dump(d,open(f'{DST}/ang{a}.v5.json','w'),ensure_ascii=False)
    r=f.replace('.v5.json','.v5.rep.json')
    if os.path.exists(r): shutil.copy(r,f'{DST}/')
json.dump(log,open(DST.rstrip('/')+'.soft.json','w'),ensure_ascii=False)
print('changes',len(log),'soft',sum(1 for x in log if len(x)>8))
