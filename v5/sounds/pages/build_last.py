import json,sys,subprocess,numpy as np
sys.path[:0]=['/home/claude/scr','/home/claude/ph','/home/claude/gurbani-timestamper/lib']
import strip as S
sys.path.insert(0,'/home/claude/scr/kit'); import pagekit
from markers import is_marker
from data import audio
G='/home/claude/gts_work'; OUT='/home/user/lpage'
def words(d,a,l): return [[w['word'],w['start'],w['end']] for w in json.load(open(f'{G}/{d}/ang{a}.v5.json'))['lines'][l-1]['words'] if not is_marker(w['word'])]
def text(a,l): return json.load(open(f'{G}/live/ang{a}.v5.json'))['lines'][l-1].get('text','')
LT=['✓ Later start is right','✓ Line is final']; BT=['✓ Earlier start is right','✓ Line is final']
P=[(1,'mukta',208,26,LT,"You asked for a tad later here."),
(1,'ੁ and mukta',594,6,LT,"You asked for a tad later on ਹਮਾਰਾ."),
(1,'mukta',1355,1,LT,"You asked for a later ਹੀਨੰ."),
(1,'ੈ',283,43,LT,"You asked for a tad later here."),
(1,'ੁ',452,2,LT,"You asked for a later start here too."),
(1,'ੁ',302,17,LT,"You weren't sure a later start helps here."),
(1,'your final',274,35,LT,"Your final is 254.49, close to the top strip. The later rule puts ਹੋਵੈ 0.07 s after your final. Is the later start still right?"),
(1,'your final',77,6,LT,"Your final for ਹੋਵਹੁ is 83.74. The later rule puts it 0.06 s after."),
(1,'new',1,8,LT,"Not heard before, picked at random."),
(1,'new',562,23,LT,"Not heard before, picked at random."),
(1,'new',1356,33,LT,"Not heard before, picked at random."),
(1,'new',302,38,LT,"Not heard before, picked at random."),
(1,'new',283,52,LT,"Not heard before, picked at random."),
(2,'your final',1102,3,BT,"Your final for ਹਰਿ is 31.04, inside the breath noise. The breath rule starts it where the noise begins."),
(2,'your final',12,7,BT,"Your final for ਹਮ is 49.74, where the breath noise ends. The breath rule starts it where the noise begins."),
(2,'your final',640,1,BT,"Your final for ਹੋਈਐ is 4.57, near the end of the breath noise. The breath rule starts it where the noise begins."),
(2,'your tick',99,12,BT,"A version you ticked has ਹਉ at 92.00, where the breath noise ends. The breath rule starts it where the noise begins."),
(2,'new',889,42,BT,"Not heard before, picked at random."),
(2,'new',1423,8,BT,"Not heard before, picked at random."),
(2,'new',96,12,BT,"Not heard before, picked at random."),
(2,'new',1102,25,BT,"Not heard before, picked at random.")]
L=[]
for part,kind,a,l,ticks,pre in P:
    fade=False
    now=words('x_p',a,l); gu=words('x_q',a,l)
    diff=[k for k in range(len(now)) if abs(now[k][1]-gu[k][1])>.005 or abs(now[k][2]-gu[k][2])>.005]
    mv='; '.join(f"{now[k][0].rstrip('.;,')} {now[k][1]:.2f} → {gu[k][1]:.2f}" for k in diff if abs(now[k][1]-gu[k][1])>.005)
    note=pre+' Moves: '+(mv or 'none')+'.'
    t0=round(max(0.0,min(now[0][1],gu[0][1])-.3),2); t1=round(now[-1][2]+.3,2)
    F=S.F_(a); v=F.v[int(t0*100):int(t1*100)]; env=[int(x) for x in np.clip((v+30)/50*100,0,100)][::2]
    clip=f'clips/a{a}_{l}.wav'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',audio(a),'-ss',str(t0),'-t',str(round(t1-t0,2)),'-ac','1','-ar','16000','-c:a','pcm_s16le',f'{OUT}/{clip}'],check=True)
    L.append(dict(part=part,kind=kind,ang=a,line=l,text=text(a,l),label=kind,note=note,clip=clip,t0=t0,t1=t1,env=env,now=now,guess=gu,diff=diff,fade=fade,ticks=ticks))
    print(a,l,[(now[k][0],now[k][1],gu[k][1]) for k in diff])
t=open('/home/claude/scr/risk_tpl.html').read()
t=t.replace('<title>Timestamper: risky lines in round 4</title>','<title>Timestamper: last ਹ check</title>')
t=t.replace('<h1>Round 4: risky lines to hear</h1>','<h1>Last ਹ check: later starts and breath</h1>')
t=t.replace(t[t.index('<p>Lines picked'):t.index('</p></header>')],'<p>Top strip: the test version you heard last. Lower strip: the new rule. Tap a word or a strip to hear it. Every word fades in over 15 ms on a smooth curve that keeps the quiet start of a ਹ, and fades out smoothly at its end. The strips, the magnified view and the dip all use the same shape. To set a cut yourself, hold the strip on a cut for a moment.')
t=t.replace(t[t.index("const heads={"):t.index("let html=''")],"const heads={1:['ਹ after a vowel, a bit later','The new rule cuts 40% of the way into the rough stretch (it was a third). After ਾ it stays at a third.'],2:['Breath into ਹ','When breath noise after a silence runs straight into a ਹ word, the new rule starts the word where the noise begins, as you chose on 274:21 and 954:43.']};\n")
t=t.replace('<div class="lab">Round 4 (not live)</div>','<div class="lab">Test version you heard</div>')
t=t.replace("'<div class=\"lab\">My guess</div>'","'<div class=\"lab\">New rule</div>'")
t=t.replace('>✓ Correct issue</button>','>${e.ticks[0]}</button>').replace('>✓ Guess is final</button>','>${e.ticks[1]}</button>')
t=t.replace("-r1-${t}","-w1-${t}")
assert 'w1-' in t
t=pagekit.handcut(pagekit.soft_start(t))
assert 'env(gn.gain' in t and 'FADE.dipOut' in t
open(f'{OUT}/index.html','w').write(t.replace('__DATA__',json.dumps(L,ensure_ascii=False).replace('</','<\\/')))
