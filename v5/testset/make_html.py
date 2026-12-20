"""usage: make_html.py OUTDIR  (reads OUTDIR/data.json, OUTDIR/header.html) -> OUTDIR/index.html"""
import sys, json, os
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
 ("const VERS=[['ref','New','--grn'],['v4','Old (V4)','--mut']];", "const VERS=[['ref','"+os.environ.get('REFLABEL','New (v5)')+"','--grn'],['v4','"+os.environ.get('V4LABEL','Old (V4)')+"','--mut'],['fin','Your final','--pru']];"),
 ("let a=w[1]-0.05,b=w[2]+0.22;", "let a=w[1]-0.05,b=w[8]?Math.min(w[2]+0.22,w[8]):w[2]+0.22;"),
 ("b=Math.max(...L.map(w=>w[2]))+0.4;", "b=Math.max(...L.map(w=>w[8]?Math.min(w[2]+0.4,Math.max(w[2],w[8])):w[2]+0.4));"),
 ("${VERS.map(v=>`<button data-i=\"${i}\"", "${VERS.filter(v=>e.v[v[0]]).map(v=>`<button data-i=\"${i}\""),
 ("ts-marks-v3", "ts-marks-v5"),
 ("[${m.ver==='ref'?'New':'Old V4'}", "[${m.ver==='ref'?'New v5':m.ver==='fin'?'Your final':'Old V4'}"),
 ("<h3>${i+1}. ${esc(e.title)} <span", "<h3>${i+1}. ${e.listen?'<span class=\"lt\">Listen</span> ':''}${esc(e.title)}${e.nlow?` <span class=\"lc\">${e.nlow} low-confidence</span>`:''} <span"),
 ("return `<span>${esc(tok)}</span>`}).join(' ');", "return `<span>${esc(tok)}</span>`}).join(' ')+L.map((w,k)=>w[6]?` <button class=\"gw rfw\" data-i=\"${i}\" data-k=\"${k}\" title=\"Sung here but not written: it goes in the verse marker\">${esc(w[0])}</button>`:'').join('')+` <button class=\"vm\" data-line=\"${i}\" aria-label=\"Verse marker: play the whole line${L.some(w=>w[6])?' with what is sung after it':''}\" title=\"Play the whole line${L.some(w=>w[6])?' with what is sung after it':''}\">॥</button>`;"),
 ("<section class=\"ex\" id=\"x${i}\">", "<section class=\"ex${e.listen?' lx':''}\" id=\"x${i}\">"),
 ("<button class=\"w${f?' f':''}", "<button class=\"w${f?' f':''}${isNew&&w[4]&&w[4].includes('listen')?' ls':''}"),
 ("<p class=\"gur\" id=\"g${i}\"></p>", "${e.listen?`<p class=\"lq\">${esc(e.listen)}</p>`:''}<p class=\"gur\" id=\"g${i}\"></p>"),
 ("<div class=\"top\"><button class=\"act alt\" id=\"expall\" aria-pressed=\"false\">Expand all</button>", "<div class=\"top\"><button class=\"act alt\" id=\"expall\" aria-pressed=\"false\">Expand all</button><button class=\"act alt\" id=\"lonly\" aria-pressed=\"false\">Only Listen (${EX.filter(e=>e.listen).length})</button>"),
]
for o, n in rep:
    assert o in s, o
    s = s.replace(o, n)
s = s.replace('</style>', '.lc{color:var(--car);font-size:15px;font-weight:400}\n.lt{display:inline-block;background:var(--lis);color:#fff;border-radius:6px;padding:1px 8px;font-size:14px;font-weight:600;vertical-align:2px}\n.lq{margin:4px 0 8px;padding:6px 10px;border-left:4px solid var(--lis);background:var(--panel);max-width:76ch}\n:root{--lis:light-dark(#7b2cbf,#c77dff)}\n.ex.lx{border-left:6px solid var(--lis);padding-left:12px;background:color-mix(in srgb,var(--lis) 7%,transparent)}\n.w.ls{border:2px solid var(--lis);box-shadow:0 0 0 2px color-mix(in srgb,var(--lis) 25%,transparent)}\n.w.ls i{color:var(--lis)}\n.gw.rfw{color:var(--mut);font-style:italic}\n.vm{font:inherit;color:var(--grn);background:none;border:1px solid var(--grn);border-radius:6px;padding:0 8px;margin-left:4px;cursor:pointer}\n#lonly[aria-pressed=true]{background:var(--lis);border-color:var(--lis);color:#fff}\n</style>', 1)
s = s.replace("document.body.insertAdjacentHTML('beforeend','<div class=\"bar\">", "document.getElementById('lonly').addEventListener('click',ev=>{const b=ev.currentTarget,on=b.getAttribute('aria-pressed')!=='true';b.setAttribute('aria-pressed',on);EX.forEach((e,i)=>{document.getElementById('x'+i).hidden=on&&!e.listen})});\ndocument.body.insertAdjacentHTML('beforeend','<div class=\"bar\">", 1)
open(OUT + '/index.html', 'w').write(s)
print(len(s))
