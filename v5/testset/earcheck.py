import json,sys
S=sys.argv[1]
chk=[(1389,4,'ਗਹੀ','s',45.33),(1356,24,'ਬਿਚਰਤੇ','s',271.90),(726,20,'ਖਰਚੁ','e',213.23),(726,20,'ਲੈ','s',213.26),
     (1430,57,'ਸਭੈ','s',446.68),(377,40,'ਆਸਾ','s',282.29),(548,19,'ਵਾਰ','s',181.40),(548,19,'੪','e',183.96),(466,17,'ਵਿਚਿ.','s',144.14),(8,42,'ਵਾਵਣਹਾਰੇ','s',288.59)]
for a,l,wd,k,t in chk:
    x=next((x for x in json.load(open(f'out/{S}/ang{a}.json'))['rep']['lines'] if x and x['line']==l),None)
    if not x: print('missing',a,l); continue
    w=next((w for w in x['words'] if w['word']==wd),None)
    v=w['start'] if k=='s' else w['end']
    print(('OK ' if abs(v-t)<=0.05 else 'BAD'),a,l,wd,k,v,'want',t)
