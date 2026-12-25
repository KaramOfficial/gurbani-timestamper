"""Start of a word that opens on a vowel (ਅ ਆ ਇ ਈ ਉ ਊ ਏ ਐ ਓ ਔ) after a word ending in a vowel (Karam on t86,
1374:12 ਲੇਇ|ਉਸਾਸ played "eusaas": the cut sat in the middle of ਇ's held vowel, the ਉ comes after a short dip).
When the cut sits in steady sound and a clear dip (silence or breath, 12 dB or more below the sound at the cut)
lies within 0.35 s after it, the word starts where the sound rises again out of the dip (halfway back to the
vowel's level). None when there is no such dip, or the cut is already at one."""
import numpy as np
VOW=set(chr(c) for c in range(0x0A05,0x0A15))-{chr(0x0A0B),chr(0x0A0C),chr(0x0A0D),chr(0x0A0E),chr(0x0A11),chr(0x0A12)}
def opens_vowel(word): return bool(word) and word[0] in VOW
def vstart(F,s,ws,we,ne=None):
    si=int(round(s*100)); lo=max(int(round(ws*100))+20,si+5); hi=min(int(round(we*100))-20,si+35)
    if hi-lo<6: return None
    v=F.v; here=float(np.median(v[max(0,si-3):si+4]))
    if float(v[max(0,si-5):si+6].min())<=here-6: return None          # the cut is already at a dip
    best=None
    for j in range(lo,hi):
        if v[j]>here-12 or not (F.sil[j] or F.breath[j] or F.quiet[j]) or F.hiss[j]: continue
        if v[j]>v[j-1] or v[j]>v[j+1]: continue                          # local bottom
        if best is None or abs(j-si)<abs(best-si): best=j
    if best is None: return None
    a=best; b=best                                                        # the whole dip: its quiet run, deepest frame
    while a-1>=lo and v[a-1]<=here-12 and not F.voiced[a-1]: a-=1
    while b+1<hi+15 and v[b+1]<=here-12 and not F.voiced[b+1] and not F.hiss[b+1]: b+=1
    best=a+int(np.argmin(v[a:b+1]))
    lvl=float(np.median(v[best+3:best+15])); half=(float(v[best])+lvl)/2
    r=best
    while r<best+15 and v[r]<half: r+=1
    if sum(F.voiced[r:r+8])<4 or not F.voiced[r:r+4].any() or F.hiss[r:r+6].any(): return None   # straight into a vowel
    return r/100
