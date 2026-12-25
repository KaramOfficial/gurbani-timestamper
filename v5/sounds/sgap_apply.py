"""Apply only the ਸ-after-a-short-silence step (sgap.py) to a finished dataset, e.g. the live round r4 files,
leaving every other cut as it is.   usage: sgap_apply.py SRC DST   (files ang<N>.v6fast.json or ang<N>.v5.json)
Writes the changed Angs' files to DST and DST/sgap.log.json (Ang, line, word before, word, old start, new start).
Same test as onsets.py: a ਸ/ਛ word, not first in its line, less than 0.25 s after the word before.
Bani files (<name>.v6fast.json with sections, features GTS_FEAT/ang<name>.feat.npz from bfeat.py) go the
same way; SKIP="jaap_sahib:-2" leaves a Bani's last N lines as they are."""
import json,os,glob,re,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cfg
from sgap import sgap
from markers import is_marker
SRC,DST=sys.argv[1],sys.argv[2]; os.makedirs(DST,exist_ok=True)
log=[]; nofeat=[]
SKIP={x.split(':')[0]:int(x.split(':')[1]) for x in os.environ.get('SKIP','').split() if ':' in x}
def apply(F,lines,key):
    n=0; last=len(lines)+SKIP.get(key,0) if key in SKIP else len(lines)
    for li,L in enumerate(lines):
        if li>=last: break
        W=[w for w in L['words'] if not is_marker(w['word'])]
        for k in range(1,len(W)):
            w=W[k]; s=w['start']; pe=W[k-1]['end']
            if w['word'][:1] in 'ਸਛ' and s-pe<.25:
                t=sgap(F,s,W[k-1]['start'])
                if t is None: continue
                log.append([key,li+1,W[k-1]['word'],w['word'],s,t]); w['start']=round(t,2); n+=1
                if W[k-1]['end']>t or s-pe<=.06: W[k-1]['end']=round(t,2)
    return n
for f in sorted(glob.glob(f'{SRC}/*.v6fast.json')):
    if '.rep.' in f or os.path.basename(f).startswith('ang'): continue
    key=os.path.basename(f).split('.')[0]
    if not os.path.exists(f'{cfg.FEAT}/ang{key}.feat.npz'): nofeat.append(key); continue
    D=json.load(open(f)); G=[{'lines':D.get('head_lines') or []}]+(D.get('sections') or [])+(D.get('paudis') or []); lines=[L for S in G for L in S.get('lines') or []]
    if apply(cfg.feat(key),lines,key):
        for S in G:
            if S.get('lines') and 'start' in S: S['start']=min(S['start'],S['lines'][0]['start'])
        json.dump(D,open(f'{DST}/{os.path.basename(f)}','w'),ensure_ascii=False)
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
