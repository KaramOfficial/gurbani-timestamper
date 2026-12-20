import json,pickle,sys,os,subprocess,numpy as np,librosa,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path[:0]=['/home/claude/gurbani-timestamper/lib','/home/claude/gurbani-timestamper','/home/claude/work/scripts']
import candidates as CD
from trim import level, trim_word
from markers import is_marker
OUT='/home/claude/work/candpage'
O=json.load(open('/home/claude/testset/original.json'))
items=[]
# the 35 cuts still off (fast pass c0 vs finals)
for e in O:
    x=next(x for x in json.load(open(f"/home/claude/work/out/c0/ang{e['ang']}.json"))['rep']['lines'] if x and x['line']==e['line'])
    lv=level(f"/home/claude/work/audio/ang{e['ang']}.mp3")
    for k,(w,f) in enumerate(zip(x['words'],e['new'])):
        te=trim_word(lv,w['start'],w['end'],20,0.05,lead=False)[1]
        for kind,v,t in (('start',w['start'],f[1]),('end',te,f[2])):
            if abs(v-t)>0.05:
                items.append(dict(group='off',ang=e['ang'],line=e['line'],word=w['word'],kind=kind,final=t,fast=v,
                    fw=[f[1],f[2]],aw=[w['start'],te]))
# vowel-onset examples
for a,l,wd in [(594,11,'ਹੀ.'),(77,11,'ਉਦਰੈ'),(368,2,'ਆਸਾ,'),(99,12,'ਅਥਾਹ'),(951,8,'ਅੰਤਰਿ'),(77,2,'ਹਰਿ')]:
    e=next(e for e in O if e['ang']==a and e['line']==l)
    x=next(x for x in json.load(open(f"/home/claude/work/out/c0/ang{a}.json"))['rep']['lines'] if x and x['line']==l)
    lv=level(f"/home/claude/work/audio/ang{a}.mp3")
    for w,f in zip(x['words'],e['new']):
        if w['word']==wd:
            te=trim_word(lv,w['start'],w['end'],20,0.05,lead=False)[1]
            items.append(dict(group='vowel',ang=a,line=l,word=wd,kind='start',final=f[1],fast=w['start'],fw=[f[1],f[2]],aw=[w['start'],te])); break
for n,it in enumerate(items):
    a=it['ang']; c=0.5*(it['final']+it['fast'])
    t0=max(0,min(it['final'],it['fast'])-0.7); t1=max(it['final'],it['fast'])+0.7
    y,sr=librosa.load(f'/home/claude/work/audio/ang{a}.mp3',sr=16000,offset=t0,duration=t1-t0)
    S=librosa.amplitude_to_db(np.abs(librosa.stft(y,n_fft=512,hop_length=80)),ref=np.max)
    fig,ax=plt.subplots(figsize=(7,2.2))
    ax.imshow(S[:160],origin='lower',aspect='auto',extent=[t0,t0+len(y)/sr,0,5000],cmap='magma',vmin=-70)
    F=pickle.load(open(f'/home/claude/work/cache/ang{a}.feat.pkl','rb'))
    C=CD.candidates(F,int(t0/0.01),int((t0+len(y)/sr)/0.01),1.5)
    for i in C: ax.axvline(i*0.01,ymin=0,ymax=0.14,color='#33e0ff',lw=2)
    ax.axvline(it['final'],color='white',lw=2.5); ax.axvline(it['fast'],color='#7CFC00',lw=2.5,ls='--')
    ax.set_yticks([]); ax.tick_params(labelsize=8)
    plt.tight_layout(); plt.savefig(f'{OUT}/img/{n}.png',dpi=70); plt.close(fig)
    it['img']=f'img/{n}.png'; it['clip']=f'clips/{n}.mp3'; it['t0']=round(t0,3)
    subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{t0:.3f}','-t',f'{t1-t0:.3f}','-i',f'/home/claude/work/audio/ang{a}.mp3','-ac','1','-b:a','64k',f'{OUT}/clips/{n}.mp3'],check=True)
    C2={int(i):sorted(v) for i,v in C.items()}
    near=min(C2,key=lambda i:abs(i*0.01-it['final'])) if C2 else None
    it['nearest']=(', '.join(C2[near]), round(near*0.01-it['final'],2)) if near is not None else None
json.dump(items,open(f'{OUT}/items.json','w'),ensure_ascii=False)
print(len(items))
