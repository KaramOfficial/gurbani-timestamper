"""Listen page for the Banis' sound-pair check after r9 went live (30 Dec): the moves I'm least sure of among the 408,
new ਰ starts first. Top: before r9. Lower: live now.
Strips: t92 (top) and my guess or the other version (lower). Two ticks, or one tick per version where a
choice between two cuts is the point; note box; hold a cut to move it."""
import json,sys,subprocess,numpy as np,copy,os
sys.path[:0]=['/home/claude/gurbani-timestamper/v5/audit','/home/claude/scr/kit','/home/claude/gurbani-timestamper/v5/sounds']
from common import *
import pagekit
N='/home/claude/gts_work/r7_full'; R6='/home/claude/gts_work/r6t'; OUT='/home/user/apage5'; N8='/home/claude/gts_work/r8_full'
def line(src,a,l): return json.load(open(f'{src}/ang{a}.v6fast.json'))['lines'][l-1]
def ws(L): return [[w['word'],w['start'],w['end']] for w in L['words'] if not is_marker(w['word'])]
HEADS={1:["New ਰ starts and ਹ after a sung word","The new rule: a ਰ sung straight on from the word before starts where the r begins; a ਹੈਂ or ਹੋ after a hummed ending starts at the h. These are the least certain of them."],
2:["The least certain move of each kind you approved","Top: before today's Bani fix. Lower: live now."]}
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

import importlib.util
sp=importlib.util.spec_from_file_location('bh','/home/claude/gurbani-timestamper/v5/full/bani_hold.py'); bh=importlib.util.module_from_spec(sp); sp.loader.exec_module(bh)
import cfg as C
C.FEAT='/home/claude/gts_work/feat_banis'
BN={'jaap_sahib':'Jaap Sahib','rehraas_sahib':'Rehraas Sahib','chaupai_sahib':'Chaupai Sahib','tav_prasad_savaiye':'Tav Prasad Savaiye','japji_sahib':'Japji Sahib','asa_di_vaar':'Asa di Vaar','sukhmani_sahib':'Sukhmani Sahib','anand_sahib':'Anand Sahib','kirtan_sohila':'Kirtan Sohila'}
LIVE='/home/claude/gurbani-checker/data/backup/v6fast/banis'
SC={}
import os
for f in os.listdir('/home/claude/gts_work/baudit/score'): SC[f[3:-5]]=json.load(open('/home/claude/gts_work/baudit/score/'+f))
LO={}
def mmss(t): return f"{int(t//60)}:{int(t%60):02d}"
def bani(part,b,l,why):
    o=bh.line_objs(json.load(open(f'/home/claude/gts_work/baudit/live_files/{b}.v6fast.json')))[l-1]
    g=bh.line_objs(json.load(open(f'/home/claude/gts_work/r9_banis/{b}.v6fast.json')))[l-1]
    n=[[w['word'],round(w['start'],2),round(w['end'],2)] for w in o['words'] if not is_marker(w['word'])]
    gg=[[w['word'],round(w['start'],2),round(w['end'],2)] for w in g['words'] if not is_marker(w['word'])]
    add(part,b,l,n,gg,'Bani fix',why,uid=f'{b}-l{l}-p{part}',where=f"{BN[b]}, at {mmss(n[0][1])}",audio=f'/home/claude/work/bani_audio/ang{b}.mp3',feat=C.feat(b),text=' '.join(w[0] for w in n))
W={'r':"A ਰ sung straight on: the start is where the r begins.",'late':"A ਹ word after a hummed ending: the hum goes back to the word before.",
   'vowel':"A word opening on a vowel: the start moves to where the vowel begins.",'T':"A word opening on a stop: the start moves to its first sound.",'D':"A word opening on a stop: the start moves to its first sound.",
   's':"A ਸ word: the start moves to the s hiss.",'n':"A ਨ or ਮ word: the start moves to its hum.",'h':"A ਹ word after a breath: the start moves to the h."}
V=set('a aa i e u o'.split())
for x in json.load(open('/tmp/vm/rev_pick.json')):
    k=x['kind'] if x['kind'] in ('r','late') else ('vowel' if x['sB'] in V else x['sB'])
    bani(1 if x['kind'] in ('r','late') else 2,x['bani'],x['l'],W[k]+f" The check was only just sure of this one.")
t=open('/home/claude/scr/risk_tpl.html').read()
t=t.replace('<title>Timestamper: risky lines in round 4</title>','<title>Timestamper: Bani fix, words to check</title>')
t=t.replace('<h1>Round 4: risky lines to hear</h1>','<h1>Today\u2019s Bani fix: words to check</h1>')
t=t.replace(t[t.index('<p>Lines picked'):t.index('</p></header>')],'<p>The Bani fix moved 408 word starts and is live. These are the moves the check was least sure of, new ਰ starts first. Tap a word or a strip to hear it; hold a cut on a strip to set it yourself. With a guess: <b>Correct issue</b> says I named the fault right, <b>Guess is final</b> makes the whole line final. Unticked means no verdict.')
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
