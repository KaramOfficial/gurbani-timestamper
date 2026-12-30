"""Listen page for round r8 (30 Dec): the first-syllable fix (firstsyl.py) on the words I'm least sure of, plus
two lines back from Karam's notes on the t92 page.
Strips: t92 (top) and my guess or the other version (lower). Two ticks, or one tick per version where a
choice between two cuts is the point; note box; hold a cut to move it."""
import json,sys,subprocess,numpy as np,copy,os
sys.path[:0]=['/home/claude/gurbani-timestamper/v5/audit','/home/claude/scr/kit','/home/claude/gurbani-timestamper/v5/sounds']
from common import *
import pagekit
N='/home/claude/gts_work/r7_full'; R6='/home/claude/gts_work/r6t'; OUT='/home/user/apage3'; N8='/home/claude/gts_work/r8_full'
def line(src,a,l): return json.load(open(f'{src}/ang{a}.v6fast.json'))['lines'][l-1]
def ws(L): return [[w['word'],w['start'],w['end']] for w in L['words'] if not is_marker(w['word'])]
HEADS={1:["The new fix: a short first syllable given back to its word","The timer had handed a word's first syllable (ਚ in ਚਖਾ) to the word before, at the silence of a stop inside the word. Top: live now (t92). Lower: the fix. These are the moves I'm least sure of: the Bani words the model's check had turned down on Dec 28, and Ang words after a final ੁ or ਿ."],
2:["Back from your notes on the t92 page","I read each strip again and set a guess."]}
E=[]
def add(part,a,l,now,guess,label,note,topLab=None,lowLab=None,choices=None,uid=None,where=None,audio=None,feat=None,text=None):
    G_=guess or now
    diff=[k for k in range(len(now)) if abs(now[k][1]-G_[k][1])>.005 or abs(now[k][2]-G_[k][2])>.005]
    t0=round(max(0.0,min(now[0][1],G_[0][1])-.3),2); t1=round(max(now[-1][2],G_[-1][2])+.3,2)
    F=feat or cfg.feat(a); v=F.v[int(t0*100):int(t1*100)]; env=[int(x) for x in np.clip((v+30)/50*100,0,100)][::2]
    uid=uid or f'a{a}-l{l}-p{part}'; clip=f'clips/{uid}.mp3'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',audio or f'{AUDIO}/ang{a}.mp3','-ss',str(t0),'-t',str(round(t1-t0,2)),'-ac','1','-ar','22050','-b:a','64k',f'{OUT}/{clip}'],check=True)
    if text is None: text=line(N,a,l).get('text','')
    if diff and guess is not None and not choices:
        mv='; '.join(f"{now[k][0].rstrip('.;,')} {'start' if abs(now[k][1]-G_[k][1])>.005 else 'end'} {now[k][1] if abs(now[k][1]-G_[k][1])>.005 else now[k][2]:.2f} → {G_[k][1] if abs(now[k][1]-G_[k][1])>.005 else G_[k][2]:.2f}" for k in diff)
        note+=' Moves: '+mv+'.'
    E.append(dict(part=part,kind=HEADS[part][0],ang=a,line=l,text=text,label=label,note=note,clip=clip,t0=t0,t1=t1,env=env,now=now,guess=guess,diff=diff,
                  topLab=topLab,lowLab=lowLab,choices=choices,uid=uid,where=where))
def setw(W,k,s=None,e=None,join=True):
    W=copy.deepcopy(W)
    if s is not None:
        if join and k>0 and W[k-1][2]>=W[k][1]-.005: W[k-1][2]=round(s,2)
        W[k][1]=round(s,2)
    if e is not None:
        if join and k+1<len(W) and W[k+1][1]<=W[k][2]+.005: W[k+1][1]=round(e,2)
        W[k][2]=round(e,2)
    return W
VS=[['top','✓ Top is right'],['low','✓ Lower is right']]

import importlib.util
sp=importlib.util.spec_from_file_location('bh','/home/claude/gurbani-timestamper/v5/full/bani_hold.py'); bh=importlib.util.module_from_spec(sp); sp.loader.exec_module(bh)
import cfg as C
def mmss(t): return f"{int(t//60)}:{int(t%60):02d}"
# Angs
for a,l,why in [(1087,47,"The line your friend sent. ਚ is released at 458.57, then the ਖ closure is silent; t92 starts ਚਖਾ at the ਖ."),
    (523,34,"The word before ends in ੁ. I hear the brief sound as the ch of ਚਖਿਆ, not that ੁ."),
    (1421,10,"The word before ends in ੁ. I hear the brief sound as the k of ਕਟੀਐ, not that ੁ."),
    (76,9,"The word before ends in ੁ. I hear the brief sound as the pa of ਪਕੀ, not that ੁ.")]:
    add(1,a,l,ws(line(N,a,l)),ws(line(N8,a,l)),'Short first syllable',why)
