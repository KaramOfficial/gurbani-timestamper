"""Review page for the boundary audit (26 Dec): top examples of each fault class with my guess.
Strips: live t90 (top) and my guess (lower). Usual two ticks, note box, hand cutter, smooth fades."""
import json,sys,subprocess,numpy as np,copy
sys.path[:0]=['/home/claude/gurbani-timestamper/v5/audit','/home/claude/scr/kit']
from common import *
import pagekit
LIVE='/home/claude/gurbani-checker/data/backup/v6fast'; R4='/home/claude/gts_work/r4src/v6fast'; OUT='/home/user/apage'
def line(src,a,l): return json.load(open(f'{src}/ang{a}.v6fast.json'))['lines'][l-1]
def ws(L): return [[w['word'],w['start'],w['end']] for w in L['words'] if not is_marker(w['word'])]
HEADS={1:["A. A consonant after a pause, left in the word before","After a silence or breath, the next word's ਸ, ਖ, ਪ, ਕ or ਤ sound comes before the cut, so the word before plays it. I guess the start where that sound begins."],
2:["B. A consonant with no break, left in the word before","The next word's ਮ, ਨ, ਰ, ਲ or ਬ hum runs straight on from the vowel before it and sits before the cut. I guess the start where the hum begins."],
3:["C. A last syllable after a pause, given to the next word","A word like ਏਕਾ or ਮਰਤੀ has a stop inside it (ਕ, ਤ). Its last syllable comes after that pause, and the cut gave it to the next word. I guess the start after that syllable."],
4:["D. A vowel word's first vowel, left in the word before","A word like ਅਪਨੈ or ਉਤਰੁ: its first vowel comes before the pause of its stop (ਪ, ਤ), and the cut sits after that pause. I guess the start where that vowel begins."],
5:["E. A vowel word starting inside the pause before it","The word starts at the start of the silence instead of where its vowel begins. Small, but it adds silence before the word. I guess the start at the vowel."],
6:["F. Singing left in a gap between words","A stretch of singing sits in a gap that no word covers, so it never plays or highlights. I guess which word it belongs to."],
8:["H. A written word with almost no singing in its span","74 words like these: the cut leaves the word's own vowel to the next word, or the word isn't sung where its cut is. I have no sure guess; hold the strip on a cut to set it, or leave a note."],
7:["G. The vowel-start step that is live (12 words)","Live since t89/t90, from your ਲੇਇ ਉਸਾਸ. None of your marked lines test it, so these are for your ear. Top strip: before the step. Lower strip: live now."]}
# (part, ang, line, word index k of the word whose start moves, new start, note)
P=[(1,1050,21,None,186.49,"The ਸ hiss of ਸਾਲਾਹੀ (0.4 s after the pause) plays at the end of ਸਚੁ."),
(1,1061,40,None,371.96,"The ਖ burst and the start of ਖੇ come before the cut."),
(1,294,24,None,172.81,"The ਪ burst and the ਰ of ਪ੍ਰਭੁ come before the cut."),
(2,78,22,None,261.14,"About 0.35 s of ਮ hum before the cut. Long for a ਮ; I may be wrong on how much of it is ਮ."),
(2,796,19,None,114.49,"The ਰ of ਰਹੀਐ sits at the end of ਕਿਉ."),
(2,835,16,None,195.31,"The ਲ of ਲਹੀਆ sits at the end of ਸੁਖੁ."),
(3,503,31,None,323.79,"The ਕਾ of ਏਕਾ comes after the ਕ pause and plays as the start of ਏਕੀ."),
(3,654,22,None,206.72,"The ਤੀ of ਮਰਤੀ plays as the start of ਬਾਰ."),
(3,240,51,None,378.53,"The cut sits before the end of ਮੈ; ਤਕੀ's ਤ comes after the silence."),
(4,860,12,None,154.46,"The ਅ of ਅਪਨੈ plays at the end of ਸਭਿ, before the ਪ pause."),
(4,938,33,None,385.77,"The ਉ of ਉਤਰੁ plays at the end of ਕੀਜੈ, before the ਤ pause."),
(4,1283,15,None,137.3,"The ਇ of ਇਕੋ plays at the end of ਵੇਪਰਵਾਹੁ, before the ਕ pause."),
(5,201,9,None,55.89,"ਇਸਨਾਂਨਾ starts at the start of the silence; its vowel begins 0.17 s later."),
(5,202,8,None,50.13,"ਆਸਨ starts at the start of the silence; its vowel begins 0.14 s later."),
(6,1355,3,'ਸਾਧਸੰਗੇਣ',18.53,"The ਸ and ਸਾ of ਸਾਧਸੰਗੇਣ are sung in the gap after ਭਜਨ; the cut sits at the ਧ."),
(6,332,20,'end',162.3,"About 1 s of singing in the gap between ਸਤਿਗੁਰ and ਪ੍ਰਸਾਦਿ. I guess it is the rest of ਸਤਿਗੁਰ and stretch its end."),
(6,1296,32,'end',443.9,"About 0.9 s of singing in the gap after ਘੁਮੇ. I guess it is the end of ਘੁਮੇ."),
(7,1374,12,None,None,"Your ਲੇਇ ਉਸਾਸ: ਉਸਾਸ 132.21 → 132.50."),
(7,624,4,None,None,"ਇਸਨਾਨਾ 18.04 → 18.33."),
(8,1081,11,None,None,"ਹੈ has only its ਹ breath (0.3 s); its vowel seems to sit after the cut, at the start of ਨਾਹੀ."),
(8,506,25,None,None,"ਸਾ has only its ਸ hiss; its ਾ seems to sit after the cut, at the start of ਵੇਲਾ."),
(8,481,1,None,None,"ਇਹ sits at the very start of the recording, 0 to 0.22 s, with only a hiss in it. It may be sung at the end of Ang 480's recording."),
(7,934,2,None,None,"ਉਸਾਰੇ 12.81 → 13.10. ਜੋ and ਉ sound alike, so my sound check couldn't confirm this one.")]
FL={(r['a'],r['l'],r['B']):r for r in json.load(open('/home/claude/gts_work/audit/r5_flagged.json'))}
L=[]
for part,a,l,which,new,note in P:
    if part==8: now=ws(line(LIVE,a,l)); gu=None
    elif part==7: now=ws(line(R4,a,l)); gu=ws(line(LIVE,a,l))
    else:
        now=ws(line(LIVE,a,l)); gu=copy.deepcopy(now)
        if which=='end':
            k=min(range(len(now)),key=lambda k:abs(now[k][2]-(new-.6))) if False else None
            # the word whose end sits at the start of the gap
            k=max(i for i in range(len(now)-1) if now[i][2]<new and now[i+1][1]>new)
            gu[k][2]=round(new,2)
        else:
            k=[i for i in range(len(now)) if now[i][0]==which][0] if which else min(range(1,len(now)),key=lambda k:abs(now[k][1]-new) if abs(now[k][1]-new)<.6 else 9)
            gu[k][1]=round(new,2)
            if gu[k-1][2]>=now[k][1]-.06 or gu[k-1][2]>new: gu[k-1][2]=round(new,2)
    G_=gu or now
    diff=[k for k in range(len(now)) if abs(now[k][1]-G_[k][1])>.005 or abs(now[k][2]-G_[k][2])>.005]
    assert diff or gu is None,(a,l)
    t0=round(max(0.0,min(now[0][1],G_[0][1])-.3),2); t1=round(max(now[-1][2],G_[-1][2])+.3,2)
    F=cfg.feat(a); v=F.v[int(t0*100):int(t1*100)]; env=[int(x) for x in np.clip((v+30)/50*100,0,100)][::2]
    clip=f'clips/a{a}_{l}.mp3'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',f'{AUDIO}/ang{a}.mp3','-ss',str(t0),'-t',str(round(t1-t0,2)),'-ac','1','-ar','22050','-b:a','64k',f'{OUT}/{clip}'],check=True)
    text=json.load(open(f'{LIVE}/ang{a}.v6fast.json'))['lines'][l-1].get('text','')
    mv='; '.join(f"{now[k][0].rstrip('.;,')} {'start' if abs(now[k][1]-G_[k][1])>.005 else 'end'} {now[k][1] if abs(now[k][1]-G_[k][1])>.005 else now[k][2]:.2f} → {G_[k][1] if abs(now[k][1]-G_[k][1])>.005 else G_[k][2]:.2f}" for k in diff)
    L.append(dict(part=part,kind=HEADS[part][0][:1],ang=a,line=l,text=text,label='I think this is off' if part!=7 else 'Live now',note=note+(' Moves: '+mv+'.' if mv else ''),clip=clip,t0=t0,t1=t1,env=env,now=now,guess=gu,diff=diff,fade=False))
    print(part,a,l,mv)
