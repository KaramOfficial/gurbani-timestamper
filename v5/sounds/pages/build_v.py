import json,sys,subprocess,numpy as np
sys.path[:0]=['/home/claude/scr','/home/claude/ph','/home/claude/gurbani-timestamper/lib']
import strip as S
from markers import is_marker
from data import audio
G='/home/claude/gts_work'; OUT='/home/user/vpage'
def words(d,a,l): return [[w['word'],w['start'],w['end']] for w in json.load(open(f'{G}/{d}/ang{a}.v5.json'))['lines'][l-1]['words'] if not is_marker(w['word'])]
def text(a,l): return json.load(open(f'{G}/live/ang{a}.v5.json'))['lines'][l-1].get('text','')
NT=['✓ New start is right','✓ Line is final']; BT=['✓ Earlier start is right','✓ Line is final']
def ov(d,a,l,word,t):
    w=words(d,a,l); k=[i for i,x in enumerate(w) if x[0]==word][0]; w[k][1]=t
    if k and w[k-1][2]>t: w[k-1][2]=t
    return w
P=[(1,'mukta',208,26,'x_noh','x_p',None,NT,"After a mukta (ਅਨ): ਹੋਰੀ moves from 302.13 to 302.25, a third of the way into its rough stretch. ਤੁਮ|ਹੀ, also after a mukta, moves 296.61 to 296.66."),
(1,'mukta',594,6,'x_noh','x_p',None,NT,"After a mukta (ਹਮ): ਹਰਿ moves earlier, 55.90 to 55.82. Also ਸਤਿਗੁਰੂ|ਹਮਾਰਾ, after ੂ: 51.71 to 51.74."),
(1,'mukta',1355,1,'x_noh','x_p',None,NT,"After a mukta (ਤ): ਹੀਨੰ moves from 5.42 to 5.56. Live starts it before the rough stretch begins (5.49)."),
(1,'ੁ',954,25,'x_noh','x_p',None,NT,"After ਸਚੁ's ੁ: ਹੈ moves from 169.02 to 169.12, just inside the rough stretch (it starts at 169.05). Live (t65) has 168.78, still inside the ੁ."),
(1,'ੁ',302,17,'x_noh','x_p',None,NT,"After ਸਚੁ's ੁ again: ਹੈ moves from 162.42 to 162.54. ਸਚਾ also starts earlier, from the ਸ rule you approved (160.52 to 160.26)."),
(1,'ੁ',452,2,'x_noh','x_p',None,NT,"After ਸੀਤਲੁ's ੁ: ਹੋਆ moves earlier, 15.20 to 15.09."),
(1,'ਿ',947,26,'x_noh','x_p',None,NT,"After ਆਪਿ's short ਿ: ਹੈ moves from 249.16 to 249.35."),
(1,'ਿ',452,10,'x_noh','x_p',None,NT,"After ਜਿਨਿ's ਿ: ਹਰਿ moves earlier, 98.55 to 98.42."),
(1,'ਾ',1094,37,'x_noh','x_p',None,NT,"After ਮੈਡਾ's ਾ: ਹਭੋ moves from 345.83 to 345.94."),
(1,'ੇ',956,47,'x_noh','x_p',None,NT,"After ਆਪੇ's ੇ: ਹੀ moves from 367.97 to 368.09."),
(1,'ੈ',283,43,'x_noh','x_p',None,NT,"After ਕੈ's ੈ: ਹਿਰਦੈ moves earlier, 303.09 to 302.96."),
(2,'breath',274,21,'x_p','x_p',('ਹੋਇ',147.09),BT,"A pause, then about 0.14 s of breath noise running straight into ਹੋਇ. Top: the start after the noise (147.23, same as live). Lower: where the noise begins (147.09). Is that noise the ਹ, or a breath before it?"),
(2,'breath',1,13,'x_p','x_p',('ਹੁਕਮੀ',115.97),BT,"Line start: silence, then about 0.14 s of breath noise into ਹੁਕਮੀ. Top: 116.11 (live). Lower: 115.97, where the noise begins."),
(2,'breath',954,43,'x_p','x_p',('ਹੋਇ',342.47),BT,"Line start with a longer noise, about 0.27 s, into ਹੋਇ. Top: 342.74 (live). Lower: 342.47, where it begins. I expect this one is an in-breath, so the top start should win.")]
L=[]
for part,kind,a,l,dn,dg,o,ticks,note in P:
    fade=False
    now=words(dn,a,l); gu=ov(dg,a,l,*o) if o else words(dg,a,l)
    diff=[k for k in range(len(now)) if abs(now[k][1]-gu[k][1])>.01 or abs(now[k][2]-gu[k][2])>.01]
    if fade: diff=[k for k,w in enumerate(now) if w[0].startswith('ਹ')]
    t0=round(max(0.0,min(now[0][1],gu[0][1])-.3),2); t1=round(now[-1][2]+.3,2)
    F=S.F_(a); v=F.v[int(t0*100):int(t1*100)]; env=[int(x) for x in np.clip((v+30)/50*100,0,100)][::2]
    clip=f'clips/a{a}_{l}.wav'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',audio(a),'-ss',str(t0),'-t',str(round(t1-t0,2)),'-ac','1','-ar','16000','-c:a','pcm_s16le',f'{OUT}/{clip}'],check=True)
    L.append(dict(part=part,kind=kind,ang=a,line=l,text=text(a,l),label=kind,note=note,clip=clip,t0=t0,t1=t1,env=env,now=now,guess=gu,diff=diff,fade=fade,ticks=ticks))
    print(a,l,[(now[k][0],now[k][1],gu[k][1]) for k in diff])
t=open('/home/claude/scr/risk_tpl.html').read()
t=t.replace('<title>Timestamper: risky lines in round 4</title>','<title>Timestamper: where ਹ starts after a vowel</title>')
t=t.replace('<h1>Round 4: risky lines to hear</h1>','<h1>Where ਹ starts after a vowel</h1>')
t=t.replace(t[t.index('<p>Lines picked'):t.index('</p></header>')],'<p>Tap a word or a strip to hear it; words play exactly from their cut, with no fade. The grey label on each line is the vowel sung just before the ਹ.')
t=t.replace(t[t.index("const heads={"):t.index("let html=''")],"const heads={1:['ਹ right after a vowel','Top strip: the test version before the new ਹ rule. Lower strip: with it, cutting a third of the way into the rough stretch.'],2:['ਹ after a breath','Breath noise running straight into a ਹ word after a silence.']};\n")
t=t.replace('<div class="lab">Round 4 (not live)</div>','<div class="lab">${e.part==1?\'Before the new ਹ rule\':\'Start after the noise\'}</div>')
t=t.replace("'<div class=\"lab\">My guess</div>'","'<div class=\"lab\">'+(e.part==1?'Test version':'Start where the noise begins')+'</div>'")
t=t.replace('>✓ Correct issue</button>','>${e.ticks[0]}</button>').replace('>✓ Guess is final</button>','>${e.ticks[1]}</button>')
# fade-in on the lower strip
t=t.replace("async function play(i,el,a,b,word){","async function play(i,el,a,b,word){const FI=(el.dataset.k==='guess'&&L[i].fade)?.03:.004;")
t=t.replace("gn.gain.linearRampToValueAtTime(1,t+.004);","gn.gain.linearRampToValueAtTime(1,t+FI);")
t=t.replace("-r1-${t}","-v1-${t}")
assert 'FI' in t and 'v1-' in t
open(f'{OUT}/index.html','w').write(t.replace('__DATA__',json.dumps(L,ensure_ascii=False).replace('</','<\\/')))
