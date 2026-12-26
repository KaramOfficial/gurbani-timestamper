"""The two passes that run after onsets.py's main loop, over whole lines, in this order (round r5):
  1. sgap_pass   a ਸ/ਛ word touching the word before starts where its hiss leaves a short silence (Karam, 1370 on t84)
  2. vstart_pass a word opening on a vowel after a held vowel starts where the sound rises out of the dip (1374:12 on t86)
They only move a word's start and the end of the word before; neither reads anything the other or the main loop
leaves behind except those two cuts, and they run after it, so applying them to saved round 4 output gives the
same result as running onsets.py from the start (checked on the development Angs)."""
from sgap import sgap
from vstart import vstart,opens_vowel
from phon import sounds
from markers import is_marker
VS={'a','aa','i','ii','e','ai','u','uu','o','au'}
def ends_held_vowel(w):
    x=sounds(w); return bool(x) and x[-1][0] in VS and not x[-1][1]
STOPS={'T','Th','D','Dh'}
def stop_after_vowel(w):
    """A vowel word whose next sound is a stop (ਆਪਿ, ਇਕ, ਅਧਾਰਾ): the stop's closure is a dip of its own just after the
    vowel, so a dip there doesn't mark where the word starts (Japji ਜਾਣੈ ਆਪੁ: the ਆ was before the dip)."""
    x=sounds(w); return len(x)>1 and x[1][0] in STOPS
def words(L): return [w for w in L['words'] if not is_marker(w['word'])]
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
def bani_lines(D):
    G=[{'lines':D.get('head_lines') or []}]+(D.get('sections') or [])+(D.get('paudis') or [])
    return G,[L for S in G for L in S.get('lines') or []]
