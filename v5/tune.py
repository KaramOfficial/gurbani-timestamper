"""Score weight configs on the checked lines only. Usage: python3 tune.py configs.json out.json
configs: list of weight dicts. Reports per-config: marks passed, overrides within 50 ms, split train/held."""
import sys,json,os,time
sys.path.insert(0,'/home/user/gurbani-timestamper/lib'); sys.path.insert(0,'/home/user/gurbani-timestamper')
W='/tmp/claude-0/s/362291859408/scratchpad/work'; sys.path.insert(0,W)
import v5align as V, detect_ic
from rules import get_rules
from score import C
from verdicts import check
V.CACHE={}
HELD={96,99,296,594,368}
def held(ang,line): return ang in HELD or (ang==196 and line>=27)
ov=json.load(open('/home/user/gurbani-timestamper/overrides/ang196.json'))
need={}
for c in C: need.setdefault(c['ang'],set()).add(c['line'])
for ln,_,_ in ov: need.setdefault(196,set()).add(ln)
sess=detect_ic.make_session('/tmp/claude-0/s/362291859408/scratchpad/model/indicconformer-pa-ctc-fp32.onnx')
R=get_rules('sggs')
data={}
for a in need:
    d=json.load(open(f'/home/user/karamofficial/gurbani-checker/data/backup/v4-files/ang{a}.v4.json'))
    wav=V.load_audio(f'{W}/audio/ang{a}.mp3')
    keep=set()
    for l in need[a]: keep|={l-1,l,l+1}
    sub=dict(d); sub['lines']=[L if i+1 in keep else {'words':[]} for i,L in enumerate(d['lines'])]
    data[a]=(sub,wav,V.Features(wav))
cfgs=json.load(open(sys.argv[1])); res=[]
for cfg in cfgs:
    t=time.time(); outs={}
    for a,(sub,wav,F) in data.items():
        outs[a],_=V.align_job(sub,wav,sess,R,w=cfg,F=F)
    r={'cfg':cfg,'train':[0,0],'held':[0,0],'fails':[]}
    for c in C:
        ok,_=check(c,outs[c['ang']]); s='held' if held(c['ang'],c['line']) else 'train'
        r[s][1]+=1; r[s][0]+=bool(ok)
        if not ok: r['fails'].append(f"{c['ang']}/{c['line']} {c['word']}")
    for ln,wp,ns in ov:
        for x in outs[196]['lines'][ln-1]['words']:
            if x['word'].startswith(wp) and x['start'] is not None:
                ok=abs(x['start']-ns)<=0.05; s='held' if held(196,ln) else 'train'
                r[s][1]+=1; r[s][0]+=ok
                if not ok: r['fails'].append(f"196/{ln} {wp} {x['start']-ns:+.2f}")
                break
    r['sec']=round(time.time()-t); res.append(r)
    print(json.dumps(cfg),'train',r['train'],'held',r['held'],r['sec'],'s',flush=True)
json.dump(res,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
