"""Apply only the vowel-start step (vstart.py) to finished Ang files (e.g. the live ones): a word opening on a vowel,
less than 0.25 s after a word that ends in a held vowel (not mukta), starts where the sound rises out of the
first clear dip after the cut.   usage: GTS_FEAT=<features> vstart_apply.py SRC DST   (log: DST/v.log.json)"""
import json,glob,re,sys,os,collections
sys.path[:0]=['/home/claude/gurbani-timestamper/v5/sounds','/home/claude/gurbani-timestamper/lib']
import cfg; cfg.FEAT=os.environ.get('GTS_FEAT',cfg.FEAT)
from vstart import vstart,opens_vowel
from phon import sounds
from markers import is_marker
VS={'a','aa','i','ii','e','ai','u','uu','o','au'}
def ends_vowel(w):
    x=sounds(w); return bool(x) and x[-1][0] in VS and not x[-1][1]
SRC,DST=sys.argv[1],sys.argv[2]; os.makedirs(DST,exist_ok=True)
log=[]
for f in sorted(glob.glob(f'{SRC}/ang*.v6fast.json')):
    if '.rep.' in f: continue
    a=int(re.search(r'ang(\d+)\.',f).group(1)); F=cfg.feat(a); D=json.load(open(f)); n=0
    for li,L in enumerate(D['lines']):
        W=[w for w in L['words'] if not is_marker(w['word'])]
        for k in range(1,len(W)):
            w=W[k]; s=w['start']; pe=W[k-1]['end']
            if opens_vowel(w['word']) and s-pe<.25 and ends_vowel(W[k-1]['word']):
                t=vstart(F,s,W[k-1]['start'],w['end'])
                if t is None or abs(t-s)<.05: continue
                log.append([a,li+1,W[k-1]['word'],w['word'],s,t]); n+=1
                w['start']=round(t,2)
                if t<s:
                    if W[k-1]['end']>t: W[k-1]['end']=round(t,2)
                elif W[k-1]['end']>=s-.06: W[k-1]['end']=round(t,2)
    if n: json.dump(D,open(f'{DST}/{os.path.basename(f)}','w'),ensure_ascii=False)
json.dump(log,open(f'{DST}/v.log.json','w'),ensure_ascii=False)
d=[round(x[5]-x[4],2) for x in log]
print('moves',len(log),'Angs',len({x[0] for x in log}),'later',sum(1 for x in d if x>0),'earlier',sum(1 for x in d if x<0))
print('shift dist', collections.Counter(round(x,1) for x in d).most_common(12))
