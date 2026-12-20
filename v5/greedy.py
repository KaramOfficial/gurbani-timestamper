import sys,json
sys.path.insert(0,'/home/user/gurbani-timestamper/lib'); sys.path.insert(0,'/home/user/gurbani-timestamper')
import v5align as V, detect_ic, numpy as np
W='/tmp/claude-0/s/362291859408/scratchpad/work'
toks=json.load(open('/tmp/claude-0/s/362291859408/scratchpad/toks.json')) if False else None
import re
src=open('/home/user/gurbani-timestamper/lib/tokens.js').read()
vocab=json.loads(src[src.index('['):src.rindex(']')+1])
sess=detect_ic.make_session('/tmp/claude-0/s/362291859408/scratchpad/model/indicconformer-pa-ctc-fp32.onnx')
a=int(sys.argv[1]); wav=V.load_audio(f'{W}/audio/ang{a}.mp3')
for spec in sys.argv[2:]:
    t0,t1=map(float,spec.split(':'))
    lp,sh=V.posteriors(sess,wav,t0,t1)
    am=lp.argmax(1); out=[]; prev=-1
    for i,k in enumerate(am):
        if k!=prev and k!=len(vocab)-1 and k<len(vocab): out.append(f'{t0+i*sh:.2f}{vocab[k]}')
        prev=k
    print(spec,' '.join(out))
