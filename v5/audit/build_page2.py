"""Listen page after round r7 (reader t92, 26 Dec): what the new version still gets wrong or needs Karam for.
Strips: t92 (top) and my guess or the other version (lower). Two ticks, or one tick per version where a
choice between two cuts is the point; note box; hold a cut to move it."""
import json,sys,subprocess,numpy as np,copy,os
sys.path[:0]=['/home/claude/gurbani-timestamper/v5/audit','/home/claude/scr/kit','/home/claude/gurbani-timestamper/v5/sounds']
from common import *
import pagekit
N='/home/claude/gts_work/r7_full'; R6='/home/claude/gts_work/r6t'; OUT='/home/user/apage2'
def line(src,a,l): return json.load(open(f'{src}/ang{a}.v6fast.json'))['lines'][l-1]
def ws(L): return [[w['word'],w['start'],w['end']] for w in L['words'] if not is_marker(w['word'])]
HEADS={1:["Answers that settle a whole kind","Each of these stands for hundreds of cuts across the Granth, so your tick decides all of them in the next version."],
2:["Your noted lines the new version doesn't fix yet","From your notes on the audit page. I read each strip again and set a guess."],
3:["Moves in t92 I couldn't settle","From my blind sample of moved cuts: the old and new cut sounded equally right or wrong to me. Top: before (t91). Lower: now (t92)."],
4:["Where your own marks disagree","Your Dec 19 final and a version you ticked a day later differ by more than 0.1 s here. Tick the one that's right; the pipeline then pins it."],
5:["One label to hear","This changes no timing, only the word shown for what is sung."]}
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
# 1. kinds
n=ws(line(N,575,19)); k=[i for i,w in enumerate(n) if w[0]=='ਹਰਿ' and abs(w[1]-170.79)<.02][0]
add(1,575,19,n,setw(n,k,s=170.65,join=False),'A word starting with ਹ',"575 doubtful ਹ starts are never moved, since they follow your ਹ rules. Here the soft h breath comes 0.14 s before the cut, after a silence. I guess the start where the h begins. If you agree, I'll move such ਹ starts by your after-a-silence rule.")
n=ws(line(N,1024,33)); k=[i for i,w in enumerate(n) if w[0].startswith('ਹੇ')][0]
add(1,1024,33,n,setw(n,k,s=284.73),'A word starting with ਹ',"After ਵਡਿਆਈ there is breath, then the h of ਹੇ. The cut sits in the breath, 0.13 s before the h. I guess the start where the h begins.")
for a,l,w,old,new in [(1063,18,'ਲੇਵੈ;',155.47,155.39),(1170,21,'ਰਾਮ',151.08,150.96)]:
    n=ws(line(N,a,l)); k=[i for i,x in enumerate(n) if x[0]==w][0]
    add(1,a,l,n,setw(n,k,s=new),'Breath before ਰ ਲ ਵ ਨ',f"The sound model would start {w.rstrip(';')} earlier, over a stretch with no voice in it. Since ਰ ਲ ਵ ਨ ਮ are voiced, I read that stretch as breath and left 237 such moves out of t92. Top: t92 (left out). Lower: the model's start.",topLab='Live now (t92)',lowLab="The model's start",choices=VS)
