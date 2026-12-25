"""ਸ word that touches the word before (Karam on t84, 1370:27 ਜਿਉ|ਸੋਨ and 1370:28 ਗਾਡਿਓ|ਸੋਝਾਈ):
the singer leaves a short silence, then the ਸ hiss runs into the vowel. The ਸ starts where the hiss leaves the silence."""
import os
SGAP=os.environ.get('SGAP','1')=='1'
def sgap(F,s,ws):
    """Start of a ਸ word that touches the word before: a silence of 0.03 s or more within 0.3 s before the cut,
    then hiss from the silence's end up to the cut (at least 0.06 s, 70% of its frames hiss). None if not so."""
    si=int(round(s*100)); lo=max(int(round(ws*100))+15,si-30)
    j=si-1; end=None
    while j>=lo:
        if F.sil[j] and F.sil[j-1] and F.sil[j-2]: end=j+1; break
        j-=1
    if end is None: return None
    span=range(end,si-1)
    if len(span)<6 or si-end<8: return None
    if sum(1 for q in span if F.hiss[q])<.7*len(span): return None
    if any(F.voiced[q] for q in range(end,end+4)): return None
    return end/100
