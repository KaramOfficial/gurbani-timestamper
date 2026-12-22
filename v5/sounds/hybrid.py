import json,os,glob,shutil,sys,numpy as np
sys.path[:0]=['/home/claude/gurbani-timestamper/lib','/home/claude/scr']
from markers import is_marker
TH=float(sys.argv[2]); D=f'/home/claude/gts_work/{sys.argv[1]}'; os.makedirs(D,exist_ok=True)
import strip as S, v5align as V
n=m=0
for f in glob.glob('/home/claude/ph/out/ang*.json'):
    a=int(os.path.basename(f)[3:-5]); P=json.load(open(f))
    if len(sys.argv)>3: F=S.F_(a); snd=F.voiced|F.hiss
    d=json.load(open(f'/home/claude/gts_work/live/ang{a}.v5.json'))
    def snap_start(t):  # first sound at or after t-0.05, going back over hiss
        j=int(round(t/V.HOP)); lo=j-8
        while j>lo and snd[j-1]: j-=1
        return round(j*V.HOP,2)
    def snap_end(t):
        j=int(round(t/V.HOP)); hi=j+8
        while j<hi and j<len(snd) and snd[j]: j+=1
        return round(j*V.HOP,2)
    for L,p in zip(d['lines'],P):
        if not p: continue
        ws=[w for w in L['words'] if not is_marker(w['word'])]
        if len(ws)!=len(p) or any(x[1] is None for x in p): continue
        for w,x in zip(ws,p):
            for k,j,sn in (('start',1,snap_start),('end',2,snap_end)):
                n+=1
                if abs(w[k]-x[j])>TH: w[k]=sn(x[j]) if len(sys.argv)>3 else x[j]; m+=1
        for u,v in zip(ws,ws[1:]):
            if v['start']<u['end']: v['start']=u['end']
    json.dump(d,open(f'{D}/ang{a}.v5.json','w'),ensure_ascii=False)
    r=f'/home/claude/gts_work/live/ang{a}.v5.rep.json'
    if os.path.exists(r): shutil.copy(r,f'{D}/ang{a}.v5.rep.json')
print('cuts',n,'taken from new',m)
