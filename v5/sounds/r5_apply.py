"""The passes after the main loop (steps.py: unsung title numbers on Angs, ਸ after a short silence, then vowel start) on saved timings:
the round 4 output (Angs, Asa di Vaar) or a Bani's stored timings.
usage: GTS_FEAT=<features> r5_apply.py SRC DST      SRC holds ang<N>.v6fast.json and/or <bani>.v6fast.json
SKIP="jaap_sahib:-2" leaves a Bani's last lines as they are (Jaap's last two lines wait for the Dasam rules).
Writes every file it read to DST (changed or not) and DST/r5.log.json."""
import json,glob,re,sys,os,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cfg
from steps import unsung_pass,sgap_pass,vstart_pass,bani_lines
SRC,DST=sys.argv[1],sys.argv[2]; os.makedirs(DST,exist_ok=True)
SKIP={x.split(':')[0]:int(x.split(':')[1]) for x in os.environ.get('SKIP','').split() if ':' in x}
log=[]; missing=[]
for f in sorted(glob.glob(f'{SRC}/*.v6fast.json')):
    if '.rep.' in f: continue
    b=os.path.basename(f); m=re.match(r'ang(\d+)\.',b); key=int(m.group(1)) if m else b.split('.')[0]
    D=json.load(open(f))
    if os.path.exists(f'{cfg.FEAT}/ang{key}.feat.npz'):
        F=cfg.feat(key); LL=D['lines'] if m else bani_lines(D)[1]
        if key in SKIP: LL=LL[:SKIP[key]]
        n=(unsung_pass(F,LL,key,log) if m else 0)+sgap_pass(F,LL,key,log)+vstart_pass(F,LL,key,log)
        if not m and n:
            for S in D.get('sections') or []:
                if S.get('lines') and 'start' in S: S['start']=min(S['start'],S['lines'][0]['start'])
    else: missing.append(key)
    json.dump(D,open(f'{DST}/{b}','w'),ensure_ascii=False)
json.dump({'moves':log,'no_features':missing},open(f'{DST}/r5.log.json','w'),ensure_ascii=False)
print('r5 passes:',dict(collections.Counter(x[4] for x in log)),'on',len({x[0] for x in log}),'items; no features:',missing)
