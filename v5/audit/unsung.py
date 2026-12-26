"""Written but maybe not sung: words (not markers) with almost no voiced sound in their span, and digit words
whose sung form repeats the word before (a twin like ਘਰੁ ਦੂਜਾ ੨). usage: unsung.py LIVE_DIR OUT.json"""
import sys,json,glob,re
from common import *
LIVE,OUT=sys.argv[1],sys.argv[2]; res=[]
for f in sorted(glob.glob(f'{LIVE}/ang*.v6fast.json')):
    if '.rep.' in f: continue
    a=int(re.search(r'ang(\d+)\.',f).group(1)); F=cfg.feat(a); D=json.load(open(f))
    for li,W in ang_words(D):
        for k,w in enumerate(W):
            i0,i1=int(round(w['start']*100)),int(round(w['end']*100))
            vo=int(F.voiced[i0:i1].sum()); dur=w['end']-w['start']
            if dur>0 and (vo<12 or dur<.2):
                res.append(dict(a=a,l=li,k=k,word=w['word'],sung=w.get('sung'),start=w['start'],end=w['end'],voiced=vo/100))
            if k and w.get('sung') and w['sung']==re.sub(r'[.,;]','',W[k-1]['word']):
                res.append(dict(a=a,l=li,k=k,word=w['word'],sung=w['sung'],start=w['start'],end=w['end'],voiced=vo/100,twin=True))
json.dump(res,open(OUT,'w'),ensure_ascii=False); print(len(res),'words;',sum(1 for r in res if r.get('twin')),'twins')