t=open('/home/claude/scr/risk_tpl.html').read()
t=t.replace('<title>Timestamper: risky lines in round 4</title>','<title>Timestamper: audit of the live timings</title>')
t=t.replace('<h1>Round 4: risky lines to hear</h1>','<h1>Audit of the live timings (reader t90)</h1>')
t=t.replace(t[t.index('<p>Lines picked'):t.index('</p></header>')],'<p>I checked all 335,222 word boundaries with a sound model of this voice: does the sound on each side of a cut belong to its word? These are the clearest examples of each kind of fault it found, with my guess. Top strip: live now. Lower strip: my guess. Tap a word or a strip to hear it; hold a cut on a strip to set it yourself. "Correct issue" says I named the fault right and approves my moved cut; "Guess is final" makes the whole line final.')
t=t.replace(t[t.index("const heads={"):t.index("let html=''")],"const heads="+json.dumps({k:v for k,v in HEADS.items()},ensure_ascii=False)+";\n")
t=t.replace('<div class="lab">Round 4 (not live)</div>','<div class="lab">${e.part===7?"Before the step":"Live now (t90)"}</div>')
t=t.replace("'<div class=\"lab\">My guess</div>'","'<div class=\"lab\">'+(e.part===7?'Live now (t90)':'My guess')+'</div>'")
t=t.replace('Nothing here is live. Your ticks and notes save as you go.','Nothing on this page changes the reader. Your ticks and notes save as you go.')
t=t.replace("-r1-${t}","-au1-${t}")
assert 'au1-' in t
t=pagekit.handcut(pagekit.soft_start(t))
open(f'{OUT}/index.html','w').write(t.replace('__DATA__',json.dumps(L,ensure_ascii=False).replace('</','<\\/')))
print('lines',len(L))
