import json,sys,subprocess,numpy as np
sys.path[:0]=['/home/claude/scr','/home/claude/ph','/home/claude/gurbani-timestamper/lib']
import strip as S
from markers import is_marker
from data import audio
G='/home/claude/gts_work'; OUT='/home/user/hpage'
def words(d,a,l): return [[w['word'],w['start'],w['end']] for w in json.load(open(f'{G}/{d}/ang{a}.v5.json'))['lines'][l-1]['words'] if not is_marker(w['word'])]
def text(a,l): return json.load(open(f'{G}/live/ang{a}.v5.json'))['lines'][l-1].get('text','')
FT=['✓ Fade sounds better','✓ Line is final']; NT=['✓ New start is right','✓ Line is final']
P=[(1,'Fade test',274,35,'x_on','x_on',True,FT,"Your final cuts on both strips. The lower strip plays every word with a 0.03 s fade-in, so the small sound at the start of ਹੋਵੈ comes in softly. Tap ਹੋਵੈ on each to compare."),
(1,'Fade test',947,14,'x_p','x_p',True,FT,"ਹੈ is back at 134.17, where it was before the start you marked wrong; the new rule leaves it there. The lower strip adds the 0.03 s fade-in."),
(1,'Fade test',956,25,'x_p','x_p',True,FT,"ਹੋਇ now starts at 186.86, a third of the way into its rough stretch (it was 186.76 when you heard ahoye). ਹਥਿ stays where you liked it. The lower strip adds the fade-in."),
(2,'ਹ after a pause, with a breath',208,31,'x_noh','x_p',False,NT,"After ਕੈ there is a pause with breath noise. The new start (364.63) is where the noise rises out of the silence; before, it was 364.75. Listen whether ਹੀਐ now begins with breath that isn't part of it."),
(2,'ਹ after a pause, no breath',366,8,'x_noh','x_p',False,NT,"No breath here: the sound rises straight out of the silence into ਹਰਿ. The new start (74.25) waits until the soft ਹ reaches its level, as your finals on 77:2 and 77:3 do; before, it was 74.21, the first rise. Listen whether the new start clips the ਹ."),
(2,'ਹ after a pause, no breath',452,11,'x_noh','x_p',False,NT,"Same kind as 366:8: the new start (104.23) is 0.04 s after the first rise from the silence (104.19).")]
L=[]
for part,kind,a,l,dn,dg,fade,ticks,note in P:
    now=words(dn,a,l); gu=words(dg,a,l)
    diff=[k for k in range(len(now)) if abs(now[k][1]-gu[k][1])>.01 or abs(now[k][2]-gu[k][2])>.01]
    if fade: diff=[k for k,w in enumerate(now) if w[0].startswith('ਹ')]
    t0=round(max(0.0,min(now[0][1],gu[0][1])-.3),2); t1=round(now[-1][2]+.3,2)
    F=S.F_(a); v=F.v[int(t0*100):int(t1*100)]; env=[int(x) for x in np.clip((v+30)/50*100,0,100)][::2]
    clip=f'clips/a{a}_{l}.wav'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',audio(a),'-ss',str(t0),'-t',str(round(t1-t0,2)),'-ac','1','-ar','16000','-c:a','pcm_s16le',f'{OUT}/{clip}'],check=True)
    L.append(dict(part=part,kind=kind,ang=a,line=l,text=text(a,l),label='',note=note,clip=clip,t0=t0,t1=t1,env=env,now=now,guess=gu,diff=diff,fade=fade,ticks=ticks))
    print(a,l,[(now[k][0],now[k][1],gu[k][1]) for k in diff])
t=open('/home/claude/scr/risk_tpl.html').read()
t=t.replace('<title>Timestamper: risky lines in round 4</title>','<title>Timestamper: ਹ starts, fade test</title>')
t=t.replace('<h1>Round 4: risky lines to hear</h1>','<h1>ਹ starts: fade test and after-pause lines</h1>')
t=t.replace(t[t.index('<p>Lines picked'):t.index('</p></header>')],'<p>Tap a word or a strip to hear it; words play exactly from their cut. On the first three lines both strips have the same cuts and the lower one fades each word in over 0.03 s. On the last three the lower strip has the new start.')
t=t.replace(t[t.index("const heads={"):t.index("let html=''")],"const heads={1:['Fade test','Same cuts, with and without a 0.03 s fade-in.'],2:['ਹ after a pause','Where a ਹ word starts when a pause comes before it.']};\n")
t=t.replace('<span class="lb${e.label.startsWith(\'I think\')?\' off\':\'\'}">${esc(e.label)}</span>','')
t=t.replace('<div class="lab">Round 4 (not live)</div>','<div class="lab">${e.fade?\'Test version, no fade\':\'Test version before\'}</div>')
t=t.replace("'<div class=\"lab\">My guess</div>'","'<div class=\"lab\">'+(e.fade?'Same cuts, 0.03 s fade-in':'With the new start')+'</div>'")
t=t.replace('>✓ Correct issue</button>','>${e.ticks[0]}</button>').replace('>✓ Guess is final</button>','>${e.ticks[1]}</button>')
# fade-in on the lower strip
t=t.replace("async function play(i,el,a,b,word){","async function play(i,el,a,b,word){const FI=(el.dataset.k==='guess'&&L[i].fade)?.03:.004;")
t=t.replace("gn.gain.linearRampToValueAtTime(1,t+.004);","gn.gain.linearRampToValueAtTime(1,t+FI);")
t=t.replace("-r1-${t}","-h1-${t}")
assert 'FI' in t and 'h1-' in t
open(f'{OUT}/index.html','w').write(t.replace('__DATA__',json.dumps(L,ensure_ascii=False).replace('</','<\\/')))