# 2. noted lines
n=ws(line(N,1061,40))
add(2,1061,40,n,setw(n,0,s=370.72,join=False),'I think this is off',"Back from your note: the ਸ of ਸਭੁ went to the line before. t92 fixed the ਸਭੁ|ਖੇਲੁ cut, but the line still starts after the ਸ hiss, which begins about 0.6 s earlier, after the silence. I guess the line start at the hiss.")
n=ws(line(N,481,1)); g=copy.deepcopy(n)
g[2][2]=3.96; g[3][1]=3.96; g[3][2]=4.55; g[4][1]=5.09
add(2,481,1,n,g,'I think this is off',"Back from your note. The ਕੀ is sung at the end of what is marked ਤਾ (its k at 3.96 s), and what is marked ਕੀ is the first half of ਕੀਤੀ. I guess ਤਾ ends at 3.96, ਕੀ runs to 4.55, and ਕੀਤੀ starts at 5.09. ਇਹ (0 to 0.22 s) holds only a hiss: it is likely sung at the end of Ang 480's recording, which the reader can't show yet.")
n=ws(line(N,1296,32)); g=copy.deepcopy(n)
i=[j for j,w in enumerate(n) if w[0]=='ਹਉ'][0]
g[i][2]=441.14; g[i+1][1]=441.72; g[i+1][2]=442.73; g[i+2][1]=442.96; g[i+2][2]=443.94
add(2,1296,32,n,g,'I think this is off',"Back from your note. The voice before the first silence is all ਹਉ (to 441.14). The first ਘੁਮਿ is the next sung stretch, and ਘੁਮੇ is the one after the second silence, which no word covered. I guess the cuts at those three stretches.")
# 3. couldn't settle (blind sample, no clearer)
for a,l,w,edge,old,new,why in [(39,38,'ਉਪਾਵ','s',354.2,354.32,"The ਉ may be the short voiced bit before the ਪ closure, or the vowel after it."),
    (815,29,'ਡਾਂਡ','s',248.77,248.37,"A long voiced stretch after ਦੁਖ, then ਡਾਂਡ clearly after the breath. I can't tell whether that stretch is part of ਦੁਖ or of ਡਾਂਡ."),
    (694,22,'ਚਿਤ','s',171.57,171.4,"0.14 s of hiss before the voice: the ਚ, or a breath before the line."),
    (1121,26,'ਸ੍ਰੋਤ','e',298.57,298.9,"After the voice there is breath and hiss: the release of the ਤ, or a breath.")]:
    n=ws(line(N,a,l)); k=[i for i,x in enumerate(n) if x[0].rstrip('.;,')==w][0]
    o=setw(n,k,s=old) if edge=='s' else setw(n,k,e=old)
    add(3,a,l,o,n,'Old or new?',why,topLab='Before (t91)',lowLab='Now (t92)',choices=VS)
# 4. his marks disagree
TS='/home/claude/gurbani-timestamper/v5/testset'
fin={(e['ang'],e['line']):[list(w) for w in e['final']] for e in json.load(open(f'{TS}/testset.json'))['original']}
tk=json.load(open(f'{TS}/ticks.json'))
for a,l,key in [(77,2,'a77-l2-cand'),(77,11,'a77-l11-cand'),(99,12,'a99-l12-cand'),(296,30,'a296-l30-cand')]:
    f=fin[(a,l)]; t=[list(w) for w in tk[key]['words'] if not is_marker(w[0])]
    d=max(max(abs(x[1]-y[1]),abs(x[2]-y[2])) for x,y in zip(f,t))
    add(4,a,l,f,t,'Your marks differ',f"Up to {d:.2f} s apart. t92 keeps the pipeline's cut here until you pick.",topLab='Your final (Dec 19)',lowLab=f"Version you ticked ({tk[key]['at'][:10]})",choices=VS,uid=f'a{a}-l{l}-p4')
# 5. ਪਾਤਸ਼ਾਹੀ ੧੦
from rules.reading import lines_of
B=lines_of(json.load(open('/home/claude/gts_work/r5b/chaupai_sahib.v6fast.json')))
n=[[w['word'],w['start'],w['end']] for w in B[1]['words'] if not is_marker(w['word'])]
import cfg as C
C.FEAT='/home/claude/gts_work/feat_banis'; Fb=C.feat('chaupai_sahib')
add(5,'chaupai_sahib',2,n,None,'Which word do you hear?',"Chaupai Sahib, opening title. The reader labels ੧੦ as ਦਸਵਾਂ. You said earlier it's ਪਾਤਸ਼ਾਹੀ ਦਸਵੀਂ, but the singer seems to end it on aa (ਦਸਵਾਂ). Your answer sets it for Jaap, Chaupai and Tav Prasad Savaiye.",
    choices=[['dasvan','✓ ਦਸਵਾਂ'],['dasvin','✓ ਦਸਵੀਂ']],uid='chaupai-l2-p5',where='Chaupai Sahib, line 2',audio='/home/claude/work/bani_audio/angchaupai_sahib.mp3',feat=Fb,text=' '.join(w[0] for w in n))
t=open('/home/claude/scr/risk_tpl.html').read()
t=t.replace('<title>Timestamper: risky lines in round 4</title>','<title>Timestamper: what t92 still needs</title>')
t=t.replace('<h1>Round 4: risky lines to hear</h1>','<h1>What the new version (t92) still needs you for</h1>')
t=t.replace(t[t.index('<p>Lines picked'):t.index('</p></header>')],'<p>t92 moved 6,150 cuts where the sound model and my reading agreed. These are the places it still gets wrong, or where only your ear can decide. Tap a word or a strip to hear it; hold a cut on a strip to set it yourself. With a guess: <b>Correct issue</b> says I named the fault right, <b>Guess is final</b> makes the whole line final. Where two versions are shown, tick the one that is right. Unticked means no verdict.')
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
