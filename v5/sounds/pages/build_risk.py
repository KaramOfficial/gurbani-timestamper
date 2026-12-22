import json,sys,subprocess,numpy as np
sys.path[:0]=['/home/claude/scr','/home/claude/ph','/home/claude/gurbani-timestamper/lib']
import strip as S
from markers import is_marker
from data import audio
G='/home/claude/gts_work'; OUT='/home/user/risk'
def words(d,a,l): return [[w['word'],w['start'],w['end']] for w in json.load(open(f'{G}/{d}/ang{a}.v5.json'))['lines'][l-1]['words'] if not is_marker(w['word'])]
def text(a,l): return json.load(open(f'{G}/live/ang{a}.v5.json'))['lines'][l-1].get('text','')
OFF="I think this is off"; UNS="Unsure"; RISK="Looks right to me, but this kind is risky"
# (part, kind, ang, line, label, guess {word: (start or None, end or None)} keyed by word index, note)
P=[
(1,'ਹ after a pause',466,18,RISK,None,"Round 4 moved ਹੈ 0.6 s later than t65: t65 gave the ਤੁ of ਮੁਕਤੁ to ਹੈ. Listen that ਮੁਕਤੁ keeps its ੁ and ਹੈ starts on its breath."),
(1,'ਹ after a pause',947,10,RISK,None,"Same kind: round 4 moved ਹੈ 0.66 s later so ਚਲਤੁ keeps its ਤੁ. Listen that ਹੈ has nothing of ਤੁ in it."),
(1,'ਹ after a vowel',466,41,RISK,None,"Round 4 gives the ਤਿ back to ਜਾਤਿ (t65 started ਹੈ 0.4 s earlier). Listen for ਤਿ at the end of ਜਾਤਿ."),
(1,'ਹ after a stop',262,8,RISK,None,"Round 4 moved ਹਰਤਾ 0.26 s later, after the ਪ of ਪਾਪ. Listen that ਪਾਪ ends with its ਪ and ਹਰਤਾ starts on the ਹ."),
(1,'ਹ after a vowel',296,39,RISK,None,"The sound match wanted ਹਰਨ much earlier; I think it is wrong and the cut is right. Two long vowels touch here, which is risky."),
(1,'ਹ after a stop',889,21,RISK,None,"The sound match wanted ਹਮਾਰਾ 0.45 s earlier. I read the stretch before it as the ਤ of ਸੰਤ, so I kept the cut."),
(1,'ਹ after a pause',44,20,OFF,{'ਪਵਿਤੁ':(None,194.30),'ਹੈ':(194.32,None)},"After the pause, the model hears ਤੁ first, so the ੁ of ਪਵਿਤੁ is sung after the pause. Today ਹੈ starts with that ਤੁ; my guess starts ਹੈ at 194.32."),
(1,'ਹ after a vowel',594,9,RISK,None,"The sound match wanted ਹਮਾਰੀ 0.4 s earlier, inside ਸਿਉ. I think the cut is right."),
(1,'ਹ after a stop',640,30,UNS,{'ਟੇਕ':(None,295.46),'ਹੈ':(295.47,None)},"ਟੇਕ may end on a short a sung into ਹੈ. The vowel changes at 295.47 with a small dip, so my guess starts ਹੈ there."),
(1,'ਹ after a pause',1423,1,OFF,{'ਦੁਖੁ':(None,4.71),'ਹੈ':(4.72,None)},"Same as 44:20: the model hears ਖੁ after the pause, so the ੁ of ਦੁਖੁ is sung there. My guess starts ਹੈ at 4.72, where the vowel changes."),
(1,'ਹ after a vowel, old step undone',1021,25,RISK,None,"The step you turned down would have started ਹੇ 0.09 s earlier. It now starts at the bottom of the dip."),
(1,'ਹ after a stop, old step undone',242,15,RISK,None,"The old step would have started ਹਾਵੈ 0.1 s earlier, where the breath begins. It now starts at the end of the breath, as t65 has it."),
(1,'ਹ after a vowel, old step undone',1094,10,RISK,None,"No dip between ਏਕੁ and ਹੈ, only a change of vowel. Listen that ਹੈ doesn't begin with the end of ਕੁ."),
(1,'ਹੀ after a stop, old step undone',1021,38,RISK,None,"ਹੀ starts at the bottom of a short dip; the old step put it 0.08 s earlier."),
(1,'ਹਉ after a vowel',1,16,UNS,{'ਤ':(None,155.15),'ਹਉਮੈ':(155.16,None)},"The ਹ breath of ਹਉਮੈ starts at 155.16; today ਹਉਮੈ starts at the end of the breath. If my guess sounds better, ਹ words should start where their breath starts."),
(1,'ਹਉ after a vowel',12,10,UNS,{'ਨਾ':(None,69.55),'ਹਉ':(69.56,None)},"The same question as 1:16: ਹਉ today starts at the end of its breath, my guess at its start."),
(2,'one breath over several words',180,32,RISK,None,"ਸਰਬ ਨਿਧਾਨ ਗੁਣ is one long breath, so the cuts rest on small dips. The sound match disagreed on ਨਿਧਾਨ; the model's letters agree with the cuts."),
(2,'same word twice',99,38,RISK,None,"ਵਾਰਿ ਵਾਰਿ in one breath: listen that each ਵਾਰਿ gets its own ਰਿ."),
(2,'one breath, mukta',898,32,RISK,None,"ਤਬ ends on a mukta sung into ਹੋਏ. Listen that ਤਬ keeps its ਬ."),
(2,'ਹ after a mukta ਨ',464,27,RISK,None,"ਨ is one short syllable between two long words. Listen that ਨ is there whole and ਹੋਵੀ starts on its ਹ."),
(2,'ਨਾਨਕ before ਹ',12,21,RISK,None,"The sound match wanted ਹਮ 0.3 s earlier; the model hears ਹ where the cut is. Listen that ਨਾਨਕ keeps its ਕ."),
(2,'same word twice',274,52,RISK,None,"ਜੋ ਜੋ in one breath. Listen that the second ਜੋ starts on its ਜ."),
(2,'first lines of an Ang recording',8,2,UNS,None,"ਤਿਥੈ ਘਾੜਤਿ ਘੜੀਐ sit inside about 1 s here, which is short for 7 syllables. I can't place them from the strip. If they sound off, a note is enough."),
(2,'vowel opening',1,11,RISK,None,"The sound match was far off around ਆਕਾਰ ਹੁਕਮੁ ਨ; the model's letters agree with these cuts. Listen to ਨ and ਕਹਿਆ."),
(2,'ਸ after a vowel-initial word',44,6,RISK,None,"The sound match wanted ਸਿਉ 0.3 s later. Listen that ਇਕਸ ends on its ਸ and ਸਿਉ is whole."),
(2,'soft opening ਮ',580,4,RISK,None,"ਮਨ ਮਹਿ after a breath. The sound match disagreed by 0.6 s; the model's letters agree with the cuts."),
(2,'title',1102,23,RISK,None,"In ਸਲੋਕ ਮਃ ੫ the stretch before ਮਃ is long. I read it as the end of ਸਲੋਕ, not the start of ਮਹਲਾ."),
(2,'title',12,5,RISK,None,"ਆਸਾ ਮਹਲਾ ੧: the sound match disagreed; the model's letters agree with the cuts."),
(2,'long hold over a pause',99,18,OFF,{'ਮਨੁ':(None,136.55),'ਤ੍ਰਿਪਤਾਇਣੁ':(137.08,None)},"ਤ੍ਰਿਪਤਾਇਣੁ starts 0.65 s before its sound, on the end of ਮਨੁ and the silence. My guess ends ਮਨੁ with its voice and starts ਤ੍ਰਿਪਤਾਇਣੁ at the ਤ."),
(2,'word too long for its syllables',1102,5,OFF,{'ਸੰਤ':(None,55.66),'ਪਕਿਆ':(55.70,None)},"ਸੰਤ holds the ਪ of ਪਕਿਆ: the model hears ਪ at 55.68. My guess starts ਪਕਿਆ there."),
(2,'same word twice, line end',283,44,OFF,{'ਰਹਤ':(None,312.38)},"ਰਹਤ runs into the next line: the model hears ਸਾ of the next ਸਚੁ at 312.94. My guess ends ਰਹਤ at 312.38; the next line's ਸਚੁ would then start about 312.62."),
(2,'same word twice',452,25,RISK,None,"ਸੋਹਿਅੜੇ ਸੋਹਿਅੜੇ, then ਬੰਕ is long for one syllable. I read it as ਬੰ plus a sung ਕ."),
(2,'long hold',1430,19,UNS,{'ਸੰਗ':(None,149.62),'ਲਾਏ':(149.64,None)},"There is a dip at 149.6 where the ਲ of ਲਾਏ seems to begin; today ਲਾਏ starts 0.24 s later."),
(2,'ਆਪਿ, deeragh then laghu',366,34,RISK,None,"ਆਪਿ should be a long ਆ and a short ਪਿ. Listen that ਪੀਆਇਆ starts on its ਪ."),
(2,'Ang outside the 57: soft openings and ਹ',711,5,RISK,None,"Ang 711 is new to round 4. Listen to ਲੋਚ ਲਗੀ (ਲ inside one breath) and ਹੇਰਾ (starts at the end of its breath)."),
(2,'Ang outside the 57: soft ਨ in one breath',1253,6,RISK,None,"ਤੈ ਨਰ is one breath. The cut sits on a small dip where the model hears ਨ."),
(2,'Ang outside the 57: stop after a mukta',1253,8,OFF,{'ਨ':(None,96.76),'ਛੂਟਿਓ':(96.76,None)},"The ਛ of ਛੂਟਿਓ starts at 96.76, but today ਨ runs on to 97.03 and takes it. My guess starts ਛੂਟਿਓ at the ਛ."),
]
L=[]
for part,kind,a,l,lab,g,note in P:
    run='x_out' if a in (7,711,1253) else 'x_noh'
    now=words(run,a,l); gu=None; diff=[]
    if g:
        gu=[list(w) for w in now]
        nm=[w[0].rstrip('.;,') for w in now]
        for key,(s,e) in g.items():
            ks=[k for k,x in enumerate(nm) if x==key]
            k=ks[-1] if key=='ਨ' else ks[0]
            if s is not None: gu[k][1]=s
            if e is not None: gu[k][2]=e
            diff.append(k)
        diff=sorted(diff)
    t0=round(max(0.0,now[0][1]-.3),2); t1=round(now[-1][2]+.3,2)
    F=S.F_(a); v=F.v[int(t0*100):int(t1*100)]; env=[int(x) for x in np.clip((v+30)/50*100,0,100)][::2]
    clip=f'clips/a{a}_{l}.wav'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',audio(a),'-ss',str(t0),'-t',str(round(t1-t0,2)),'-ac','1','-ar','16000','-c:a','pcm_s16le',f'{OUT}/{clip}'],check=True)
    L.append(dict(part=part,kind=kind,ang=a,line=l,text=text(a,l),label=lab,note=note,clip=clip,t0=t0,t1=t1,env=env,now=now,guess=gu,diff=diff))
json.dump(L,open(f'{OUT}/lines.json','w'),ensure_ascii=False)
from collections import Counter
print(len(L),Counter((x['part'],x['label']) for x in L))