# Banis: the 11 the Dec 28 model check turned down
BN={'jaap_sahib':'Jaap Sahib','rehraas_sahib':'Rehraas Sahib','chaupai_sahib':'Chaupai Sahib','tav_prasad_savaiye':'Tav Prasad Savaiye'}
LIVE='/home/claude/gurbani-checker/data/backup/v6fast/banis'
for b,l in [('jaap_sahib',175),('jaap_sahib',179),('jaap_sahib',187),('jaap_sahib',381),('jaap_sahib',386),('jaap_sahib',411),('rehraas_sahib',121),('rehraas_sahib',399),('chaupai_sahib',53),('tav_prasad_savaiye',31),('tav_prasad_savaiye',33)]:
    o=bh.line_objs(json.load(open(f'{LIVE}/{b}.v6fast.json')))[l-1]; g=bh.line_objs(json.load(open(f'/home/claude/gts_work/r8_banis/{b}.v6fast.json')))[l-1]
    n=[[w['word'],round(w['start'],2),round(w['end'],2)] for w in o['words'] if not is_marker(w['word'])]
    gg=[[w['word'],round(w['start'],2),round(w['end'],2)] for w in g['words'] if not is_marker(w['word'])]
    C.FEAT='/home/claude/gts_work/feat_banis'
    add(1,b,l,n,gg,'Short first syllable',"On Dec 28 the model's check turned this move down. The sound shows a short voiced syllable right after a silence, before the word's start.",
        uid=f'{b}-l{l}-p1',where=f"{BN[b]}, at {mmss(n[0][1])}",audio=f'/home/claude/work/bani_audio/ang{b}.mp3',feat=C.feat(b),text=' '.join(w[0] for w in n))
# 2. back from his notes
C.FEAT='/home/claude/gts_work/feat_all'
n=ws(line(N,481,1)); g=copy.deepcopy(n); g[0][1]=0.66; g[0][2]=1.50; g[1][1]=1.54
add(2,481,1,n,g,'I think this is off',"Back from your note that ਇਹ is the word before ਸ੍ਰਪਨੀ. The singing from 0.66 to 1.50 s, after the silence, is ਇਹ; what t92 calls ਇਹ is only a hiss at the start of the recording.")
n=ws(line(N,575,19)); k=[i for i,w in enumerate(n) if w[0]=='ਹਰਿ' and abs(w[1]-170.79)<.02][0]
g=setw(n,k,s=170.65,join=False); g[k][2]=171.47; g[k+1][1]=171.54
add(2,575,19,n,g,'I think this is off',"Back from your note that ਹਰਿ ends late. Its sound fades into a silence at 171.47, and ਰੰਗਿ rises at 171.54; t92 runs ਹਰਿ through the silence. The ਹ start is your after-a-silence rule.")
t=open('/home/claude/scr/risk_tpl.html').read()
t=t.replace('<title>Timestamper: risky lines in round 4</title>','<title>Timestamper: the first-syllable fix</title>')
t=t.replace('<h1>Round 4: risky lines to hear</h1>','<h1>The first-syllable fix: words to hear</h1>')
t=t.replace(t[t.index('<p>Lines picked'):t.index('</p></header>')],'<p>The fix moves 109 word starts in the Angs and 22 in the Banis. Here are the ones I am least sure of, and two lines back from your notes. Tap a word or a strip to hear it; hold a cut on a strip to set it yourself. With a guess: <b>Correct issue</b> says I named the fault right, <b>Guess is final</b> makes the whole line final. Unticked means no verdict.')
t=t.replace(t[t.index("const heads={"):t.index("let html=''")],"const heads="+json.dumps(HEADS,ensure_ascii=False)+";\n")
t=t.replace('<div class="lab">Round 4 (not live)</div>','<div class="lab">${esc(e.topLab||"Live now (t92)")}</div>')
t=t.replace("'<div class=\"lab\">My guess</div>'","'<div class=\"lab\">'+esc(e.lowLab||'My guess')+'</div>'")
old='${g?`<button id="b${i}-issue"'
i0=t.index('<div class="ticks">')+len('<div class="ticks">'); i1=t.index('</div>',i0)
t=t[:i0]+'${e.choices?e.choices.map(c=>`<button id="b${i}-${c[0]}" data-i="${i}" data-t="${c[0]}" aria-pressed="false">${esc(c[1])}</button>`).join(""):(g?`<button id="b${i}-issue" data-i="${i}" data-t="issue" aria-pressed="false">✓ Correct issue</button><button id="b${i}-final" data-i="${i}" data-t="final" aria-pressed="false">✓ Guess is final</button>`:`<button id="b${i}-final" data-i="${i}" data-t="final" aria-pressed="false">✓ This is final</button>`)}'+t[i1:]
t=t.replace("['issue','final'].forEach","(e.choices?e.choices.map(c=>c[0]):['issue','final']).forEach")
t=t.replace("const id=(i,t)=>`a${L[i].ang}-l${L[i].line}-r1-${t}`;","const id=(i,t)=>`${L[i].uid}-${t}`;")
t=t.replace('Ang ${e.ang}, line ${e.line} · ${esc(e.kind)}','${esc(e.where||("Ang "+e.ang+", line "+e.line))}')
t=t.replace('Nothing here is live. Your ticks and notes save as you go.','Nothing on this page changes the reader. Your ticks and notes save as you go.')
t=t.replace("'Correct issue':ticks[id(i,'issue')]?'yes':'','Final':ticks[id(i,'final')]?'yes':''","'Ticked':Object.keys(ticks).filter(k=>k.startsWith(x.uid+'-')).map(k=>k.slice(x.uid.length+1)).join(' ')")
assert '${L[i].uid}' in t and 'e.choices?e.choices.map' in t
t=pagekit.handcut(pagekit.soft_start(t))
open(f'{OUT}/index.html','w').write(t.replace('__DATA__',json.dumps(E,ensure_ascii=False).replace('</','<\\/')))
print(len(E),'lines')
for e in E: print(e['part'],e['uid'],e['note'][:90])
