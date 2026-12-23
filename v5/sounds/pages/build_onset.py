import json,sys,subprocess,numpy as np
sys.path[:0]=['/home/claude/scr','/home/claude/ph','/home/claude/gurbani-timestamper/lib']
import strip as S
from markers import is_marker
from data import audio
G='/home/claude/gts_work'; OUT='/home/user/onset'
def words(d,a,l): return [[w['word'],w['start'],w['end']] for w in json.load(open(f'{G}/{d}/ang{a}.v5.json'))['lines'][l-1]['words'] if not is_marker(w['word'])]
def text(a,l): return json.load(open(f'{G}/live/ang{a}.v5.json'))['lines'][l-1].get('text','')
R="Looks right to me"; U="Unsure"
P=[(1,'ਹ after a vowel',956,25,R,"The new rule starts ਹੋਇ where ਨਿਰਾਸਾ's vowel stops (0.14 s earlier), so its breath is no longer cut off."),
(1,'ਹ after a stop',274,35,R,"ਹੋਵੈ now starts 0.07 s earlier, where ਊਤਮ's vowel has faded and the ਹ breath begins."),
(1,'ਹ after a vowel',947,14,U,"Here ਹੈ moves 0.07 s later, past the dip, to where its breath noise starts. Listen whether ਹੈ now sounds like ਐ."),
(1,'ਹ after ਨਾਨਕ',466,38,U,"ਹੁਕਮੀ moves 0.06 s later. Listen whether ਨਾਨਕ keeps its ਕ and ਹੁਕਮੀ still starts on ਹ."),
(1,'ਹ after a vowel',302,36,U,"ਹੋਇ moves 0.05 s later, from the bottom of the dip to where its breath starts."),
(2,'ਸ at a line start',302,7,R,"The line you heard in the reader: ਸਤਿਗੁਰੁ now starts 0.26 s earlier, on the quiet ਸ hiss."),
(2,'ਸ at a line start',302,6,R,"The line before it had the same fault: ਸਤਿਗੁਰੁ now starts 0.26 s earlier, on its hiss."),
(2,'ਸ after a pause',1423,3,R,"ਸਹ now starts 0.23 s earlier, at the start of a clear ਸ hiss."),
(2,'ਸ after a pause',1102,15,R,"ਸੋਈ now starts 0.2 s earlier, on its hiss."),
(2,'ਸ after a pause',144,50,R,"ਸੋਇ now starts 0.19 s earlier, on its hiss."),
(2,'ਸ after a pause',180,58,R,"ਸਾਜੀ now starts 0.19 s earlier, on its hiss."),
(2,'ਸ after a pause',594,7,R,"ਸਤਿਗੁਰੂ now starts 0.14 s earlier, on its hiss."),
(2,'ਸ after a pause',415,47,U,"ਸਬਦੁ now starts 0.14 s earlier; the hiss here is weak, so listen that nothing of the pause comes in.")]
L=[]
for part,kind,a,l,lab,note in P:
    now=words('x_noh',a,l); gu=words('x_on',a,l)
    diff=[k for k in range(len(now)) if abs(now[k][1]-gu[k][1])>.01 or abs(now[k][2]-gu[k][2])>.01]
    t0=round(max(0.0,min(now[0][1],gu[0][1])-.3),2); t1=round(now[-1][2]+.3,2)
    F=S.F_(a); v=F.v[int(t0*100):int(t1*100)]; env=[int(x) for x in np.clip((v+30)/50*100,0,100)][::2]
    clip=f'clips/a{a}_{l}.wav'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',audio(a),'-ss',str(t0),'-t',str(round(t1-t0,2)),'-ac','1','-ar','16000','-c:a','pcm_s16le',f'{OUT}/{clip}'],check=True)
    L.append(dict(part=part,kind=kind,ang=a,line=l,text=text(a,l),label=lab,note=note,clip=clip,t0=t0,t1=t1,env=env,now=now,guess=gu,diff=diff))
    print(a,l,[(now[k][0],now[k][1:],gu[k][1:]) for k in diff])
t=open('/home/claude/scr/risk_tpl.html').read()
t=t.replace('<title>Timestamper: risky lines in round 4</title>','<title>Timestamper: new ਹ and ਸ starts</title>')
t=t.replace('<h1>Round 4: risky lines to hear</h1>','<h1>Round 4: new ਹ and ਸ starts</h1>')
t=t.replace('<p>Lines picked by signs of risk, not by my own reading alone, so many may be fine. Each says what to listen for.','<p>Random lines that the two new rules change, plus the ਸਤਿਗੁਰੁ line you heard in the reader. The top strip is round 4 before these rules, the lower strip with the new starts.')
t=t.replace("const heads={1:['Part 1: words opening on ਹ','ਹੈ, ਹਰਿ, ਹੋਇ, ਹੀ and ਹਉ after a vowel, a stop and a pause, including lines the dropped step would have moved.'],2:['Part 2: other blind spots','Soft openings, vowel openings, short endings, one-breath joins, repeated words, long holds, titles, and three Angs round 4 was not built on.']};",
"const heads={1:['ਹ starts','A word opening on ਹ now starts where the vowel before it stops, or where its breath noise begins.'],2:['ਸ starts after a pause','A word opening on ਸ after a pause or at a line start now starts where its hiss comes up.']};")
t=t.replace('<div class="lab">My guess</div>','<div class="lab">With the new starts</div>')
t=t.replace("-r1-${t}","-o1-${t}")
open(f'{OUT}/index.html','w').write(t.replace('__DATA__',json.dumps(L,ensure_ascii=False).replace('</','<\\/')))
