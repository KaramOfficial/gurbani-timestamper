"""The owner's checked words, as constraints on what a tap should play.

Source: the `marks` collection of the two checker pages
("New timestamper: test lines", "...: harder lines"), 19 Dec.
Each mark was made while listening to the page's tap slice of the
"new" timings:  from max(s-0.05, min(s, prev_end)) to min(e+0.22, max(e, next_start)).
Marks saved before 16:37:54Z were made with the old playback, which
played every slice 50 ms early, so the slice actually heard is shifted.

Meaning per mark (the note wins where the chip disagrees):
  right        the heard slice sounds right: start within 0.08 s, end within -0.05/+0.20 s
  right_start  only the start was judged right (owner unsure)
  end_later    the heard slice cut the word: the word's sound runs past the heard end
  start_later  the heard slice began inside the previous word
  start_earlier the heard slice began after the word had started
Two notes are left out as ambiguous (92/10 ਰਹਾਉ "cut a bit earlier than it
should" next to ਦੂਜਾ "starts a bit earlier": one could not tell which way).
"""
import json, re, unicodedata
FIXED_AT = '2026-12-19T16:37:54Z'
MEANING = {
 (144,36,1):'right',(144,36,2):'right',
 (208,18,3):'end_later',(208,18,4):'start_later',(208,18,5):'start_later',
 (242,1,1):'right',(242,1,2):'right',
 (273,48,3):'end_later',(296,30,0):'end_later',(368,2,5):'right',
 (377,25,0):'end_later',(377,25,1):'start_later',(377,25,3):'right_start',
 (594,11,0):'end_later',(594,11,1):'start_later',
 (77,11,4):'end_later',(77,11,5):'start_later',
 (77,2,0):'end_later',(77,2,1):'start_later',(77,9,3):'end_later',
 (92,10,0):'end_later',(92,10,1):'start_later',
 (96,24,0):'end_later',(96,24,1):'start_later',(96,24,2):'right',(96,24,4):'right',(96,24,5):'right',
 (96,28,7):'end_later',
 (99,12,1):'end_later',(99,12,2):'end_later',(99,12,3):'start_later',(99,12,7):'right',(99,12,8):'start_later',
 (1,13,6):'right',(1,13,7):'start_earlier',
}
TOL_S=0.10; TOL_E_EARLY=0.06; TOL_E_LATE=0.20

def bare(s): return ''.join(c for c in unicodedata.normalize('NFC',s) if c not in '।॥;:,.·—-() ')

def slice_of(ws, k):
    """The tap slice of word k in a list of (word,start,end)."""
    w=ws[k]; s,e=w[1],w[2]
    a=s-0.05; b=e+0.22
    if k+1<len(ws): b=min(b,max(e,ws[k+1][1]))
    if k>0: a=max(a,min(s,ws[k-1][2]))
    return a,b

def load_marks(marks_files, pages):
    """pages: {(ang,line): new word list from the page}; returns constraint list."""
    out=[]
    for f in marks_files:
        for l in open(f):
            i=l.find('{')
            if i<0: continue
            try: o=json.loads(l[i:])
            except Exception: continue
            m=o.get('data',o)
            key=(m['ang'],m['line'],m['k'])
            kind=MEANING.get(key)
            if kind is None: continue
            ws=list(pages[(m['ang'],m['line'])])
            # the mark keeps the timings it was made on; if the page was
            # re-timed since, splice them in and assume joined neighbours
            if abs(ws[m['k']][1]-m['start'])>0.005 or abs(ws[m['k']][2]-m['end'])>0.005:
                a,b=m['start'],m['end']
            else:
                a,b=slice_of(ws,m['k'])
            shift=0.05 if m['at']<FIXED_AT else 0.0
            out.append(dict(ang=m['ang'],line=m['line'],k=m['k'],word=m['word'],kind=kind,
                            heard=(round(a-shift,3),round(b-shift,3)),tags=m['tags'],note=m['note'],old_playback=shift>0))
    return out

def spoken(data, line):
    from markers import is_marker
    return [(w['word'],w['start'],w['end']) for w in data['lines'][line-1]['words'] if not is_marker(w['word'])]

def locate(ws, word, near):
    c=[j for j,w in enumerate(ws) if bare(w[0])==bare(word)]
    return min(c,key=lambda j:abs(ws[j][1]-near)) if c else None

def check(c, data):
    ws=spoken(data,c['line'])
    j=locate(ws,c['word'],c['heard'][0])
    if j is None: return None,None
    a,b=slice_of(ws,j); ha,hb=c['heard']; k=c['kind']
    if k=='right': ok=abs(a-ha)<=TOL_S and hb-TOL_E_EARLY<=b<=hb+TOL_E_LATE
    elif k=='right_start': ok=abs(a-ha)<=TOL_S
    elif k=='end_later': ok=b>hb+0.01
    elif k=='start_later': ok=a>ha+0.01
    elif k=='start_earlier': ok=a<ha-0.01
    return ok,(round(a,2),round(b,2))
