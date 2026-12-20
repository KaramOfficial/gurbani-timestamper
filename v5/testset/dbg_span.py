import sys,json,pickle,math,numpy as np
sys.path.insert(0,'/home/claude/gurbani-timestamper/lib'); sys.path.insert(0,'/home/claude/gurbani-timestamper')
import v5align as V, detect_ic
from rules import get_rules
a,ln=int(sys.argv[1]),int(sys.argv[2]); hyps=json.loads(sys.argv[3])  # list of [ [k,start,end],... ] per hypothesis
d=json.load(open(f'/home/claude/karamofficial/gurbani-checker/data/backup/v4-files/ang{a}.v4.json'))
F=pickle.load(open(f'cache/ang{a}.feat.pkl','rb'))
sess=detect_ic.make_session('model/indicconformer-pa-ctc-fp32.onnx')
cap={}
orig=V.Line.search
def search(self):
    cap['L']=self; return orig(self)
V.Line.search=search
sub=dict(d); sub['lines']=[L if i+1==ln else dict(L,words=[]) for i,L in enumerate(d['lines'])]
o,r=V.align_job(sub,F.wav,sess,get_rules('sggs'),F=F)
L=cap['L']; w=L.w
def parts(k,a_,d_):
    b_=a_+d_
    A=int(a_/L.ratio); B=int(math.ceil(b_/L.ratio)); dm=max(1,min(B-A,L.ctc[k].shape[1]-1))
    letter=L.ctc[k][min(A,L.ctc[k].shape[0]-1),dm]
    sec=d_*V.HOP; rr=math.log(sec/L.exp[k]); sg=L.sig_long[k] if rr>0 else w['sig_short']; dur=-w['dur']*rr*rr/(2*sg*sg)
    cut=L.qsk[k][min(a_,L.T-1)]+L.qe[min(b_,L.T-1)]
    v4=0
    if L.v4s[k] is not None: v4+=w['v4']*math.exp(-((a_-L.v4s[k])*V.HOP/w['v4_s'])**2)
    if L.v4e[k] is not None: v4+=w['v4']*math.exp(-((b_-L.v4e[k])*V.HOP/w['v4_s'])**2)
    tot=float(L.span(k,np.array([a_]),d_)[0])
    return dict(letter=round(float(w['letter']*letter),2),dur=round(dur,2),cut=round(float(cut),2),v4=round(v4,2),total=round(tot,2),exp=round(float(L.exp[k]),2))
for h in hyps:
    print('--')
    for k,s,e in h:
        a_=int(round(s/V.HOP))-L.a0; d_=int(round((e-s)/V.HOP))
        print(L.words[k]['word'],s,e,parts(k,a_,d_))
    # gap between
