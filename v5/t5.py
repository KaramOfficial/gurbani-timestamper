import sys,json,time
sys.path.insert(0,'/home/user/gurbani-timestamper/lib'); sys.path.insert(0,'/home/user/gurbani-timestamper')
import v5align as V, detect_ic
from rules import get_rules
W='/tmp/claude-0/s/362291859408/scratchpad/work'
a=int(sys.argv[1]); lines=[int(x) for x in sys.argv[2].split(',')]
d=json.load(open(f'/home/user/karamofficial/gurbani-checker/data/backup/v4-files/ang{a}.v4.json'))
wav=V.load_audio(f'{W}/audio/ang{a}.mp3')
sess=detect_ic.make_session('/tmp/claude-0/s/362291859408/scratchpad/model/indicconformer-pa-ctc-fp32.onnx')
sub=dict(d); sub['lines']=[L if i+1 in lines or i in lines or i+2 in lines else {'words':[]} for i,L in enumerate(d['lines'])]
t=time.time(); out,rep=V.align_job(sub,wav,sess,get_rules('sggs'))
print('time',round(time.time()-t,1))
for r in rep['lines']:
    if r and r['line'] in lines:
        print('line',r['line'],r['region'],'pace',r['pace'])
        for w in r['words']: print('  ',w['word'],w['sung'],'v4',w['v4'],'->',w['start'],w['end'],'m',w['margin_start'],w['margin_end'],'q',w['quiet_frac'],'v',w['voiced_frac'],w['cand_start'][:3])
