import json,sys,subprocess,numpy as np
sys.path[:0]=['/home/claude/scr','/home/claude/ph','/home/claude/gurbani-timestamper/lib']
import strip as S
from markers import is_marker
from data import audio, lines as appr
G='/home/claude/gts_work'; OUT='/home/user/angs'
A=appr()
R={(o['a'],o['l']):o for o in json.load(open('/home/claude/aud/risk.json'))+json.load(open('/home/claude/aud/risk_out.json'))}
def reasons(o,ws):
    out=[]
    for t,k,v in o['sig']:
        if t=='ph' and abs(v)>=.25: out.append(f"The sound match puts the start of {ws[k]} {abs(v):.2f} s {'later' if v>0 else 'earlier'} than this cut.")
        elif t=='len': out.append(f"{ws[k]} is {'short' if v<1 else 'long'} for its syllables at this line's pace.")
        elif t=='unowned': out.append(f"About {v:.1f} s of voice runs on across words here, so the cuts rest on small dips.")
    return out
ANGS=[(1276,'x_noh'),(1088,'x_noh'),(7,'x_out')]
D=[]
for a,run in ANGS:
    Ls=json.load(open(f'{G}/{run}/ang{a}.v5.json'))['lines']; F=S.F_(a); lines=[]
    for i,l in enumerate(Ls):
        ws=[[w['word'],w['start'],w['end']] for w in l['words'] if not is_marker(w['word'])]
        e=dict(line=i+1,text=l.get('text',''),words=ws)
        ap=A.get((a,i+1)); e['fin']='final' if ap and ap['cuts'] is None else ('part' if ap else '')
        o=R.get((a,i+1)); rs=reasons(o,[w[0] for w in ws]) if o else []
        if rs: e['why']=rs
        if ws:
            t0=round(max(0.0,ws[0][1]-.25),2); t1=round(ws[-1][2]+.25,2); e['t0'],e['t1']=t0,t1
            v=F.v[int(t0*100):int(t1*100)]; e['env']=[int(x) for x in np.clip((v+30)/50*100,0,100)][::3]
            e['clip']=f'clips/a{a}_{i+1}.wav'
            subprocess.run(['ffmpeg','-loglevel','error','-y','-i',audio(a),'-ss',str(t0),'-t',str(round(t1-t0,2)),'-ac','1','-ar','16000','-c:a','pcm_s16le',f'{OUT}/{e["clip"]}'],check=True)
        lines.append(e)
    D.append(dict(ang=a,lines=lines))
    print(a,len(lines),'flagged',sum(1 for x in lines if 'why' in x),'final',sum(1 for x in lines if x['fin']=='final'),'part',sum(1 for x in lines if x['fin']=='part'))
json.dump(D,open(f'{OUT}/angs.json','w'),ensure_ascii=False)
