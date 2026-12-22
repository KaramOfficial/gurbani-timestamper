import json,sys,os,re,numpy as np,collections
sys.path[:0]=['/home/claude/gurbani-timestamper/v5/sounds','/home/claude/scr','/home/claude/gurbani-timestamper/lib']
import cfg; from crest import sylrange; from phon import sounds
from markers import is_marker
G='/home/claude/gts_work'; PH=os.environ.get('PHD',f'{G}/x_repo.ph'); RUN=os.environ.get('RUN','x_noh')
marked={tuple(x) for x in json.load(open('/home/claude/aud/marked.json'))}
soft={(a,l):(w0,w1) for a,l,w0,w1,*_ in json.load(open(f'{G}/x_m3.soft.json'))}
angs=[int(a) for a in sys.argv[1:]] or sorted(int(re.match(r'ang(\d+)',f).group(1)) for f in os.listdir(cfg.FEAT))
SOFTC=set('ਜਗਦਬਨਮਵਯਰਲ'); IVC=set('ਅਆਇਈਉਊਏਐਓਔੲੳ')
def wl(L): return [(w['word'],w['start'],w['end']) for w in L['words'] if not is_marker(w['word'])]
out=[]
for a in angs:
    LV=json.load(open(f'{G}/live/ang{a}.v5.json'))['lines']; NO=json.load(open(f'{G}/{RUN}/ang{a}.v5.json'))['lines']
    try: P=json.load(open(f'{PH}/ang{a}.json'))
    except Exception: P=None
    F=cfg.feat(a); vo=F.voiced
    for i,(l1,l2) in enumerate(zip(LV,NO)):
        if (a,i+1) in marked: continue
        lv,no=wl(l1),wl(l2)
        if len(no)<2 or len(lv)!=len(no): continue
        ph=P[i] if P and i<len(P) and P[i] and len(P[i])==len(no) else None
        text=l1.get('text','')
        syl=[max(1,sum(sylrange(w[0]))/2) for w in no]; d=[w[2]-w[1] for w in no]
        pace=np.median([x/s for x,s in zip(d,syl)])
        sig=[]; kinds=set()
        for k,w in enumerate(no):
            r=d[k]/syl[k]/pace
            if r<.4 or r>2.5: sig.append(('len',k,round(r,2)))
            ch=w[0][0]
            if k>0 and ch in SOFTC: kinds.add('soft')
            if ch in IVC: kinds.add('vowel')
            if w[0].rstrip('.;,')[-1:] in ('ੁ','ਿ'): kinds.add('final ੁ/ਿ')
            # breath inside a word
            i0,i1=int(w[1]*100),int(w[2]*100); m=vo[i0:i1]
            if len(m)>20:
                dd=np.diff(np.r_[1,m.astype(int),1]); s=np.nonzero(dd==-1)[0]; e=np.nonzero(dd==1)[0]
                if any((y-x)>=15 and x>3 and y<len(m)-3 for x,y in zip(s,e)): sig.append(('breath',k,0)); kinds.add('breath inside')
            if d[k]>2.2: kinds.add('long hold')
            if k>0:
                if ph and abs(ph[k][1]-w[1])>.15 and abs(lv[k][1]-w[1])<.02: sig.append(('ph',k,round(ph[k][1]-w[1],2)))
                if w[0].startswith('ਹ'): kinds.add('ਹ')
                if w[1]-no[k-1][2]<.03: kinds.add('one breath') if ch in SOFTC|IVC else None
        ws=[w[0].rstrip('.;,') for w in no]
        if any(c>1 for c in collections.Counter(ws).values()) or ('ਆਪੇ' in ws and 'ਆਪਿ' in ws): kinds.add('repeat')
        if i==0 or 'ਮਹਲਾ' in text or 'ਸਲੋਕ' in text or 'ਰਾਗੁ' in text: kinds.add('title/first')
        # unowned voiced stretch
        t0,t1=no[0][1],no[-1][2]; i0,i1=int(t0*100),int(t1*100); m=vo[i0:i1].astype(int)
        dd=np.diff(np.r_[0,m,0]); s=np.nonzero(dd==1)[0]; e=np.nonzero(dd==-1)[0]
        for x,y in zip(s,e):
            x0,y0=(x+i0)/100,(y+i0)/100
            if y0-x0<.15: continue
            ov=max(min(y0,w[2])-max(x0,w[1]) for w in no)
            if ov<.5*(y0-x0): sig.append(('unowned',-1,round(y0-x0,2)))
        moved=any(abs(u[1]-v[1])>.05 or abs(u[2]-v[2])>.05 for u,v in zip(lv,no))
        if sig or 'ਹ' in kinds: out.append(dict(a=a,l=i+1,sig=sig,kinds=sorted(kinds),moved=moved,soft=(a,i+1) in soft,text=text))
json.dump(out,open(os.environ.get('OUTF','/home/claude/aud/risk.json'),'w'),ensure_ascii=False)
c=collections.Counter(s[0] for o in out for s in o['sig']); print(len(out),c)
