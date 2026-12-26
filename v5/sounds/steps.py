"""The passes that run after onsets.py's main loop, over whole lines, in this order:
  0. unsung_pass a title number the granth rules leave unsung holds no time (Ang 23:21 ਘਰੁ ਦੂਜਾ ੨, Karam; the five
                 ਸਵਈਏ ਮਹਲੇ … ਕੇ N titles, Vishraam Pothi: "N ਅੰਕ ਨਹੀਂ ਪੜੑਨਾ"); added after round r5
  1. sgap_pass   a ਸ/ਛ word touching the word before starts where its hiss leaves a short silence (Karam, 1370 on t84)
  2. vstart_pass a word opening on a vowel after a held vowel starts where the sound rises out of the dip (1374:12 on t86)
They only move a word's start and the end of the word before; neither reads anything the other or the main loop
leaves behind except those two cuts, and they run after it, so applying them to saved round 4 output gives the
same result as running onsets.py from the start (checked on the development Angs)."""
from sgap import sgap
from vstart import vstart,opens_vowel
from phon import sounds
from markers import is_marker
from refine import silent
import os as _os,sys as _sys
_sys.path.insert(0,_os.path.abspath(_os.path.join(_os.path.dirname(__file__),'..','..')))
from rules.sggs import spoken_form
VS={'a','aa','i','ii','e','ai','u','uu','o','au'}
def ends_held_vowel(w):
    x=sounds(w); return bool(x) and x[-1][0] in VS and not x[-1][1]
STOPS={'T','Th','D','Dh'}
def stop_after_vowel(w):
    """A vowel word whose next sound is a stop (ਆਪਿ, ਇਕ, ਅਧਾਰਾ): the stop's closure is a dip of its own just after the
    vowel, so a dip there doesn't mark where the word starts (Japji ਜਾਣੈ ਆਪੁ: the ਆ was before the dip)."""
    x=sounds(w); return len(x)>1 and x[1][0] in STOPS
def words(L): return [w for w in L['words'] if not silent(w)]
def sgap_pass(F,lines,key,log):
    n=0
    for li,L in enumerate(lines):
        W=words(L)
        for k in range(1,len(W)):
            w=W[k]; s=w['start']; pe=W[k-1]['end']
            if w['word'][:1] in 'ਸਛ' and s-pe<.25:
                t=sgap(F,s,W[k-1]['start'])
                if t is None: continue
                log.append([key,li+1,W[k-1]['word'],w['word'],'s-gap',s,t]); w['start']=round(t,2); n+=1
                if W[k-1]['end']>t or s-pe<=.06: W[k-1]['end']=round(t,2)
    return n
def vstart_pass(F,lines,key,log):
    n=0
    for li,L in enumerate(lines):
        W=words(L)
        for k in range(1,len(W)):
            w=W[k]; s=w['start']; pe=W[k-1]['end']
            if opens_vowel(w['word']) and not stop_after_vowel(w['word']) and s-pe<.25 and ends_held_vowel(W[k-1]['word']):
                t=vstart(F,s,W[k-1]['start'],w['end'])
                if t is None or abs(t-s)<.05: continue
                log.append([key,li+1,W[k-1]['word'],w['word'],'vowel',s,t]); n+=1
                w['start']=round(t,2)
                if W[k-1]['end']>=s-.06: W[k-1]['end']=round(t,2)
    return n
DIGITS=set('੦੧੨੩੪੫੬੭੮੯')
def unsung_digit(ws,k):
    """True for a token the reading layer says is not read (rules/reading.annotate marks it read=False)."""
    return ws[k].get('read') is False
def unsung_pass(F,lines,key,log):
    """Since 26 Dec the reading layer (rules/reading.py) runs in v5align, so a fresh run gives unread tokens no
    time and this pass finds nothing; it stays as the check and repair for output saved before that (round 4's
    v6fast files that r5_apply starts from). Returns how many it repaired.
    An unsung title number gets no time. The model gave it the tail of the word before (ਕੇ held long, or the
    second half of ਦੂਜਾ), or, where the voiced stretch is a word of its own, it pushed the words before it one word
    left (1392:27: ਤੀਜੇ's last vowel was given to ਕੇ). The word before takes the number's time; if that word's start
    then sits inside unbroken singing while a break followed by a fresh onset lies just after it, the start moves to
    that onset and the word before it ends at the break. The number keeps zero length at the word's end."""
    from rules.reading import annotate
    annotate({'lines':lines},'sggs',stem=f'ang{key}' if isinstance(key,int) else key)
    n=0; fr=lambda t:int(round(t*100))
    for li,L in enumerate(lines):
        ws=L['words']
        for k in range(1,len(ws)):
            if not unsung_digit(ws,k): continue
            if ws[k]['end']-ws[k]['start']<=0.005: continue  # already holds no time (v5align with the reading layer)
            d=ws[k]; d.pop('sung',None)
            j=k-1
            while j>=0 and is_marker(ws[j]['word']): j-=1
            if j<0: continue
            p=ws[j]; ds,de=d['start'],d['end']
            if de-ds>0.02 and abs(ds-p['end'])<0.1:
                v=F.voiced[fr(ds):fr(de)]
                if len(v) and v.mean()>=0.5:
                    old=(p['start'],p['end']); p['end']=round(de,2)
                    i=j-1
                    while i>=0 and is_marker(ws[i]['word']): i-=1
                    s0=fr(p['start'])
                    if i>=0 and F.voiced[max(0,s0-5):s0+5].mean()>=0.8:
                        hi=min(fr(p['end']),s0+int(0.6*(fr(p['end'])-s0)))
                        seg=F.voiced[s0:hi]; t=None
                        for q in range(len(seg)-6):
                            if not seg[q:q+6].any():              # a break of 60 ms or more
                                r=q
                                while r<len(seg) and not seg[r]: r+=1
                                if r<len(seg):
                                    o=lambda x: F.hiss[s0+x] or F.burst[s0+x]
                                    h=r
                                    z=[x for x in range(max(q,r-10),r) if o(x)]   # the consonant's burst or hiss
                                    if z:
                                        h=z[-1]
                                        while h>q and o(h-1): h-=1
                                    t=((s0+q)/100,(s0+h)/100)
                                break
                        if t:
                            ws[i]['end']=round(t[0],2); p['start']=round(t[1],2)
                    log.append([key,li+1,p['word'],d['word'],'unsung',list(old),[p['start'],p['end']]]); n+=1
            d['start']=d['end']=p['end']
    return n
def bani_lines(D):
    G=[{'lines':D.get('head_lines') or []}]+(D.get('sections') or [])+(D.get('paudis') or [])
    return G,[L for S in G for L in S.get('lines') or []]
