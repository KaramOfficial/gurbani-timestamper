import sys,json,time,os
sys.path.insert(0,'/home/user/gurbani-timestamper/lib'); sys.path.insert(0,'/home/user/gurbani-timestamper')
import v5align as V, detect_ic
from rules import get_rules
W='/tmp/claude-0/s/362291859408/scratchpad/work'
suffix=os.environ.get('SUF','v5'); wj=json.loads(os.environ.get('WJ','{}'))
sess=detect_ic.make_session('/tmp/claude-0/s/362291859408/scratchpad/model/indicconformer-pa-ctc-fp32.onnx')
for a in [int(x) for x in sys.argv[1:]]:
    d=json.load(open(f'/home/user/karamofficial/gurbani-checker/data/backup/v4-files/ang{a}.v4.json'))
    wav=V.load_audio(f'{W}/audio/ang{a}.mp3')
    pins=V.load_pins(f'/home/user/gurbani-timestamper/overrides/ang{a}.json',d) if os.environ.get('PINS') else {}
    t=time.time(); out,rep=V.align_job(d,wav,sess,get_rules('sggs'),w=wj,pins=pins)
    json.dump(out,open(f'{W}/out/ang{a}.{suffix}.json','w'),ensure_ascii=False)
    json.dump(rep,open(f'{W}/out/ang{a}.{suffix}.rep.json','w'),ensure_ascii=False)
    print(a,round(time.time()-t,1),flush=True)
