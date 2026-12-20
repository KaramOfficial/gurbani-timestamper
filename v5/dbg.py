import sys,json,math
sys.path.insert(0,'/home/user/gurbani-timestamper/lib'); sys.path.insert(0,'/home/user/gurbani-timestamper')
import v5align as V, detect_ic, numpy as np
from rules import get_rules
W='/tmp/claude-0/s/362291859408/scratchpad/work'
a=int(sys.argv[1]); li=int(sys.argv[2])-1
d=json.load(open(f'/home/user/karamofficial/gurbani-checker/data/backup/v4-files/ang{a}.v4.json'))
wav=V.load_audio(f'{W}/audio/ang{a}.mp3')
sess=detect_ic.make_session('/tmp/claude-0/s/362291859408/scratchpad/model/indicconformer-pa-ctc-fp32.onnx')
F=V.Features(wav)
L=d['lines'][li]; sg=V.sung_forms(L['words'],get_rules('sggs'))
sp=[k for k,x in enumerate(L['words']) if not V.is_marker(x['word'])]
t0,t1=float(sys.argv[3]),float(sys.argv[4])
ws=[L['words'][k] for k in sp]; sung=[sg[k] for k in sp]
if len(sys.argv)>7:
    N=d['lines'][li+1]; ws=ws+[N['words'][0]]; sung=sung+[V.sung_forms(N['words'],get_rules('sggs'))[0]]
Lx=V.Line(F,sess,ws,sung,F.i(t0),F.i(t1),[x['start'] for x in ws],[x['end'] for x in ws],[False]*(len(ws)-1)+[True],float(sys.argv[5]),V.W)
def comp(k,s,e):
    a_=np.array([int(round(s/V.HOP))-Lx.a0]); dd=int(round(e/V.HOP))-Lx.a0-int(a_[0])
    w=Lx.w; A=(a_/Lx.ratio).astype(int); B=np.ceil((a_+dd)/Lx.ratio).astype(int)
    let=Lx.ctc[k][A,np.clip(B-A,1,Lx.ctc[k].shape[1]-1)][0]
    return round(float(Lx.span(k,a_,dd)[0]),1), round(float(let),1)
segs=json.loads(sys.argv[6])
for name,seg in segs.items():
    tot=0
    for k,(s,e) in enumerate(seg):
        sc,let=comp(k,s,e); tot+=sc; print(name,sung[k],s,e,'span',sc,'letter',let)
    print(name,'TOTAL',round(tot,1))

st,en,tot,_,_=Lx.search(); print('search', [(round((Lx.a0+a)*V.HOP,2),round((Lx.a0+b)*V.HOP,2)) for a,b in zip(st,en)], round(tot,1))
