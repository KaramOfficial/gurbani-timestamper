import json,sys,os,re,collections
sys.path[:0]=['/home/claude/gurbani-timestamper/v5/sounds','/home/claude/gurbani-timestamper/lib']
from phon import sounds; from markers import is_marker
G='/home/claude/gts_work'
marked={tuple(x) for x in json.load(open('/home/claude/aud/marked.json'))}
soft={(a,l,w1):(ne,ns,oe,os_) for a,l,w0,w1,oe,os_,ne,ns,k in json.load(open(f'{G}/x_m3.soft.json'))}
s25={(a,i+1) for a,i,_ in json.load(open('/home/claude/aud/s25.json'))}
def wl(L): return [(w['word'],w['start'],w['end']) for w in L['words'] if not is_marker(w['word'])]
VOW={'a','aa','i','u','e','ai','o','au'}
rows=[]
for f in sorted(os.listdir(f'{G}/audio_features_cache')):
    a=int(re.match(r'ang(\d+)',f).group(1))
    LV=json.load(open(f'{G}/live/ang{a}.v5.json'))['lines']; NO=json.load(open(f'{G}/x_noh/ang{a}.v5.json'))['lines']
    try: P=json.load(open(f'{G}/x_repo.ph/ang{a}.json'))
    except Exception: P=None
    for i,(x,y) in enumerate(zip(LV,NO)):
        if (a,i+1) in marked: continue
        lv,no=wl(x),wl(y)
        if len(lv)!=len(no): continue
        ph=P[i] if P and i<len(P) and P[i] and len(P[i])==len(no) else None
        for k in range(1,len(no)):
            w=no[k][0]
            if not w.startswith('ਹ'): continue
            gap=no[k][1]-no[k-1][2]; last=[s for s,o in sounds(no[k-1][0]) if not o]
            ctx='pause' if gap>.1 else ('vowel' if last and last[-1] in VOW else ('stop' if last and last[-1] in ('T','Th','D','Dh') else 'other'))
            mv=round(no[k][1]-lv[k][1],2); pd=round(ph[k][1]-no[k][1],2) if ph else None
            sf=soft.get((a,i+1,lv[k][0]))
            rows.append((a,i+1,no[k-1][0],w,ctx,mv,pd,round(sf[1]-lv[k][1],2) if sf else None,(a,i+1) in s25))
cat=collections.Counter()
A=[r for r in rows if abs(r[5])>.05]; B=[r for r in rows if abs(r[5])<=.05 and r[6] is not None and abs(r[6])>.1]; C=[r for r in rows if r[7] is not None and abs(r[5])<=.05]
print('ਹ boundaries',len(rows),'moved by own',len(A),'kept but sound match disagrees',len(B),'old step moves now at t65',len(C))
print('A',A[:40]); print('B',sorted(B,key=lambda r:-abs(r[6]))[:30]); print('C s25',[r for r in C if r[8]])
