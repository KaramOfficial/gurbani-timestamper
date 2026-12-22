import json,sys,numpy as np,collections
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import cfg
import v5align as V
from phon import sounds
VOW={'a','aa','i','u','e','ai','o','au'}
def sylrange(word):
    s=sounds(word); req=sum(1 for x,o in s if x in VOW and not o); opt=sum(1 for x,o in s if x in VOW and o)
    return req,req+opt
def crests(F,t0,t1,prom=4.0,gap=0.06,mn=0.06):
    """voiced runs split at pauses and at level dips of prom dB: list of (start,end,dip_start_before) in s"""
    i0,i1=int(round(t0/V.HOP)),int(round(t1/V.HOP)); vo=F.voiced[i0:i1]; lv=np.convolve(F.v[i0:i1],np.ones(3)/3,'same')
    d=np.diff(np.r_[0,vo.astype(int),0]); runs=list(zip(np.nonzero(d==1)[0],np.nonzero(d==-1)[0])); R=[]
    for x,y in runs:
        if R and x-R[-1][1]<=gap/V.HOP: R[-1][1]=y
        else: R.append([x,y])
    out=[]
    for x,y in R:
        if (y-x)*V.HOP<mn: continue
        seg=lv[x:y]; cuts=[x]
        # local minima with prominence
        j=x+3
        while j<y-3:
            if lv[j]<=lv[j-1] and lv[j]<=lv[j+1]:
                lm=lv[cuts[-1]:j].max() if j>cuts[-1] else lv[j]; rm=lv[j:y].max()
                # right max: within next 0.4 s
                rm=lv[j:min(y,j+40)].max(); lm=lv[max(cuts[-1],j-40):j].max()
                if min(lm,rm)-lv[j]>=prom and (j-cuts[-1])*V.HOP>=mn and (y-j)*V.HOP>=mn:
                    # falling edge: last frame before j where level within 1.5 dB of left max
                    k=j
                    while k>cuts[-1]+1 and lv[k-1]<lm-1.5: k-=1
                    cuts.append(j); out.append(None); out[-1]=('dip',k,j)
            j+=1
        out.append(('run',x,y,cuts))
    # flatten into crest list [(s,e,kind_before,dipstart)]
    C=[]
    for item in [o for o in out if o and o[0]=='run']:
        _,x,y,cuts=item; b=cuts+[y]
        for q in range(len(b)-1):
            C.append([(i0+b[q])*V.HOP,(i0+b[q+1])*V.HOP,'pause' if q==0 else 'dip'])
    dips={}
    for o in out:
        if o and o[0]=='dip': dips[round((i0+o[2])*V.HOP,2)]=round((i0+o[1])*V.HOP,2)
    for c in C:
        if c[2]=='dip': c.append(dips.get(round(c[0],2),c[0]))
        else: c.append(c[0])
    return C
if __name__=='__main__':
    from data import lines
    A=lines()
    for prom in (3,4,5,6):
        ok=tot=0; R=collections.Counter()
        for (a,l),v in A.items():
            if v['cuts'] is not None: continue
            ws=v['words']; F=S.F_(a)
            if ws[0][1]<0.2 or ws[-1][2]*100>len(F.v): continue
            C=crests(F,ws[0][1]-.2,ws[-1][2]+.2,prom)
            for w,s,e in ws:
                n=sum(1 for c in C if s-.03<=(c[0]+c[1])/2<=e+.03)
                lo,hi=sylrange(w); tot+=1; ok+= lo<=n<=hi; R[n-hi if n>hi else (n-lo if n<lo else 0)]+=1
        print(prom,ok,tot,sorted(R.items()))
