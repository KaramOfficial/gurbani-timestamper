"""Shared add-ons for the listening review pages built from risk_tpl.html."""
import os
D=os.path.dirname(os.path.abspath(__file__))
def rd(n): return open(os.path.join(D,n)).read()
def handcut(t):
    """Hold a cut on a strip to move it by hand in a magnified popup; saved as kind 'cut'."""
    t=t.replace('</style>',rd('handcut.css')+'</style>',1)
    t=t.replace('<main id="list"></main>','<main id="list"></main>\n'+rd('handcut.html'),1)
    a="W.map((w,j)=>`<div class=\"w${e.diff.includes(j)?' d':''}\" data-j=\"${j}\" style=\"left:${X(w[1])};width:calc(${X(w[2])} - ${X(w[1])})\">${esc(w[0].replace(/[.;,]/g,''))}</div>`).join('')+'<div class=\"cur\"></div></div>'"
    assert a in t; t=t.replace(a,a.replace("+'<div class=\"cur\"></div></div>'","+(e.hc||[]).map(t=>`<div class=\"hc\" style=\"left:${X(t)}\"></div>`).join('')+'<div class=\"cur\"></div></div>'"))
    a="changed:e.diff,"; assert a in t; t=t.replace(a,"changed:e.diff,hand:cutsOf(i),")
    a="document.getElementById('list').addEventListener('click',ev=>{"; assert a in t; t=t.replace(a,rd('handcut.js')+'\n'+a,1)
    a="db.collection('ticks').onSnapshot(s=>{if(s.metadata&&s.metadata.fromCache&&!s.docs.length)return;for(const k in ticks)delete ticks[k];s.docs.forEach(d=>{const x=d.data();if(x.kind==='note')"
    assert a in t; t=t.replace(a,a.replace("s.docs.forEach(d=>{const x=d.data();if(x.kind==='note')","const cd=[];s.docs.forEach(d=>{const x=d.data();if(x.kind==='cut'){cd.push([d.id,x]);return}if(x.kind==='note')"))
    a="else ticks[d.id]=x});show()"; assert a in t; t=t.replace(a,"else ticks[d.id]=x});cutsFromSnapshot(cd);show()")
    a="let ctx=null,src=null,raf=0;"; assert a in t; t=t.replace(a,a+"const XS=[];",1)
    a="function stop(){if(src){try{src.stop()}catch(e){}src=null}"; assert a in t; t=t.replace(a,a+"XS.forEach(x=>{try{x.stop()}catch(e){}});XS.length=0;",1)
    return t
def soft_start(t,ms=15):
    """One fade shape for every word the page plays (strips, magnified view, dips):
    in = quarter sine (equal power: keeps the quiet start of a ਹ, no click), out = raised cosine (smooth to silence)."""
    a="gn.gain.setValueAtTime(0,t);gn.gain.linearRampToValueAtTime(1,t+.004);gn.gain.setValueAtTime(1,t+Math.max(.004,d-.006));gn.gain.linearRampToValueAtTime(0,t+d);"
    assert a in t; t=t.replace(a,"env(gn.gain,t,d,FADE.in,FADE.out);")
    a="async function play(i,el,a,b,word){"; assert a in t
    t=t.replace(a,"const FADE={in:%s,out:.012,dipOut:.04,dipGap:.06};const CIN=new Float32Array(64).map((_,k)=>Math.sin(k/63*Math.PI/2)),COUT=new Float32Array(64).map((_,k)=>.5+.5*Math.cos(k/63*Math.PI));\nfunction env(g,t,d,fi,fo){const s=Math.min(1,(d-.002)/(fi+fo));fi*=s;fo*=s;g.setValueCurveAtTime(CIN,t,fi);g.setValueCurveAtTime(COUT,t+d-fo,fo)}\n"%(ms/1000)+a,1)
    return t
