import json,sys,os,numpy as np
sys.path[:0]=['/home/claude/ph','/home/claude/gurbani-timestamper/lib']
from data import lines, held; from markers import is_marker
A=lines(); G='/home/claude/gts_work'
def rw(d,a,l):
    p=f'{G}/{d}/ang{a}.v5.json'
    if not os.path.exists(p): p=f'{G}/live/ang{a}.v5.json'
    L=json.load(open(p))['lines'][l-1]
    return [(w['word'],w['start'],w['end']) for w in L['words'] if not is_marker(w['word'])]
E={}
for (a,l),v in A.items():
    ws=v['words']; cs=[(k,i) for k in range(len(ws)) for i in (1,2)] if v['cuts'] is None else [(k,1 if e=='s' else 2) for k,e in v['cuts'] if k<len(ws)]
    for d in sys.argv[1:]:
        P=rw(d,a,l)
        if len(P)!=len(ws): continue
        for k,i in cs: E.setdefault(d,{})[(a,l,k,i)]=abs(P[k][i]-ws[k][i])
lv=E['live']
for d in sys.argv[1:]:
    e=E[d]; ks=[k for k in e if k in lv]
    off=[k for k in ks if e[k]>.2]; reg=[k for k in ks if lv[k]<=.2 and e[k]>.2]
    print(f"{d:8s} cuts {len(ks)} off {len(off)} (tune {sum(1 for k in off if not held(k[:2]))} held {sum(1 for k in off if held(k[:2]))}) within50 {sum(1 for k in ks if e[k]<=.05)} worse-than-t65 {len(reg)} {sorted({k[:2] for k in reg})} off-lines {sorted({k[:2] for k in off})}")
if os.environ.get('W50'):
    for d in sys.argv[2:]:
        e=E[d]; w=[(k,round(lv[k],3),round(e[k],3)) for k in e if k in lv and lv[k]<=.05 and e[k]>.05]
        print(d,'within 50 ms in t65 but not here:',len(w),w)
