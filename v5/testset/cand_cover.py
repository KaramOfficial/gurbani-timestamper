import json,pickle,sys,numpy as np,collections
sys.path[:0]=['/home/claude/gurbani-timestamper/lib','/home/claude/gurbani-timestamper']
import candidates as CD
O=json.load(open('/home/claude/testset/original.json'))
from markers import is_marker
tot=0; hit=collections.Counter(); nb=0; dens=[]; miss=[]
for e in O:
    F=pickle.load(open(f"/home/claude/work/cache/ang{e['ang']}.feat.pkl",'rb'))
    W=[w for w in e['new'] if not is_marker(w[0])]
    lo,hi=int(W[0][1]/0.01)-50,int(W[-1][2]/0.01)+50
    C=CD.candidates(F,lo,hi, float(sys.argv[1]) if len(sys.argv)>1 else 1.0)
    keys=np.array(sorted(C)); dens.append(len(keys)/((hi-lo)*0.01))
    for kind,t in [(k,x) for w in W for k,x in (('start',w[1]),('end',w[2]))]:
        i=int(round(t/0.01)); nb+=1
        near=keys[np.abs(keys-i)<=5]
        if len(near):
            hit['any']+=1
            for j in near:
                for ty in C[j]: hit[ty]+=0
            types=set(ty for j in near for ty in C[j]); 
            for ty in types: hit[ty]+=1
        else: miss.append((e['ang'],e['line'],kind,t))
print('boundaries',nb,'within 50 ms of a candidate',hit['any'],f"{hit['any']/nb:.0%}",'candidates per second',round(float(np.mean(dens)),1))
print({k:v for k,v in hit.items() if k!='any'})
print('misses',miss[:30])
