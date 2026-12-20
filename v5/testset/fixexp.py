import sys, json, os, pickle
REPO='/home/claude/gurbani-timestamper'; sys.path[:0]=[REPO+'/lib',REPO]
import v5align as V, detect_ic
from rules import get_rules
WK='/home/claude/work'; V4D='/home/claude/karamofficial/gurbani-checker/data/backup/v4-files'
_o=V._posteriors; CUR={}
def cached(sess,wav,t0,t1):
    p=f"{WK}/cache/ang{CUR['a']}_{t0:.2f}_{t1:.2f}.pkl"
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    r=_o(sess,wav,t0,t1); pickle.dump(r,open(p,'wb')); return r
V._posteriors=cached
wj=json.loads(os.environ.get('WJ','{}')); REF=os.environ.get('REF','s1')
sess=detect_ic.make_session(WK+'/model/indicconformer-pa-ctc-fp32.onnx')
R=get_rules('sggs'); out=[]
for spec in open(WK+'/specs.txt').read().split():
    a,ls=spec.split(':'); a=int(a); lines=[int(x) for x in ls.split(',')]
    CUR['a']=a
    d=json.load(open(f'{V4D}/ang{a}.v4.json'))
    F=pickle.load(open(f'{WK}/cache/ang{a}.feat.pkl','rb'))
    prev=[json.load(open(f'{V4D}/ang{b}.v4.json')) for b in range(a-1,max(0,a-15),-1)]
    refr=V.find_refrains(d,prev); d,reps=V.plan_repeats(d,R); refr.update(reps)
    log={}
    mv=V.fix_line_cuts(d,sess,R,F,w=wj,only={x for l in lines for x in (l-3,l-2,l-1)},skip=set(refr),log=log)
    rp=f'{WK}/out/{REF}/ang{a}.json'
    ref={r['line']:r for r in json.load(open(rp))['rep']['lines'] if r} if os.path.exists(rp) else {}
    for li,g in log.get('_gain',{}).items():
        # reference cut: next line's first word start in REF if that line was run
        nl=li+2; rc=ref[nl]['words'][0]['start'] if nl in ref else (ref[li+1]['words'][-1]['end'] if li+1 in ref else None)
        c=mv.get(li)
        print(a,li+1,'->',nl,'v4cut',  'new', c, 'gain',g,'ref',rc, 'ACCEPT' if c else 'reject')
