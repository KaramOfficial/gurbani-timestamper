"""usage: make_html.py OUTDIR  (reads OUTDIR/data.json, OUTDIR/header.html) -> OUTDIR/index.html"""
import sys, json
OUT = sys.argv[1]
s = open('/home/claude/testset/raw/hard22.html').read()
s = s.replace('<title>Refined timestamps: hard lines</title>', '<title>Timestamper v5: test set</title>')
s = s.replace(s[s.find('<meta name="claude:search" content="'):s.find('">', s.find('<meta name="claude:search"')) + 2],
  '<meta name="claude:search" content="A listening checker for a Gurbani word timestamper. Each test line plays the recording with the new v5 word timings, the old V4 timings, or the listener\'s own final timings, flags low-confidence boundaries, and lets the listener mark words as starting or ending early or late with a note. Like an audio karaoke timing checker comparing old and new cuts.">')
i = s.find('<header>'); j = s.find('</header>') + len('</header>')
s = s[:i] + open(OUT + '/header.html').read() + s[j:]
k = s.find('<footer>'); k2 = s.find('</footer>') + len('</footer>')
s = s[:k] + open(OUT + '/footer.html').read() + s[k2:]
a = s.find('<script id="data" type="application/json">') + len('<script id="data" type="application/json">'); b = s.find('</script>', a)
data = json.dumps(json.load(open(OUT + '/data.json')), ensure_ascii=False).replace('</', '<\\/')
s = s[:a] + data + s[b:]
rep = [
 ("const VERS=[['ref','New','--grn'],['v4','Old (V4)','--mut']];", "const VERS=[['ref','New (v5)','--grn'],['v4','Old (V4)','--mut'],['fin','Your final','--pru']];"),
 ("${VERS.map(v=>`<button data-i=\"${i}\"", "${VERS.filter(v=>e.v[v[0]]).map(v=>`<button data-i=\"${i}\""),
 ("ts-marks-v3", "ts-marks-v5"),
 ("[${m.ver==='ref'?'New':'Old V4'}", "[${m.ver==='ref'?'New v5':m.ver==='fin'?'Your final':'Old V4'}"),
 ("<h3>${i+1}. ${esc(e.title)} <span", "<h3>${i+1}. ${esc(e.title)}${e.nlow?` <span class=\"lc\">${e.nlow} low-confidence</span>`:''} <span"),
]
for o, n in rep:
    assert o in s, o
    s = s.replace(o, n)
s = s.replace('</style>', '.lc{color:var(--car);font-size:15px;font-weight:400}\n</style>', 1)
open(OUT + '/index.html', 'w').write(s)
print(len(s))
