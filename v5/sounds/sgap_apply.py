"""Apply only the ਸ-after-a-short-silence step (sgap.py) to a finished dataset, e.g. the live round r4 files,
leaving every other cut as it is.   usage: sgap_apply.py SRC DST   (files ang<N>.v6fast.json or ang<N>.v5.json)
Writes the changed Angs' files to DST and DST/sgap.log.json (Ang, line, word before, word, old start, new start).
Same test as onsets.py: a ਸ/ਛ word, not first in its line, less than 0.25 s after the word before."""
import json,os,glob,re,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cfg
from sgap import sgap
from markers import is_marker
SRC,DST=sys.argv[1],sys.argv[2]; os.makedirs(DST,exist_ok=True)
log=[]; nofeat=[]
for f in sorted(glob.glob(f'{SRC}/ang*.v6fast.json')+glob.glob(f'{SRC}/ang*.v5.json'),key=lambda p:int(re.search(r'ang(\d+)\.',p).group(1))):
    a=int(re.search(r'ang(\d+)\.',f).group(1))
    if not os.path.exists(f'{cfg.FEAT}/ang{a}.feat.npz'): nofeat.append(a); continue
    F=cfg.feat(a); D=json.load(open(f)); n=0
    for li,L in enumerate(D['lines']):
        W=[w for w in L['words'] if not is_marker(w['word'])]
        for k in range(1,len(W)):
            w=W[k]; s=w['start']; pe=W[k-1]['end']
            if w['word'][:1] in 'ਸਛ' and s-pe<.25:
                t=sgap(F,s,W[k-1]['start'])
                if t is None: continue
                log.append([a,li+1,W[k-1]['word'],w['word'],s,t]); w['start']=round(t,2); n+=1
                if W[k-1]['end']>t or s-pe<=.06: W[k-1]['end']=round(t,2)
    if n: json.dump(D,open(f'{DST}/{os.path.basename(f)}','w'),ensure_ascii=False)
json.dump({'moves':log,'no_features':nofeat},open(f'{DST}/sgap.log.json','w'),ensure_ascii=False)
print(f'sgap: {len(log)} starts moved on {len({x[0] for x in log})} Angs; no features for {len(nofeat)} Angs')
