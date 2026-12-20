import json,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
W=os.path.dirname(os.path.abspath(__file__))
V4='/home/user/karamofficial/gurbani-checker/data/backup/v4-files'
suf=sys.argv[1] if len(sys.argv)>1 else 'v5'
def overrides(suf, quiet=False):
    ov=json.load(open('/home/user/gurbani-timestamper/overrides/ang196.json'))
    p=f'{W}/out/ang196.{suf}.json'
    if not os.path.exists(p): return None
    d=json.load(open(p)); v4=json.load(open(f'{V4}/ang196.v4.json'))
    bad=[]; errs=[]
    for ln,wp,ns in ov:
        for w,w0 in zip(d['lines'][ln-1]['words'],v4['lines'][ln-1]['words']):
            if w['word'].startswith(wp) and w['start'] is not None:
                e=w['start']-ns; errs.append(abs(e))
                if not quiet: print(f'  196/{ln} {wp:8s} truth {ns:7.2f} v4 {w0["start"]:7.2f} {suf} {w["start"]:7.2f} err {e:+.2f}')
                if abs(e)>0.05: bad.append((ln,wp,round(e,2)))
                break
    print(f'Ang 196 overrides: {len(errs)-len(bad)}/{len(errs)} within 50 ms, worst {max(errs):.2f}')
    return bad
if __name__=='__main__':
    overrides(suf)
    from score import run; run(suf)
